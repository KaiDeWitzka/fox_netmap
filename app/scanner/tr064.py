import ipaddress
import json
import logging
import xml.etree.ElementTree as ET
from contextlib import suppress
from typing import Any

import httpx

from .. import netutil

log = logging.getLogger("fox_netmap.tr064")

HOSTS_SERVICE = "urn:dslforum-org:service:Hosts:1"
HOSTS_PATH = "/upnp/control/hosts"
WAN_SERVICES = (
    ("urn:dslforum-org:service:WANIPConnection:1", "/upnp/control/wanipconn"),
    ("urn:dslforum-org:service:WANPPPConnection:1", "/upnp/control/wanpppconn1"),
)
# Review Runde 3: GetInfo (Modell, Seriennummer, Firmware, Uptime) liegt im TR-064-Dienst DeviceInfo:1
DEVICE_INFO_SERVICE = "urn:dslforum-org:service:DeviceInfo:1"
DEVICE_INFO_PATH = "/upnp/control/deviceinfo"
WAN_COMMON_SERVICE = "urn:dslforum-org:service:WANCommonInterfaceConfig:1"
WAN_COMMON_PATH = "/upnp/control/wancommonifconfig1"
PORT_FORWARD_CAP = 256
# W20: FRITZ!Box-Dienste mit externem Port (MyFRITZ!-Freigabe, HTTPS-Fernzugriff). Die stehen in der
# FRITZ!Box-Oberflaeche unter "FRITZ!Box-Dienste", NICHT in der Portfreigaben-Tabelle (WANIP/PPPConnection).
# controlURLs laut tr64desc.xml: /upnp/control/x_myfritz und /upnp/control/x_remote.
# W30: eigene IPv6-WAN-Adresse (GetAppRemoteInfo, Recht "App"). Die Antwort enthaelt auch DynDNS- und
# MyFRITZ-Namen - davon wird NICHTS uebernommen, nur NewExternalIPv6Address.
APPSETUP_SERVICE = "urn:dslforum-org:service:X_AVM-DE_AppSetup:1"
APPSETUP_PATH = "/upnp/control/x_appsetup"
MYFRITZ_SERVICE = "urn:dslforum-org:service:X_AVM-DE_MyFritz:1"
MYFRITZ_PATH = "/upnp/control/x_myfritz"
REMOTEACCESS_SERVICE = "urn:dslforum-org:service:X_AVM-DE_RemoteAccess:1"
REMOTEACCESS_PATH = "/upnp/control/x_remote"
BOX_SERVICE_CAP = 64
# Review Runde 4 (AVM TR-064_WLAN_Configuration): bis zu vier WLANConfiguration-Instanzen; welche welches
# Band (oder den Gast-AP) bedient, ist hardwareabhaengig -> Band aus X_AVM-DE_FrequencyBand (GetInfo).
WLAN_INSTANCES = (1, 2, 3, 4)
_FREQ_BAND = {"2400": "2,4 GHz", "5000": "5 GHz", "6000": "6 GHz"}
WLAN_CAP = 256
# Hostliste per Pfad (Runde 2): Groessenlimit fuer die heruntergeladene Datei
LIST_MAX_BYTES = 5 * 1024 * 1024


def _to_int(v: Any) -> int:
    try:
        return int(str(v).strip())
    except TypeError, ValueError:
        return 0  # S-15: kaputte Zahl -> 0, Scan laeuft weiter


_DEVICE_INFO_KEYS = (
    "NewModelName",
    "NewSerialNumber",
    "NewSoftwareVersion",
    "NewHardwareVersion",
    "NewManufacturerName",
    "NewManufacturerOUI",
    "NewDescription",
    "NewUpTime",
)


class TR064Error(Exception):
    pass


def _soap_body(service: str, action: str, args: dict[str, Any]) -> str:
    return (
        '<?xml version="1.0"?>'
        '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
        "<s:Body>"
        f'<u:{action} xmlns:u="{service}">'
        + "".join(f"<{k}>{v}</{k}>" for k, v in args.items())
        + f"</u:{action}></s:Body></s:Envelope>"
    )


def _soap_fault_root(root: ET.Element) -> str:
    desc, code, faultstring = "", "", ""
    for el in root.iter():
        if el.text is None:
            continue
        tag = el.tag.split("}")[-1]
        if tag in ("UPnPErrorDescription", "errorDescription") and not desc:
            desc = el.text.strip()
        elif tag in ("UPnPErrorCode", "errorCode") and not code:
            code = el.text.strip()
        elif tag == "faultstring" and not faultstring:
            faultstring = el.text.strip()
    return " ".join(p for p in (faultstring, code, desc) if p)


def _parse_fields(root: ET.Element) -> dict[str, Any]:
    out = {}
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag.startswith("New") and el.text is not None:
            out[tag] = el.text.strip()
    return out


