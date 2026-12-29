import logging
import os
import signal

import pytest

from app import db
from app.config import Settings
from app.scanner import run


def make(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    settings = Settings(data_dir=str(tmp_path), history_hours=1)
    return conn, settings


def dev(mac, ip, **kw):
    base = {
        "mac": mac,
        "ip": ip,
        "hostname": "",
        "vendor": "",
        "category": "Unbekannt",
        "status": "online",
        "subnet": "10.0.0.0/24",
        "source": "ping+arp",
        "ports": [],
        "layout": {},
    }
    base.update(kw)
    return base


def test_failed_apply_scan_rolls_back(tmp_path, monkeypatch):
    conn, settings = make(tmp_path)
    run.apply_scan(conn, settings, [dev("aa:aa:aa:aa:aa:01", "10.0.0.2")])
    n_hist = len(db.get_device(conn, "aa:aa:aa:aa:aa:01")["history"])

    def boom(c, mac, type_, detail, now):
        raise RuntimeError("kaputt")

    monkeypatch.setattr(db, "add_event", boom)
    with pytest.raises(RuntimeError):
        run.apply_scan(
            conn,
            settings,
            [dev("aa:aa:aa:aa:aa:01", "10.0.0.2"), dev("bb:bb:bb:bb:bb:02", "10.0.0.3")],
        )
    assert not conn.in_transaction
    assert db.get_device(conn, "bb:bb:bb:bb:bb:02") is None
    d = db.get_device(conn, "aa:aa:aa:aa:aa:01")
    assert len(d["history"]) == n_hist
    conn.close()


def test_sigterm_stops_loop(tmp_path, monkeypatch):
    settings = Settings(data_dir=str(tmp_path), scan_interval=0, history_hours=1)
    monkeypatch.setattr(run, "get_settings", lambda: settings)
    calls = {"n": 0}

    def fake_run_once(s, c):
        calls["n"] += 1
        os.kill(os.getpid(), signal.SIGTERM)
        return {"seen": 0, "new": 0, "new_devices": [], "new_online": [], "removed": 0}

    monkeypatch.setattr(run, "run_once", fake_run_once)
    monkeypatch.setattr(run, "get_logger", lambda **kw: logging.getLogger("fox_netmap.test"))
    try:
        run.main()
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    assert calls["n"] >= 1


def test_run_once_notifies_only_new_non_vpn_devices(tmp_path, monkeypatch):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    settings = Settings(
        data_dir=str(tmp_path), history_hours=1, subnets="10.0.0.0/24", alarm_whitelist="cc:cc:cc:cc:cc:03"
    )
    devices = [
        dev("aa:aa:aa:aa:aa:01", "10.0.0.2"),
        dev("bb:bb:bb:bb:bb:02", "10.0.0.201", vpn=True),
        dev("cc:cc:cc:cc:cc:03", "10.0.0.3"),
    ]
    monkeypatch.setattr(run, "collect_devices", lambda s, c: devices)
    sent = []
    monkeypatch.setattr(run.notify, "notify_new_devices", lambda s, ds: sent.append([d["mac"] for d in ds]) or True)
    summary = run.run_once(settings, conn)
    assert summary["new"] == 3
    assert sent == [["aa:aa:aa:aa:aa:01"]]
    assert db.get_setting(conn, "last_notify_status") == "ok"
    assert db.get_setting(conn, "last_notify_at")
    conn.close()


def test_run_once_notifies_no_pods(tmp_path, monkeypatch):
    """W43 (Review-Runde 21, Punkt 4, Vorgabe Kai 2026-12-29): Pods loesen keinen Neugeraet-Alarm aus,
    auch laufende nicht - jeder Rollout erzeugt neue Pod-Namen. Wie bei VPN-Geraeten ausnehmen."""
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    settings = Settings(data_dir=str(tmp_path), history_hours=1, subnets="10.0.0.0/24")
    devices = [
        dev("aa:aa:aa:aa:aa:01", "10.0.0.2"),
        dev("k8s:shop/web-abc", "10.244.0.10", hostname="web-abc.shop", source="kubernetes", category="Container"),
    ]
    monkeypatch.setattr(run, "collect_devices", lambda s, c: devices)
    sent = []
    monkeypatch.setattr(run.notify, "notify_new_devices", lambda s, ds: sent.append([d["mac"] for d in ds]) or True)
    summary = run.run_once(settings, conn)
    assert summary["new"] == 2
    assert sent == [["aa:aa:aa:aa:aa:01"]]
    conn.close()


def test_run_once_resets_scanning_after_exception(tmp_path, monkeypatch):
    conn, settings = make(tmp_path)

    def boom(s, c):
        raise RuntimeError("scan kaputt")

    monkeypatch.setattr(run, "collect_devices", boom)
    with pytest.raises(RuntimeError):
        run.run_once(settings, conn)
    state = db.get_scan_state(conn)
    assert state["scanning"] == 0
    assert "scan kaputt" in (state["last_error"] or "")
    assert state["consecutive_failures"] == 1
    assert state["last_error_at"]
    conn.close()


def test_main_loop_calls_run_once(tmp_path, monkeypatch):
    settings = Settings(data_dir=str(tmp_path), scan_interval=60, history_hours=1)
    monkeypatch.setattr(run, "get_settings", lambda: settings)
    calls = {"n": 0}

    def fake_run_once(s, c):
        calls["n"] += 1
        return {"seen": 0, "new": 0, "new_devices": [], "new_online": [], "removed": 0}

    monkeypatch.setattr(run, "run_once", fake_run_once)
    monkeypatch.setattr(run, "get_logger", lambda **kw: logging.getLogger("fox_netmap.test"))
    sleeps = {"n": 0}

    def fake_sleep(s):
        sleeps["n"] += 1
        if sleeps["n"] >= 3:
            raise RuntimeError("stop-loop")

    monkeypatch.setattr(run.time, "sleep", fake_sleep)
    try:
        with pytest.raises(RuntimeError, match="stop-loop"):
            run.main()
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    assert calls["n"] >= 1
    assert sleeps["n"] == 3


def test_run_once_cancel_w15(tmp_path, monkeypatch):
    """W15: cancel_requested mitten im Scan -> ScanCancelled, sauberer Zustand (scanning=0, Flag reset)."""
    conn, settings = make(tmp_path)

    def fake_collect(settings, conn):
        db.set_scan_state(conn, cancel_requested=1)  # Cancel waehrend der Erkennung
        conn.commit()
        return []

    monkeypatch.setattr(run, "collect_devices", fake_collect)
    out = run.run_once(settings, conn)
    assert out == {"cancelled": True}
    st = db.get_scan_state(conn)
    assert st["scanning"] == 0
    assert st["cancel_requested"] == 0
    assert "abgebrochen" in (st["last_error"] or "")
    conn.close()


def test_main_loop_cancel_w15_kein_scan_fehler(tmp_path, monkeypatch, caplog):
    """Fix: Cancel in main() darf nicht als Scan-Fehler (ERROR+Traceback) geloggt werden -
    run_once liefert {"cancelled": True} ohne seen/new, main greift dann nicht mehr darauf zu."""
    settings = Settings(data_dir=str(tmp_path), scan_interval=60, history_hours=1)
    monkeypatch.setattr(run, "get_settings", lambda: settings)
    calls = {"n": 0}

    def fake_run_once(s, c):
        calls["n"] += 1
        return {"cancelled": True}

    monkeypatch.setattr(run, "run_once", fake_run_once)
    monkeypatch.setattr(run, "get_logger", lambda **kw: logging.getLogger("fox_netmap.test"))
    sleeps = {"n": 0}

    def fake_sleep(s):
        sleeps["n"] += 1
        if sleeps["n"] >= 3:
            raise RuntimeError("stop-loop")

    monkeypatch.setattr(run.time, "sleep", fake_sleep)
    try:
        with caplog.at_level(logging.INFO, logger="fox_netmap.test"), pytest.raises(RuntimeError, match="stop-loop"):
            run.main()
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    assert calls["n"] >= 1
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR], caplog.text
    assert "Scan-Fehler" not in caplog.text


