"""Regressionstests MAC-Konflikt ARP vs TR-064 (Kai, 2026-11-30).

Log: "MAC-Konflikt bei 192.168.178.33: ARP b0:4a:39:01:78:3c vs TR-064 bc:24:11:67:14:23 -> ARP gewinnt",
obwohl der ARP-Eintrag veraltet war. Der Host-ARP-Cache haelt STALE-Eintraege lange (gc_thresh1),
/proc/net/arp zeigt den Zustand nicht, und die Tabelle wurde vor dem Ping-Sweep gelesen.
"""

import logging

import pytest

from app.scanner import discover
from app.scanner.pipeline import merge_sources

IP = "192.0.2.33"
ARP_MAC = "b0:4a:39:01:78:3c"
TR_MAC = "bc:24:11:67:14:23"
REAL_NEIGH4 = discover.neigh4_table  # beim Import gesichert, bevor conftest sie pro Test ersetzt

NEIGH4 = """\
192.0.2.1 dev eth0 lladdr aa:bb:cc:00:11:22 router REACHABLE
192.0.2.33 dev eth0 lladdr B0:4A:39:01:78:3C STALE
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
