"""Regressionstests TR-064 gegen die echten AVM-Formate (Review Runden 2, 3, 4; 2026-12-01).

- Runde 2 (#149): X_AVM-DE_GetHostListPath liefert einen PFAD (NewX_AVM-DE_HostListPath), die Liste wird
  per HTTP-GET geholt (List/Item). Kais Log: 22x "NewHostList fehlt" -> Bulk griff nie.
- Runde 3 (#151): GetInfo liegt in urn:dslforum-org:service:DeviceInfo:1 unter /upnp/control/deviceinfo,
  nicht in "InternetGatewayDevice:1"/igd. router_detail nicht per Embed-Token ausliefern.
- Runde 4 (#152): X_AVM-DE_GetWLANDeviceListPath liefert einen Pfad zu <List><Item> ueber ALLE Baender
  (AVM TR-064_WLAN_Configuration 2.23); Rueckfall GetTotalAssociations + GetGenericAssociatedDeviceInfo je
  Instanz 1..4. Band aus X_AVM-DE_FrequencyBand (2400/5000/6000) - die Instanznummer legt es nicht fest.
"""

import json

import pytest

from app import db
from app.scanner import tr064

ENV = (
    '<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body>%s'
    "</s:Body></s:Envelope>"
)
HOSTLIST_PATH_RESP = ENV % (
    '<u:X_AVM-DE_GetHostListPathResponse xmlns:u="urn:dslforum-org:service:Hosts:1">'
    "<NewX_AVM-DE_HostListPath>/devicehostlist.lua?sid=0123456789abcdef</NewX_AVM-DE_HostListPath>"
    "</u:X_AVM-DE_GetHostListPathResponse>"
)
# Format laut AVM/ioBroker: <List><Item>Index, IPAddress, MACAddress, Active, HostName, InterfaceType ...
HOSTLIST_FILE = (
    '<?xml version="1.0" encoding="utf-8"?><List>'
    "<Item><Index>1</Index><IPAddress>192.0.2.30</IPAddress><MACAddress>AA:BB:CC:DD:EE:FF</MACAddress>"
    "<Active>1</Active><HostName>wohnzimmer-tv</HostName><InterfaceType>Ethernet</InterfaceType>"
    "<X_AVM-DE_Port>2</X_AVM-DE_Port><X_AVM-DE_Speed>1000</X_AVM-DE_Speed><X_AVM-DE_Guest>0</X_AVM-DE_Guest></Item>"
    "<Item><Index>2</Index><IPAddress>192.0.2.31</IPAddress><MACAddress>11:22:33:44:55:66</MACAddress>"
    "<Active>0</Active><HostName>nas</HostName><InterfaceType>802.11</InterfaceType></Item>"
    "</List>"
)


class _Resp:
    def __init__(self, text: str, status: int = 200):
        self.text, self.status_code = text, status


class _Stream:
    def __init__(self, body: bytes, status: int = 200):
        self.body, self.status_code = body, status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def iter_bytes(self):
        yield self.body


def _body(content) -> str:
    return content if isinstance(content, str) else (content or b"").decode()


def _patch(monkeypatch, routes: dict, stream_body: bytes = b"", stream_status: int = 200):
    calls: list[tuple[str, str]] = []
    gets: list[tuple[str, bool]] = []

    def fake_post(url, content=None, headers=None, auth=None, timeout=None, verify=None):
        body = _body(content)
        calls.append((url, body))
        for key, resp in routes.items():
            if all(k in url + body for k in key.split("|")):
                return resp if isinstance(resp, _Resp) else _Resp(resp)
        return _Resp("", 404)

    def fake_stream(method, url, timeout=None, follow_redirects=None, verify=None):
        gets.append((url, follow_redirects))
        return _Stream(stream_body, stream_status)

    monkeypatch.setattr(tr064.httpx, "post", fake_post)
    monkeypatch.setattr(tr064.httpx, "stream", fake_stream)
    return calls, gets


# --- Runde 2: Hostliste per Pfad ---


def test_fetch_hosts_downloads_list_from_path(monkeypatch):
    calls, gets = _patch(monkeypatch, {"X_AVM-DE_GetHostListPath": HOSTLIST_PATH_RESP}, HOSTLIST_FILE.encode())
    hosts = tr064.fetch_hosts("http://192.0.2.1:49000", "u", "p")
    assert gets == [("http://192.0.2.1:49000/devicehostlist.lua?sid=0123456789abcdef", False)]
    assert not any("GetGenericHostEntry" in b for _u, b in calls), "Bulk griff -> kein Einzelabruf"
    assert [(h["mac"], h["ip"], h["hostname"], h["active"], h["type"]) for h in hosts] == [
        ("aa:bb:cc:dd:ee:ff", "192.0.2.30", "wohnzimmer-tv", True, "Ethernet"),
        ("11:22:33:44:55:66", "192.0.2.31", "nas", False, "802.11"),
    ]