def _soap_call_root(
    base_url: str,
    path: str,
    service: str,
    action: str,
    args: dict[str, Any],
    user: str,
    password: str,
    timeout: float = 8.0,
    verify: bool = True,
) -> ET.Element:
    url = f"{base_url.rstrip('/')}{path}"
    headers = {"Content-Type": 'text/xml; charset="utf-8"', "SOAPAction": f'"{service}#{action}"'}
    auth = httpx.DigestAuth(user, password) if user else None
    try:
        response = httpx.post(
            url, content=_soap_body(service, action, args), headers=headers, auth=auth, timeout=timeout, verify=verify
        )
    except httpx.HTTPError as exc:
        raise TR064Error(f"{action} -> {url}: Verbindungsfehler: {exc}") from exc
    # S-15: Antwortgroesse auf ~1 MB deckeln (declared + gelesen) - ein boeser Gegenueber darf nicht unbegrenzt liefern
    headers = getattr(response, "headers", None) or {}
    cl = headers.get("content-length")
    content = getattr(response, "content", b"") or b""
    if (cl and int(cl) > 1_000_000) or len(content) > 1_000_000:
        raise TR064Error(f"{action} -> {url}: Antwort zu gross (>1 MB)")
    if response.status_code >= 400:
        try:
            fault = _soap_fault_root(ET.fromstring(response.text))  # noqa: S314 - SOAP-Antwort aus dem LAN; Groessen-/Host-Limit in W2 (S-15)
        except ET.ParseError:
            fault = ""
        raise TR064Error(f"{action} -> HTTP {response.status_code}" + (f" ({fault})" if fault else ""))
    try:
        root = ET.fromstring(response.text)  # noqa: S314 - SOAP-Antwort aus dem LAN; Groessen-/Host-Limit in W2 (S-15)
    except ET.ParseError as exc:
        raise TR064Error(f"{action} -> {url}: ungültige XML-Antwort") from exc
    fault = _soap_fault_root(root)
    if fault:
        raise TR064Error(f"{action} -> SOAP Fault: {fault}")
    return root


def _soap_call(
    base_url: str,
    path: str,
    service: str,
    action: str,
    args: dict[str, Any],
    user: str,
    password: str,
    timeout: float = 8.0,
    verify: bool = True,
) -> dict[str, Any]:
    return _parse_fields(
        _soap_call_root(base_url, path, service, action, args, user, password, timeout=timeout, verify=verify)
    )


def _normalize_base(base_url: str) -> str:
    if "://" not in base_url:
        base_url = "http://" + base_url
    return base_url.rstrip("/")


def _box_url(base_url: str, path: str, label: str) -> str:
    """Abruf-URL fuer einen Pfad aus einer TR-064-Antwort. Nur relative Pfade auf derselben Box (SSRF-Schutz)."""
    path = (path or "").strip()
    if not path.startswith("/") or path.startswith("//") or "://" in path or "\\" in path:
        raise TR064Error(f"{label}: ungültiger Pfad in der Antwort")
    return base_url.rstrip("/") + path


def _fetch_box_path(base_url: str, path: str, label: str, verify: bool, timeout: float = 10.0) -> bytes:
    """GET auf einen Pfad derselben Box (ohne Redirects, Groessenlimit). Die URL enthaelt eine Session-ID
    und wird deshalb nie geloggt."""
    url = _box_url(base_url, path, label)
    try:
        with httpx.stream("GET", url, timeout=timeout, follow_redirects=False, verify=verify) as response:
            if response.status_code >= 400:
                raise TR064Error(f"{label}: HTTP {response.status_code}")
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > LIST_MAX_BYTES:
                    raise TR064Error(f"{label}: Antwort zu groß")
    except httpx.HTTPError as exc:
        raise TR064Error(f"{label}: Verbindungsfehler ({type(exc).__name__})") from exc
    return bytes(body)


def _parse_host_list(xml_bytes: bytes) -> list[dict[str, Any]]:
    """Hostliste-Datei von X_AVM-DE_GetHostListPath: <List><Item>IPAddress, MACAddress, Active, HostName,
    InterfaceType, ...</Item></List> (Review Runde 2 - frueher wurde ein eingebettetes NewHostList erwartet)."""
    hosts: list[dict[str, Any]] = []
    root = ET.fromstring(xml_bytes)  # noqa: S314 - Datei der FRITZ!Box aus dem LAN, Groessenlimit LIST_MAX_BYTES
    for item in root.iter():
        if item.tag.split("}")[-1] != "Item":
            continue
        f = {el.tag.split("}")[-1]: (el.text or "").strip() for el in item}
        mac = netutil.normalize_mac_key(f.get("MACAddress", ""))
        if mac or f.get("IPAddress"):
            hosts.append(
                {
                    "mac": mac,
                    "ip": f.get("IPAddress", ""),
                    "hostname": f.get("HostName", ""),
                    "active": f.get("Active", "0") == "1",
                    "type": f.get("InterfaceType", "") or f.get("X_AVM-DE_ConnectionType", ""),
                    "source": "tr064",
                }
            )
    return hosts


