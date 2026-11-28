"""Proxmox VE API (read-only) fuer den VM/CT-Scan (E-9, Backlog #112 #13).

Nur lesende GET-Endpunkte auf https://host:8006/api2/json:
  /nodes, /nodes/{node}/qemu, /nodes/{node}/lxc,
  /nodes/{node}/{qemu|lxc}/{vmid}/config          (MAC/IP aus net0),
  /nodes/{node}/qemu/{vmid}/agent/network-get-interfaces  (IP, falls der QEMU-Guest-Agent laeuft).

Authentifizierung ausschliesslich per API-Token im Header
`Authorization: PVEAPIToken=<user@realm!token-id>=<secret>` - das Secret wird nur in diesem
Header gesendet und nie geloggt (S-12). Es wird kein Passwort gespeichert oder uebertragen.
"""

import json
import logging
import re
import ssl
import urllib.error
import urllib.request
from typing import Any

from ..logsetup import warn_once
from ..types import Device
from ..validation import parse_pve_url

log = logging.getLogger("fox_netmap")

DEFAULT_PORT = 8006
API_PATH = "/api2/json"
DEFAULT_TIMEOUT = 10.0
MAC_RE = re.compile(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}")
NET_IP_RE = re.compile(r"\bip=(\d{1,3}(?:\.\d{1,3}){3})/")


class PveError(Exception):
    """API nicht erreichbar, Authentifizierung fehlgeschlagen oder Antwort nicht als JSON lesbar."""


def _ssl_context(verify: bool) -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if not verify:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