@pytest.mark.parametrize(
    "path",
    ["http://203.0.113.5/x", "//203.0.113.5/x", "devicehostlist.lua", "/a\\b", ""],
)
def test_fetch_hosts_rejects_foreign_path_and_falls_back(monkeypatch, path):
    resp = HOSTLIST_PATH_RESP.replace("/devicehostlist.lua?sid=0123456789abcdef", path)
    count = (
        ENV
        % '<u:GetHostNumberOfEntriesResponse xmlns:u="x"><NewHostNumberOfEntries>0</NewHostNumberOfEntries></u:GetHostNumberOfEntriesResponse>'
    )
    calls, gets = _patch(
        monkeypatch, {"X_AVM-DE_GetHostListPath": resp, "GetHostNumberOfEntries": count}, HOSTLIST_FILE.encode()
    )
    assert tr064.fetch_hosts("http://192.0.2.1:49000", "u", "p") == []
    assert gets == []  # SSRF-Schutz: kein Abruf eines fremden Ziels
    assert any("GetHostNumberOfEntries" in b for _u, b in calls)  # Fallback lief


def test_fetch_hosts_list_too_large_falls_back(monkeypatch):
    big = b"<List>" + b"<Item><MACAddress>aa:bb:cc:dd:ee:01</MACAddress></Item>" * 200000 + b"</List>"
    assert len(big) > tr064.LIST_MAX_BYTES
    count = (
        ENV
        % '<u:GetHostNumberOfEntriesResponse xmlns:u="x"><NewHostNumberOfEntries>0</NewHostNumberOfEntries></u:GetHostNumberOfEntriesResponse>'
    )
    _patch(monkeypatch, {"X_AVM-DE_GetHostListPath": HOSTLIST_PATH_RESP, "GetHostNumberOfEntries": count}, big)
    assert tr064.fetch_hosts("http://192.0.2.1:49000", "u", "p") == []


# --- Runde 3: DeviceInfo-Dienst, router_detail nicht per Token ---

DEVICEINFO_RESP = ENV % (
    '<u:GetInfoResponse xmlns:u="urn:dslforum-org:service:DeviceInfo:1">'
    "<NewModelName>FRITZ!Box 7590</NewModelName><NewSerialNumber>ABC123</NewSerialNumber>"
    "<NewSoftwareVersion>154.08.00</NewSoftwareVersion><NewUpTime>3600</NewUpTime></u:GetInfoResponse>"
)


def test_router_detail_reads_deviceinfo_service(monkeypatch):
    calls, _ = _patch(monkeypatch, {"/upnp/control/deviceinfo|<u:GetInfo ": DEVICEINFO_RESP})
    d = tr064.fetch_router_detail("http://192.0.2.1:49000", "u", "p")
    assert d["device"]["ModelName"] == "FRITZ!Box 7590"
    assert d["device"]["SerialNumber"] == "ABC123"
    assert not any("InternetGatewayDevice" in b or u.endswith("/igd") for u, b in calls)


def _store_detail(app) -> str:
    conn = db.connect(app.state.db_path)
    detail = {"device": {"SerialNumber": "ABC123"}, "port_forwards": [{"int_client": "192.0.2.31", "int_port": "22"}]}
    db.set_setting(conn, "router_detail", json.dumps(detail))
    token = "embedtoken-0123456789abcdef"
    db.create_token(conn, token, "2099-01-01T00:00:00+00:00", "", "", db.utcnow())
    conn.commit()
    conn.close()
    return token


def test_meta_router_detail_only_with_session(auth_client, app):
    from fastapi.testclient import TestClient

    token = _store_detail(app)
    r = auth_client.get("/api/meta")
    assert r.status_code == 200 and r.json()["router_detail"]["device"]["SerialNumber"] == "ABC123"
    with TestClient(app) as anon:  # eigener Client ohne Sitzungs-Cookie
        r = anon.get(f"/api/meta?token={token}")
        assert r.status_code == 200, r.text
        assert r.json()["router_detail"] == {}  # Seriennummer/Port-Forwards nicht ueber Embed-Links
        assert anon.get("/api/meta").status_code == 401


