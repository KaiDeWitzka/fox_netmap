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
IGD_SERVICE = "urn:dslforum-org:service:InternetGatewayDevice:1"
IGD_PATH = "/upnp/control/igd"
WAN_COMMON_SERVICE = "urn:dslforum-org:service:WANCommonInterfaceConfig:1"
WAN_COMMON_PATH = "/upnp/control/wancommonifconfig1"
PORT_FORWARD_CAP = 256
WLAN_SERVICE = "urn:dslforum-org:service:WLANConfiguration:1"
WLAN_PATH = "/upnp/control/wlanconfig1"
WLAN_CAP = 256
# Feldname (ohne New-) -> Schluessel im WLAN-Eintrag; numerische Felder werden int
_WLAN_MAP = {
    "HostName": ("hostname", str),
    "IPAddress": ("ip", str),
    "Standard": ("standard", str),
    "SignalStrength": ("signal", int),
    "MaxBitRate": ("max_bitrate", int),
    "LastDataDownstreamRate": ("rate_down", int),
    "LastDataUpstreamRate": ("rate_up", int),
    "LastDataTransmitRate": ("rate_tx", int),
    "X_AVM-DE_Band": ("band", str),
    "X_AVM-DE_Channel": ("channel", str),
}


def _to_int(v: Any) -> int:
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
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


def _parse_host_list(xml_text: str) -> list[dict[str, Any]]:
    """X_AVM-DE_GetHostListPath liefert die gesamte Hostliste als eingebettetes XML (NewHostList)."""
    hosts: list[dict[str, Any]] = []
    root = ET.fromstring(xml_text)  # noqa: S314 - TR-064-Antwort aus dem LAN; Groessenlimit in _soap_call_root (S-15)
    for host_el in root.iter():
        if host_el.tag.split("}")[-1] != "Host":
            continue
        f = {el.tag.split("}")[-1]: (el.text or "").strip() for el in host_el}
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
    # W11/Backlog #112 #3: Bulk-Call X_AVM-DE_GetHostListPath (1 statt 1+n SOAP-Calls je Scan)
    try:
        root = _soap_call_root(
            base_url, HOSTS_PATH, HOSTS_SERVICE, "X_AVM-DE_GetHostListPath", {}, user, password, verify=verify
        )
        el = next((e for e in root.iter() if e.tag.split("}")[-1] == "NewHostList" and e.text), None)
        if el is None:
            raise TR064Error("X_AVM-DE_GetHostListPath: NewHostList fehlt")
        hosts = _parse_host_list((el.text or "").strip())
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
        return {
            "wan_ip": wan_ip,
            "status": status.get("NewStatus", ""),
            "error": status.get("NewLastConnectionError", ""),
            "uptime": status.get("NewUptime", ""),
            "service": service,
        }
    return None


def fetch_router_detail(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, Any]:
    """W12/Backlog #112 #1 - Router-Detail Pack 1: DeviceInfo (IGD GetInfo), WAN-Sync-Raten
    (WANCommonInterfaceConfig GetCommonLinkProperties), Port-Forwards (WANIP/PPPConnection).
    Einzelne Calls duerfen fehlschlagen (N-5) - das jeweilige Feld bleibt dann leer."""
    base_url = _normalize_base(base_url)
    detail: dict[str, Any] = {"device": {}, "link": {}, "wan": {}, "port_forwards": []}

    with suppress(TR064Error):
        info = _soap_call(base_url, IGD_PATH, IGD_SERVICE, "GetInfo", {}, user, password, verify=verify)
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
    for service, path in WAN_SERVICES:
        try:
            raw = _soap_call(
                base_url, path, service, "GetPortMappingNumberOfEntries", {}, user, password, verify=verify
            )
            n = _to_int(raw.get("NewPortMappingNumberOfEntries"))
        except TR064Error:
            continue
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
    return detail


def fetch_router_detail_with_fallback(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, Any]:
    base_url = _normalize_base(base_url)
    detail = fetch_router_detail(base_url, user, password, verify=verify)
    fb = _http_fallback_url(base_url)
    if fb and not any(detail.values()):
        return fetch_router_detail(fb, user, password, verify=verify)
    return detail


def _wlan_entry(fields: dict[str, str]) -> dict[str, Any]:
    entry: dict[str, Any] = {}
    for raw_key, (key, conv) in _WLAN_MAP.items():
        if raw_key in fields:
            val = fields[raw_key]
            entry[key] = conv(val[:32]) if conv is str else conv(val)
    return entry


