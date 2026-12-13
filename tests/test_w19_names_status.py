"""W19: Default-Namen (PC-<IP>) verlieren gegen PTR/mDNS; ping/TCP-Treffer schlaegt TR-064 Active=0."""

from app import db
from app.config import Settings
from app.scanner import pipeline, run
from tests.test_pipeline import NAS, patched_scan  # noqa: F401 - Fixture wird per Name genutzt

IP = "192.168.178.100"
MAC = "aa:00:00:00:03:9d"


def finalize_one(tmp_path, dev, hostnames):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    settings = Settings(data_dir=str(tmp_path), scan_interval=900, history_hours=1, snmp_enabled=False)
    ctx = {
        "settings": settings,
        "conn": conn,
        "subnets": ["192.168.178.0/24"],
        "v6_addrs": {},
        "oui_table": {},
        "oui_budget": {},
        "wlan_by_mac": {},
        "gateway": "192.168.178.1",
        "gateway6": "",
        "vpn_pool_eff": "off",
        "mesh_info": None,
        "tr064_parent": {},
        "hostnames": hostnames,
        "mdns_map": {},
        "snmp_map": {},
    }
    out = pipeline.finalize([dev], ctx)
    conn.close()
    return out[0]


def test_w19_default_hostname_prefers_ptr(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "PC-192-168-178-100", "source": "ping+arp,tr064", "tr064_active": True}
    out = finalize_one(tmp_path, d, {IP: "heimnas"})
    assert out["hostname"] == "heimnas"


def test_w19_real_tr064_name_kept(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "HeimNAS", "source": "ping+arp,tr064", "tr064_active": True}
    out = finalize_one(tmp_path, d, {IP: "heimnas"})
    assert out["hostname"] == "HeimNAS"


def test_w19_ping_wins_over_tr064_inactive_nas(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "PC-192-168-178-100", "source": "ping+arp,tr064", "tr064_active": False}
    out = finalize_one(tmp_path, d, {IP: "heimnas"})
    assert out["status"] == "online"
    assert out["hostname"] == "heimnas"


def test_w19_tr064_only_inactive_stays_offline(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "heimnas", "source": "tr064", "tr064_active": False}
    out = finalize_one(tmp_path, d, {})
    assert out["status"] == "offline"


def test_w19_arp_only_with_inactive_stays_offline(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "", "source": "arp,tr064", "tr064_active": False}
    out = finalize_one(tmp_path, d, {})
    assert out["status"] == "offline"


def test_w19_arp_without_tr064_is_online_and_uses_ptr(tmp_path):
    d = {"mac": MAC, "ip": IP, "source": "arp"}
    out = finalize_one(tmp_path, d, {IP: "heimnas"})
    assert out["status"] == "online"
    assert out["hostname"] == "heimnas"


def test_w19_helpers():
    assert pipeline._reachable_now({"source": "ping+arp,tr064"})
    assert pipeline._reachable_now({"source": "tcp"})
    assert not pipeline._reachable_now({"source": "arp,tr064"})
    assert not pipeline._reachable_now({"source": "tr064"})
    assert pipeline._is_default_hostname("PC-192-168-178-100", IP)
    assert not pipeline._is_default_hostname("HeimNAS", IP)
    assert not pipeline._is_default_hostname("PC-other", IP)


# --- Review-Runde 11b (2026-12-13): die beiden W19-Teilfixe in collect_devices waren ohne Test ------------
# Rueckbau von live-Filter bzw. Namensaufloesung liess die gesamte Suite gruen. Die Tests laufen durch die
# echte Pipeline (Fakes aus tests/test_pipeline.py::patched_scan).

OLD = "aa:aa:aa:00:00:09"  # Alt-Eintrag der Box: inaktiv, nicht erreichbar, Platzhaltername


def _inactive_hosts(monkeypatch):
    hosts = [
        # NAS antwortet auf ping (discover), die Box meldet es aber als inaktiv
        {"mac": NAS, "ip": "192.168.178.101", "hostname": "nas", "active": False, "type": "LAN", "source": "tr064"},
        {
            "mac": OLD,
            "ip": "192.168.178.120",
            "hostname": "PC-192-168-178-120",
            "active": False,
            "type": "LAN",
            "source": "tr064",
        },
    ]
    monkeypatch.setattr(run.tr064, "fetch_hosts_with_fallback", lambda *a, **k: [dict(h) for h in hosts])


def test_w19_ping_reachable_but_tr064_inactive_is_port_scanned(patched_scan, monkeypatch):  # noqa: F811
    settings, conn = patched_scan
    _inactive_hosts(monkeypatch)
    scanned: list[str] = []

    def scan_ports(ip, ports_, timeout=0.5, workers=64):
        scanned.append(ip)
        return [{"port": 445, "proto": "tcp", "service": "microsoft-ds"}] if ip == "192.168.178.101" else []

    monkeypatch.setattr(run.ports, "scan_ports", scan_ports)
    devices = pipeline.collect_devices(settings, conn)
    nas = next(d for d in devices if d["mac"] == NAS)
    assert "192.168.178.101" in scanned  # vorher: TR-064 Active=0 nahm das NAS aus dem Portscan
    assert [p["port"] for p in nas["ports"]] == [445]
    assert nas["status"] == "online"
    assert "192.168.178.120" not in scanned  # nicht erreichbarer Alt-Eintrag bleibt draussen


def test_w19_inactive_device_with_placeholder_gets_ptr_name(patched_scan, monkeypatch):  # noqa: F811
    settings, conn = patched_scan
    _inactive_hosts(monkeypatch)
    asked: list[str] = []

    def resolve_all(ips_, use_mdns=False):
        asked.extend(ips_)
        return {"192.168.178.120": "alter-laptop"}

    monkeypatch.setattr(run.names, "resolve_all", resolve_all)
    devices = pipeline.collect_devices(settings, conn)
    old = next(d for d in devices if d["mac"] == OLD)
    assert "192.168.178.120" in asked  # vorher: nur live-Geraete wurden aufgeloest
    assert old["hostname"] == "alter-laptop"
    assert old["status"] == "offline"