def fetch_hosts(base_url: str, user: str, password: str, verify: bool = True) -> list[dict[str, Any]]:
    base_url = _normalize_base(base_url)
    # W11/Backlog #112 #3 + Review Runde 2: X_AVM-DE_GetHostListPath liefert einen Pfad; die Liste wird
    # per GET von derselben Box geholt (1 SOAP-Call + 1 GET statt 1+n SOAP-Calls je Scan)
    try:
        res = _soap_call(
            base_url, HOSTS_PATH, HOSTS_SERVICE, "X_AVM-DE_GetHostListPath", {}, user, password, verify=verify
        )
        raw = _fetch_box_path(base_url, res.get("NewX_AVM-DE_HostListPath", ""), "Hostliste", verify)
        hosts = _parse_host_list(raw)
        if len(hosts) > 4096:
            log.warning("TR-064 Hostliste: %s Eintraege - auf 4096 begrenzt", len(hosts))
            hosts = hosts[:4096]
        return hosts
    except (TR064Error, ET.ParseError) as exc:
        log.debug(
            "TR-064: Bulk-Hostliste nicht verfuegbar (%s) - Fallback auf GetGenericHostEntry", exc
        )  # W14: erst bei NETZ_LOG_LEVEL=debug sichtbar
    count = _soap_call(base_url, HOSTS_PATH, HOSTS_SERVICE, "GetHostNumberOfEntries", {}, user, password, verify=verify)
    try:
        n = int(count.get("NewHostNumberOfEntries", "0") or 0)
    except ValueError as exc:
        # S-15: kaputte Zahl darf den Scan nicht abbrechen
        raise TR064Error(f"GetHostNumberOfEntries: ungueltige Zahl {count.get('NewHostNumberOfEntries')!r}") from exc
    if n > 4096:
        log.warning("TR-064 meldet %s Hosts - auf 4096 begrenzt", n)
        n = 4096
    hosts = []
    for i in range(n):
        h = _soap_call(
            base_url,
            HOSTS_PATH,
            HOSTS_SERVICE,
            "GetGenericHostEntry",
            {"NewIndex": str(i)},
            user,
            password,
            verify=verify,
        )
        mac = netutil.normalize_mac_key(h.get("NewMACAddress", ""))
        if mac or h.get("NewIPAddress"):
            hosts.append(
                {
                    "mac": mac,
                    "ip": h.get("NewIPAddress", ""),
                    "hostname": h.get("NewHostName", ""),
                    "active": h.get("NewActive", "0") == "1",
                    "type": h.get("NewInterfaceType", "") or h.get("NewX_AVM-DE_ConnectionType", ""),
                    "source": "tr064",
                }
            )
    return hosts


def _http_fallback_url(base_url: str) -> str | None:
    """https://… -> http://… (gleicher Host/Port), sonst None."""
    if base_url.startswith("https://"):
        return "http://" + base_url[len("https://") :]
    return None


def fetch_hosts_with_fallback(base_url: str, user: str, password: str, verify: bool = True) -> list[dict[str, Any]]:
    base_url = _normalize_base(base_url)
    try:
        return fetch_hosts(base_url, user, password, verify=verify)
    except TR064Error:
        fb = _http_fallback_url(base_url)
        if fb:
            return fetch_hosts(fb, user, password, verify=verify)
        raise


def fetch_wan_with_fallback(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, Any] | None:
    base_url = _normalize_base(base_url)
    try:
        wan = fetch_wan(base_url, user, password, verify=verify)
        if wan is not None:
            return wan
        raise TR064Error("kein WAN-Service erreichbar")
    except TR064Error:
        fb = _http_fallback_url(base_url)
        if fb:
            return fetch_wan(fb, user, password, verify=verify)
        raise


def fetch_mesh_with_fallback(
    base_url: str, user: str, password: str, timeout: float = 10.0, verify: bool = True
) -> dict[str, Any]:
    base_url = _normalize_base(base_url)
    try:
        return fetch_mesh(base_url, user, password, timeout=timeout, verify=verify)
    except TR064Error:
        fb = _http_fallback_url(base_url)
        if fb:
            return fetch_mesh(fb, user, password, timeout=timeout, verify=verify)
        raise


def fetch_wan(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, Any] | None:
    base_url = _normalize_base(base_url)
    for service, path in WAN_SERVICES:
        try:
            status = _soap_call(base_url, path, service, "GetStatusInfo", {}, user, password, verify=verify)
        except TR064Error:
            try:
                status = _soap_call(base_url, path, service, "GetInfo", {}, user, password, verify=verify)
            except TR064Error:
                continue
        wan_ip = ""
        with suppress(TR064Error):
            wan_ip = _soap_call(base_url, path, service, "GetExternalIPAddress", {}, user, password, verify=verify).get(
                "NewExternalIPAddress", ""
            )
        # W30: IPv6-Status steht im GetInfo desselben Dienstes (seit FRITZ!OS mit TR-064-Version 2025-12;
        # aeltere Boxen liefern die Felder nicht). GetInfo enthaelt auch den PPPoE-Benutzernamen - nur die
        # beiden IPv6-Felder werden uebernommen.
        info: dict[str, str] = {}
        with suppress(TR064Error):
            info = _soap_call(base_url, path, service, "GetInfo", {}, user, password, verify=verify)
        return {
            "wan_ip": wan_ip,
            "status": status.get("NewStatus", ""),
            "error": status.get("NewLastConnectionError", ""),
            "uptime": status.get("NewUptime", ""),
            "service": service,
            **wan_ipv6_status(info),
        }
    return None


_IP6_STATUS = {
    "Unconfigured",
    "Connecting",
    "Authenticating",
    "PendingDisconnect",
    "Disconnecting",
    "Disconnected",
    "Connected",
}


def wan_ipv6_status(info: dict[str, Any]) -> dict[str, str]:
    """W30: nur X_AVM-DE_IPv6ConnectionStatus (erlaubte Werte) und X_AVM-DE_IPv6Uptime aus GetInfo."""
    st = str(info.get("NewX_AVM-DE_IPv6ConnectionStatus", ""))
    up = str(info.get("NewX_AVM-DE_IPv6Uptime", ""))
    return {
        "ip6_status": st if st in _IP6_STATUS else "",
        "ip6_uptime": up if up.isdigit() else "",
    }


def parse_external_ipv6(info: dict[str, Any]) -> str:
    """W30: NewExternalIPv6Address aus GetAppRemoteInfo - nur eine gueltige globale Adresse, sonst ''."""
    raw = str(info.get("NewExternalIPv6Address", "")).strip()
    try:
        addr = ipaddress.IPv6Address(raw)
    except ValueError:
        return ""
    return str(addr) if addr.is_global or addr in ipaddress.ip_network("2001:db8::/32") else ""


