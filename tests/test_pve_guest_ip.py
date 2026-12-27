"""W39 (Kai 2026-12-26): IPs und Namen von Proxmox-Gaesten, IPv6-Geister-Geraete.

Gemeldet: von mehreren laufenden Gaesten eines Testnetzes hatte nur einer eine IP. Alle Adressen hier sind
Dokumentationsadressen (192.0.2.0/24, 198.51.100.0/24, 2001:db8::/32), kein echtes Netz.
"""

from typing import Any

import pytest

from app import db, netutil
from app.scanner import discover, pipeline, pve, run
from tests.test_pipeline import NAS, PC, patched_scan  # noqa: F401 - Fixture wird per Name genutzt
from tests.test_pve import full_settings

MAC = "52:54:00:12:34:56"
BASE = "https://pve.example:8006/api2/json"


def guests(
    monkeypatch: pytest.MonkeyPatch,
    gtype: str,
    config: dict[str, Any],
    answers: dict[str, Any],
    status: str = "running",
    arp: dict[str, str] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Ein Gast (vmid 100) hinter einer gefaelschten API; `answers`: Pfadende -> Antwort oder HTTP-Status."""
    asked: list[str] = []

    def api_get(base: str, path: str, *a: Any, **k: Any) -> Any:
        asked.append(path)
        table: dict[str, Any] = {
            "/nodes": [{"node": "pve1", "status": "online"}],
            "/nodes/pve1/qemu": [],
            "/nodes/pve1/lxc": [],
            f"/nodes/pve1/{gtype}": [{"vmid": 100, "name": "gast", "status": status}],
            f"/nodes/pve1/{gtype}/100/config": config,
            **answers,
        }
        value = table.get(path, 501)
        if isinstance(value, int):
            raise pve.PveError(f"{base}{path}: HTTP {value}")
        return {"data": value}

    monkeypatch.setattr(pve, "api_get", api_get)
    monkeypatch.setattr(discover, "arp_table", lambda: arp or {})
    devs, _parent, _sdn = pve.pve_stage(full_settings("https://pve.example"), [])
    return dict(devs[0]), asked


AGENT = "/nodes/pve1/qemu/100/agent/network-get-interfaces"
LXC_IF = "/nodes/pve1/lxc/100/interfaces"
VM = {"net0": f"virtio={MAC},bridge=vmbr1"}
CT = {"net0": f"name=eth0,bridge=vmbr1,hwaddr={MAC.upper()},ip=dhcp"}


def test_agent_answer_is_wrapped_in_result(monkeypatch):
    # vorher: data.result wurde nicht gelesen - Agent-IPs kamen von echtem PVE nie an
    iface = {"name": "eth0", "hardware-address": MAC, "ip-addresses": [{"ip-address": "198.51.100.10"}]}
    dev, _ = guests(monkeypatch, "qemu", VM, {AGENT: {"result": [iface]}})
    assert dev["ip"] == "198.51.100.10" and dev["ip_hint"] == ""


def test_agent_prefers_own_nic_over_docker_bridge(monkeypatch):
    result = [
        {"name": "docker0", "hardware-address": "02:42:00:00:00:01", "ip-addresses": [{"ip-address": "172.17.0.1"}]},
        {"name": "eth0", "hardware-address": MAC, "ip-addresses": [{"ip-address": "198.51.100.10"}]},
    ]
    dev, _ = guests(monkeypatch, "qemu", VM, {AGENT: {"result": result}})
    assert dev["ip"] == "198.51.100.10"


@pytest.mark.parametrize(
    "iface",
    [
        {"name": "eth0", "hwaddr": MAC, "inet": "198.51.100.20/24"},
        {"name": "eth0", "hardware-address": MAC, "ip-addresses": [{"ip-address": "198.51.100.20", "prefix": 24}]},
    ],
)
def test_container_with_dhcp_gets_runtime_ip(monkeypatch, iface):
    dev, _ = guests(monkeypatch, "lxc", CT, {LXC_IF: [{"name": "lo", "inet": "127.0.0.1/8"}, iface]})
    assert dev["ip"] == "198.51.100.20" and dev["ip_hint"] == ""


def test_cloudinit_ip_belongs_to_the_primary_nic(monkeypatch):
    cfg = {
        **VM,
        "net1": "virtio=52:54:00:12:34:57,bridge=vmbr0",
        "ipconfig0": "ip=198.51.100.30/24,gw=198.51.100.1",
        "ipconfig1": "ip=192.0.2.30/24",
    }
    dev, _ = guests(monkeypatch, "qemu", cfg, {AGENT: 500})
    assert dev["ip"] == "198.51.100.30" and dev["ip_hint"] == ""
    assert pve.cloudinit_ip({"ipconfig0": "ip=dhcp,ip6=auto"}, "net0") == ""


def test_sdn_ipam_delivers_dhcp_ip(monkeypatch):
    answers = {
        AGENT: 500,
        "/cluster/sdn/vnets": [{"vnet": "test"}],
        "/cluster/sdn/vnets/test/subnets": [{"subnet": "198.51.100.0/24"}],
        "/cluster/sdn/ipams/pve/status": [
            {"ip": "198.51.100.1", "mac": MAC, "gateway": 1},
            {"ip": "2001:db8::40", "mac": MAC},
            {"ip": "198.51.100.40", "mac": MAC.upper(), "vmid": "100"},
        ],
    }
    dev, _ = guests(monkeypatch, "qemu", VM, answers)
    assert dev["ip"] == "198.51.100.40"


def test_ipam_is_only_asked_with_sdn(monkeypatch):
    _, asked = guests(monkeypatch, "qemu", VM, {AGENT: 500, "/cluster/sdn/vnets": []})
    assert not [p for p in asked if "ipams" in p]


def test_arp_fallback_uses_ip_to_mac_table(monkeypatch):
    # vorher: Suche mit der MAC in {ip: mac} - der Rueckfall fand nie etwas
    dev, _ = guests(monkeypatch, "qemu", VM, {AGENT: 500}, arp={"192.0.2.50": MAC})
    assert dev["ip"] == "192.0.2.50"


@pytest.mark.parametrize(
    ("gtype", "config", "answers", "hint"),
    [
        ("qemu", VM, {AGENT: 500}, "agent_disabled"),
        ("qemu", {**VM, "agent": "0"}, {AGENT: 500}, "agent_disabled"),
        ("qemu", {**VM, "agent": 1}, {AGENT: 500}, "agent_off"),
        ("qemu", {**VM, "agent": "enabled=1,type=virtio"}, {AGENT: 500}, "agent_off"),
        ("qemu", {**VM, "agent": "1"}, {AGENT: 403}, "agent_forbidden"),
        ("qemu", {**VM, "agent": "1"}, {AGENT: {"result": [{"name": "eth0"}]}}, "no_ip"),
        ("lxc", CT, {LXC_IF: 501}, "no_ip"),
    ],
)
def test_reason_for_missing_ip(monkeypatch, gtype, config, answers, hint):
    dev, _ = guests(monkeypatch, gtype, config, answers)
    assert dev["ip"] == "" and dev["ip_hint"] == hint


def test_stopped_guest_is_not_asked_and_has_no_hint(monkeypatch):
    dev, asked = guests(monkeypatch, "qemu", VM, {}, status="stopped")
    assert dev["ip_hint"] == "" and AGENT not in asked


# --- Pipeline und Datenbank ---


def _pve_guest(mac: str, **kw: Any) -> dict[str, Any]:
    info = {"type": "qemu", "vmid": "100", "node": "pve1", "status": "running"}
    return {"mac": mac, "ip": "", "hostname": "vm-aus-pve", "source": "pve", "pve": info, "ip_hint": "", **kw}


@pytest.mark.parametrize(
    ("ptr", "expected"),
    [({}, "vm-aus-pve"), ({"192.168.178.100": "echter-name"}, "echter-name")],
)
def test_pve_name_replaces_fritzbox_placeholder(patched_scan, monkeypatch, ptr, expected):  # noqa: F811
    settings, conn = patched_scan
    host = {"mac": PC, "ip": "192.168.178.100", "hostname": "PC-192-168-178-100", "active": True, "type": "LAN"}
    monkeypatch.setattr(run.tr064, "fetch_hosts_with_fallback", lambda *a, **k: [dict(host)])
    monkeypatch.setattr(run.names, "resolve_all", lambda ips, use_mdns=False: ptr)
    monkeypatch.setattr(pipeline, "pve_stage", lambda *a: ([_pve_guest(PC)], {}, []))
    dev = next(d for d in pipeline.collect_devices(settings, conn) if d["mac"] == PC)
    assert dev["hostname"] == expected


def test_pve_name_keeps_real_name(patched_scan, monkeypatch):  # noqa: F811
    settings, conn = patched_scan
    monkeypatch.setattr(pipeline, "pve_stage", lambda *a: ([_pve_guest(NAS)], {}, []))
    dev = next(d for d in pipeline.collect_devices(settings, conn) if d["mac"] == NAS)
    assert dev["hostname"] == "nas"


@pytest.mark.parametrize(("gtype", "expected"), [("qemu", ("Server/NAS", "pve:vm")), ("lxc", ("Container", "pve:ct"))])
def test_pve_guest_gets_its_category(patched_scan, monkeypatch, gtype, expected):  # noqa: F811
    # vorher: die Pipeline uebergab "qemu"/"lxc", classify() kannte nur "vm"/"ct" - Gaeste blieben "Unbekannt"
    settings, conn = patched_scan
    guest = _pve_guest(MAC, pve={"type": gtype, "vmid": "100", "node": "pve1", "status": "running"})
    monkeypatch.setattr(pipeline, "pve_stage", lambda *a: ([guest], {}, []))
    dev = next(d for d in pipeline.collect_devices(settings, conn) if d["mac"] == MAC)
    assert (dev["category"], dev["category_reason"]) == expected


def test_manual_category_of_a_guest_is_kept(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    db.upsert_device(conn, {"mac": MAC}, db.utcnow())
    db.update_device(conn, MAC, category="Client")
    db.upsert_device(conn, {"mac": MAC, "category": "Server/NAS"}, db.utcnow())
    assert db.list_devices(conn)[0]["category"] == "Client"


def test_ip_hint_is_stored_and_cleared(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    db.upsert_device(conn, {"mac": MAC, "ip_hint": "agent_off"}, db.utcnow())
    assert db.list_devices(conn)[0]["ip_hint"] == "agent_off"
    db.upsert_device(conn, {"mac": MAC, "ip": "198.51.100.10"}, db.utcnow())
    assert db.list_devices(conn)[0]["ip_hint"] == ""


# --- Geister-Geraete ip:<IPv6> ---

REAL = "00:11:22:33:44:55"
GHOST_IP = "2001:db8:0:1:211:22ff:fe33:4455"


def test_mac_from_eui64():
    assert netutil.mac_from_eui64(GHOST_IP) == REAL
    assert netutil.mac_from_eui64("2001:db8::10") == ""
    assert netutil.mac_from_eui64("2001:db8::300:ff:fe00:1") == ""  # Multicast-Bit
    assert netutil.mac_from_eui64("192.0.2.1") == "" and netutil.mac_from_eui64("") == ""


def test_v6_hit_without_ndp_mac_joins_the_known_device():
    found = [
        {"ip": "192.0.2.10", "mac": REAL, "source": "ping+arp"},
        {"ip": GHOST_IP, "mac": None, "source": "ndp"},
    ]
    merged = pipeline.merge_sources(found, {})
    assert [d["mac"] for d in merged] == [REAL]  # vorher zusaetzlich ip:2001:db8:...
    assert merged[0]["ip"] == "192.0.2.10" and merged[0]["ip6"] == GHOST_IP


def test_ndp_mac_survives_second_table_read(monkeypatch):
    # Eintrag steht nach dem Multicast-Ping auf FAILED und fehlt in der zweiten Abfrage
    addr = "2001:db8:0:1:1234:5678:9abc:def0"  # keine EUI-64-Adresse
    tables = [{addr: REAL}, {}]
    monkeypatch.setattr(discover, "neigh6_table", lambda: tables.pop(0))
    monkeypatch.setattr(discover, "ping6_all_nodes", lambda t: set())
    monkeypatch.setattr(discover, "arp_table_with_state", lambda: {})
    monkeypatch.setattr(discover.topology, "gateway_ip6", lambda: "")
    out = discover.discover(["2001:db8:0:1::/64"])
    assert [(d["ip"], d["mac"]) for d in out] == [(addr, REAL)]


def test_existing_ghosts_are_removed_on_start(tmp_path):
    path = str(tmp_path / "t.db")
    conn = db.connect(path)
    db.init_db(conn)
    now = "2026-01-01T00:00:00+00:00"
    ghost, foreign = "ip:" + GHOST_IP, "ip:2001:db8::99"
    db.upsert_device(conn, {"mac": REAL, "ip": "192.0.2.10", "hostname": "nas"}, now)
    db.replace_ports(conn, REAL, [{"port": 22}], now)
    for mac in (ghost, foreign):
        db.upsert_device(conn, {"mac": mac, "status": "offline"}, now)
        db.replace_ports(conn, mac, [{"port": 22}], now)
        db.add_event(conn, mac, "new", "neues Geraet", now)
    conn.execute("UPDATE devices SET note = 'Keller' WHERE mac = ?", (ghost,))
    conn.commit()
    conn.close()

    conn = db.connect(path)
    db.init_db(conn)
    rows = {r["mac"]: r for r in db.list_devices(conn)}
    assert set(rows) == {REAL, foreign}  # ohne passendes Geraet bleibt der Eintrag stehen
    assert rows[REAL]["hostname"] == "nas" and rows[REAL]["note"] == "Keller" and rows[REAL]["ports_str"] == "22"
    assert conn.execute("SELECT COUNT(*) FROM device_events WHERE mac = ?", (REAL,)).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM device_ports WHERE mac = ?", (ghost,)).fetchone()[0] == 0
