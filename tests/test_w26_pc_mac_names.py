"""W26 (Kai 2026-12-12): FRITZ!Box-Platzhalter aus der MAC (PC-AA-00-00-00-00-47) verlieren wie PC-<IP>
(W19) gegen einen echten Namen aus PTR/mDNS. Die Box vergibt sie, wenn ein Geraet per DHCP keinen Namen
schickt (haeufig bei privater/zufaelliger WLAN-MAC). Werte: TEST-NET/Platzhalter."""

import pytest

from app.scanner import pipeline
from tests.test_w19_names_status import finalize_one

IP = "10.0.0.47"
MAC = "aa:00:00:00:00:47"


@pytest.mark.parametrize(
    "name",
    [
        "PC-AA-00-00-00-00-47",
        "pc-aa-00-00-00-00-47",
        "PC-AA-00-00-00-00-47.fritz.box",
        "PC-10-0-0-47",
        "PC-10-0-0-47.fritz.box",
    ],
)
def test_default_names_detected(name):
    assert pipeline._is_default_hostname(name, IP)


@pytest.mark.parametrize("name", ["PC-Kai", "PC-AA-00-00", "Kais-PC", "PC-AA-00-00-00-00-47-extra", "laptop", ""])
def test_real_names_not_detected(name):
    assert not pipeline._is_default_hostname(name, IP)


def test_mac_placeholder_prefers_ptr_or_mdns(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "PC-AA-00-00-00-00-47", "source": "ping+arp,tr064", "tr064_active": True}
    out = finalize_one(tmp_path, d, {IP: "kais-iphone"})
    assert out["hostname"] == "kais-iphone"


def test_placeholder_not_replaced_by_other_placeholder(tmp_path):
    # PTR der FRITZ!Box liefert oft denselben Platzhalter zurueck - dann bleibt der TR-064-Name stehen
    d = {"mac": MAC, "ip": IP, "hostname": "PC-AA-00-00-00-00-47", "source": "ping+arp,tr064", "tr064_active": True}
    out = finalize_one(tmp_path, d, {IP: "pc-10-0-0-47.fritz.box"})
    assert out["hostname"] == "PC-AA-00-00-00-00-47"


def test_mac_placeholder_without_resolved_name_stays(tmp_path):
    d = {"mac": MAC, "ip": IP, "hostname": "PC-AA-00-00-00-00-47", "source": "ping+arp,tr064", "tr064_active": True}
    out = finalize_one(tmp_path, d, {})
    assert out["hostname"] == "PC-AA-00-00-00-00-47"


def test_resolve_all_asks_mdns_when_ptr_is_placeholder(monkeypatch):
    # FRITZ!Box-DNS liefert fuer Geraete ohne DHCP-Namen den Platzhalter als PTR - dann mDNS fragen
    from app.scanner import names

    ptr = {
        "10.0.0.47": "PC-AA-00-00-00-00-47.fritz.box",
        "10.0.0.48": "pc-10-0-0-48.fritz.box",
        "10.0.0.49": "nas.fritz.box",
    }
    mdns = {"10.0.0.47": "kais-iphone.local", "10.0.0.48": "", "10.0.0.49": "sollte-nicht-gefragt-werden.local"}
    asked: list[str] = []
    monkeypatch.setattr(names, "resolve_hostname", lambda ip: ptr[ip])

    def fake_mdns(ip, timeout):
        asked.append(ip)
        return mdns[ip]

    monkeypatch.setattr(names, "resolve_hostname_mdns", fake_mdns)
    out = names.resolve_all(list(ptr), use_mdns=True)
    assert out["10.0.0.47"] == "kais-iphone.local"
    assert out["10.0.0.48"] == "pc-10-0-0-48.fritz.box"  # mDNS ohne Antwort -> Platzhalter bleibt
    assert out["10.0.0.49"] == "nas.fritz.box"
    assert sorted(asked) == ["10.0.0.47", "10.0.0.48"]  # echter PTR-Name -> kein mDNS


def test_resolve_all_without_mdns_keeps_ptr(monkeypatch):
    from app.scanner import names

    monkeypatch.setattr(names, "resolve_hostname", lambda ip: "PC-AA-00-00-00-00-47.fritz.box")
    monkeypatch.setattr(names, "resolve_hostname_mdns", lambda ip, t: (_ for _ in ()).throw(AssertionError("mDNS aus")))
    assert names.resolve_all([IP], use_mdns=False) == {IP: "PC-AA-00-00-00-00-47.fritz.box"}