def fetch_wan_ipv6(base_url: str, user: str, password: str, verify: bool = True) -> str:
    """W30: eigene IPv6-WAN-Adresse der Box (X_AVM-DE_AppSetup GetAppRemoteInfo); Fehler -> ''."""
    try:
        info = _soap_call(
            base_url, APPSETUP_PATH, APPSETUP_SERVICE, "GetAppRemoteInfo", {}, user, password, verify=verify
        )
    except TR064Error as exc:
        log.debug("TR-064 AppSetup GetAppRemoteInfo: %s", exc)
        return ""
    return parse_external_ipv6(info)


def fetch_router_detail(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, Any]:
    """W12/Backlog #112 #1 - Router-Detail Pack 1: DeviceInfo (DeviceInfo:1 GetInfo), WAN-Sync-Raten
    (WANCommonInterfaceConfig GetCommonLinkProperties), Port-Forwards (WANIP/PPPConnection).
    Einzelne Calls duerfen fehlschlagen (N-5) - das jeweilige Feld bleibt dann leer."""
    base_url = _normalize_base(base_url)
    detail: dict[str, Any] = {"device": {}, "link": {}, "wan": {}, "port_forwards": [], "box_services": []}

    with suppress(TR064Error):
        info = _soap_call(base_url, DEVICE_INFO_PATH, DEVICE_INFO_SERVICE, "GetInfo", {}, user, password, verify=verify)
        detail["device"] = {k[len("New") :]: str(v)[:128] for k, v in info.items() if k in _DEVICE_INFO_KEYS}
    with suppress(TR064Error):
        link = _soap_call(
            base_url, WAN_COMMON_PATH, WAN_COMMON_SERVICE, "GetCommonLinkProperties", {}, user, password, verify=verify
        )
        detail["link"] = {
            "access_type": link.get("NewWANAccessType", ""),
            "down_max": _to_int(link.get("NewLayer1DownstreamMaxBitRate")),
            "up_max": _to_int(link.get("NewLayer1UpstreamMaxBitRate")),
        }
    with suppress(TR064Error):
        wan = fetch_wan(base_url, user, password, verify=verify)
        if wan:
            detail["wan"] = wan
    if detail["wan"]:
        detail["wan"]["wan_ip6"] = fetch_wan_ipv6(base_url, user, password, verify=verify)
    for service, path in WAN_SERVICES:
        try:
            raw = _soap_call(
                base_url, path, service, "GetPortMappingNumberOfEntries", {}, user, password, verify=verify
            )
            n = _to_int(raw.get("NewPortMappingNumberOfEntries"))
        except TR064Error as exc:
            # W20: Debug-Log, damit ein leeres Internet-Panel gegen die Box nachvollziehbar ist
            log.debug("TR-064 Port-Forwards %s: %s", service, exc)
            continue
        log.debug("TR-064 Port-Forwards %s: %s Eintraege", service, n)
        if n > PORT_FORWARD_CAP:
            log.warning("TR-064 meldet %s Port-Forwards - auf %s begrenzt", n, PORT_FORWARD_CAP)
            n = PORT_FORWARD_CAP
        for i in range(n):
            with suppress(TR064Error):
                e = _soap_call(
                    base_url,
                    path,
                    service,
                    "GetGenericPortMappingEntry",
                    {"NewIndex": str(i)},
                    user,
                    password,
                    verify=verify,
                )
                detail["port_forwards"].append(
                    {
                        "enabled": e.get("NewEnabled", "0") == "1",
                        "desc": str(e.get("NewPortMappingDescription", ""))[:128],
                        "ext_port": str(e.get("NewExternalPort", ""))[:8],
                        "proto": str(e.get("NewProtocol", ""))[:8],
                        "int_port": str(e.get("NewInternalPort", ""))[:8],
                        "int_client": str(e.get("NewInternalClient", ""))[:64],
                    }
                )
        if detail["port_forwards"]:
            break  # erster WAN-Service mit Eintraegen genuegt
    detail["box_services"] = _fetch_box_services(base_url, user, password, verify=verify)
    return detail


def _fetch_box_services(base_url: str, user: str, password: str, verify: bool = True) -> list[dict[str, Any]]:
    """W20: FRITZ!Box-Dienste mit externem Port - MyFRITZ! (X_AVM-DE_MyFritz GetInfo/GetServiceByIndex,
    NewPort = externer MyFRITZ!-Port) und HTTPS-Fernzugriff
    (X_AVM-DE_RemoteAccess GetInfo, NewPort). Einzelne Calls duerfen fehlschlagen."""
    services: list[dict[str, Any]] = []
    with suppress(TR064Error):
        info = _soap_call(base_url, MYFRITZ_PATH, MYFRITZ_SERVICE, "GetInfo", {}, user, password, verify=verify)
        services.append(
            {
                "name": "MyFRITZ!",
                "port": str(info.get("NewPort", ""))[:8],
                "enabled": info.get("NewEnabled", "0") == "1",
            }
        )
        try:
            raw = _soap_call(
                base_url, MYFRITZ_PATH, MYFRITZ_SERVICE, "GetNumberOfServices", {}, user, password, verify=verify
            )
            n = _to_int(raw.get("NewNumberOfServices"))
        except TR064Error as exc:
            log.debug("TR-064 MyFRITZ! GetNumberOfServices: %s", exc)
            n = 0
        for i in range(min(n, BOX_SERVICE_CAP)):
            with suppress(TR064Error):
                e = _soap_call(
                    base_url,
                    MYFRITZ_PATH,
                    MYFRITZ_SERVICE,
                    "GetServiceByIndex",
                    {"NewIndex": str(i)},
                    user,
                    password,
                    verify=verify,
                )
                services.append(
                    {
                        "name": str(e.get("NewName", ""))[:64],
                        "port": str(e.get("NewPort", ""))[:8],
                        "enabled": e.get("NewEnabled", "0") == "1",
                    }
                )
    with suppress(TR064Error):
        ra = _soap_call(base_url, REMOTEACCESS_PATH, REMOTEACCESS_SERVICE, "GetInfo", {}, user, password, verify=verify)
        services.append(
            {
                "name": "HTTPS-Fernzugriff",
                "port": str(ra.get("NewPort", ""))[:8],
                "enabled": ra.get("NewEnabled", "0") == "1",
            }
        )
    return services


