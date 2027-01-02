import sqlite3

import pytest

from app import db
from app.config import Settings, effective_settings

OLD_SCHEMA = """
CREATE TABLE devices (
    mac TEXT PRIMARY KEY, ip TEXT NOT NULL DEFAULT '', hostname TEXT NOT NULL DEFAULT '',
    vendor TEXT NOT NULL DEFAULT '', category TEXT NOT NULL DEFAULT 'Unbekannt', category_override TEXT,
    status TEXT NOT NULL DEFAULT 'offline', subnet TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '', first_seen TEXT NOT NULL DEFAULT '', last_seen TEXT NOT NULL DEFAULT ''
);
CREATE TABLE embed_tokens (
    token TEXT PRIMARY KEY, expires TEXT, subnets TEXT NOT NULL DEFAULT '',
    categories TEXT NOT NULL DEFAULT '', created TEXT NOT NULL DEFAULT ''
);
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '');
CREATE TABLE scan_state (
    id INTEGER PRIMARY KEY CHECK (id = 1), last_scan TEXT, next_scan TEXT, scanning INTEGER NOT NULL DEFAULT 0
);
"""


def test_v10_db_upgrade_keeps_rows_and_tokens(tmp_path):
    path = str(tmp_path / "v10.db")
    conn = sqlite3.connect(path)
    conn.executescript(OLD_SCHEMA)
    conn.execute(
        "INSERT INTO devices (mac, ip, hostname, status, source, note, first_seen, last_seen) VALUES "
        "('aa:bb:cc:dd:ee:ff', '10.0.0.9', 'alt-pc', 'online', 'ping+arp', 'wichtig',"
        " '2025-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"
    )
    conn.execute(
        "INSERT INTO embed_tokens (token, expires, created) VALUES "
        "('geheimertoken123', '2030-01-01T00:00:00+00:00', '2025-01-01T00:00:00+00:00')"
    )
    conn.execute("INSERT INTO settings (key, value) VALUES ('theme', 'dark')")
    conn.commit()
    conn.close()

    conn = db.connect(path)
    db.init_db(conn)
    row = conn.execute("SELECT * FROM devices WHERE mac = 'aa:bb:cc:dd:ee:ff'").fetchone()
    assert row["hostname"] == "alt-pc"
    assert row["note"] == "wichtig"
    assert row["status"] == "online"
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(devices)")}
    assert {"connection", "ip6", "link_port", "category_reason", "vpn", "room", "mesh", "mesh_updated_at"} <= cols
    tok = conn.execute("SELECT token, hint, expires FROM embed_tokens").fetchone()
    assert tok["token"] == db.token_key("geheimertoken123")
    assert tok["token"].startswith("sha256:")
    assert tok["hint"] == "geheim"
    assert tok["expires"] == "2030-01-01T00:00:00+00:00"
    ss_cols = {r["name"] for r in conn.execute("PRAGMA table_info(scan_state)")}
    assert {"last_error", "last_error_at", "consecutive_failures", "scan_started_at"} <= ss_cols
    assert db.get_setting(conn, "theme") == "dark"
    assert db.get_scan_state(conn)["id"] == 1
    conn.close()


