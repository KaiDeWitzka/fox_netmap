"""Experimentell (Kai 2026-12-10): Portfreigaben aus der FRITZ!Box-Weboberflaeche (data.lua portoverview).

Regression: TR-064 liefert nur selbststaendige (UPnP-)Freigaben - Kais in der Oberflaeche angelegte IPv4-
und IPv6-Freigaben fehlten deshalb in netmap. Die Testdatei ist eine vollstaendig anonymisierte Antwort von
FRITZ!OS 8.51 (Struktur unveraendert, Werte ersetzt: TEST-NET, 2001:db8::, aa:00:..., neutrale Namen).
"""

import json
import logging
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest

from app import db
from app.config import Settings
from app.scanner import fritz_web, pipeline, tr064

FIXTURE = Path(__file__).parent / "fixtures" / "fritz_web" / "portoverview_fritzos851.json"
PASSWORD = "geheim-xyz"
SID = "5ec0dbee5ec0dbee"
CHALLENGE = "2$10000$5A1711$2000$5A1722"


def _session(sid: str = "0000000000000000", challenge: str = CHALLENGE, block: int = 0) -> bytes:
    return (
        f'<?xml version="1.0" encoding="utf-8"?><SessionInfo><SID>{sid}</SID><Challenge>{challenge}</Challenge>'
        f"<BlockTime>{block}</BlockTime><Rights></Rights><Users><User>fox</User></Users></SessionInfo>"
    ).encode()


class FakeBox:
    """Simulierte FRITZ!Box: login_sid.lua (Challenge/Login/Logout) und data.lua (portoverview)."""

    def __init__(self, data: bytes | None = None, data_status: int = 200, challenge: str = CHALLENGE, block: int = 0):
        self.data = FIXTURE.read_bytes() if data is None else data
        self.data_status = data_status
        self.challenge = challenge
        self.block = block
        self.calls: list[tuple[str, str, dict[str, list[str]]]] = []
        self.logged_out: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        form = parse_qs(request.content.decode()) if request.method == "POST" else {}
        self.calls.append((request.method, request.url.path, form))
        if request.url.path == "/login_sid.lua":
            if request.method == "GET":
                return httpx.Response(200, content=_session(challenge=self.challenge, block=self.block))
            if form.get("logout") == ["1"]:
                self.logged_out.append(form.get("sid", [""])[0])
                return httpx.Response(200, content=_session())
            ok = form.get("response") == [fritz_web.pbkdf2_response(CHALLENGE, PASSWORD)]
            return httpx.Response(200, content=_session(SID if ok else "0000000000000000"))
        if request.url.path == "/data.lua":
            assert form.get("sid") == [SID] and form.get("page") == ["portoverview"]
            return httpx.Response(self.data_status, content=self.data)
        return httpx.Response(404)

    def paths(self) -> list[str]:
        return [f"{m} {p}" for m, p, _ in self.calls]


def _fetch(box: FakeBox, password: str = PASSWORD, endpoint: str = "https://192.0.2.1:49443") -> dict[str, Any]:
    return fritz_web.fetch_portforwards(endpoint, "fox", password, transport=httpx.MockTransport(box))


def test_pbkdf2_response_matches_avm_example():
    # Rechenbeispiel aus AVMs Technical Note "Session-ID" (Passwort "1example!")
    assert fritz_web.pbkdf2_response(CHALLENGE, "1example!") == (
        "5A1722$1798a1672bca7c6463d6b245f82b53703b0f50813401b03e4045a5861e689adb"
    )


@pytest.mark.parametrize(
    "challenge", ["1234567z", "2$10000$5A1711$2000", "2$x$5A1711$2000$5A1722", "2$99999999$5A1711$2000$5A1722"]
)
def test_md5_or_broken_challenge_is_refused_without_login(challenge):
    box = FakeBox(challenge=challenge)
    with pytest.raises(fritz_web.FritzWebError):
        _fetch(box)
    assert box.paths() == ["GET /login_sid.lua"]  # kein Login-POST mit MD5, kein data.lua