def api_get(base: str, path: str, auth: str, verify: bool = True, timeout: float = DEFAULT_TIMEOUT) -> Any:
    """GET <base><path> als JSON. Read-only: der Aufrufer fragt nur lesende Pfade ab."""
    req = urllib.request.Request(base + path, headers={"Accept": "application/json"})  # noqa: S310 - Schema aus normalize_base (nur http/https)
    if auth:
        req.add_header("Authorization", "PVEAPIToken=" + auth)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context(verify)) as resp:  # noqa: S310 - siehe Request oben
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise PveError(f"{base}{path}: HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise PveError(f"{base}{path}: {type(exc).__name__}") from exc


def normalize_base(url: str) -> str:
    """NETZ_PVE_URLS-Eintrag -> API-Basis inkl. /api2/json; Default-Port 8006."""
    u = parse_pve_url(url)  # validiert: http(s), Host, kein user:pass@, nur /api2/json als Pfad
    if "://" not in u:
        u = "https://" + u
    scheme, _, rest = u.partition("://")
    host = rest
    if ":" not in host.split("/")[0] and not host.startswith("["):
        host = f"{host}:{DEFAULT_PORT}"
    elif host.startswith("[") and "]:" not in host:
        host = host.replace("]", f"]:{DEFAULT_PORT}", 1)
    return f"{scheme}://{host}{API_PATH}"


def parse_pve_urls(spec: str) -> list[str]:
    """Kommagetrennte NETZ_PVE_URLS -> normalisierte API-Basen (ungueltige Eintraege werden uebersprungen)."""
    out: list[str] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            base = normalize_base(part)
        except ValueError as exc:
            warn_once(f"pve:url:{part}", "ungueltige PVE-URL wird uebersprungen: %s", exc)
            continue
        if base not in out:
            out.append(base)
    return out


def auth_header_value(settings: Any) -> str:
    """Wert fuer den PVEAPIToken-Header: <token_id>=<secret> (token_id enthaelt user@realm!name)."""
    return f"{settings.pve_token_id}={settings.pve_token_secret}"


def config_complete(settings: Any) -> bool:
    return all(
        str(getattr(settings, k, "") or "").strip()
        for k in ("pve_urls", "pve_user", "pve_token_id", "pve_token_secret")
    )


def parse_net_mac(net: str) -> str:
    """MAC aus einer net0-Zeile (z. B. 'virtio=AA:BB:...,bridge=vmbr0') - '' wenn keine."""
    m = MAC_RE.search(net or "")
    return m.group(0).lower() if m else ""


def parse_net_ip(net: str) -> str:
    """Statische IP aus einer net0-Zeile ('... ip=10.0.0.5/24 ...') - '' wenn keine."""
    m = NET_IP_RE.search(net or "")
    return m.group(1) if m else ""


def fetch_nodes(base: str, auth: str, verify: bool, timeout: float) -> list[dict[str, Any]]:
    data = api_get(base, "/nodes", auth, verify, timeout)
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise PveError(f"{base}/nodes: unerwartete Antwort")
    return [n for n in data["data"] if isinstance(n, dict)]


def fetch_guests(base: str, node: str, auth: str, verify: bool, timeout: float) -> list[dict[str, Any]]:
    """VMs (qemu) und CTs (lxc) eines Nodes; Templates werden uebersprungen."""
    out: list[dict[str, Any]] = []
    for gtype, key in (("qemu", "qemu"), ("lxc", "lxc")):
        data = api_get(base, f"/nodes/{node}/{key}", auth, verify, timeout)
        items = data.get("data") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise PveError(f"{base}/nodes/{node}/{key}: unerwartete Antwort")
        for g in items:
            if not isinstance(g, dict) or g.get("template"):
                continue
            out.append(
                {
                    "vmid": str(g.get("vmid", "")),
                    "name": str(g.get("name") or f"{gtype}-{g.get('vmid', '?')}"),
                    "type": gtype,
                    "status": str(g.get("status") or ""),
                    "node": node,
                }
            )
    return out


def fetch_guest_config(
    base: str, node: str, guest: dict[str, Any], auth: str, verify: bool, timeout: float
) -> dict[str, Any]:
    data: Any = api_get(base, f"/nodes/{node}/{guest['type']}/{guest['vmid']}/config", auth, verify, timeout)
    if isinstance(data, dict):
        inner = data.get("data")
        if isinstance(inner, dict):
            return dict(inner)
    return {}


def fetch_agent_ips(base: str, node: str, vmid: str, auth: str, verify: bool, timeout: float) -> list[str]:
    """IPs aus dem QEMU-Guest-Agent; ohne laufenden Agent (HTTP 500/501/...) leer."""
    try:
        data = api_get(base, f"/nodes/{node}/qemu/{vmid}/agent/network-get-interfaces", auth, verify, timeout)
    except PveError as exc:
        if "HTTP 5" in str(exc):
            return []  # Agent nicht aktiv/installiert - kein Fehler
        raise
    ips: list[str] = []
    items = data.get("data") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return ips
    for iface in items:
        if not isinstance(iface, dict) or iface.get("name") == "lo":
            continue
        for addr in iface.get("ip-addresses") or []:
            ip = addr.get("ip-address") if isinstance(addr, dict) else None
            if ip and "." in ip and ip != "0.0.0.0" and ip not in ips:  # noqa: S104 - Stringvergleich, kein Bind
                ips.append(ip)
    return ips


def to_device(guest: dict[str, Any], mac: str, ip: str, host_ip: str, host_mac: str) -> Device:
    """PVE-Gast -> Geraete-Dict. Ohne MAC aus der Config synthetischer Schluessel `pve:<node>:<vmid>`."""
    return {
        "mac": mac or f"pve:{guest['node']}:{guest['vmid']}",
        "ip": ip,
        "hostname": guest["name"],
        "source": "pve",
        "pve_host": host_ip,
        "pve_host_mac": host_mac,
        "pve": {"type": guest["type"], "vmid": guest["vmid"], "node": guest["node"], "status": guest["status"]},
    }


def _host_mac_for(host: str, node_name: str, live: list[dict[str, Any]]) -> str:
    """MAC des PVE-Hosts aus den bereits gescannten Geraeten (IP der URL oder Knotenname als Hostname)."""
    for d in live:
        mac = str(d.get("mac") or "")
        if mac and d.get("ip") == host:
            return mac
    for d in live:
        mac = str(d.get("mac") or "")
        if mac and d.get("hostname") == node_name:
            return mac
    return ""


def _guests_for_node(
    base: str,
    node_name: str,
    auth: str,
    verify: bool,
    url_host: str,
    host_mac: str,
    arp: dict[str, str],
) -> list[Device]:
    """Alle VMs/CTs eines Knotens als Devices (Template werden in fetch_guests uebersprungen)."""
    out: list[Device] = []
    for guest in fetch_guests(base, node_name, auth, verify, DEFAULT_TIMEOUT):
        config = fetch_guest_config(base, node_name, guest, auth, verify, DEFAULT_TIMEOUT)
        net0 = str(config.get("net0") or "")
        mac = parse_net_mac(net0)
        ip = parse_net_ip(net0)
        if not ip and guest["type"] == "qemu":
            try:
                agent_ips = fetch_agent_ips(base, node_name, guest["vmid"], auth, verify, DEFAULT_TIMEOUT)
            except PveError as exc:
                warn_once(f"pve:{base}:{node_name}:agent:{guest['vmid']}", "PVE-Agent nicht lesbar: %s", exc)
                agent_ips = []
            ip = agent_ips[0] if agent_ips else ""
        if not ip and mac:
            ip = arp.get(mac, "")  # ARP-Tabelle des Hosts als Fallback
        out.append(to_device(guest, mac, ip, url_host, host_mac))
    return out


def pve_stage(settings: Any, live: list[dict[str, Any]]) -> tuple[list[Device], dict[str, str]]:
    """Stufe nach Docker: PVE-Hosts (NETZ_PVE_URLS) read-only abfragen, VMs/CTs als Geraete liefern.

    Rueckgabe: (Gast-Devices, {Gast-MAC: Host-MAC}).
    """
    if not getattr(settings, "pve_enabled", False):
        return [], {}
    if not config_complete(settings):
        warn_once(
            "pve:incomplete",
            "Proxmox VE aktiv, aber NETZ_PVE_URLS/_USER/_TOKEN_ID/_TOKEN_SECRET fehlt - Stage uebersprungen",
        )
        return [], {}
    verify = not getattr(settings, "pve_insecure_tls", False)
    if not verify:
        log.warning(
            "Proxmox VE: NETZ_PVE_INSECURE_TLS=1 - TLS-Zertifikatspruefung deaktiviert; nur im eigenen LAN verwenden (MITM-Risiko)"
        )
    auth = auth_header_value(settings)
    bases = parse_pve_urls(getattr(settings, "pve_urls", "") or "")
    if not bases:
        return [], {}

    from . import discover

    arp = discover.arp_table()
    devices: list[Device] = []
    parent: dict[str, str] = {}
    for base in bases:
        url_host = base.partition("://")[2].split(":")[0].strip("[]")
        try:
            nodes = fetch_nodes(base, auth, verify, DEFAULT_TIMEOUT)
        except PveError as exc:
            warn_once(f"pve:{base}", "PVE-API nicht erreichbar (%s): %s", base, exc)
            continue
        log.info("Proxmox VE: %s erreichbar, %s Knoten", base, len(nodes))
        for node in nodes:
            node_name = str(node.get("node") or "")
            if not node_name or node.get("status") not in (None, "online", "unknown"):
                continue
            host_mac = _host_mac_for(url_host, node_name, live)
            try:
                guests = _guests_for_node(base, node_name, auth, verify, url_host, host_mac, arp)
            except PveError as exc:
                warn_once(f"pve:{base}:{node_name}", "PVE-Gäste nicht lesbar (%s): %s", node_name, exc)
                continue
            for dev in guests:
                devices.append(dev)
                if host_mac:
                    parent[dev["mac"]] = host_mac
    if devices:
        log.info("Proxmox VE: %s VMs/CTs erkannt", len(devices))
    return devices, parent
