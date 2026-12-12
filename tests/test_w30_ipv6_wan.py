"""W30 (Kai 2026-12-12, Backlog #112 #14 Pakete 3+4): IPv6 am Anschluss ueber TR-064, IPv6-Praefix vom
Scanner-Host, Geraete nur mit IPv6.

Die SOAP-Antworten folgen dem Format von Kais FRITZ!Box (FRITZ!OS 8.x, DSL/PPPoE), alle Werte sind
Platzhalter: Dokumentationsnetze (192.0.2.0/24, 198.51.100.0/24, 2001:db8::/32), erfundene Namen."""

import json
from datetime import UTC, datetime

from app import db
from app.config import Settings
from app.scanner import discover, ipv6, pipeline, tr064
from tests.test_tr064_avm_formats import ENV, _patch

PPP_USER = "beispielkennung@zugang.example"  # steht in GetInfo - darf nirgends landen
DDNS = "cloud.beispiel.example"
MYFRITZ = "abcdefgh12345678.myfritz.example"

PPP_INFO = ENV % (
    '<u:GetInfoResponse xmlns:u="urn:dslforum-org:service:WANPPPConnection:1">'
    "<NewEnable>1</NewEnable><NewConnectionStatus>Connected</NewConnectionStatus>"
    "<NewConnectionType>IP_Routed</NewConnectionType><NewName>internet</NewName><NewUptime>2429339</NewUptime>"
    f"<NewUserName>{PPP_USER}</NewUserName><NewNATEnabled>1</NewNATEnabled>"
    "<NewExternalIPAddress>198.51.100.7</NewExternalIPAddress>"
    "<NewDNSServers>2001:db8:53::1, 2001:db8:53::2, 198.51.100.53</NewDNSServers>"
    "<NewMACAddress>00:00:5e:00:53:01</NewMACAddress><NewPPPoEACName>ZUGANGSKNOTEN1</NewPPPoEACName>"
    "<NewX_AVM-DE_IPv6ConnectionStatus>Connected</NewX_AVM-DE_IPv6ConnectionStatus>"
    "<NewX_AVM-DE_IPv6Uptime>2429341</NewX_AVM-DE_IPv6Uptime>"
    "</u:GetInfoResponse>"
)
PPP_STATUS = ENV % (
    '<u:GetStatusInfoResponse xmlns:u="urn:dslforum-org:service:WANPPPConnection:1">'
    "<NewConnectionStatus>Connected</NewConnectionStatus><NewLastConnectionError>ERROR_NONE</NewLastConnectionError>"
    "<NewUptime>2429339</NewUptime></u:GetStatusInfoResponse>"
)
PPP_EXT = ENV % (
    '<u:GetExternalIPAddressResponse xmlns:u="urn:dslforum-org:service:WANPPPConnection:1">'
    "<NewExternalIPAddress>198.51.100.7</NewExternalIPAddress></u:GetExternalIPAddressResponse>"
)
APP_REMOTE = ENV % (
    '<u:GetAppRemoteInfoResponse xmlns:u="urn:dslforum-org:service:X_AVM-DE_AppSetup:1">'
    "<NewSubnetMask>255.255.255.0</NewSubnetMask><NewIPAddress>192.0.2.1</NewIPAddress>"
    "<NewExternalIPAddress>198.51.100.7</NewExternalIPAddress>"
    "<NewExternalIPv6Address>2001:db8:157b:27a:a4ff:fe9b:d96a:1</NewExternalIPv6Address>"
    f"<NewRemoteAccessDDNSEnabled>1</NewRemoteAccessDDNSEnabled><NewRemoteAccessDDNSDomain>{DDNS}</NewRemoteAccessDDNSDomain>"
    f"<NewMyFritzEnabled>1</NewMyFritzEnabled><NewMyFritzDynDNSName>{MYFRITZ}</NewMyFritzDynDNSName>"
    "</u:GetAppRemoteInfoResponse>"
)


def _routes() -> dict:
    # Wie bei Kai: WANIPConnection ist die IPTV-Verbindung (hier nicht erreichbar), Internet laeuft ueber PPP
    return {
        "/upnp/control/wanpppconn1|<u:GetStatusInfo": PPP_STATUS,
        "/upnp/control/wanpppconn1|<u:GetExternalIPAddress": PPP_EXT,
        "/upnp/control/wanpppconn1|<u:GetInfo": PPP_INFO,
        "/upnp/control/x_appsetup|<u:GetAppRemoteInfo": APP_REMOTE,
    }