def test_reads_all_forwards_from_fixture_and_logs_out():
    box = FakeBox()
    res = _fetch(box)
    fw = res["web_forwards"]
    assert len(fw) == 36
    assert box.logged_out == [SID]
    assert box.paths()[-1] == "POST /login_sid.lua"  # Abmeldung zuletzt
    srv = [f for f in fw if f["device"] == "server"]
    assert {(f["family"], f["ext"], f["int"], f["proto"]) for f in srv} == {
        ("ipv4", "8006", "8006", "TCP"),
        ("ipv6", "8006", "8006", "TCP"),
    }
    assert all(f["mac"] == "aa:00:00:00:00:06" and f["ip"] == "10.0.0.16" for f in srv)
    k1 = {(f["app"], f["family"]): f for f in fw if f["device"] == "konsole-1"}
    # externer und interner Port verschieden, inkl. Bereich
    assert (k1[("PSRP1", "ipv4")]["ext"], k1[("PSRP1", "ipv4")]["int"]) == ("18572", "8572")
    assert (k1[("PSRP3", "ipv4")]["ext"], k1[("PSRP3", "ipv4")]["int"]) == ("19296-19297", "9296-9297")
    assert all(f["enabled"] and f["source"] == "web" for f in fw)
    assert res["web_devices"] == []  # kein Exposed Host im Beispiel


def test_external_addresses_are_not_kept():
    res = _fetch(FakeBox())
    dumped = json.dumps(res)
    assert "198.51.100.7" not in dumped  # WAN-IP
    assert "2001:db8" not in dumped  # globale IPv6-Adressen aus adrlist
    assert not re.search(r"landevice\d|forw\d", dumped)  # interne Kennungen der Box


def test_logout_even_when_data_request_fails():
    for box in (FakeBox(data_status=500), FakeBox(data=b"<html>Fehler</html>"), FakeBox(data=b'{"data": {}}')):
        with pytest.raises(fritz_web.FritzWebError):
            _fetch(box)
        assert box.logged_out == [SID]


def test_wrong_password_stops_before_data_and_hides_nothing_secret():
    box = FakeBox()
    with pytest.raises(fritz_web.FritzWebError) as ei:
        _fetch(box, password="falsch")
    assert "FRITZ!Box Einstellungen" in str(ei.value)
    assert "falsch" not in str(ei.value)
    assert not any(p.endswith("/data.lua") for p in box.paths())
    assert box.logged_out == []


def test_blocktime_stops_without_login_attempt():
    box = FakeBox(block=42)
    with pytest.raises(fritz_web.FritzWebError, match="gesperrt"):
        _fetch(box)
    assert box.paths() == ["GET /login_sid.lua"]


def test_sid_and_password_never_logged(caplog: pytest.LogCaptureFixture):
    with caplog.at_level(logging.DEBUG):
        _fetch(FakeBox())
        with pytest.raises(fritz_web.FritzWebError) as ei:
            _fetch(FakeBox(data_status=500))
    assert SID not in caplog.text and SID not in str(ei.value)
    assert PASSWORD not in caplog.text


def test_http_endpoint_warns_unencrypted(caplog: pytest.LogCaptureFixture):
    with caplog.at_level(logging.WARNING):
        _fetch(FakeBox(), endpoint="192.0.2.1:49000")
    assert "unverschlüsselt" in caplog.text


@pytest.mark.parametrize(
    ("endpoint", "expected"),
    [
        ("https://192.0.2.1:49443", ("https://192.0.2.1", True)),
        ("http://192.0.2.1:49000", ("http://192.0.2.1", False)),
        ("192.0.2.1:49000", ("http://192.0.2.1", False)),
        ("https://[2001:db8::1]:49443", ("https://[2001:db8::1]", True)),
    ],
)
def test_web_base_from_endpoint(endpoint, expected):
    assert fritz_web.web_base_from_endpoint(endpoint) == expected


def test_exposed_host_prefix_and_upnp_rules_are_reported():
    payload = {
        "data": {
            "devices": [
                {
                    "devicename": "kamera",
                    "mac": "AA:00:00:00:00:21",
                    "localIpv4": "10.0.0.21",
                    "exposed_ipv4": True,
                    "exposed_ipv6": False,
                    "fw_open_for_prefix": True,
                    "rules": [],
                    "igdrules": [
                        {
                            "app": "upnp-app",
                            "protocol": "udp",
                            "port": "4000",
                            "endport": "4000",
                            "fwport": "4000",
                            "fwendport": "4000",
                            "accesstype": "ipv4",
                            "activated": True,
                        },
                        {"app": "kaputt", "port": "x"},
                    ],
                }
            ]
        }
    }
    res = fritz_web.parse_portoverview(payload)
    assert res["web_devices"] == [
        {
            "device": "kamera",
            "mac": "aa:00:00:00:00:21",
            "ip": "10.0.0.21",
            "exposed_ipv4": True,
            "exposed_ipv6": False,
            "fw_open_for_prefix": True,
        }
    ]
    assert [(f["source"], f["proto"], f["ext"]) for f in res["web_forwards"]] == [("upnp", "UDP", "4000")]


