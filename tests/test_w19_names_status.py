"""W19: Default-Namen (PC-<IP>) verlieren gegen PTR/mDNS; ping/TCP-Treffer schlaegt TR-064 Active=0."""

from app import db
from app.config import Settings
from app.scanner import pipeline

IP = "192.168.178.100"
MAC = "00:11:32:b3:c7:9d"


def finalize_one(tmp_path, dev, hostnames):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    settings = Settings(data_dir=str(tmp_path), scan_interval=900, history_hours=1, snmp_enabled=False)
    ctx = {
        "settings": settings,
        "conn": conn,
        "subnets": ["192.168.178.0/24"],
        "v6_by_mac": {},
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
    out = finalize_one(tmp_path, d, {IP: "pupsnas"})
    assert out["hostname"] == "pupsnas"


def test_w19_real_tr064_name_kept(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "PupsNAS", "source": "ping+arp,tr064", "tr064_active": True}
    out = finalize_one(tmp_path, d, {IP: "pupsnas"})
    assert out["hostname"] == "PupsNAS"


def test_w19_ping_wins_over_tr064_inactive_nas(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "PC-192-168-178-100", "source": "ping+arp,tr064", "tr064_active": False}
    out = finalize_one(tmp_path, d, {IP: "pupsnas"})
    assert out["status"] == "online"
    assert out["hostname"] == "pupsnas"


def test_w19_tr064_only_inactive_stays_offline(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "pupsnas", "source": "tr064", "tr064_active": False}
    out = finalize_one(tmp_path, d, {})
    assert out["status"] == "offline"


def test_w19_arp_only_with_inactive_stays_offline(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "", "source": "arp,tr064", "tr064_active": False}
    out = finalize_one(tmp_path, d, {})
    assert out["status"] == "offline"


def test_w19_arp_without_tr064_is_online_and_uses_ptr(tmp_path):
    d = {"mac": MAC, "ip": IP, "source": "arp"}
    out = finalize_one(tmp_path, d, {IP: "pupsnas"})
    assert out["status"] == "online"
    assert out["hostname"] == "pupsnas"


def test_w19_helpers():
    assert pipeline._reachable_now({"source": "ping+arp,tr064"})
    assert pipeline._reachable_now({"source": "tcp"})
    assert not pipeline._reachable_now({"source": "arp,tr064"})
    assert not pipeline._reachable_now({"source": "tr064"})
    assert pipeline._is_default_hostname("PC-192-168-178-100", IP)
    assert not pipeline._is_default_hostname("PupsNAS", IP)
    assert not pipeline._is_default_hostname("PC-other", IP)