def test_mesh_timestamp_backfill_uses_last_seen(tmp_path):
    path = str(tmp_path / "mesh-v2100.db")
    conn = sqlite3.connect(path)
    conn.executescript(OLD_SCHEMA)
    conn.execute("ALTER TABLE devices ADD COLUMN mesh TEXT NOT NULL DEFAULT ''")
    conn.execute(
        "INSERT INTO devices (mac, status, mesh, first_seen, last_seen) VALUES "
        "('aa:bb:cc:dd:ee:ff', 'offline', '{\"link\":{}}', '2026-01-01T00:00:00+00:00', '2026-12-31T23:00:00+00:00'),"
        "('aa:bb:cc:dd:ee:00', 'offline', '', '2026-01-01T00:00:00+00:00', '2026-12-30T23:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    conn = db.connect(path)
    db.init_db(conn)
    row = conn.execute("SELECT mesh_updated_at FROM devices WHERE mac = 'aa:bb:cc:dd:ee:ff'").fetchone()
    empty = conn.execute("SELECT mesh_updated_at FROM devices WHERE mac = 'aa:bb:cc:dd:ee:00'").fetchone()
    assert row["mesh_updated_at"] == "2026-12-31T23:00:00+00:00"
    assert empty["mesh_updated_at"] == ""
    conn.close()


def test_migrate_ignores_duplicate_column(monkeypatch, tmp_path):
    conn = db.connect(str(tmp_path / "m.db"))
    db.init_db(conn)

    def boom(c):
        raise sqlite3.OperationalError("duplicate column name: devices.room")

    monkeypatch.setattr(db, "_migrate_inner", boom)
    db._migrate(conn)
    conn.close()


def test_migrate_reraises_other_errors(monkeypatch, tmp_path):
    conn = db.connect(str(tmp_path / "m.db"))
    db.init_db(conn)

    def boom(c):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(db, "_migrate_inner", boom)
    with pytest.raises(sqlite3.OperationalError):
        db._migrate(conn)
    conn.close()


def _old_db_with_settings(path, rows):
    conn = sqlite3.connect(path)
    conn.executescript(OLD_SCHEMA)
    for k, v in rows.items():
        conn.execute("INSERT INTO settings (key, value) VALUES (?,?)", (k, v))
    conn.commit()
    conn.close()


def test_settings_survive_upgrade_and_stay_effective(tmp_path):
    path = str(tmp_path / "alt.db")
    _old_db_with_settings(
        path,
        {
            "scan_interval": "300",
            "scan_timeout": "0.5",
            "port_top": "200",
            "ports": "22,80,443",
            "subnets": "192.168.1.0/24",
            "subnet": "10.9.0.0/24",
            "fritz_urls": "http://fritz2.box",
            "fritz_url": "http://fritz.box",
            "fritz_pass": "geheim123",
            "theme": "light",
            "alarm_whitelist": "",
        },
    )
    conn = db.connect(path)
    db.init_db(conn)
    assert db.get_setting(conn, "scan_interval") == "300"
    assert db.get_setting(conn, "scan_timeout") == "0.5"
    assert db.get_setting(conn, "port_top") == "200"
    assert db.get_setting(conn, "ports") == "22,80,443"
    assert db.get_setting(conn, "fritz_pass") == "geheim123"
    assert db.get_setting(conn, "theme") == "light"
    # Q-16: subnet wird nach subnets uebernommen (kanonischer Wert gewinnt); fritz_url ist seit #159
    # KEIN Alias mehr (TR-064-Hauptgeraet) und bleibt unveraendert stehen
    assert db.get_setting(conn, "subnet") is None
    assert db.get_setting(conn, "subnets") == "192.168.1.0/24"
    assert db.get_setting(conn, "fritz_url") == "http://fritz.box"
    assert db.get_setting(conn, "fritz_urls") == "http://fritz2.box"
    # C-2: nur leere Altzeilen werden beim Start entfernt
    assert db.get_setting(conn, "alarm_whitelist") is None
    base = Settings(
        scan_interval=900, scan_timeout=1.0, port_top=1000, ports="", subnets="", fritz_pass="", theme="dark"
    )
    eff = effective_settings(conn, base)
    assert eff.scan_interval == 300
    assert eff.scan_timeout == 0.5
    assert eff.port_top == 200
    assert eff.ports == "22,80,443"
    assert eff.fritz_pass == "geheim123"
    assert eff.subnets == "192.168.1.0/24"
    # erneuter Start (naechstes Update) aendert nichts
    db.init_db(conn)
    assert db.get_setting(conn, "scan_interval") == "300"
    assert db.get_setting(conn, "ports") == "22,80,443"
    assert db.get_setting(conn, "fritz_pass") == "geheim123"
    assert effective_settings(conn, base).scan_interval == 300
    # C-2: gespeicherter leerer String wird beim Start entfernt, der Default greift wieder
    db.set_setting(conn, "ports", "")
    conn.commit()
    db.init_db(conn)
    assert db.get_setting(conn, "ports") is None
    assert effective_settings(conn, base).ports == ""
    conn.close()


def test_legacy_setting_aliases_moved_when_canonical_empty(tmp_path):
    path = str(tmp_path / "alt2.db")
    _old_db_with_settings(path, {"subnet": "10.9.0.0/24", "fritz_url": "http://alt.box"})
    conn = db.connect(path)
    db.init_db(conn)
    assert db.get_setting(conn, "subnets") == "10.9.0.0/24"
    assert db.get_setting(conn, "subnet") is None
    # fritz_url ist seit #159 kein Alias mehr und bleibt stehen
    assert db.get_setting(conn, "fritz_url") == "http://alt.box"
    assert db.get_setting(conn, "fritz_urls") is None
    conn.close()
