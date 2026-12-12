"""W31 (Kai 2026-12-12, Hotfix 2.8.1): Der Scanner darf die SQLite-Schreibsperre nicht ueber Netzwerkzugriffe
halten. In 2.8.0 hielt er sie ab dem Setzen von lan_prefix6 bis nach der Netzsuche (> 30 s) - die
Weboberflaeche brach beim Start mit "database is locked" ab; seit W29 zusaetzlich von der IPv6-Einordnung bis
zum Ende des IPv6-Portscans (Speichern in der Oberflaeche scheiterte waehrend des Scans)."""

import sqlite3

from app import db
from app.scanner import discover, pipeline, run
from tests.test_pipeline import NAS, PC, patched_scan  # noqa: F401 - Fixture wird per Name genutzt

EUI_PC = "2001:db8:1:2:a8aa:aaff:fe00:1"  # EUI-64 von aa:aa:aa:00:00:01


def _prober(path: str, blocked: list[str], seen: list[str]):
    def probe(tag: str) -> None:
        seen.append(tag)
        c2 = sqlite3.connect(path, timeout=0.2)
        try:
            c2.execute("BEGIN IMMEDIATE")  # wie die Schreibprobe der Weboberflaeche
            c2.execute("ROLLBACK")
        except sqlite3.OperationalError:
            blocked.append(tag)
        finally:
            c2.close()

    return probe


def test_web_can_write_during_every_network_stage(patched_scan, monkeypatch, tmp_path):  # noqa: F811
    settings, conn = patched_scan
    path = str(tmp_path / "t.db")
    blocked: list[str] = []
    seen: list[str] = []
    probe = _prober(path, blocked, seen)

    monkeypatch.setattr(discover, "local_ipv6_prefixes", lambda: ["2001:db8:1:2::/64"])  # schreibt lan_prefix6
    orig_discover = run.discover.discover
    monkeypatch.setattr(run.discover, "discover", lambda s, t: probe("discover") or orig_discover(s, t))
    monkeypatch.setattr(run.discover, "neigh6_table", lambda: {EUI_PC: PC})  # IPv6-Einordnung schreibt ip6_seen
    monkeypatch.setattr(run.discover, "ping_host", lambda ip, timeout: True)

    def scan_ports(ip, ports_, timeout=0.5, workers=64):
        probe("ports:" + ip)
        return [{"port": 445, "proto": "tcp", "service": "microsoft-ds"}] if ip == "192.168.178.101" else []

    monkeypatch.setattr(run.ports, "scan_ports", scan_ports)
    orig_hosts = run.tr064.fetch_hosts_with_fallback
    monkeypatch.setattr(run.tr064, "fetch_hosts_with_fallback", lambda *a, **k: probe("tr064") or orig_hosts(*a, **k))

    devices = pipeline.collect_devices(settings, conn)

    assert "discover" in seen and "tr064" in seen and "ports:192.168.178.100" in seen
    assert "ports:" + EUI_PC in seen  # IPv6-Portscan lief nach der IPv6-Einordnung
    assert next(d for d in devices if d["mac"] == PC)["ip6_addrs"] == [EUI_PC]
    assert blocked == [], f"Schreibsperre gehalten waehrend: {blocked}"
    assert db.get_setting(conn, "lan_prefix6") == "2001:db8:1:2::/64"


def test_ipv6_classify_leaves_no_open_transaction(tmp_path):
    from app.scanner import ipv6

    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    conn.commit()
    ipv6.classify(conn, PC, [EUI_PC, "2001:db8:1:2:5e1d:93c4:7a20:1b6f"], [])
    assert not conn.in_transaction
    ipv6.prune(conn)
    assert not conn.in_transaction


def test_web_start_survives_a_locked_database(tmp_path, monkeypatch, caplog):
    """2.8.0: Die Schreibprobe beim Start brach bei einer vom Scanner gesperrten Datenbank mit
    "database is locked" ab (Container-Neustart). Jetzt: warten, dann ohne Probe weiterstarten."""
    path = str(tmp_path / "netmap.db")
    first = db.connect(path)
    db.init_db(first)
    first.commit()
    monkeypatch.setattr(db, "PROBE_BUSY_MS", 100)
    db._journal_probed.discard(path)
    holder = sqlite3.connect(path, timeout=1)
    holder.execute("BEGIN IMMEDIATE")  # der "Scanner" haelt die Schreibsperre
    try:
        with caplog.at_level("WARNING"):
            conn = db.connect(path)  # vorher: sqlite3.OperationalError: database is locked
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"  # kein Wechsel auf DELETE
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 30000
        assert "Schreibprobe uebersprungen" in caplog.text
        assert "nicht beschreibbar" not in caplog.text
    finally:
        holder.execute("ROLLBACK")
        holder.close()
    conn.execute("INSERT INTO settings (key, value) VALUES ('w31', '1')")  # danach normal beschreibbar
    conn.commit()


def test_web_start_still_fails_on_real_io_errors(monkeypatch):
    calls = []

    def boom(conn):
        calls.append(1)
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(db, "_write_probe", boom)
    c = sqlite3.connect(":memory:")
    try:
        db._probe(c)
    except sqlite3.OperationalError as exc:
        assert "disk I/O error" in str(exc)
    else:
        raise AssertionError("I/O-Fehler darf nicht verschluckt werden")
    assert calls == [1]