def fetch_router_detail_with_fallback(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, Any]:
    base_url = _normalize_base(base_url)
    detail = fetch_router_detail(base_url, user, password, verify=verify)
    fb = _http_fallback_url(base_url)
    if fb and not any(detail.values()):
        return fetch_router_detail(fb, user, password, verify=verify)
    return detail


_WLAN_STANDARDS = {"a", "b", "g", "n", "ac", "ax", "be"}


def _wlan_radio_info(base_url: str, idx: int, user: str, password: str, verify: bool) -> dict[str, str]:
    """Band, Kanal und Standard einer WLANConfiguration-Instanz (GetInfo); fehlt die Instanz -> leer."""
    with suppress(TR064Error):
        info = _soap_call(
            base_url,
            f"/upnp/control/wlanconfig{idx}",
            f"urn:dslforum-org:service:WLANConfiguration:{idx}",
            "GetInfo",
            {},
            user,
            password,
            verify=verify,
        )
        std = str(info.get("NewStandard", "")).strip()[:16]
        radio = {
            "band": _FREQ_BAND.get(str(info.get("NewX_AVM-DE_FrequencyBand", "")).strip(), ""),
            "channel": str(info.get("NewChannel", "")).strip()[:8],
            "standard": f"802.11{std}" if std in _WLAN_STANDARDS else std,
        }
        return {k: v for k, v in radio.items() if v and v != "0"}
    return {}


def _parse_wlan_list(xml_bytes: bytes, by_channel: dict[str, dict[str, str]]) -> dict[str, dict[str, Any]]:
    """WLAN-Liste von X_AVM-DE_GetWLANDeviceListPath: <List><TotalAssociations/><Item>...</Item></List>
    (AVM 2.23, alle Baender). Band/Standard ueber den Kanal der Instanz, die auf diesem Kanal sendet."""
    out: dict[str, dict[str, Any]] = {}
    root = ET.fromstring(xml_bytes)  # noqa: S314 - Datei der FRITZ!Box aus dem LAN, Groessenlimit LIST_MAX_BYTES
    for item in root.iter():
        if item.tag.split("}")[-1] != "Item":
            continue
        f = {el.tag.split("}")[-1]: (el.text or "").strip() for el in item}
        mac = netutil.normalize_mac_key(f.get("AssociatedDeviceMACAddress", ""))
        channel = f.get("AssociatedDeviceChannel", "")[:8]
        if not mac or channel in ("", "0"):  # Kanal 0 = mit keinem AP verbunden (AVM)
            continue
        radio = by_channel.get(channel, {})
        entry: dict[str, Any] = {
            "ip": f.get("AssociatedDeviceIPAddress", "")[:64],
            "speed": _to_int(f.get("X_AVM-DE_Speed")),
            "signal": _to_int(f.get("X_AVM-DE_SignalStrength")),
            "channel": channel,
            "channel_width": _to_int(f.get("X_AVM-DE_ChannelWidth")),
            "band": radio.get("band", ""),
            "standard": radio.get("standard", ""),
        }
        if f.get("AssociatedDeviceGuest") == "1":
            entry["guest"] = True
        out[mac] = {k: v for k, v in entry.items() if v not in ("", None, 0)}
        if len(out) >= WLAN_CAP:
            log.warning("TR-064: WLAN-Liste auf %s Geraete begrenzt", WLAN_CAP)
            break
    return out


def _wlan_per_instance(
    base_url: str, user: str, password: str, verify: bool, radios: dict[int, dict[str, str]]
) -> dict[str, dict[str, Any]]:
    """Rueckfall: GetTotalAssociations + GetGenericAssociatedDeviceInfo je Instanz 1..4."""
    out: dict[str, dict[str, Any]] = {}
    for idx in WLAN_INSTANCES:
        path = f"/upnp/control/wlanconfig{idx}"
        service = f"urn:dslforum-org:service:WLANConfiguration:{idx}"
        try:
            raw = _soap_call(base_url, path, service, "GetTotalAssociations", {}, user, password, verify=verify)
        except TR064Error:
            continue
        n = _to_int(raw.get("NewTotalAssociations"))
        if n <= 0:
            continue
        if n + len(out) > WLAN_CAP:
            log.warning("TR-064: %s WLAN-Geraete auf wlanconfig%s - auf %s begrenzt", n, idx, WLAN_CAP)
            n = max(0, WLAN_CAP - len(out))
        for i in range(n):
            with suppress(TR064Error):
                e = _soap_call(
                    base_url,
                    path,
                    service,
                    "GetGenericAssociatedDeviceInfo",
                    {"NewAssociatedDeviceIndex": str(i)},
                    user,
                    password,
                    verify=verify,
                )
                mac = netutil.normalize_mac_key(e.get("NewAssociatedDeviceMACAddress", ""))
                if not mac:
                    continue
                entry: dict[str, Any] = {
                    "ip": str(e.get("NewAssociatedDeviceIPAddress", "")).strip()[:64],
                    "speed": _to_int(e.get("NewX_AVM-DE_Speed")),
                    "signal": _to_int(e.get("NewX_AVM-DE_SignalStrength")),
                    "channel_width": _to_int(e.get("NewX_AVM-DE_ChannelWidth")),
                    **radios.get(idx, {}),
                }
                out[mac] = {k: v for k, v in entry.items() if v not in ("", None, 0)}
    return out