# --- Runde 4: WLAN ueber GetTotalAssociations + GetGenericAssociatedDeviceInfo, drei Funkbaender ---


def _assoc(mac: str, ip: str, speed: str, signal: str) -> str:
    return ENV % (
        '<u:GetGenericAssociatedDeviceInfoResponse xmlns:u="urn:dslforum-org:service:WLANConfiguration:1">'
        f"<NewAssociatedDeviceMACAddress>{mac}</NewAssociatedDeviceMACAddress>"
        f"<NewAssociatedDeviceIPAddress>{ip}</NewAssociatedDeviceIPAddress>"
        "<NewAssociatedDeviceAuthState>1</NewAssociatedDeviceAuthState>"
        f"<NewX_AVM-DE_Speed>{speed}</NewX_AVM-DE_Speed><NewX_AVM-DE_SignalStrength>{signal}</NewX_AVM-DE_SignalStrength>"
        "</u:GetGenericAssociatedDeviceInfoResponse>"
    )


def _total(n: int) -> str:
    return ENV % (
        f'<u:GetTotalAssociationsResponse xmlns:u="x"><NewTotalAssociations>{n}</NewTotalAssociations>'
        "</u:GetTotalAssociationsResponse>"
    )


def _info(channel: str, standard: str, freq: str) -> str:
    return ENV % (
        f'<u:GetInfoResponse xmlns:u="x"><NewChannel>{channel}</NewChannel><NewStandard>{standard}</NewStandard>'
        f"<NewX_AVM-DE_FrequencyBand>{freq}</NewX_AVM-DE_FrequencyBand></u:GetInfoResponse>"
    )


WLANLIST_PATH_RESP = ENV % (
    '<u:X_AVM-DE_GetWLANDeviceListPathResponse xmlns:u="urn:dslforum-org:service:WLANConfiguration:1">'
    "<NewX_AVM-DE_WLANDeviceListPath>/wlandevicelist.lua?sid=0123456789abcdef</NewX_AVM-DE_WLANDeviceListPath>"
    "</u:X_AVM-DE_GetWLANDeviceListPathResponse>"
)
# Format laut AVM TR-064_WLAN_Configuration 2.23: <List><TotalAssociations/><Item>...</Item></List>
WLANLIST_FILE = (
    '<?xml version="1.0" encoding="utf-8"?><List><TotalAssociations>3</TotalAssociations>'
    "<Item><AssociatedDeviceIndex>0</AssociatedDeviceIndex><AssociatedDeviceMACAddress>aa:bb:cc:00:00:01</AssociatedDeviceMACAddress>"
    "<AssociatedDeviceIPAddress>192.0.2.40</AssociatedDeviceIPAddress><AssociatedDeviceAuthState>1</AssociatedDeviceAuthState>"
    "<X_AVM-DE_Speed>65</X_AVM-DE_Speed><X_AVM-DE_SignalStrength>25</X_AVM-DE_SignalStrength>"
    "<AssociatedDeviceChannel>6</AssociatedDeviceChannel><X_AVM-DE_ChannelWidth>20</X_AVM-DE_ChannelWidth>"
    "<AssociatedDeviceGuest>0</AssociatedDeviceGuest></Item>"
    "<Item><AssociatedDeviceIndex>1</AssociatedDeviceIndex><AssociatedDeviceMACAddress>aa:bb:cc:00:00:02</AssociatedDeviceMACAddress>"
    "<AssociatedDeviceIPAddress>192.0.2.41</AssociatedDeviceIPAddress><AssociatedDeviceAuthState>1</AssociatedDeviceAuthState>"
    "<X_AVM-DE_Speed>866</X_AVM-DE_Speed><X_AVM-DE_SignalStrength>60</X_AVM-DE_SignalStrength>"
    "<AssociatedDeviceChannel>44</AssociatedDeviceChannel><X_AVM-DE_ChannelWidth>80</X_AVM-DE_ChannelWidth>"
    "<AssociatedDeviceGuest>0</AssociatedDeviceGuest></Item>"
    "<Item><AssociatedDeviceIndex>2</AssociatedDeviceIndex><AssociatedDeviceMACAddress>aa:bb:cc:00:00:03</AssociatedDeviceMACAddress>"
    "<AssociatedDeviceIPAddress>192.0.2.42</AssociatedDeviceIPAddress><X_AVM-DE_Speed>144</X_AVM-DE_Speed>"
    "<X_AVM-DE_SignalStrength>40</X_AVM-DE_SignalStrength><AssociatedDeviceChannel>11</AssociatedDeviceChannel>"
    "<AssociatedDeviceGuest>1</AssociatedDeviceGuest></Item>"
    "</List>"
)
# Box mit Instanz 1 = 5 GHz, 2 = 2,4 GHz (Zuordnung ist laut AVM hardwareabhaengig), 3 fehlt, 4 = Gast 2,4 GHz
RADIOS = {
    "wlanconfig1|<u:GetInfo ": _info("44", "ac", "5000"),
    "wlanconfig2|<u:GetInfo ": _info("6", "n", "2400"),
    "wlanconfig4|<u:GetInfo ": _info("11", "n", "2400"),
}