def _parse_wlan_list(xml_text: str) -> dict[str, dict[str, Any]]:
    """NewWLANDeviceList (X_AVM-DE_GetWLANDeviceListPath / GetWLANDeviceList) als eingebettetes XML."""
    out: dict[str, dict[str, Any]] = {}
    root = ET.fromstring(xml_text)  # noqa: S314 - TR-064-Antwort aus dem LAN; Groessenlimit in _soap_call_root (S-15)
    for el in root.iter():
        if el.tag.split("}")[-1] != "WLANDevice":
            continue
        f = {c.tag.split("}")[-1]: (c.text or "").strip() for c in el}
        mac = netutil.normalize_mac_key(f.get("MACAddress", ""))
        if mac:
            out[mac] = _wlan_entry(f)
    return out


def fetch_wlan_devices(base_url: str, user: str, password: str, verify: bool = True) -> dict[str, dict[str, Any]]:
    """W13/Backlog #112 #2: WLAN-Geraete (Rate/Band/Signal) per Bulk-Call X_AVM-DE_GetWLANDeviceListPath,
    keyed by MAC. Fallback: GetWLANDeviceNumberOfEntries + GetGenericWLANDeviceEntry je Index."""
    base_url = _normalize_base(base_url)
    try:
        root = _soap_call_root(
            base_url, WLAN_PATH, WLAN_SERVICE, "X_AVM-DE_GetWLANDeviceListPath", {}, user, password, verify=verify
        )
        el = next((e for e in root.iter() if e.tag.split("}")[-1] == "NewWLANDeviceList" and e.text), None)
        if el is None:
            raise TR064Error("X_AVM-DE_GetWLANDeviceListPath: NewWLANDeviceList fehlt")
        devices = _parse_wlan_list((el.text or "").strip())
        if len(devices) > WLAN_CAP:
            log.warning("TR-064: %s WLAN-Geraete - auf %s begrenzt", len(devices), WLAN_CAP)
            devices = dict(list(devices.items())[:WLAN_CAP])
        return devices
    except (TR064Error, ET.ParseError) as exc:
        log.debug(
            "TR-064: WLAN-Bulk nicht verfuegbar (%s) - Fallback GetGenericWLANDeviceEntry", exc
        )  # W14: erst bei NETZ_LOG_LEVEL=debug sichtbar
    out: dict[str, dict[str, Any]] = {}
    try:
        raw = _soap_call(
            base_url, WLAN_PATH, WLAN_SERVICE, "GetWLANDeviceNumberOfEntries", {}, user, password, verify=verify
        )
        n = _to_int(raw.get("NewWLANDeviceNumberOfEntries"))
    except TR064Error:
        return out
    if n > WLAN_CAP:
        log.warning("TR-064: %s WLAN-Geraete - auf %s begrenzt", n, WLAN_CAP)
        n = WLAN_CAP
    for i in range(n):
        with suppress(TR064Error):
            e = _soap_call(
                base_url,
                WLAN_PATH,
                WLAN_SERVICE,
                "GetGenericWLANDeviceEntry",
                {"NewIndex": str(i)},
                user,
                password,
                verify=verify,
            )
            mac = netutil.normalize_mac_key(e.get("NewMACAddress", ""))
            if mac:
                out[mac] = _wlan_entry({k[len("New") :]: v for k, v in e.items()})
    return out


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
_ZERO_MAC = "00:00:00:00:00:00"
_LINK_PRIO = {"LAN": 0, "WLAN": 1, "PLC": 2}


def _mesh_url(base_url: str, path: str) -> str:
    """Baut die Abruf-URL. Nur relative Pfade auf derselben Box, keine fremden Hosts (SSRF-Schutz)."""
    path = (path or "").strip()
    if not path.startswith("/") or path.startswith("//") or "://" in path or "\\" in path:
        raise TR064Error("Mesh: ungültiger Pfad in der Antwort")
    return base_url.rstrip("/") + path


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