def fetch_wlan_devices(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, dict[str, Any]]:
    """W13/Backlog #112 #2 + Review Runde 4: WLAN-Geraete keyed by MAC.

    Erst X_AVM-DE_GetWLANDeviceListPath (Pfad -> GET derselben Box, Liste ueber alle Baender), sonst
    GetTotalAssociations + GetGenericAssociatedDeviceInfo je WLANConfiguration-Instanz 1..4. Band,
    Kanal und Standard kommen aus GetInfo der Instanzen (X_AVM-DE_FrequencyBand)."""
    base_url = _normalize_base(base_url)
    radios = {idx: r for idx in WLAN_INSTANCES if (r := _wlan_radio_info(base_url, idx, user, password, verify))}
    by_channel = {r["channel"]: r for r in radios.values() if r.get("channel")}
    try:
        res = _soap_call(
            base_url,
            "/upnp/control/wlanconfig1",
            "urn:dslforum-org:service:WLANConfiguration:1",
            "X_AVM-DE_GetWLANDeviceListPath",
            {},
            user,
            password,
            verify=verify,
        )
        raw = _fetch_box_path(base_url, res.get("NewX_AVM-DE_WLANDeviceListPath", ""), "WLAN-Liste", verify)
        return _parse_wlan_list(raw, by_channel)
    except (TR064Error, ET.ParseError) as exc:
        # wie bei der Hostliste: auch bei ungueltigem Pfad nur SOAP-Rueckfall auf dieselbe Box, nie ein fremdes Ziel
        log.debug("TR-064: WLAN-Liste nicht verfuegbar (%s) - Einzelabruf je Instanz", exc)
    return _wlan_per_instance(base_url, user, password, verify, radios)


def fetch_wlan_devices_with_fallback(
    base_url: str, user: str, password: str, verify: bool = True
) -> dict[str, dict[str, Any]]:
    base_url = _normalize_base(base_url)
    devices = fetch_wlan_devices(base_url, user, password, verify=verify)
    fb = _http_fallback_url(base_url)
    if fb and not devices:
        return fetch_wlan_devices(fb, user, password, verify=verify)
    return devices


# --- Mesh-Topologie (X_AVM-DE_GetMeshListPath) ------------------------------------------------------------
# AVM liefert ueber TR-064 einen Pfad (mit Session-ID) zu einem JSON-Dokument mit Knoten, Schnittstellen und
# Verbindungen. Schema: https://fritz.support/resources/Mesh-Topology.pdf (je FRITZ!OS-Version ein JSON-Schema).
# Laut AVM kann die Topologie Schleifen enthalten (Powerline, WLAN-DBDC); die Eltern werden deshalb per
# Breitensuche ab dem Mesh-Master bestimmt.

MESH_MAX_BYTES = 5 * 1024 * 1024
MESH_UPLINK_CAP = 32
_ZERO_MAC = "00:00:00:00:00:00"
_LINK_PRIO = {"LAN": 0, "WLAN": 1, "PLC": 2}
_WIFI_GENERATIONS = (("be", "Wi-Fi 7"), ("ax", "Wi-Fi 6"), ("ac", "Wi-Fi 5"), ("n", "Wi-Fi 4"))
_WIFI_MODES = {mode for mode, _ in _WIFI_GENERATIONS}


def _mesh_url(base_url: str, path: str) -> str:
    """Baut die Abruf-URL. Nur relative Pfade auf derselben Box, keine fremden Hosts (SSRF-Schutz)."""
    return _box_url(base_url, path, "Mesh")


def fetch_mesh(base_url: str, user: str, password: str, timeout: float = 10.0, verify: bool = True) -> dict[str, Any]:
    base_url = _normalize_base(base_url)
    res = _soap_call(base_url, HOSTS_PATH, HOSTS_SERVICE, "X_AVM-DE_GetMeshListPath", {}, user, password, verify=verify)
    url = _mesh_url(base_url, res.get("NewX_AVM-DE_MeshListPath", ""))
    try:
        with httpx.stream("GET", url, timeout=timeout, follow_redirects=False, verify=verify) as response:
            if response.status_code >= 400:
                # Die URL enthaelt eine Session-ID; sie wird nicht protokolliert.
                raise TR064Error(f"Mesh: HTTP {response.status_code}")
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > MESH_MAX_BYTES:
                    raise TR064Error("Mesh: Antwort zu groß")
    except httpx.HTTPError as exc:
        raise TR064Error(f"Mesh: Verbindungsfehler ({type(exc).__name__})") from exc
    try:
        data = json.loads(bytes(body).decode("utf-8", "replace"))
    except ValueError as exc:
        raise TR064Error("Mesh: ungültiges JSON") from exc
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
        raise TR064Error("Mesh: keine Knotenliste im JSON")
    return data


