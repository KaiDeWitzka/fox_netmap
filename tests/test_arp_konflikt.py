"""Regressionstests MAC-Konflikt ARP vs TR-064 (Kai, 2026-11-30).

Log: "MAC-Konflikt bei 192.168.178.33: ARP aa:00:00:00:01:33 vs TR-064 bc:24:11:67:14:23 -> ARP gewinnt",
obwohl der ARP-Eintrag veraltet war. Der Host-ARP-Cache haelt STALE-Eintraege lange (gc_thresh1),
/proc/net/arp zeigt den Zustand nicht, und die Tabelle wurde vor dem Ping-Sweep gelesen.
"""

import logging

import pytest

from app.scanner import discover
from app.scanner.pipeline import merge_sources

IP = "192.0.2.33"
ARP_MAC = "aa:00:00:00:01:33"
TR_MAC = "bc:24:11:67:14:23"
REAL_NEIGH4 = discover.neigh4_table  # beim Import gesichert, bevor conftest sie pro Test ersetzt

NEIGH4 = """\
192.0.2.1 dev eth0 lladdr aa:bb:cc:00:11:22 router REACHABLE
192.0.2.33 dev eth0 lladdr AA:00:00:00:01:33 STALE
192.0.2.40 dev eth0 lladdr 02:00:00:00:00:40 DELAY
192.0.2.41 dev eth0 lladdr 02:00:00:00:00:41 PERMANENT
192.0.2.50 dev eth0 FAILED
192.0.2.51 dev eth0 INCOMPLETE
192.0.2.52 dev eth0 lladdr 00:00:00:00:00:00 NOARP
"""


def _tr(active: bool = True) -> dict:
    return {TR_MAC: {"mac": TR_MAC, "ip": IP, "hostname": "vm-robot", "active": active, "type": "Ethernet"}}


# --- Zustand aus ip -4 neigh ---


def test_parse_neigh4_with_state():
    assert discover.parse_neigh4(NEIGH4) == {
        "192.0.2.1": ("aa:bb:cc:00:11:22", "REACHABLE"),
        "192.0.2.33": (ARP_MAC, "STALE"),
        "192.0.2.40": ("02:00:00:00:00:40", "DELAY"),
        "192.0.2.41": ("02:00:00:00:00:41", "PERMANENT"),
    }


def test_arp_table_with_state_falls_back_to_proc(monkeypatch):
    monkeypatch.setattr(discover, "neigh4_table", lambda: {})
    monkeypatch.setattr(discover, "arp_table", lambda: {IP: ARP_MAC})
    assert discover.arp_table_with_state() == {IP: (ARP_MAC, "")}


def test_discover_reads_arp_after_sweep(monkeypatch):
    # der Sweep loest ARP neu auf - die Tabelle muss danach gelesen werden, nicht davor
    swept = {"done": False}

    def probe(subnet, timeout, live):
        swept["done"] = True
        live[IP] = "ping"

    monkeypatch.setattr(discover, "_probe_subnet_v4", probe)
    monkeypatch.setattr(discover, "neigh6_table", lambda: {})
    monkeypatch.setattr(
        discover, "neigh4_table", lambda: {IP: (TR_MAC, "REACHABLE")} if swept["done"] else {IP: (ARP_MAC, "STALE")}
    )
    devs = discover.discover(["192.0.2.0/24"])
    assert [(d["ip"], d["mac"], d["arp_state"]) for d in devs] == [(IP, TR_MAC, "REACHABLE")]


# --- Konfliktaufloesung ---


@pytest.mark.parametrize("state", ["STALE", "DELAY", "PROBE"])
def test_unconfirmed_arp_loses_against_active_tr064(state, caplog):
    found = [{"ip": IP, "mac": ARP_MAC, "source": "ping+arp", "arp_state": state}]
    with caplog.at_level(logging.INFO):
        out = merge_sources(found, _tr(active=True))
    assert [d["mac"] for d in out] == [TR_MAC]
    assert out[0]["hostname"] == "vm-robot"
    assert "ARP gewinnt" not in caplog.text
    assert "TR-064 gewinnt" in caplog.text and state in caplog.text


def test_inactive_tr064_loses_without_warning(caplog):
    found = [{"ip": IP, "mac": ARP_MAC, "source": "ping+arp", "arp_state": "STALE"}]
    with caplog.at_level(logging.WARNING):
        out = merge_sources(found, _tr(active=False))
    assert out[0]["mac"] == ARP_MAC
    assert "MAC-Konflikt" not in caplog.text  # inaktiver FRITZ!Box-Eintrag ist selbst veraltet


