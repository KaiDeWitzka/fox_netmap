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
    """Wert fuer den PVEAPIToken-Header: <token_id>=<secret> (token_id enthaelt user@realm!name).

    Leerzeichen/Zeilenenden (z. B. beim Kopieren aus dem PVE-Dialog angehaengt) werden entfernt -
    sonst lehnt PVE das Token mit HTTP 401 ab.
    """
    token_id = str(settings.pve_token_id or "").strip()
    secret = str(settings.pve_token_secret or "").strip()
    return f"{token_id}={secret}"


def pve_http_hint(exc: Exception) -> str:
    """Hinweis zum HTTP-Status: 401 = Anmeldung abgelehnt (Token-ID/Secret), 403 = Rechte fehlen."""
    text = str(exc)
    if "HTTP 401" in text:
        return (
            " - HTTP 401: PVE lehnt die Anmeldung ab (keine Rechtefrage). Token-ID (user@realm!name) und"
            " Secret pruefen, Token ggf. abgelaufen oder geloescht; im Zweifel Token neu anlegen und das"
            " Secret neu einsetzen"
        )
    if "HTTP 403" in text:
        return (
            " - HTTP 403: Token angemeldet, aber Rechte fehlen. Rolle (VM.Audit, Sys.Audit, ggf. SDN.Audit)"
            " ueber Datacenter > Permissions > Add > API Token Permission auf Pfad / zuweisen; mit"
            " Privilege Separation braucht auch der Benutzer selbst die Rolle (User Permission)"
        )
    return ""


def pve_agent_hint(exc: Exception) -> str:
    """Hinweis fuer den Guest-Agent-Aufruf: 403 heisst hier fehlendes Agent-Recht, nicht SDN/VM.Audit."""
    if "HTTP 403" in str(exc):
        return (
            " - HTTP 403: Rolle braucht fuer Agent-IPs VM.GuestAgent.Audit (PVE 9) bzw. VM.Monitor (PVE 8,"
            " nicht rein lesend); ohne das Recht werden IPs per ARP ermittelt"
        )
    return pve_http_hint(exc)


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


def parse_nics(config: dict[str, Any]) -> list[dict[str, str]]:
    """Alle NICs (net0..net31) aus der VM/CT-Config: [{net, mac, ip}, ...] - MAC/IP aus der Zeile."""
    nics: list[dict[str, str]] = []
    for key in sorted(config):
        if not re.fullmatch(r"net\d+", key):
            continue
        net = str(config.get(key) or "")
        mac = parse_net_mac(net)
        ip = parse_net_ip(net)
        if mac or ip:
            nics.append({"net": key, "mac": mac, "ip": ip})
    return nics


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


def to_device(
    guest: dict[str, Any], mac: str, ip: str, host_ip: str, host_mac: str, extra: dict[str, Any] | None = None
) -> Device:
    """PVE-Gast -> Geraete-Dict. Ohne MAC aus der Config synthetischer Schluessel `pve:<node>:<vmid>`."""
    pve_info: dict[str, Any] = {
        "type": guest["type"],
        "vmid": guest["vmid"],
        "node": guest["node"],
        "status": guest["status"],
    }
    if extra:
        pve_info.update(extra)
    return {
        "mac": mac or f"pve:{guest['node']}:{guest['vmid']}",
        "ip": ip,
        "hostname": guest["name"],
        "source": "pve",
        "pve_host": host_ip,
        "pve_host_mac": host_mac,
        "pve": pve_info,
    }


def fetch_sdn_subnets(base: str, auth: str, verify: bool, timeout: float = DEFAULT_TIMEOUT) -> list[dict[str, Any]]:
    """SDN-VNets + Subnetze (read-only): /cluster/sdn/vnets + /cluster/sdn/vnets/{vnet}/subnets.

    Ohne SDN-Rechte (403) oder deaktiviertem SDN (404/501) -> [] mit einmaligem WARN
    (Rolle braucht ggf. zusaetzlich das Privileg SDN.Audit).
    """
    try:
        vnets = api_get(base, "/cluster/sdn/vnets", auth, verify, timeout)
    except PveError as exc:
        if "HTTP 401" in str(exc):
            # Anmeldung abgelehnt - Hinweis kommt beim /nodes-Aufruf, hier nur ohne SDN.Audit-Irrweg melden
            warn_once(f"pve:{base}:sdn", "SDN-API nicht verfuegbar (%s) - keine SDN-Subnetze gelesen", exc)
            return []
        if "HTTP 4" in str(exc) or "HTTP 5" in str(exc):
            warn_once(
                f"pve:{base}:sdn",
                "SDN-API nicht verfuegbar (%s) - keine SDN-Subnetze gelesen (Rolle braucht ggf. SDN.Audit)",
                exc,
            )
            return []
        raise
    items = vnets.get("data") if isinstance(vnets, dict) else None
    if not isinstance(items, list):
        return []
    out: list[dict[str, Any]] = []
    for v in items:
        if not isinstance(v, dict) or not v.get("vnet"):
            continue
        vnet = str(v["vnet"])
        try:
            subs = api_get(base, f"/cluster/sdn/vnets/{vnet}/subnets", auth, verify, timeout)
        except PveError as exc:
            warn_once(f"pve:{base}:sdn:{vnet}", "SDN-Subnetze von VNet %s nicht lesbar: %s", vnet, exc)
            continue
        sub_items = subs.get("data") if isinstance(subs, dict) else None
        if not isinstance(sub_items, list):
            continue
        for s in sub_items:
            if isinstance(s, dict) and s.get("subnet"):
                out.append(
                    {
                        "subnet": str(s["subnet"]),
                        "gateway": str(s.get("gateway") or ""),
                        "vnet": vnet,
                        "snat": bool(s.get("snat")),
                    }
                )
    return out