def _mac(v: Any) -> str:
    v = (v or "").strip().lower() if isinstance(v, str) else ""
    return "" if v in ("", _ZERO_MAC) else v


def _band(iface_name: str) -> str:
    n = (iface_name or "").upper()
    for tag, band in (("2G", "2,4 GHz"), ("5G", "5 GHz"), ("6G", "6 GHz")):
        if f":{tag}" in n:
            return band
    return ""


def _freq_band(iface: dict[str, Any]) -> str:
    info = iface.get("current_channel_info")
    freq = info.get("primary_freq") if isinstance(info, dict) else None
    if isinstance(freq, bool) or not isinstance(freq, (int, float)):
        return ""
    if 2_400_000 <= freq < 2_500_000:
        return "2,4 GHz"
    if 4_900_000 <= freq < 5_925_000:
        return "5 GHz"
    if 5_925_000 <= freq <= 7_125_000:
        return "6 GHz"
    return ""


def _link_band(own: dict[str, Any], peer: dict[str, Any]) -> str:
    return (
        _freq_band(own) or _freq_band(peer) or _band(str(own.get("name") or "")) or _band(str(peer.get("name") or ""))
    )


def _phymodes(iface: dict[str, Any]) -> set[str]:
    modes = iface.get("phymodes")
    if not isinstance(modes, list):
        return set()
    return {mode.lower() for mode in modes if isinstance(mode, str)}


def _wifi_capabilities(own: dict[str, Any], peer: dict[str, Any], band: str) -> tuple[str, list[str]]:
    common = _phymodes(own) & _phymodes(peer) & _WIFI_MODES
    for mode, label in _WIFI_GENERATIONS:
        if mode in common:
            return ("Wi-Fi 6E" if mode == "ax" and band == "6 GHz" else label), sorted(common)
    return "", []


def _link_number(link: dict[str, Any], key: str) -> int:
    value = link.get(key, 0)
    if isinstance(value, bool):
        return 0
    try:
        return max(0, int(str(value).strip()))
    except TypeError, ValueError:
        return 0


def _rcpi_dbm(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value) if -120 <= value < 0 else None


def _link_rank(link: dict[str, Any], ltype: str) -> tuple[bool, bool, int]:
    speed = min(_link_number(link, "max_data_rate_rx"), _link_number(link, "max_data_rate_tx"))
    return link.get("state") == "CONNECTED", ltype == "LAN", speed


def _uplink_rank(link: dict[str, Any]) -> tuple[bool, bool, int]:
    speed = min(int(link.get("max_rx_kbps") or 0), int(link.get("max_tx_kbps") or 0))
    return link.get("state") == "CONNECTED", link.get("conn") == "lan", speed


def _link_info(
    entry: tuple[Any, ...], iface: dict[str, dict[str, Any]], parent_mac: str, child_uid: str
) -> dict[str, Any]:
    _, ltype, own_uid, peer_uid, raw = entry
    own = iface.get(own_uid, {})
    peer = iface.get(peer_uid, {})
    band = _link_band(own, peer) if ltype == "WLAN" else ""
    standard, modes = _wifi_capabilities(own, peer, band) if ltype == "WLAN" else ("", [])
    swap = child_uid == raw.get("node_2_uid")
    cur_rx, cur_tx = ("cur_data_rate_tx", "cur_data_rate_rx") if swap else ("cur_data_rate_rx", "cur_data_rate_tx")
    max_rx, max_tx = ("max_data_rate_tx", "max_data_rate_rx") if swap else ("max_data_rate_rx", "max_data_rate_tx")
    info = {
        "uid": str(raw.get("uid") or ""),
        "parent": parent_mac,
        "state": str(raw.get("state") or ""),
        "conn": ltype.lower() if ltype in _LINK_PRIO else "",
        "port": str(own.get("name") or ""),
        "peer_port": str(peer.get("name") or ""),
        "band": band,
        "cur_rx_kbps": _link_number(raw, cur_rx),
        "cur_tx_kbps": _link_number(raw, cur_tx),
        "max_rx_kbps": _link_number(raw, max_rx),
        "max_tx_kbps": _link_number(raw, max_tx),
    }
    rx_source, tx_source = ("tx_rcpi", "rx_rcpi") if swap else ("rx_rcpi", "tx_rcpi")
    for key, source in (("rx_dbm", rx_source), ("tx_dbm", tx_source)):
        value = _rcpi_dbm(raw.get(source))
        if value is not None:
            info[key] = value
    if standard:
        info["wifi_standard"] = standard
    if modes:
        info["phymodes"] = modes
    return info


def _valid_uid(value: Any) -> bool:
    return isinstance(value, str) and bool(value)


def _parse_nodes(
    data: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, str], dict[str, list[str]]]:
    """Knoten, Schnittstellen und MAC-Zuordnung aus dem Mesh-JSON."""
    nodes = [n for n in data.get("nodes", []) if isinstance(n, dict) and _valid_uid(n.get("uid"))]
    iface = {}
    node_mac = {}
    node_macs = {}
    for n in nodes:
        macs = []
        dm = _mac(n.get("device_mac_address"))
        if dm:
            macs.append(dm)
        interfaces = n.get("node_interfaces") or []
        if not isinstance(interfaces, list):
            interfaces = []
        for i in interfaces:
            if not isinstance(i, dict) or not _valid_uid(i.get("uid")):
                continue
            iface[i["uid"]] = {
                **i,
                "node": n["uid"],
                "name": i.get("name") or "",
                "type": str(i.get("type") or "").upper(),
            }
            im = _mac(i.get("mac_address"))
            if im and im not in macs:
                macs.append(im)
        if macs:
            node_mac[n["uid"]] = macs[0]
            node_macs[n["uid"]] = macs

    return nodes, iface, node_mac, node_macs