def _parse_nodes(
    data: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, str], dict[str, list[str]]]:
    """Knoten, Schnittstellen und MAC-Zuordnung aus dem Mesh-JSON."""
    nodes = [n for n in data.get("nodes", []) if isinstance(n, dict) and n.get("uid")]
    iface = {}
    node_mac = {}
    node_macs = {}
    for n in nodes:
        macs = []
        dm = _mac(n.get("device_mac_address"))
        if dm:
            macs.append(dm)
        for i in n.get("node_interfaces") or []:
            if not isinstance(i, dict) or not i.get("uid"):
                continue
            iface[i["uid"]] = {"node": n["uid"], "name": i.get("name") or "", "type": (i.get("type") or "").upper()}
            im = _mac(i.get("mac_address"))
            if im and im not in macs:
                macs.append(im)
        if macs:
            node_mac[n["uid"]] = macs[0]
            node_macs[n["uid"]] = macs

    return nodes, iface, node_mac, node_macs


def _parse_links(nodes: list[dict[str, Any]]) -> dict[str, list[Any]]:
    """Adjazenzliste aus den CONNECTED-Links (jede Kante nur einmal)."""
    adj: dict[str, list[Any]] = {n["uid"]: [] for n in nodes}
    seen_links = set()
    for n in nodes:
        for i in n.get("node_interfaces") or []:
            for link in (i.get("node_links") or []) if isinstance(i, dict) else []:
                if not isinstance(link, dict) or link.get("state") != "CONNECTED":
                    continue
                uid = link.get("uid")
                if uid in seen_links:
                    continue
                seen_links.add(uid)
                a, b = link.get("node_1_uid"), link.get("node_2_uid")
                if a not in adj or b not in adj or a == b:
                    continue
                ltype = (link.get("type") or "").upper()
                ia, ib = link.get("node_interface_1_uid"), link.get("node_interface_2_uid")
                adj[a].append((b, ltype, ia))
                adj[b].append((a, ltype, ib))

    return adj


def _resolve_attachment(
    adj: dict[str, list[Any]],
    role: dict[str, str],
    node_mac: dict[str, str],
    node_macs: dict[str, list[str]],
    iface: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], str]:
    """Breitensuche ab dem Mesh-Master: Eltern je Knoten bestimmen (AVM: Topologie darf Schleifen enthalten)."""
    masters = [u for u in role if role[u] == "master"]
    root = masters[0] if masters else (max(adj, key=lambda u: len(adj[u])) if adj else "")

    parents = {}
    if root:
        from collections import deque

        visited = {root}
        queue = deque([root])
        while queue:
            cur = queue.popleft()
            # Mesh-Knoten (Repeater) zuerst, damit Clients nicht ueber einen Nachbar-Client "verbunden" werden
            for other, ltype, own_iface in sorted(
                adj[cur], key=lambda x: (role.get(x[0]) == "unknown", _LINK_PRIO.get(x[1], 9))
            ):
                if other in visited:
                    continue
                visited.add(other)
                queue.append(other)
                child_mac, parent_mac = node_mac.get(other), node_mac.get(cur)
                if not child_mac or not parent_mac:
                    continue
                port = iface.get(own_iface, {}).get("name", "")
                info = {
                    "parent": parent_mac,
                    "conn": ltype.lower() if ltype in _LINK_PRIO else "",
                    "port": port,
                    "band": _band(port) if ltype == "WLAN" else "",
                    "role": role.get(cur, "unknown"),
                }
                for m in node_macs.get(other, [child_mac]):
                    parents[m] = info

    return parents, root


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
            }
    return out_nodes


def parse_mesh(data: dict[str, Any]) -> dict[str, Any]:
    """Wertet das Mesh-JSON aus (Q-14: in parse_nodes/parse_links/resolve_attachment zerlegt).

    Rueckgabe:
      parents: {mac: {"parent": mac, "conn": "lan"|"wlan"|"plc", "port": Schnittstelle am Elternknoten,
                      "band": "5 GHz"|..., "role": Rolle des Elternknotens}}
      nodes:   {mac: {"name", "role", "meshed", "macs"}}  (alle Knoten, macs = Geraete- und Schnittstellen-MACs)
      master:  MAC des Mesh-Masters oder ""
    """
    nodes, iface, node_mac, node_macs = _parse_nodes(data)
    adj = _parse_links(nodes)
    parents, root = _resolve_attachment(
        adj, {n["uid"]: (n.get("mesh_role") or "unknown") for n in nodes}, node_mac, node_macs, iface
    )
    role = {n["uid"]: (n.get("mesh_role") or "unknown") for n in nodes}
    out_nodes = _node_summary(nodes, role, node_mac, node_macs)
    return {"parents": parents, "nodes": out_nodes, "master": node_mac.get(root, "") if root else ""}