def test_wlan_bulk_list_covers_all_bands(monkeypatch):
    calls, gets = _patch(
        monkeypatch, {"X_AVM-DE_GetWLANDeviceListPath": WLANLIST_PATH_RESP, **RADIOS}, WLANLIST_FILE.encode()
    )
    devs = tr064.fetch_wlan_devices("http://192.0.2.1:49000", "u", "p")
    assert gets == [("http://192.0.2.1:49000/wlandevicelist.lua?sid=0123456789abcdef", False)]
    assert not any("GetGenericAssociatedDeviceInfo" in b for _u, b in calls), "Bulk griff -> kein Einzelabruf"
    a, b, g = devs["aa:bb:cc:00:00:01"], devs["aa:bb:cc:00:00:02"], devs["aa:bb:cc:00:00:03"]
    assert (a["ip"], a["speed"], a["signal"], a["channel"], a["band"], a["standard"]) == (
        "192.0.2.40",
        65,
        25,
        "6",
        "2,4 GHz",
        "802.11n",
    )
    assert (b["band"], b["channel"], b["channel_width"], b["standard"]) == ("5 GHz", "44", 80, "802.11ac")
    assert g["guest"] is True and g["band"] == "2,4 GHz"
    assert "guest" not in a


def test_wlan_fallback_per_instance_band_from_frequency(monkeypatch):
    # Bulk nicht verfuegbar -> Einzelabruf je Instanz 1..4; Band aus X_AVM-DE_FrequencyBand, nicht aus der Nummer
    routes = {
        "X_AVM-DE_GetWLANDeviceListPath": _Resp("", 500),
        "wlanconfig1|GetTotalAssociations": _total(1),
        "wlanconfig1|GetGenericAssociatedDeviceInfo": _assoc("AA:BB:CC:00:00:02", "192.0.2.41", "866", "60"),
        "wlanconfig2|GetTotalAssociations": _total(1),
        "wlanconfig2|GetGenericAssociatedDeviceInfo": _assoc("AA:BB:CC:00:00:01", "192.0.2.40", "65", "25"),
        "wlanconfig4|GetTotalAssociations": _total(0),
        **RADIOS,
        # wlanconfig3 gibt es auf dieser Box nicht -> 404, darf nicht abbrechen
    }
    calls, _ = _patch(monkeypatch, routes)
    devs = tr064.fetch_wlan_devices("http://192.0.2.1:49000", "u", "p")
    assert devs["aa:bb:cc:00:00:02"]["band"] == "5 GHz" and devs["aa:bb:cc:00:00:02"]["channel"] == "44"
    assert devs["aa:bb:cc:00:00:01"]["band"] == "2,4 GHz" and devs["aa:bb:cc:00:00:01"]["standard"] == "802.11n"
    bodies = " ".join(body for _u, body in calls)
    assert "GetWLANDeviceNumberOfEntries" not in bodies and "GetGenericWLANDeviceEntry" not in bodies
    assert "<NewAssociatedDeviceIndex>0</NewAssociatedDeviceIndex>" in bodies
    assert any(u.endswith("/upnp/control/wlanconfig4") for u, _b in calls)  # Gast-Instanz 4 abgefragt


def test_wlan_bulk_rejects_foreign_path(monkeypatch):
    resp = WLANLIST_PATH_RESP.replace("/wlandevicelist.lua?sid=0123456789abcdef", "http://203.0.113.5/x")
    calls, gets = _patch(monkeypatch, {"X_AVM-DE_GetWLANDeviceListPath": resp}, WLANLIST_FILE.encode())
    assert tr064.fetch_wlan_devices("http://192.0.2.1:49000", "u", "p") == {}
    assert gets == []  # kein Abruf eines fremden Ziels
    assert any("GetTotalAssociations" in b for _u, b in calls)  # Rueckfall per SOAP auf dieselbe Box