def test_fetch_wan_reads_ipv6_status_from_the_internet_service(monkeypatch):
    _patch(monkeypatch, _routes())
    wan = tr064.fetch_wan("http://192.0.2.1:49000", "u", "p")
    assert wan["service"].endswith("WANPPPConnection:1")
    assert wan["ip6_status"] == "Connected" and wan["ip6_uptime"] == "2429341"


def test_router_detail_has_wan_ipv6_and_no_credentials_or_names(monkeypatch):
    _patch(monkeypatch, _routes())
    d = tr064.fetch_router_detail("http://192.0.2.1:49000", "u", "p")
    assert d["wan"]["wan_ip6"] == "2001:db8:157b:27a:a4ff:fe9b:d96a:1"
    assert d["wan"]["ip6_status"] == "Connected"
    dump = json.dumps(d)
    for secret in (PPP_USER, "beispielkennung", DDNS, MYFRITZ, "ZUGANGSKNOTEN1", "2001:db8:53::1"):
        assert secret not in dump, secret


def test_old_fritzos_without_ipv6_fields_and_failing_appsetup(monkeypatch):
    routes = _routes()
    routes["/upnp/control/wanpppconn1|<u:GetInfo"] = PPP_INFO.replace("NewX_AVM-DE_IPv6", "NewX_AVM-DE_Alt")
    del routes["/upnp/control/x_appsetup|<u:GetAppRemoteInfo"]
    _patch(monkeypatch, routes)
    d = tr064.fetch_router_detail("http://192.0.2.1:49000", "u", "p")
    assert d["wan"]["wan_ip"] == "198.51.100.7"
    assert (d["wan"]["wan_ip6"], d["wan"]["ip6_status"], d["wan"]["ip6_uptime"]) == ("", "", "")


def test_ipv6_status_and_address_are_validated():
    assert tr064.wan_ipv6_status({"NewX_AVM-DE_IPv6ConnectionStatus": "<script>", "NewX_AVM-DE_IPv6Uptime": "x"}) == {
        "ip6_status": "",
        "ip6_uptime": "",
    }
    assert tr064.parse_external_ipv6({"NewExternalIPv6Address": "2001:::157b:27a"}) == ""  # kaputt
    assert tr064.parse_external_ipv6({"NewExternalIPv6Address": "fe80::1"}) == ""
    assert tr064.parse_external_ipv6({"NewExternalIPv6Address": "fd00::1"}) == ""  # kein WAN
    assert tr064.parse_external_ipv6({"NewExternalIPv6Address": " 2001:DB8::7 "}) == "2001:db8::7"


IP_ADDR = """\
1: lo    inet6 ::1/128 scope host noprefixroute \\       valid_lft forever preferred_lft forever
2: eth0    inet6 2001:db8:1:2:5e1d:93c4:7a20:1b6f/64 scope global temporary dynamic \\       valid_lft 86000sec
2: eth0    inet6 2001:db8:1:2:a800:ff:fe00:10/64 scope global dynamic mngtmpaddr noprefixroute \\       valid_lft 86000sec
2: eth0    inet6 fd00:db8:0:1::10/64 scope global noprefixroute \\       valid_lft forever preferred_lft forever
2: eth0    inet6 2001:db8:1:2::77/128 scope global dynamic noprefixroute \\       valid_lft 3000sec
3: docker0    inet6 fd00:dead:beef::1/64 scope global \\       valid_lft forever preferred_lft forever
4: br-0a1b2c3d4e5f    inet6 fd00:cafe::1/64 scope global \\       valid_lft forever preferred_lft forever
5: veth1234@if4    inet6 fd00:abba::1/64 scope global \\       valid_lft forever preferred_lft forever
"""


def test_parse_ipv6_prefixes_skips_container_bridges_and_shortens_128():
    assert discover.parse_ipv6_prefixes(IP_ADDR) == ["2001:db8:1:2::/64", "fd00:db8:0:1::/64"]


def test_auto_prefix_added_to_configured_subnets_once(tmp_path, monkeypatch):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    monkeypatch.setattr(discover, "local_ipv6_prefixes", lambda: ["2001:db8:1:2::/64", "fd00:db8:0:1::/64"])
    s = Settings(data_dir=str(tmp_path), subnets="192.0.2.0/24,fd00:db8::/48")
    out = pipeline._with_auto_prefixes(s, conn, ["192.0.2.0/24", "fd00:db8::/48"])
    assert out == ["192.0.2.0/24", "fd00:db8::/48", "2001:db8:1:2::/64"]  # ULA schon von /48 abgedeckt
    assert db.get_setting(conn, "lan_prefix6") == "2001:db8:1:2::/64,fd00:db8:0:1::/64"
    off = Settings(data_dir=str(tmp_path), ipv6_auto_prefix=False)
    assert pipeline._with_auto_prefixes(off, conn, ["192.0.2.0/24"]) == ["192.0.2.0/24"]
    assert db.get_setting(conn, "lan_prefix6") == ""