def test_reachable_arp_still_wins_with_warning(caplog):
    found = [{"ip": IP, "mac": ARP_MAC, "source": "ping+arp", "arp_state": "REACHABLE"}]
    with caplog.at_level(logging.WARNING):
        out = merge_sources(found, _tr(active=True))
    assert out[0]["mac"] == ARP_MAC
    assert "MAC-Konflikt" in caplog.text and "ARP gewinnt" in caplog.text


def test_mac_from_history_loses_against_active_tr064(tmp_path, caplog):
    # MAC kam nicht aus ARP, sondern aus der Geraete-Historie (known_mac) -> aktuelles TR-064 gewinnt
    from app import db

    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    conn.execute(
        "INSERT INTO devices (mac, ip, hostname, status, last_seen) VALUES (?, ?, 'alt', 'offline', '2026-11-20T04:21:00+00:00')",
        (ARP_MAC, IP),
    )
    conn.commit()
    with caplog.at_level(logging.WARNING):
        out = merge_sources([{"ip": IP, "mac": None, "source": "ping"}], _tr(active=True), conn)
    assert [d["mac"] for d in out] == [TR_MAC]
    assert "ARP gewinnt" not in caplog.text
    conn.close()


def test_merge_does_not_leak_internal_keys():
    found = [{"ip": IP, "mac": ARP_MAC, "source": "ping+arp", "arp_state": "REACHABLE"}]
    out = merge_sources(found, {})
    assert "arp_state" not in out[0] and "mac_source" not in out[0]


def test_neigh4_table_runs_ip_neigh_and_handles_missing_binary(monkeypatch):
    import subprocess

    calls = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=NEIGH4, stderr="")

    monkeypatch.setattr(discover.subprocess, "run", fake_run)
    assert REAL_NEIGH4()[IP] == (ARP_MAC, "STALE")
    assert calls[0][1:] == ["-4", "neigh", "show"]

    def boom(cmd, **kw):
        raise FileNotFoundError("ip")

    monkeypatch.setattr(discover.subprocess, "run", boom)
    assert REAL_NEIGH4() == {}


# --- Stufe 2: arping als Schiedsrichter (nur fuer Konflikt-IPs) ---

REAL_ARP_PROBE = getattr(discover, "arp_probe", None)

ROUTE_ONLINK = "192.0.2.33 dev eth0 src 192.0.2.10 uid 10001 \n    cache \n"
ROUTE_VIA = "198.51.100.7 via 192.0.2.1 dev eth0 src 192.0.2.10 uid 10001 \n    cache \n"
ARPING_TR = (
    "ARPING 192.0.2.33 from 192.0.2.10 eth0\n"
    "Unicast reply from 192.0.2.33 [BC:24:11:67:14:23]  0.612ms\n"
    "Unicast reply from 192.0.2.33 [BC:24:11:67:14:23]  0.588ms\n"
    "Sent 2 probes (2 broadcast(s))\nReceived 2 response(s)\n"
)
ARPING_BOTH = (
    "ARPING 192.0.2.33 from 192.0.2.10 eth0\n"
    "Unicast reply from 192.0.2.33 [AA:00:00:00:01:33]  0.701ms\n"
    "Unicast reply from 192.0.2.33 [BC:24:11:67:14:23]  0.733ms\n"
    "Sent 2 probes (2 broadcast(s))\nReceived 2 response(s)\n"
)


def _fake_run(outputs):
    import subprocess

    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        name = cmd[1] if cmd[0].endswith("ip") else "arping"
        out, rc = outputs[name]
        return subprocess.CompletedProcess(cmd, rc, stdout=out, stderr="")

    return run, calls


def test_parse_arping_replies_only_for_target():
    assert discover.parse_arping(ARPING_BOTH, "192.0.2.33") == {ARP_MAC, TR_MAC}
    assert discover.parse_arping(ARPING_TR.replace("192.0.2.33 [", "192.0.2.99 ["), "192.0.2.33") == set()


