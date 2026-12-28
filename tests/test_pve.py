"""Tests fuer den Proxmox-VE-Scan ueber die PVE-API (read-only, E-9, Backlog #112 #13).

Fixture: lokaler HTTP-Server (127.0.0.1, ephemerer Port), der die read-only Endpunkte
/api2/json/nodes, .../qemu, .../lxc, .../config, .../agent/... und .../cluster/sdn/...
answered. Kein PVE noetig. Alle IPs sind TEST-NET-Adressen (192.0.2.0/24) - keine echten
Netzwerkdaten.
"""

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, ClassVar

import pytest

from app import logsetup
from app.config import Settings
from app.scanner import categorize, pve
from app.settings_schema import FIELDS

SECRET = "11111111-2222-3333-4444-555555555555"
TOKEN_ID = "root@pam!fox_netmap"

NODES = {"data": [{"node": "pve1", "status": "online", "cpu": 0.1, "maxcpu": 8}]}
QEMU = {
    "data": [
        {"vmid": 100, "name": "vm-web", "status": "running", "mem": 1024, "maxmem": 2048},
        {"vmid": 101, "name": "tpl-win", "status": "stopped", "template": 1},  # Template -> ueberspringen
        {"vmid": 102, "name": "vm-off", "status": "stopped"},
    ]
}
LXC = {"data": [{"vmid": 200, "name": "ct-db", "status": "running"}]}
CFG_VM100 = {
    "data": {
        "net0": "virtio=52:54:00:12:34:56,bridge=vmbr0",
        "net1": "virtio=52:54:00:12:34:57,bridge=vmbr1",
        "cores": 2,
        "memory": 4096,
        "ostype": "l26",
    }
}
CFG_VM102 = {"data": {"net0": "virtio=52:54:00:00:00:66,bridge=vmbr0"}}  # kein Agent, keine IP
CFG_CT200 = {"data": {"net0": "name=eth0,bridge=vmbr0,hwaddr=52:54:00:AA:BB:CC,ip=192.0.2.20/24"}}
# echtes PVE verpackt die Agent-Antwort in data.result (bis 2.8.3 bildete diese Fixture data=[...] nach)
AGENT_100 = {
    "data": {
        "result": [
            {"name": "lo", "ip-addresses": [{"ip-address": "127.0.0.1"}]},
            {
                "name": "docker0",
                "hardware-address": "02:42:00:00:00:01",
                "ip-addresses": [{"ip-address": "172.17.0.1"}],
            },
            {
                "name": "eth0",
                "hardware-address": "52:54:00:12:34:56",
                "ip-addresses": [{"ip-address": "192.0.2.10"}, {"ip-address": "fe80::1"}],
            },
        ]
    }
}
SDN_VNETS = {"data": [{"vnet": "vlan10", "zone": "simple"}]}
SDN_SUBNETS = {"data": [{"subnet": "192.0.2.0/26", "gateway": "192.0.2.1", "snat": 0}, {"subnet": "kaputt"}]}


class PveHandler(BaseHTTPRequestHandler):
    seen_headers: ClassVar[list[dict[str, str]]] = []
    agent_http: ClassVar[int] = 200
    sdn_http: ClassVar[int] = 200
    expected_auth: ClassVar[str] = ""  # gesetzt: falscher Header -> 401 wie echtes PVE

    def _json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        type(self).seen_headers.append(dict(self.headers))
        if type(self).expected_auth and self.headers.get("Authorization", "") != type(self).expected_auth:
            self._json({"data": None}, status=401)  # PVE: Token unbekannt/Secret falsch
            return
        p = self.path
        if p == "/api2/json/cluster/sdn/vnets":
            self._json(SDN_VNETS) if type(self).sdn_http == 200 else self._json(
                {"data": None}, status=type(self).sdn_http
            )
        elif p == "/api2/json/cluster/sdn/vnets/vlan10/subnets":
            self._json(SDN_SUBNETS) if type(self).sdn_http == 200 else self._json(
                {"data": None}, status=type(self).sdn_http
            )
        elif p == "/api2/json/nodes":
            self._json(NODES)
        elif p == "/api2/json/nodes/pve1/qemu":
            self._json(QEMU)
        elif p == "/api2/json/nodes/pve1/lxc":
            self._json(LXC)
        elif p == "/api2/json/nodes/pve1/qemu/100/config":
            self._json(CFG_VM100)
        elif p == "/api2/json/nodes/pve1/qemu/102/config":
            self._json(CFG_VM102)
        elif p == "/api2/json/nodes/pve1/lxc/200/config":
            self._json(CFG_CT200)
        elif p == "/api2/json/nodes/pve1/qemu/100/agent/network-get-interfaces":
            if type(self).agent_http == 200:
                self._json(AGENT_100)
            else:
                self._json({"data": None}, status=type(self).agent_http)
        elif p == "/api2/json/nodes/pve1/qemu/102/agent/network-get-interfaces":
            self._json({"data": None}, status=500)  # Agent nicht installiert
        else:
            self._json({"data": None}, status=404)

    def log_message(self, *args: Any) -> None:
        pass