def test_meta_lan_prefix_only_with_session(auth_client, app):
    from fastapi.testclient import TestClient

    conn = db.connect(app.state.db_path)
    db.set_setting(conn, "lan_prefix6", "2001:db8:1:2::/64")
    token = "embedtoken-w30-0123456789abcdef"
    db.create_token(conn, token, "2099-01-01T00:00:00+00:00", "", "", db.utcnow())
    conn.commit()
    conn.close()
    assert auth_client.get("/api/meta").json()["lan_prefix6"] == "2001:db8:1:2::/64"
    with TestClient(app) as anon:
        assert anon.get(f"/api/meta?token={token}").json()["lan_prefix6"] == ""


MAC = "aa:00:00:00:00:30"
TEMP = "2001:db8:1:2:5e1d:93c4:7a20:1b6f"
STABLE = "2001:db8:1:2:a800:ff:fe00:30"  # EUI-64 von MAC


def _ctx(conn, settings, v6):
    return {
        "settings": settings,
        "conn": conn,
        "subnets": ["2001:db8:1:2::/64"],
        "v6_addrs": v6,
        "oui_table": {},
        "oui_budget": {},
        "wlan_by_mac": {},
        "gateway": "192.0.2.1",
        "gateway6": "",
        "vpn_pool_eff": "off",
        "mesh_info": None,
        "tr064_parent": {},
        "hostnames": {},
        "mdns_map": {},
        "snmp_map": {},
    }


def test_ipv6_only_device_never_uses_a_temporary_address_as_ip(tmp_path, monkeypatch):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    settings = Settings(data_dir=str(tmp_path), snmp_enabled=False)
    monkeypatch.setattr(pipeline.discover, "ping_host", lambda ip, timeout: True)
    monkeypatch.setattr(pipeline.names, "resolve_aaaa", lambda h: "")
    dev = {"mac": MAC, "ip": TEMP, "source": "ndp"}  # discover hat die temporaere Adresse zuerst gesehen
    out = pipeline.finalize([dict(dev)], _ctx(conn, settings, {MAC: [TEMP, STABLE]}))[0]
    assert out["ip"] == STABLE and out["ip6"] == STABLE and out["ip6_temp"] == 1
    only_temp = pipeline.finalize([dict(dev)], _ctx(conn, settings, {MAC: [TEMP]}))[0]
    assert only_temp["ip"] == "" and only_temp["ip6_temp"] == 1


def test_migration_clears_possibly_temporary_ipv6_ip_once(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    conn.execute("DELETE FROM settings WHERE key = 'migr_w30_ip6'")
    db.upsert_device(conn, {"mac": MAC, "ip": TEMP}, db.utcnow())  # Altbestand: temporaere v6 als IP
    db.upsert_device(conn, {"mac": "aa:00:00:00:00:31", "ip": STABLE, "ip6_addrs": [STABLE]}, db.utcnow())
    db.upsert_device(conn, {"mac": "aa:00:00:00:00:32", "ip": "192.0.2.32"}, db.utcnow())
    db.init_db(conn)
    ips = {r["mac"]: r["ip"] for r in conn.execute("SELECT mac, ip FROM devices")}
    assert ips == {MAC: "", "aa:00:00:00:00:31": STABLE, "aa:00:00:00:00:32": "192.0.2.32"}
    db.upsert_device(conn, {"mac": MAC, "ip": TEMP}, db.utcnow())
    db.init_db(conn)  # nur einmal
    assert conn.execute("SELECT ip FROM devices WHERE mac = ?", (MAC,)).fetchone()["ip"] == TEMP


def test_stable_check_still_works_for_ipv6_only_device(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    now = datetime(2026, 12, 12, tzinfo=UTC)
    assert ipv6.classify(conn, MAC, [STABLE, TEMP], [], now=now) == ([STABLE], 1)


def test_meta_strips_myfritz_name_from_previously_stored_router_detail(auth_client, app):
    """Kai (2026-12-12): MyFRITZ!-Name entfernen - auch aus vor dem Update gespeicherten router_detail."""
    conn = db.connect(app.state.db_path)
    stored = {"box_services": [{"name": "MyFRITZ!", "host": MYFRITZ, "port": "41453", "enabled": True}]}
    db.set_setting(conn, "router_detail", json.dumps(stored))
    conn.commit()
    conn.close()
    body = auth_client.get("/api/meta").text
    assert MYFRITZ not in body and "abcdefgh12345678" not in body
    assert auth_client.get("/api/meta").json()["router_detail"]["box_services"][0]["port"] == "41453"