def _parse_links(nodes: list[dict[str, Any]]) -> dict[str, list[Any]]:
    """Adjazenzliste aller Links; die Elternauflösung berücksichtigt nur CONNECTED."""
    adj: dict[str, list[Any]] = {n["uid"]: [] for n in nodes}
    seen_links = set()
    for n in nodes:
        interfaces = n.get("node_interfaces") or []
        if not isinstance(interfaces, list):
            continue
        for i in interfaces:
            if not isinstance(i, dict) or not _valid_uid(i.get("uid")):
                continue
            links = i.get("node_links") or []
            if not isinstance(links, list):
                continue
            for link in links:
                if not isinstance(link, dict):
                    continue
                uid = link.get("uid")
                if uid is not None and not isinstance(uid, str):
                    continue
                if uid and uid in seen_links:
                    continue
                a, b = link.get("node_1_uid"), link.get("node_2_uid")
                ia, ib = link.get("node_interface_1_uid"), link.get("node_interface_2_uid")
                if not all(_valid_uid(value) for value in (a, b, ia, ib)):
                    continue
                if a not in adj or b not in adj or a == b:
                    continue
                if uid:
                    seen_links.add(uid)
                ltype = str(link.get("type") or i.get("type") or "").upper()
                adj[a].append((b, ltype, ia, ib, link))
                adj[b].append((a, ltype, ib, ia, link))

    return adj


def _connected_degree(entries: list[Any]) -> int:
    return sum(1 for entry in entries if entry[4].get("state") == "CONNECTED")


def _resolve_attachment(
    adj: dict[str, list[Any]],
    role: dict[str, str],
    node_mac: dict[str, str],
    node_macs: dict[str, list[str]],
    iface: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    """Breitensuche ab dem Mesh-Master: Eltern je Knoten bestimmen (AVM: Topologie darf Schleifen enthalten)."""
    masters = [u for u in role if role[u] == "master"]
    root = masters[0] if masters else (max(adj, key=lambda u: _connected_degree(adj[u])) if adj else "")

    parents = {}
    links = {}
    if root:
        from collections import deque

        visited = {root}
        queue = deque([root])
        while queue:
            cur = queue.popleft()
            for entry in sorted(
                adj[cur],
                key=lambda x: (
                    role.get(x[0]) == "unknown",
                    not _link_rank(x[4], x[1])[0],
                    _LINK_PRIO.get(x[1], 9),
                    -_link_rank(x[4], x[1])[2],
                ),
            ):
                other, ltype, own_iface, peer_iface, raw = entry
                if other in visited or raw.get("state") != "CONNECTED":
                    continue
                visited.add(other)
                queue.append(other)
                child_mac, parent_mac = node_mac.get(other), node_mac.get(cur)
                if not child_mac or not parent_mac:
                    continue
                own = iface.get(own_iface, {})
                peer = iface.get(peer_iface, {})
                port = str(own.get("name") or "")
                info = {
                    "parent": parent_mac,
                    "conn": ltype.lower() if ltype in _LINK_PRIO else "",
                    "port": port,
                    "band": _link_band(own, peer) if ltype == "WLAN" else "",
                    "role": role.get(cur, "unknown"),
                }
                selected_entry = (cur, ltype, peer_iface, own_iface, raw)
                selected = _link_info(selected_entry, iface, parent_mac, other)
                candidates = [
                    _link_info(candidate, iface, parent_mac, other) for candidate in adj[other] if candidate[0] == cur
                ]
                candidates.sort(key=_uplink_rank, reverse=True)
                candidates = candidates[:MESH_UPLINK_CAP]
                if role.get(other) == "slave":
                    selected["uplinks"] = candidates
                for m in node_macs.get(other, [child_mac]):
                    parents[m] = info
                    links[m] = selected

    return parents, root, links


def _node_summary(
    nodes: list[dict[str, Any]], role: dict[str, str], node_mac: dict[str, str], node_macs: dict[str, list[str]]
) -> dict[str, Any]:
    out_nodes = {}
    for n in nodes:
        mac = node_mac.get(n["uid"])
        if mac:
            out_nodes[mac] = {
                "name": n.get("device_name") or "",
                "role": role[n["uid"]],
                "meshed": bool(n.get("is_meshed")),
                "macs": node_macs[n["uid"]],
                "model": str(n.get("device_model") or ""),
                "manufacturer": str(n.get("device_manufacturer") or ""),
                "firmware": str(n.get("device_firmware_version") or ""),
            }
    return out_nodes


def parse_mesh(data: dict[str, Any]) -> dict[str, Any]:
    """Wertet Mesh-Knoten, Eltern, Link-Metriken und Uplink-Kandidaten aus."""
    nodes, iface, node_mac, node_macs = _parse_nodes(data)
    adj = _parse_links(nodes)
    role = {n["uid"]: (n.get("mesh_role") or "unknown") for n in nodes}
    parents, root, links = _resolve_attachment(adj, role, node_mac, node_macs, iface)
    out_nodes = _node_summary(nodes, role, node_mac, node_macs)
    return {"parents": parents, "nodes": out_nodes, "master": node_mac.get(root, "") if root else "", "links": links}