def test_main_loop_applies_log_level_from_db(tmp_path, monkeypatch):
    """Review Runde 5 (#156): log_level aus der Oberflaeche (DB) muss im Scanner-Prozess wirken -
    Web und Scanner sind getrennte Container, apply_log_level im PATCH wirkt nur im Web."""
    settings = Settings(data_dir=str(tmp_path), scan_interval=0, history_hours=1, log_level="info")
    monkeypatch.setattr(run, "get_settings", lambda: settings)
    conn = db.connect(db.db_path(str(tmp_path)))
    db.init_db(conn)
    db.set_setting(conn, "log_level", "debug")
    conn.commit()
    conn.close()
    seen = {}

    def fake_run_once(s, c):
        seen["level"] = logging.getLogger("fox_netmap").level
        os.kill(os.getpid(), signal.SIGTERM)
        return {"seen": 0, "new": 0, "new_devices": [], "new_online": [], "removed": 0}

    monkeypatch.setattr(run, "run_once", fake_run_once)
    monkeypatch.setattr(run, "get_logger", lambda **kw: logging.getLogger("fox_netmap.test"))
    before = logging.getLogger("fox_netmap").level
    try:
        run.main()
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        logging.getLogger("fox_netmap").setLevel(before)
    assert seen["level"] == logging.DEBUG


def test_cancel_stops_pipeline_between_stages(tmp_path, monkeypatch):
    """Review Runde 6 (#157): Abbruch muss zwischen den Pipeline-Stufen greifen, nicht erst nach der
    ganzen Pipeline (bei Kai ~137 s). Abbruch nach der Erkennung -> TR-064/Ports/... laufen nicht."""
    from app.scanner import pipeline

    conn, settings = make(tmp_path)
    called = []

    def fake_gather(s, c):
        # waehrend der Erkennung klickt jemand "Abbrechen"
        db.set_scan_state(c, cancel_requested=1)
        c.commit()
        return [], [], {}, {}, "", ""

    monkeypatch.setattr(pipeline, "gather_raw", fake_gather)
    for name in (
        "fetch_tr064_stage",
        "fetch_mesh_info",
        "scan_ports_stage",
        "names_mdns_stage",
        "snmp_stage",
        "docker_stage",
        "pve_stage",
    ):
        monkeypatch.setattr(pipeline, name, lambda *a, _n=name, **k: called.append(_n) or ([], [], {}))
    result = run.run_once(settings, conn)
    assert result == {"cancelled": True}
    assert called == [], f"nach dem Abbruch liefen noch: {called}"
    st = db.get_scan_state(conn)
    assert st["scanning"] == 0 and st["cancel_requested"] == 0
    conn.close()


def test_scan_cancelled_reexported_from_run():
    from app.scanner import pipeline

    assert run.ScanCancelled is pipeline.ScanCancelled