@pytest.fixture()
def pve_server():
    logsetup.reset_run_warnings()  # warn_once-Zustand pro Test zuruecksetzen
    PveHandler.seen_headers = []
    PveHandler.agent_http = 200
    PveHandler.sdn_http = 200
    PveHandler.expected_auth = ""
    srv = ThreadingHTTPServer(("127.0.0.1", 0), PveHandler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield srv.server_address[1]
    srv.shutdown()
    t.join(timeout=5)


def make_settings(**kw: Any) -> Settings:
    base: dict[str, Any] = {"auth_enabled": False}
    base.update(kw)
    return Settings(**base)


def full_settings(url: str) -> Settings:
    return make_settings(
        pve_enabled=True,
        pve_urls=url,
        pve_user="root@pam",
        pve_token_id=TOKEN_ID,
        pve_token_secret=SECRET,
    )


def test_normalize_base_defaults_and_path() -> None:
    assert pve.normalize_base("https://pve.local") == "https://pve.local:8006/api2/json"
    assert pve.normalize_base("https://pve.local:8006/api2/json") == "https://pve.local:8006/api2/json"
    assert pve.normalize_base("http://192.0.2.9:8006") == "http://192.0.2.9:8006/api2/json"
    assert pve.normalize_base("https://pve.local:8443/") == "https://pve.local:8443/api2/json"
    with pytest.raises(ValueError):
        pve.normalize_base("https://user:pass@pve.local:8006")  # S-8: keine Zugangsdaten in der URL


def test_parse_pve_urls_skips_invalid(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        bases = pve.parse_pve_urls("https://pve1.local, bla, https://pve1.local, https://pve2.local:8006/api2/json")
    assert bases == ["https://pve1.local:8006/api2/json", "https://pve2.local:8006/api2/json"]
    assert "bla" in caplog.text


def test_parse_net_mac_and_ip() -> None:
    assert pve.parse_net_mac("virtio=52:54:00:12:34:56,bridge=vmbr0") == "52:54:00:12:34:56"
    assert pve.parse_net_mac("name=eth0,bridge=vmbr0") == ""
    assert pve.parse_net_ip("name=eth0,hwaddr=52:54:00:AA:BB:CC,ip=192.0.2.20/24") == "192.0.2.20"
    assert pve.parse_net_ip("virtio=52:54:00:12:34:56,bridge=vmbr0") == ""


def test_parse_nics_multiple() -> None:
    cfg = {
        "net0": "virtio=52:54:00:12:34:56,bridge=vmbr0",
        "net1": "hwaddr=52:54:00:AA:BB:CC,ip=192.0.2.20/24",
        "scsi0": "local:32",
    }
    assert pve.parse_nics(cfg) == [
        {"net": "net0", "mac": "52:54:00:12:34:56", "ip": ""},
        {"net": "net1", "mac": "52:54:00:aa:bb:cc", "ip": "192.0.2.20"},
    ]


def test_api_get_sends_pveapitoken_header(pve_server: int) -> None:
    base = f"http://127.0.0.1:{pve_server}/api2/json"
    data = pve.api_get(base, "/nodes", auth=f"{TOKEN_ID}={SECRET}")
    assert data["data"][0]["node"] == "pve1"
    auth = [h.get("Authorization", "") for h in PveHandler.seen_headers]
    assert auth == [f"PVEAPIToken={TOKEN_ID}={SECRET}"]


def test_api_get_error_contains_no_secret(pve_server: int, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING), pytest.raises(pve.PveError) as exc:
        pve.api_get(f"http://127.0.0.1:{pve_server}/api2/json", "/missing", auth=f"{TOKEN_ID}={SECRET}")
    assert SECRET not in str(exc.value)
    assert SECRET not in caplog.text


def test_stage_disabled_by_default() -> None:
    devs, parent, sdn = pve.pve_stage(make_settings(), [])
    assert devs == [] and parent == {} and sdn == []


def test_stage_incomplete_config_warns_once(caplog: pytest.LogCaptureFixture) -> None:
    s = make_settings(pve_enabled=True, pve_urls="https://pve.local")  # User/Token fehlen
    with caplog.at_level(logging.WARNING):
        devs, parent, sdn = pve.pve_stage(s, [])
    assert devs == [] and parent == {} and sdn == []
    assert "NETZ_PVE" in caplog.text


def test_stage_full_flow(pve_server: int) -> None:
    live = [{"ip": "192.0.2.1", "mac": "aa:bb:cc:dd:ee:ff", "hostname": "pve1"}]
    devs, parent, sdn = pve.pve_stage(full_settings(f"http://127.0.0.1:{pve_server}"), live)
    by_mac = {d["mac"]: d for d in devs}
    assert set(by_mac) == {"52:54:00:12:34:56", "52:54:00:aa:bb:cc", "52:54:00:00:00:66"}  # Template 101 fehlt
    vm = by_mac["52:54:00:12:34:56"]
    assert vm["ip"] == "192.0.2.10"  # aus dem Guest-Agent
    assert vm["hostname"] == "vm-web"
    assert vm["source"] == "pve"
    assert vm["pve"]["type"] == "qemu" and vm["pve"]["vmid"] == "100" and vm["pve"]["status"] == "running"
    assert vm["pve"]["cores"] == "2" and vm["pve"]["memory"] == "4096" and vm["pve"]["ostype"] == "l26"
    assert vm["pve"]["nics"] == [
        {"net": "net0", "mac": "52:54:00:12:34:56", "ip": ""},
        {"net": "net1", "mac": "52:54:00:12:34:57", "ip": ""},
    ]
    ct = by_mac["52:54:00:aa:bb:cc"]
    assert ct["ip"] == "192.0.2.20"  # statische IP aus net0
    assert ct["pve"]["type"] == "lxc"
    assert by_mac["52:54:00:00:00:66"]["ip"] == ""  # Agent 500, kein ARP-Eintrag
    # SDN-Subnetze (gueltige CIDR; "kaputt" wird verworfen)
    assert sdn == ["192.0.2.0/26"]
    # Anbindung an den PVE-Host (per Hostname 'pve1' im Live-Scan gefunden)
    assert parent == {
        "52:54:00:12:34:56": "aa:bb:cc:dd:ee:ff",
        "52:54:00:aa:bb:cc": "aa:bb:cc:dd:ee:ff",
        "52:54:00:00:00:66": "aa:bb:cc:dd:ee:ff",
    }


def test_stage_agent_down_falls_back_to_arp(pve_server: int, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.scanner import discover

    PveHandler.agent_http = 500  # vm-web-Agent antwortet 500 -> ARP-Fallback
    monkeypatch.setattr(
        discover, "arp_table", lambda: {"192.0.2.99": "52:54:00:12:34:56"}
    )  # {ip: mac} wie /proc/net/arp
    devs, _parent, _sdn = pve.pve_stage(full_settings(f"http://127.0.0.1:{pve_server}"), [])
    by_mac = {d["mac"]: d for d in devs}
    assert by_mac["52:54:00:12:34:56"]["ip"] == "192.0.2.99"


def test_stage_unreachable_warns_once(caplog: pytest.LogCaptureFixture) -> None:
    s = full_settings("http://127.0.0.1:1")  # Port 1: Verbindung abgelehnt
    with caplog.at_level(logging.WARNING):
        devs, parent, sdn = pve.pve_stage(s, [])
    assert devs == [] and parent == {} and sdn == []
    assert "PVE-API nicht erreichbar" in caplog.text
    assert SECRET not in caplog.text


def test_sdn_subnet_cidrs_filters_invalid(caplog: pytest.LogCaptureFixture) -> None:
    logsetup.reset_run_warnings()
    with caplog.at_level(logging.WARNING):
        out = pve.sdn_subnet_cidrs([{"subnet": "192.0.2.0/26"}, {"subnet": "kaputt"}, {"subnet": "2001:db8::/64"}])
    assert out == ["192.0.2.0/26", "2001:db8::/64"]
    assert "kaputt" in caplog.text


def test_sdn_subnet_cidrs_pve9_zone_key() -> None:
    # PVE 9: Subnetz als kombinierter Schluessel "<zone>-<ip>-<prefix>" (z. B. orgtest-10.99.0.0-24)
    logsetup.reset_run_warnings()
    out = pve.sdn_subnet_cidrs([{"subnet": "orgtest-10.99.0.0-24"}, {"subnet": "10.10.0.0/24"}])
    assert out == ["10.10.0.0/24", "10.99.0.0/24"]


def test_fetch_sdn_subnets_ok(pve_server: int) -> None:
    base = f"http://127.0.0.1:{pve_server}/api2/json"
    subs = pve.fetch_sdn_subnets(base, auth=f"{TOKEN_ID}={SECRET}", verify=True, timeout=5)
    # Rohliste enthaelt auch den ungueltigen Eintrag - Filtern macht sdn_subnet_cidrs
    assert subs == [
        {"subnet": "192.0.2.0/26", "gateway": "192.0.2.1", "vnet": "vlan10", "snat": False},
        {"subnet": "kaputt", "gateway": "", "vnet": "vlan10", "snat": False},
    ]


def test_stage_sdn_forbidden_warns_once(pve_server: int, caplog: pytest.LogCaptureFixture) -> None:
    PveHandler.sdn_http = 403  # Rolle ohne SDN.Audit
    logsetup.reset_run_warnings()
    with caplog.at_level(logging.WARNING):
        devs, _parent, sdn = pve.pve_stage(full_settings(f"http://127.0.0.1:{pve_server}"), [])
    assert sdn == [] and len(devs) == 3
    assert "SDN.Audit" in caplog.text
    assert SECRET not in caplog.text


def test_classify_guest_vm_and_ct() -> None:
    assert categorize.classify(guest="vm") == ("Server/NAS", "pve:vm")
    assert categorize.classify(guest="ct") == ("Container", "pve:ct")
    assert categorize.classify(is_container=True) == ("Container", "docker:container")


def test_settings_schema_pve_fields() -> None:
    for key in ("pve_enabled", "pve_urls", "pve_user", "pve_token_id", "pve_token_secret", "pve_insecure_tls"):
        assert key in FIELDS, key
    assert FIELDS["pve_token_secret"].secret is True


# --- PVE-401: Leerzeichen in Token-ID/Secret und irrefuehrender SDN.Audit-Hinweis ---


def test_auth_header_value_strips_whitespace() -> None:
    s = make_settings(pve_token_id=f"  {TOKEN_ID} ", pve_token_secret=f" {SECRET}\n")
    assert pve.auth_header_value(s) == f"{TOKEN_ID}={SECRET}"


def test_stage_secret_with_whitespace_authenticates(pve_server: int, caplog: pytest.LogCaptureFixture) -> None:
    # beim Kopieren aus dem PVE-Dialog angehaengtes Leerzeichen/Zeilenende darf nicht zu HTTP 401 fuehren
    PveHandler.expected_auth = f"PVEAPIToken={TOKEN_ID}={SECRET}"
    s = make_settings(
        pve_enabled=True,
        pve_urls=f"http://127.0.0.1:{pve_server}",
        pve_user="root@pam",
        pve_token_id=f"{TOKEN_ID} ",
        pve_token_secret=f"{SECRET} \n",
    )
    with caplog.at_level(logging.WARNING):
        devs, _parent, sdn = pve.pve_stage(s, [])
    assert len(devs) == 3 and sdn == ["192.0.2.0/26"]
    assert "HTTP 401" not in caplog.text


def test_stage_401_hint_names_token_not_sdn_audit(pve_server: int, caplog: pytest.LogCaptureFixture) -> None:
    # HTTP 401 = Anmeldung abgelehnt (Token-ID/Secret), nicht fehlende Rechte -> kein SDN.Audit-Hinweis
    PveHandler.expected_auth = "PVEAPIToken=anderes@pam!x=y"
    with caplog.at_level(logging.WARNING):
        devs, _parent, sdn = pve.pve_stage(full_settings(f"http://127.0.0.1:{pve_server}"), [])
    assert devs == [] and sdn == []
    assert "HTTP 401" in caplog.text
    assert "Token-ID" in caplog.text and "Secret" in caplog.text
    assert "SDN.Audit" not in caplog.text
    assert SECRET not in caplog.text


def test_pve_http_hint_403_names_token_permission() -> None:
    assert "API Token Permission" in pve.pve_http_hint(pve.PveError("x/nodes: HTTP 403"))
    assert pve.pve_http_hint(pve.PveError("x/nodes: HTTP 404")) == ""


def test_stage_agent_403_hints_guest_agent_privilege(pve_server: int, caplog: pytest.LogCaptureFixture) -> None:
    # PVE-Agent 403: Rolle braucht VM.GuestAgent.Audit (PVE 9) bzw. VM.Monitor (PVE 8), nicht SDN.Audit
    PveHandler.agent_http = 403
    with caplog.at_level(logging.WARNING):
        devs, _parent, _sdn = pve.pve_stage(full_settings(f"http://127.0.0.1:{pve_server}"), [])
    assert devs  # Gäste kommen trotzdem (ARP-/Config-Fallback)
    assert "HTTP 403" in caplog.text
    assert "VM.GuestAgent.Audit" in caplog.text and "VM.Monitor" in caplog.text
    assert "SDN.Audit" not in caplog.text
    assert SECRET not in caplog.text


def test_pve_http_hint_403_mentions_user_acl_with_privsep() -> None:
    # Privilege Separation: Token darf nur die Schnittmenge aus Benutzer- und Token-Rechten
    hint = pve.pve_http_hint(pve.PveError("x/nodes: HTTP 403"))
    assert "Privilege Separation" in hint and "Benutzer" in hint