def test_arp_probe_uses_route_dev_and_broadcast(monkeypatch):
    run, calls = _fake_run({"-4": (ROUTE_ONLINK, 0), "arping": (ARPING_TR, 0)})
    monkeypatch.setattr(discover.subprocess, "run", run)
    assert REAL_ARP_PROBE("192.0.2.33") == {TR_MAC}
    assert calls[0][1:] == ["-4", "route", "get", "192.0.2.33"]
    cmd = calls[1]
    assert "-b" in cmd and cmd[cmd.index("-I") + 1] == "eth0" and cmd[-1] == "192.0.2.33"
    assert "-U" not in cmd and "-A" not in cmd  # nie fremde ARP-Caches aendern


def test_arp_probe_skips_routed_targets(monkeypatch):
    run, calls = _fake_run({"-4": (ROUTE_VIA, 0), "arping": (ARPING_TR, 0)})
    monkeypatch.setattr(discover.subprocess, "run", run)
    assert REAL_ARP_PROBE("198.51.100.7") is None
    assert len(calls) == 1  # kein arping fuer Ziele hinter einem Router


def test_arp_probe_no_reply_returns_empty_set(monkeypatch):
    run, _ = _fake_run(
        {"-4": (ROUTE_ONLINK, 0), "arping": ("ARPING 192.0.2.33\nSent 2 probes\nReceived 0 response(s)\n", 1)}
    )
    monkeypatch.setattr(discover.subprocess, "run", run)
    assert REAL_ARP_PROBE("192.0.2.33") == set()


def test_arp_probe_missing_binary_returns_none(monkeypatch, caplog):
    import subprocess

    def run(cmd, **kw):
        if cmd[0].endswith("ip"):
            return subprocess.CompletedProcess(cmd, 0, stdout=ROUTE_ONLINK, stderr="")
        raise FileNotFoundError("arping")

    monkeypatch.setattr(discover.subprocess, "run", run)
    with caplog.at_level(logging.WARNING):
        assert REAL_ARP_PROBE("192.0.2.33") is None
    assert "arping" in caplog.text


def test_arping_confirms_tr064_even_if_arp_reachable(monkeypatch, caplog):
    monkeypatch.setattr(discover, "arp_probe", lambda ip: {TR_MAC})
    found = [{"ip": IP, "mac": ARP_MAC, "source": "ping+arp", "arp_state": "REACHABLE"}]
    with caplog.at_level(logging.INFO):
        out = merge_sources(found, _tr(active=True))
    assert [d["mac"] for d in out] == [TR_MAC]
    assert "arping" in caplog.text and "ARP gewinnt" not in caplog.text


def test_arping_confirms_arp_without_warning(monkeypatch, caplog):
    monkeypatch.setattr(discover, "arp_probe", lambda ip: {ARP_MAC})
    found = [{"ip": IP, "mac": ARP_MAC, "source": "ping+arp", "arp_state": "STALE"}]
    with caplog.at_level(logging.WARNING):
        out = merge_sources(found, _tr(active=True))
    assert out[0]["mac"] == ARP_MAC
    assert "MAC-Konflikt" not in caplog.text


def test_arping_both_answer_is_ip_conflict(monkeypatch, caplog):
    monkeypatch.setattr(discover, "arp_probe", lambda ip: {ARP_MAC, TR_MAC})
    found = [{"ip": IP, "mac": ARP_MAC, "source": "ping+arp", "arp_state": "REACHABLE"}]
    with caplog.at_level(logging.WARNING):
        out = merge_sources(found, _tr(active=True))
    assert out[0]["mac"] == ARP_MAC
    assert "IP-Konflikt" in caplog.text and ARP_MAC in caplog.text and TR_MAC in caplog.text


def test_arping_skipped_for_inactive_tr064_and_budget_limited(monkeypatch):
    calls = []
    monkeypatch.setattr(discover, "arp_probe", lambda ip: calls.append(ip) or None)
    merge_sources([{"ip": IP, "mac": ARP_MAC, "source": "arp", "arp_state": "STALE"}], _tr(active=False))
    assert calls == []  # inaktiver TR-064-Eintrag -> kein arping noetig
    n = discover.ARP_PROBE_MAX + 5
    found = [
        {"ip": f"192.0.2.{i}", "mac": f"02:00:00:00:01:{i:02x}", "source": "arp", "arp_state": "REACHABLE"}
        for i in range(1, n + 1)
    ]
    tr = {
        f"02:00:00:00:02:{i:02x}": {"mac": f"02:00:00:00:02:{i:02x}", "ip": f"192.0.2.{i}", "active": True}
        for i in range(1, n + 1)
    }
    merge_sources(found, tr)
    assert len(calls) == discover.ARP_PROBE_MAX