def sdn_subnet_cidrs(subnets: list[dict[str, Any]]) -> list[str]:
    """Nur gueltige CIDRs uebernehmen (ipaddress), Rest mit warn_once melden."""
    import ipaddress

    out: list[str] = []
    for s in subnets:
        cidr = s.get("subnet", "")
        try:
            out.append(str(ipaddress.ip_network(cidr, strict=False)))
        except ValueError:
            warn_once(f"pve:sdn:cidr:{cidr}", "ungueltiges SDN-Subnetz wird uebersprungen: %s", cidr)
    return sorted(set(out))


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
        nics = parse_nics(config)
        primary = (
            next((n for n in nics if n["net"] == "net0" and n["mac"]), None)
            or next((n for n in nics if n["mac"]), None)
            or (nics[0] if nics else {"net": "net0", "mac": "", "ip": ""})
        )
        mac = primary["mac"]
        ip = primary["ip"]
        if not ip and guest["type"] == "qemu":
            try:
                agent_ips = fetch_agent_ips(base, node_name, guest["vmid"], auth, verify, DEFAULT_TIMEOUT)
            except PveError as exc:
                warn_once(
                    f"pve:{base}:{node_name}:agent:{guest['vmid']}",
                    "PVE-Agent nicht lesbar: %s%s",
                    exc,
                    pve_agent_hint(exc),
                )
                agent_ips = []
            ip = agent_ips[0] if agent_ips else ""
        if not ip and mac:
            ip = arp.get(mac, "")  # ARP-Tabelle des Hosts als Fallback
        extra: dict[str, Any] = {
            "nics": nics,
            "cores": str(config.get("cores") or ""),
            "memory": str(config.get("memory") or ""),
            "ostype": str(config.get("ostype") or ""),
        }
        out.append(to_device(guest, mac, ip, url_host, host_mac, extra))
    return out


def pve_stage(settings: Any, live: list[dict[str, Any]]) -> tuple[list[Device], dict[str, str], list[str]]:
    """Stufe nach Docker: PVE-Hosts (NETZ_PVE_URLS) read-only abfragen, VMs/CTs als Geraete liefern.

    Rueckgabe: (Gast-Devices, {Gast-MAC: Host-MAC}, SDN-Subnetze als CIDRs).
    """
    if not getattr(settings, "pve_enabled", False):
        return [], {}, []
    if not config_complete(settings):
        warn_once(
            "pve:incomplete",
            "Proxmox VE aktiv, aber NETZ_PVE_URLS/_USER/_TOKEN_ID/_TOKEN_SECRET fehlt - Stage uebersprungen",
        )
        return [], {}, []
    verify = not getattr(settings, "pve_insecure_tls", False)
    if not verify:
        log.warning(
            "Proxmox VE: NETZ_PVE_INSECURE_TLS=1 - TLS-Zertifikatspruefung deaktiviert; nur im eigenen LAN verwenden (MITM-Risiko)"
        )
    auth = auth_header_value(settings)
    bases = parse_pve_urls(getattr(settings, "pve_urls", "") or "")
    if not bases:
        return [], {}, []

    from . import discover

    arp = discover.arp_table()
    devices: list[Device] = []
    parent: dict[str, str] = {}
    sdn_subnets: list[str] = []
    for base in bases:
        try:
            sdn_subnets += sdn_subnet_cidrs(fetch_sdn_subnets(base, auth, verify, DEFAULT_TIMEOUT))
        except PveError as exc:
            warn_once(f"pve:{base}:sdn", "SDN-Subnetze nicht lesbar (%s): %s", base, exc)
        url_host = base.partition("://")[2].split(":")[0].strip("[]")
        try:
            nodes = fetch_nodes(base, auth, verify, DEFAULT_TIMEOUT)
        except PveError as exc:
            warn_once(f"pve:{base}", "PVE-API nicht erreichbar (%s): %s%s", base, exc, pve_http_hint(exc))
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
                warn_once(
                    f"pve:{base}:{node_name}", "PVE-Gäste nicht lesbar (%s): %s%s", node_name, exc, pve_http_hint(exc)
                )
                continue
            for dev in guests:
                devices.append(dev)
                if host_mac:
                    parent[dev["mac"]] = host_mac
    if devices:
        log.info("Proxmox VE: %s VMs/CTs erkannt", len(devices))
    if sdn_subnets:
        log.info("Proxmox VE: %s SDN-Subnetze erkannt: %s", len(sdn_subnets), ", ".join(sorted(set(sdn_subnets))))
    return devices, parent, sorted(set(sdn_subnets))
