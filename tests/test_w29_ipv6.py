"""W29 (Kai 2026-12-12, Backlog #112 #14): mehrere IPv6-Adressen je Geraet, temporaere nur gezaehlt,
IPv6-Portscan auf der stabilen globalen Adresse. Nur Dokumentationsadressen (2001:db8::/32, fd00::/8)."""

from datetime import UTC, datetime, timedelta

from app import db, exporters
from app.config import Settings
from app.scanner import ipv6, pipeline, run

MAC = "aa:00:00:00:00:29"
EUI = "2001:db8:1:2:a800:ff:fe00:29"  # EUI-64 aus MAC (U/L-Bit gekippt: aa -> a8)
RAND_A = "2001:db8:1:2:5e1d:93c4:7a20:1b6f"  # zufaellige Interface-ID
RAND_B = "2001:db8:1:2:c3f0:11aa:8e47:d902"
ULA_LOW = "fd00:db8::10"  # kleine Interface-ID (manuell/DHCPv6)
LL = "fe80::a800:ff:fe00:29"
NOW = datetime(2026, 12, 12, 12, 0, 0, tzinfo=UTC)


def _conn(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    return conn


def test_by_mac_collects_all_global_and_ula_without_link_local():
    neigh = {
        EUI: MAC,
        RAND_A: MAC,
        LL: MAC,
        ULA_LOW: MAC,
        "ff02::1": "33:33:00:00:00:01",
        "2001:db8::99": "bb:00:00:00:00:01",
    }
    out = ipv6.by_mac(neigh)
    assert out[MAC] == [EUI, RAND_A, ULA_LOW]
    assert out["bb:00:00:00:00:01"] == ["2001:db8::99"]
    assert "33:33:00:00:00:01" not in out
    assert ipv6.addr_kind(ULA_LOW) == "ula" and ipv6.addr_kind(EUI) == "global" and ipv6.addr_kind(LL) == ""


def test_eui64_and_low_iid_are_stable_random_is_only_counted(tmp_path):
    conn = _conn(tmp_path)
    stable, temp = ipv6.classify(conn, MAC, [EUI, RAND_A, RAND_B, ULA_LOW], [], ping=lambda a: True, now=NOW)
    assert stable == [EUI, ULA_LOW]  # global vor ULA
    assert temp == 2
    assert ipv6.primary(stable) == EUI


def test_merkliste_speichert_nur_hmac_keine_adresse(tmp_path):
    conn = _conn(tmp_path)
    ipv6.classify(conn, MAC, [RAND_A], [], now=NOW)
    rows = [dict(r) for r in conn.execute("SELECT * FROM ip6_seen")]
    assert len(rows) == 1 and set(rows[0]) == {"h", "first_seen", "last_seen"}
    assert len(rows[0]["h"]) == 64 and int(rows[0]["h"], 16) >= 0
    dump = "\n".join(conn.iterdump())
    assert RAND_A not in dump and "5e1d" not in dump  # weder die Adresse noch Teile davon


def test_random_address_becomes_stable_after_seven_days_only_if_it_answers(tmp_path):
    conn = _conn(tmp_path)
    ipv6.classify(conn, MAC, [RAND_A, RAND_B], [], now=NOW)
    later = NOW + timedelta(days=8)
    stable, temp = ipv6.classify(conn, MAC, [RAND_A, RAND_B], [], ping=lambda a: a == RAND_A, now=later)
    assert stable == [RAND_A]  # RAND_B steht noch in der NDP-Tabelle, antwortet aber nicht mehr (abgelaufen)
    assert temp == 1
    # eine Woche ist zu frueh
    stable2, _ = ipv6.classify(conn, MAC, [RAND_B], [], ping=lambda a: True, now=NOW + timedelta(days=6))
    assert stable2 == []


def test_stored_addresses_kept_when_nothing_observed_and_for_48h_when_missing(tmp_path):
    conn = _conn(tmp_path)
    ipv6.classify(conn, MAC, [EUI], [], now=NOW)
    assert ipv6.classify(conn, MAC, [], [EUI], now=NOW + timedelta(days=30)) == ([EUI], 0)  # Geraet stumm/offline
    assert ipv6.classify(conn, MAC, [RAND_A], [EUI], now=NOW + timedelta(hours=40))[0] == [EUI]
    assert ipv6.classify(conn, MAC, [RAND_A], [EUI], now=NOW + timedelta(hours=60))[0] == []


def test_prune_removes_old_entries(tmp_path):
    conn = _conn(tmp_path)
    ipv6.classify(conn, MAC, [RAND_A], [], now=NOW)
    ipv6.prune(conn, now=NOW + timedelta(days=10))
    assert conn.execute("SELECT COUNT(*) FROM ip6_seen").fetchone()[0] == 0


def test_upsert_replaces_legacy_temporary_ip6_and_stores_list(tmp_path):
    """Vorher blieb eine einmal gesehene (temporaere) ip6 per COALESCE fuer immer stehen."""
    conn = _conn(tmp_path)
    now = db.utcnow()
    db.upsert_device(conn, {"mac": MAC, "ip": "10.0.0.29", "ip6": RAND_A}, now)  # Altpfad
    db.upsert_device(conn, {"mac": MAC, "ip": "10.0.0.29", "ip6": "", "ip6_addrs": [], "ip6_temp": 2}, now)
    row = db.get_device(conn, MAC)
    assert row["ip6"] == "" and row["ip6_temp"] == 2 and row["ip6_addrs"] == "[]"
    db.upsert_device(conn, {"mac": MAC, "ip": "10.0.0.29", "ip6": EUI, "ip6_addrs": [EUI, ULA_LOW], "ip6_temp": 0}, now)
    assert db.get_ip6_addrs(conn, MAC) == [EUI, ULA_LOW]
    assert db.get_device(conn, MAC)["ip6"] == EUI


def test_migration_clears_old_single_ip6(tmp_path):
    conn = db.connect(str(tmp_path / "alt.db"))
    conn.executescript(db.SCHEMA)
    conn.execute("ALTER TABLE devices ADD COLUMN ip6 TEXT NOT NULL DEFAULT ''")
    conn.execute("INSERT INTO devices (mac, ip, ip6) VALUES (?,?,?)", (MAC, "10.0.0.29", RAND_A))
    db.init_db(conn)
    row = conn.execute("SELECT ip6, ip6_addrs, ip6_temp FROM devices WHERE mac = ?", (MAC,)).fetchone()
    assert (row["ip6"], row["ip6_addrs"], row["ip6_temp"]) == ("", "[]", 0)


def test_search_finds_ipv6_addresses(tmp_path):
    conn = _conn(tmp_path)
    db.upsert_device(conn, {"mac": MAC, "ip": "10.0.0.29", "ip6": EUI, "ip6_addrs": [EUI, ULA_LOW]}, db.utcnow())
    assert [d["mac"] for d in db.list_devices(conn, q="fd00:db8::10")] == [MAC]
    assert [d["mac"] for d in db.list_devices(conn, q="fe00:29")] == [MAC]


def _ctx(conn, settings, v6):
    return {
        "settings": settings,
        "conn": conn,
        "subnets": ["10.0.0.0/24", "2001:db8:1:2::/64"],
        "v6_addrs": v6,
        "oui_table": {},
        "oui_budget": {},
        "wlan_by_mac": {},
        "gateway": "10.0.0.1",
        "gateway6": "",
        "vpn_pool_eff": "off",
        "mesh_info": None,
        "tr064_parent": {},
        "hostnames": {},
        "mdns_map": {},
        "snmp_map": {},
    }


def test_finalize_sets_stable_list_temp_count_and_primary(tmp_path, monkeypatch):
    conn = _conn(tmp_path)
    settings = Settings(data_dir=str(tmp_path), snmp_enabled=False)
    monkeypatch.setattr(pipeline.discover, "ping_host", lambda ip, timeout: True)
    monkeypatch.setattr(pipeline.names, "resolve_aaaa", lambda h: "")
    dev = {"mac": MAC, "ip": "10.0.0.29", "hostname": "nas", "source": "ping+arp", "tr064_active": True}
    out = pipeline.finalize([dev], _ctx(conn, settings, {MAC: [RAND_A, EUI, RAND_B]}))[0]
    assert out["ip6_addrs"] == [EUI] and out["ip6_temp"] == 2 and out["ip6"] == EUI


def test_dns_aaaa_address_counts_as_stable(tmp_path, monkeypatch):
    conn = _conn(tmp_path)
    settings = Settings(data_dir=str(tmp_path), snmp_enabled=False)
    monkeypatch.setattr(pipeline.discover, "ping_host", lambda ip, timeout: True)
    monkeypatch.setattr(pipeline.names, "resolve_aaaa", lambda h: RAND_A if h == "nas" else "")
    dev = {"mac": MAC, "ip": "10.0.0.29", "hostname": "nas", "source": "ping+arp", "tr064_active": True}
    out = pipeline.finalize([dev], _ctx(conn, settings, {MAC: [RAND_A, RAND_B]}))[0]
    assert out["ip6_addrs"] == [RAND_A] and out["ip6_temp"] == 1


def test_ports6_only_on_stable_global_address_of_online_devices(tmp_path, monkeypatch):
    scanned = []
    monkeypatch.setattr(
        pipeline.ports, "scan_ports", lambda ip, plan, timeout: scanned.append(ip) or [{"port": 22, "service": "ssh"}]
    )
    devs = [
        {"mac": MAC, "status": "online", "ip6_addrs": [EUI, ULA_LOW]},
        {"mac": "aa:00:00:00:00:30", "status": "offline", "ip6_addrs": ["2001:db8::30"]},
        {"mac": "aa:00:00:00:00:31", "status": "online", "ip6_addrs": [ULA_LOW]},  # nur ULA: nicht aus dem Internet
        {"mac": "aa:00:00:00:00:32", "status": "online", "ip6_addrs": [], "ip6_temp": 3},  # nur temporaer
    ]
    pipeline.ports6_stage(Settings(data_dir=str(tmp_path)), devs, [22])
    assert scanned == [EUI]
    assert devs[0]["ports6"] == [{"port": 22, "service": "ssh"}]
    assert all(d["ports6"] == [] for d in devs[1:])
    scanned.clear()
    pipeline.ports6_stage(Settings(data_dir=str(tmp_path), ipv6_portscan=False), devs, [22])
    assert scanned == [] and devs[0]["ports6"] == []


def test_apply_scan_stores_ports6_detail_and_exports(tmp_path, auth_client, app, settings):
    dev = {
        "mac": MAC,
        "ip": "10.0.0.29",
        "ip6": EUI,
        "ip6_addrs": [EUI, ULA_LOW],
        "ip6_temp": 2,
        "hostname": "nas",
        "status": "online",
        "subnet": "10.0.0.0/24",
        "source": "ping+arp",
        "ports": [{"port": 445, "service": "smb"}],
        "ports6": [{"port": 443, "service": "https"}],
        "layout": {},
    }
    conn = db.connect(app.state.db_path)
    try:
        run.apply_scan(conn, settings, [dev])
    finally:
        conn.close()
    d = auth_client.get(f"/api/device/{MAC}").json()
    assert d["ip6_addrs"] == [EUI, ULA_LOW] and d["ip6_temp"] == 2
    assert [p["port"] for p in d["ports6"]] == [443] and [p["port"] for p in d["ports"]] == [445]
    payload = auth_client.get("/api/export/json").json()["devices"][0]
    assert payload["ip6_addrs"] == [EUI, ULA_LOW] and payload["ip6_temp"] == 2 and payload["ports6"] == [443]
    lines = auth_client.get("/api/export/csv").text.splitlines()
    head = lines[0].split(";")
    assert head[-3:] == ["ip6_addrs", "ip6_temp", "ports6"]
    assert lines[1].split(";")[-3:] == [f"{EUI} {ULA_LOW}", "2", "443"]
    assert exporters.CSV_FIELDS[:3] == ["mac", "ip", "ip6"]  # bestehende Spalten unveraendert vorn