def test_wlan_caps_total_associations(monkeypatch):
    routes = {
        "X_AVM-DE_GetWLANDeviceListPath": _Resp("", 500),
        "wlanconfig1|GetTotalAssociations": _total(100000),
        "wlanconfig1|GetGenericAssociatedDeviceInfo": _assoc("AA:BB:CC:00:00:01", "192.0.2.40", "65", "25"),
    }
    calls, _ = _patch(monkeypatch, routes)
    tr064.fetch_wlan_devices("http://192.0.2.1:49000", "u", "p")
    n = sum("GetGenericAssociatedDeviceInfo" in b for _u, b in calls)
    assert n == tr064.WLAN_CAP


# --- W20: FRITZ!Box-Dienste (MyFRITZ!-Freigabe, HTTPS-Fernzugriff) als box_services in router_detail ---

MYFRITZ_INFO_RESP = ENV % (
    '<u:GetInfoResponse xmlns:u="urn:dslforum-org:service:X_AVM-DE_MyFritz:1">'
    "<NewEnabled>1</NewEnabled><NewDynDNSName>demo123abc456.myfritz.net</NewDynDNSName>"
    "<NewPort>41453</NewPort><NewState>registered</NewState></u:GetInfoResponse>"
)
MYFRITZ_COUNT_RESP = ENV % (
    '<u:GetNumberOfServicesResponse xmlns:u="urn:dslforum-org:service:X_AVM-DE_MyFritz:1">'
    "<NewNumberOfServices>1</NewNumberOfServices></u:GetNumberOfServicesResponse>"
)
MYFRITZ_SERVICE_RESP = ENV % (
    '<u:GetServiceByIndexResponse xmlns:u="urn:dslforum-org:service:X_AVM-DE_MyFritz:1">'
    "<NewEnabled>1</NewEnabled><NewName>HTTPS-Fernzugriff</NewName><NewScheme>https</NewScheme>"
    "<NewPort>443</NewPort><NewURLPath>/</NewURLPath><NewType>all</NewType></u:GetServiceByIndexResponse>"
)
REMOTEACCESS_INFO_RESP = ENV % (
    '<u:GetInfoResponse xmlns:u="urn:dslforum-org:service:X_AVM-DE_RemoteAccess:1">'
    "<NewEnabled>1</NewEnabled><NewPort>443</NewPort></u:GetInfoResponse>"
)
WAN_COUNT_ZERO = ENV % (
    '<u:GetPortMappingNumberOfEntriesResponse xmlns:u="urn:dslforum-org:service:WANIPConnection:1">'
    "<NewPortMappingNumberOfEntries>0</NewPortMappingNumberOfEntries></u:GetPortMappingNumberOfEntriesResponse>"
)


def test_router_detail_reads_box_services_myfritz_and_remoteaccess(monkeypatch):
    routes = {
        "x_myfritz|<u:GetInfo ": MYFRITZ_INFO_RESP,
        "x_myfritz|GetNumberOfServices": MYFRITZ_COUNT_RESP,
        "x_myfritz|GetServiceByIndex": MYFRITZ_SERVICE_RESP,
        "x_remote|<u:GetInfo ": REMOTEACCESS_INFO_RESP,
        "GetPortMappingNumberOfEntries": WAN_COUNT_ZERO,
    }
    calls, _ = _patch(monkeypatch, routes)
    d = tr064.fetch_router_detail("http://192.0.2.1:49000", "u", "p")
    bs = {s["name"]: s for s in d["box_services"]}
    assert bs["MyFRITZ!"]["port"] == "41453"  # externer MyFRITZ!-Port aus der FRITZ!Box-UI
    # Kai (2026-12-12): der MyFRITZ!-Name wird nicht mehr uebernommen (war W20), nur Dienst, Port, an/aus
    assert "host" not in bs["MyFRITZ!"]
    assert "demo123abc456" not in json.dumps(d)
    assert bs["MyFRITZ!"]["enabled"] is True
    assert bs["HTTPS-Fernzugriff"]["port"] == "443"
    assert bs["HTTPS-Fernzugriff"]["enabled"] is True
    urls = " ".join(u for u, _b in calls)
    assert "/upnp/control/x_myfritz" in urls and "/upnp/control/x_remote" in urls


def test_router_detail_box_services_tolerate_missing_services(monkeypatch):
    # Box ohne MyFRITZ!/RemoteAccess (oder 401): box_services bleibt leer, Werfen nicht
    routes = {"GetPortMappingNumberOfEntries": WAN_COUNT_ZERO}
    _patch(monkeypatch, routes)
    d = tr064.fetch_router_detail("http://192.0.2.1:49000", "u", "p")
    assert d["box_services"] == []