def test_rule_cap(caplog: pytest.LogCaptureFixture):
    rule = {"app": "a", "protocol": "TCP", "port": "1", "endport": "1", "accesstype": "ipv4", "activated": True}
    devices = [{"devicename": f"d{i}", "mac": "", "rules": [rule] * 200} for i in range(10)]
    with caplog.at_level(logging.WARNING):
        res = fritz_web.parse_portoverview({"data": {"devices": devices}})
    assert len(res["web_forwards"]) == fritz_web.MAX_RULES
    assert "begrenzt" in caplog.text


# --- Pipeline: nur auf ausdrueckliche Einstellung, nur beim Internet-Router, Fehler brechen den Scan nicht ab ---


def _stage(monkeypatch: pytest.MonkeyPatch, enabled: bool, web: Any) -> tuple[list[str], dict[str, Any]]:
    calls: list[str] = []
    monkeypatch.setattr(tr064, "fetch_hosts_with_fallback", lambda *a, **k: [])
    monkeypatch.setattr(tr064, "fetch_wlan_devices_with_fallback", lambda *a, **k: {})
    monkeypatch.setattr(
        tr064,
        "fetch_wan_with_fallback",
        lambda ep, *a, **k: (
            {"wan_ip": "198.51.100.7", "status": "Connected", "service": "urn:x:WANIPConnection:1"}
            if "192.0.2.1" in ep
            else None
        ),
    )
    monkeypatch.setattr(tr064, "fetch_router_detail_with_fallback", lambda *a, **k: {"device": {"ModelName": "x"}})

    def fake_fetch(ep: str, *a: Any, **k: Any) -> Any:
        calls.append(ep)
        if isinstance(web, Exception):
            raise web
        return web

    monkeypatch.setattr(fritz_web, "fetch_portforwards", fake_fetch)
    conn = db.connect(":memory:")
    db.init_db(conn)
    s = Settings(
        auth_enabled=False,
        fritz_url="https://192.0.2.1:49443",
        fritz_urls="http://192.0.2.2:49000",
        fritz_user="fox",
        fritz_pass=PASSWORD,
        fritz_web_portforwards=enabled,
    )
    pipeline.fetch_tr064_stage(s, pipeline.endpoints_for(s, ""), conn)
    raw = db.get_setting(conn, "router_detail") or "{}"
    return calls, json.loads(raw)


def test_stage_does_not_touch_web_ui_by_default(monkeypatch):
    assert Settings(auth_enabled=False).fritz_web_portforwards is False
    calls, rd = _stage(monkeypatch, False, {"web_forwards": [{"x": 1}]})
    assert calls == []
    assert "web_forwards" not in rd


def test_stage_reads_web_ui_once_from_router_only(monkeypatch):
    calls, rd = _stage(
        monkeypatch, True, {"web_forwards": [{"mac": "aa:00:00:00:00:06", "device": "server"}], "web_devices": []}
    )
    assert calls == ["https://192.0.2.1:49443"]  # nicht der Repeater
    assert rd["web_forwards"][0]["device"] == "server"
    assert rd["device"] == {"ModelName": "x"}  # TR-064-Detail bleibt


@pytest.mark.parametrize("exc", [fritz_web.FritzWebError("Anmeldung abgelehnt"), KeyError("data")])
def test_stage_survives_web_ui_errors(monkeypatch, caplog: pytest.LogCaptureFixture, exc):
    with caplog.at_level(logging.WARNING):
        calls, rd = _stage(monkeypatch, True, exc)
    assert calls == ["https://192.0.2.1:49443"]
    assert rd["device"] == {"ModelName": "x"} and "web_forwards" not in rd
    assert "experimentell" in caplog.text
