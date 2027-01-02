"""Scanner-Pipeline (W7/Q-3): reine Stufen - sammeln (discover/TR-064), zusammenfuehren
(merge_sources), anreichern (Ports/Namen/mDNS/SNMP/Mesh), finalisieren (Kategorie/Layout).
run.py haelt nur noch run_once/apply_scan/main und importiert von hier, damit bestehende
Imports und Monkeypatches auf app.scanner.run weitergreifen."""

import hashlib
import ipaddress
import json
import logging
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from typing import Any, NotRequired, TypedDict
from urllib.parse import urlparse

from .. import db, netutil
from ..config import Settings
from ..types import Device
from . import categorize, discover, docker, fritz_web, ipv6, k8s, mdns, names, oui, ports, pve, snmp, topology, tr064

SEED_OUI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "oui_seed.txt")

log = logging.getLogger("fox_netmap")


def load_oui_table(settings: Settings) -> dict[str, str]:
    table = oui.load_oui(SEED_OUI)
    table.update(oui.load_oui(os.path.join(settings.data_dir, "oui.txt")))
    return table


def add_source(d: dict[str, Any], src: str) -> None:
    parts = [s for s in d.get("source", "").split(",") if s]
    if src not in parts:
        parts.append(src)
    d["source"] = ",".join(parts)


def known_mac(conn: sqlite3.Connection | None, ip: str) -> str | None:
    if conn is None or not ip:
        return None
    row = conn.execute(
        "SELECT mac FROM devices WHERE ip = ? AND mac NOT LIKE 'ip:%' ORDER BY last_seen DESC LIMIT 1",
        (ip,),
    ).fetchone()
    return row["mac"] if row else None


def _is_v6(ip: str) -> bool:
    return ":" in (ip or "")


def _merge_addr(target: dict[str, Any], ip: str) -> None:
    """C-4: IPv4 gewinnt fuer `ip`; eine reine IPv6-Adresse landet in `ip6` (Dual-Stack-Geraet
    mit v4+ping+arp und v6+ndp bleibt sonst nur die IPv6 stehen)."""
    if not ip:
        return
    cur = target.get("ip", "")
    if not cur:
        target["ip"] = ip
    elif _is_v6(cur) and not _is_v6(ip):
        target["ip6"] = cur
        target["ip"] = ip
    elif _is_v6(ip) and not _is_v6(cur):
        target["ip6"] = ip


def _adopt_history_mac(d: dict[str, Any], conn: sqlite3.Connection | None) -> None:
    """Ohne ARP-MAC: bekannte MAC zur IP aus der Historie, sonst Platzhalter ip:<ip>."""
    # W39: eine EUI-64-Adresse enthaelt die MAC selbst - sonst entstuende je IPv6-Praefix ein Geister-Geraet
    own = netutil.mac_from_eui64(d["ip"])
    if own:
        d["mac"] = own
        return
    hist = known_mac(conn, d["ip"])
    d["mac"] = hist or f"ip:{d['ip']}"
    if hist:
        d["mac_source"] = "history"  # nicht live gesehen -> verliert im Konflikt gegen aktives TR-064


def _arping_verdict(ip: str, arp_mac: str, tr_mac: str, budget: dict[str, int]) -> bool | None:
    """arping als Schiedsrichter: True = TR-064, False = ARP, None = keine Aussage (dann ARP-Zustand)."""
    if budget["left"] <= 0:
        return None
    budget["left"] -= 1
    answers = discover.arp_probe(ip)
    if not answers:
        return None
    if tr_mac in answers and arp_mac in answers:
        log.warning(
            "IP-Konflikt bei %s: arping-Antworten von %s und %s - zwei Geraete mit derselben IP", ip, arp_mac, tr_mac
        )
        return False
    if tr_mac in answers:
        log.info(
            "MAC-Konflikt bei %s: arping bestaetigt TR-064 %s, ARP %s veraltet -> TR-064 gewinnt", ip, tr_mac, arp_mac
        )
        return True
    if arp_mac in answers:
        log.info(
            "MAC-Konflikt bei %s: arping bestaetigt ARP %s, TR-064 %s veraltet -> ARP gewinnt", ip, arp_mac, tr_mac
        )
        return False
    log.info("MAC-Konflikt bei %s: arping antwortet %s (weder ARP noch TR-064)", ip, ", ".join(sorted(answers)))
    return None


def _tr064_wins_conflict(
    dev: dict[str, Any], arp_mac: str, tr_mac: str, h: dict[str, Any], budget: dict[str, int]
) -> bool:
    """MAC-Konflikt gleiche IP: True = TR-064-MAC uebernehmen, False = bisherige (ARP-)MAC behalten.

    Reihenfolge (Kai, 2026-11-30): inaktiver TR-064-Eintrag ist selbst veraltet -> ARP; arping-Antwort
    (wer hat die IP JETZT) entscheidet; MAC nur aus der Historie -> TR-064; ARP-Zustand STALE/DELAY/PROBE
    (vom Kernel nicht bestaetigt) -> TR-064; sonst (REACHABLE/PERMANENT/unbekannt) -> ARP mit WARN wie bisher.
    """
    ip = h.get("ip", "")
    if not h.get("active", True):
        log.debug("MAC-Konflikt bei %s: TR-064 %s inaktiv -> ARP %s bleibt", ip, tr_mac, arp_mac)
        return False
    verdict = _arping_verdict(ip, arp_mac, tr_mac, budget)
    if verdict is not None:
        return verdict
    if dev.get("mac_source") == "history":
        log.info(
            "MAC-Konflikt bei %s: %s nur aus der Historie vs TR-064 %s (aktiv) -> TR-064 gewinnt", ip, arp_mac, tr_mac
        )
        return True
    state = str(dev.get("arp_state") or "")
    if state in discover.UNCONFIRMED_ARP_STATES:
        log.info(
            "MAC-Konflikt bei %s: ARP %s (%s, unbestaetigt) vs TR-064 %s (aktiv) -> TR-064 gewinnt",
            ip,
            arp_mac,
            state,
            tr_mac,
        )
        return True
    log.warning(
        "MAC-Konflikt bei %s: ARP %s%s vs TR-064 %s -> ARP gewinnt",
        ip,
        arp_mac,
        f" ({state})" if state else "",
        tr_mac,
    )
    return False


def merge_sources(
    found: list[dict[str, Any]], tr064_hosts: dict[str, dict[str, Any]], conn: sqlite3.Connection | None = None
) -> list[dict[str, Any]]:
    by_mac: dict[str, dict[str, Any]] = {}
    probe_budget = {"left": discover.ARP_PROBE_MAX}  # arping nur fuer Konflikte, begrenzt pro Scan
    for d in found:
        if not d.get("ip"):
            continue
        if not d.get("mac"):
            _adopt_history_mac(d, conn)
        existing = by_mac.get(d["mac"])
        if existing is None:
            by_mac[d["mac"]] = d
        else:
            _merge_addr(existing, d["ip"])
            add_source(existing, d.get("source", ""))
    by_ip = {d["ip"]: d for d in by_mac.values() if d.get("ip")}
    for mac, h in tr064_hosts.items():
        dev: dict[str, Any] | None
        if mac in by_mac:
            dev = by_mac[mac]
        elif h.get("ip") in by_ip:
            dev = by_ip[h["ip"]]
            existing = dev.get("mac", "")
            # Platzhalter-MAC oder Konflikt zugunsten TR-064 -> TR-064-MAC uebernehmen
            if existing.startswith("ip:") or not existing or _tr064_wins_conflict(dev, existing, mac, h, probe_budget):
                by_mac.pop(existing, None)
                dev["mac"] = mac
                by_mac[mac] = dev
            else:
                dev = by_mac[existing]
        else:
            dev = None
        if dev is not None:
            _merge_addr(dev, h.get("ip", ""))  # C-4: IPv4 aus TR-064 gewinnt gegen IPv6
            if h.get("hostname"):
                dev["hostname"] = h["hostname"]
            add_source(dev, "tr064")
            dev["tr064_type"] = h.get("type", "")
            dev["tr064_active"] = h.get("active", True)
            if topology.is_vpn_tr064(h.get("type", "")):
                dev["vpn"] = True
            if h.get("endpoint"):
                dev["tr064_endpoint"] = h["endpoint"]
        else:
            by_mac[mac] = {
                "ip": h["ip"],
                "mac": mac,
                "hostname": h.get("hostname", ""),
                "source": "tr064",
                "tr064_type": h.get("type", ""),
                "tr064_active": h.get("active", True),
                "vpn": topology.is_vpn_tr064(h.get("type", "")),
            }
    for d in by_mac.values():  # interne Hilfsfelder nicht in die Pipeline weiterreichen
        d.pop("arp_state", None)
        d.pop("mac_source", None)
    return list(by_mac.values())


def tr064_401_hint(exc: Exception) -> str:
    """HTTP 401 = Authentifizierung/Berechtigung fehlgeschlagen: Der TR-064-Benutzer braucht in der
    FRITZ!Box Admin-Rechte bzw. alle Berechtigungen sowie 'Zugriff fuer Anwendungen zulassen' und
    'Statusinformationen ueber UPnP uebermitteln' (Heimnetz > Netzwerk > Netzwerkeinstellungen).
    Manche Modelle lehnen einzelne Actions trotz korrekter Zugangsdaten mit 401 ab."""
    if "HTTP 401" in str(exc):
        return " — HTTP 401: TR-064-Benutzer in der FRITZ!Box pruefen (laut AVM braucht er die Berechtigung 'App' oder 'Phone', am einfachsten Admin-Rechte; zusaetzlich 'Zugriff fuer Anwendungen zulassen' + 'Statusinformationen ueber UPnP uebermitteln' in Heimnetz > Netzwerk > Netzwerkeinstellungen; manche Modelle lehnen einzelne Actions trotz korrekter Zugangsdaten mit 401 ab; nach mehreren Fehlversuchen sperrt die FRITZ!Box den Benutzer kurzzeitig (Brute-Force-Schutz) - einmal erfolgreich als TR-064-Benutzer im Web-UI anmelden (hebt die Sperre auf) oder einige Minuten warten; System > Ereignisse zeigt die Fehlversuche; danach erneut scannen)"
    return ""


def tr064_tls_hint(exc: Exception, endpoint: str = "") -> str:
    """TLS-/Port-Hinweis: https auf Klartext-Port 49000 -> SSL WRONG_VERSION_NUMBER;
    der HTTPS-Port der FRITZ!Box ist 49443. Fallback auf http wurde versucht."""
    msg = str(exc).lower()
    norm = endpoint if "://" in endpoint else ("http://" + endpoint if endpoint else "")
    https_49000 = norm.startswith("https://") and urlparse(norm).netloc.endswith(":49000")
    if "wrong_version_number" in msg or "wrong version number" in msg or https_49000:
        return (
            " \u2014 TLS/Port: HTTPS laeuft auf Port 49443, nicht 49000 (https://\u2026:49000 -> SSL WRONG_VERSION_NUMBER); "
            "URL auf https://\u2026:49443 aendern oder http://\u2026:49000 verwenden; http-Fallback wurde versucht"
        )
    return ""


def fetch_mesh_info(settings: Settings, endpoints: list[str]) -> dict[str, Any] | None:
    """Mesh-Topologie vom ersten erreichbaren FRITZ!-Endpunkt (in der Regel der Mesh-Master)."""
    if not (settings.fritz_mesh and settings.fritz_user and settings.fritz_pass):
        return None
    for ep in endpoints:
        try:
            raw = tr064.fetch_mesh_with_fallback(
                ep,
                settings.fritz_user,
                settings.fritz_pass,
                verify=not getattr(settings, "tr064_insecure_tls", False),
            )
            try:
                info = tr064.parse_mesh(raw)
            except (TypeError, ValueError, KeyError) as exc:
                raise tr064.TR064Error(f"Mesh: ungueltige Daten ({type(exc).__name__})") from exc
        except tr064.TR064Error as exc:
            log.warning(
                "Mesh-Topologie nicht abrufbar (%s): %s%s%s",
                urlparse(ep if "://" in ep else "http://" + ep).hostname,
                exc,
                tr064_401_hint(exc),
                tr064_tls_hint(exc, ep),
            )
            continue
        repeaters = sum(1 for n in info["nodes"].values() if n["role"] == "slave")
        log.info("Mesh: %s Knoten, %s Repeater, %s Zuordnungen", len(info["nodes"]), repeaters, len(info["parents"]))
        return info
    return None


def mesh_role_map(mesh_info: dict[str, Any] | None) -> dict[str, str]:
    """{mac: "master" | "slave"} fuer alle Mesh-Knoten, auch unter ihren Schnittstellen-MACs."""
    out: dict[str, str] = {}
    for mac, node in ((mesh_info or {}).get("nodes") or {}).items():
        role = node.get("role", "")
        if role not in ("master", "slave"):
            continue
        for m in [mac, *node.get("macs", [])]:
            out.setdefault(netutil.normalize_mac_key(m), role)
    return out


def mesh_node_map(mesh_info: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for mac, node in ((mesh_info or {}).get("nodes") or {}).items():
        for m in [mac, *node.get("macs", [])]:
            out.setdefault(netutil.normalize_mac_key(m), node)
    return out


def mesh_parent_map(mesh_info: dict[str, Any], devices: list[dict[str, Any]], gateway: str) -> dict[str, str]:
    """Bildet die Mesh-Eltern auf gescannte Geraete ab.

    Die Mesh-Liste fuehrt Geraete-MAC und Schnittstellen-MACs. Ist der Elternknoten unter keiner davon gescannt,
    wird der Mesh-Master auf die Gateway-IP abgebildet; andere unbekannte Eltern entfallen (Fallback greift).
    """
    known = {netutil.normalize_mac_key(d["mac"]) for d in devices if d.get("mac")}
    nodes = mesh_info.get("nodes", {})
    out: dict[str, str] = {}
    for child, link in mesh_info.get("parents", {}).items():
        parent = link["parent"]
        target = next((m for m in nodes.get(parent, {}).get("macs", [parent]) if m in known), "")
        if not target and parent == mesh_info.get("master") and gateway:
            target = gateway
        if target and target != child:
            out[netutil.normalize_mac_key(child)] = target
    return out


def effective_vpn_pool(settings: Settings, endpoints: list[str]) -> str:
    """Effektiver VPN-Pool: explizit konfigurierter Wert gewinnt. Bei 'off' und konfiguriertem
    TR-064 (FRITZ!Box mit User/Pass) greift die FRITZ!-Konvention 'auto' (letzte Oktett >= 201
    im Gateway-/24) — WireGuard-Peers tauchen naemlich nicht in TR-064 auf."""
    pool = (getattr(settings, "vpn_pool", "off") or "off").strip().lower()
    if pool == "off" and endpoints and getattr(settings, "fritz_user", "") and getattr(settings, "fritz_pass", ""):
        return "auto"
    return pool


class Ctx(TypedDict):
    """Kontext der Finalisierungsstufe - alles, was der alte Monolith collect_devices lokal hielt."""

    settings: Settings
    conn: Any
    subnets: list[str]
    v6_addrs: dict[str, list[str]]  # W29: MAC -> alle globalen/ULA-Adressen aus NDP/SLAAC
    oui_table: dict[str, str]
    oui_budget: dict[str, int]
    wlan_by_mac: dict[str, dict[str, Any]]
    gateway: str
    gateway6: str
    vpn_pool_eff: str
    mesh_info: dict[str, Any] | None
    mesh_fetched_at: NotRequired[str]
    tr064_parent: dict[str, str]
    hostnames: dict[str, str]
    mdns_map: dict[str, Any]
    snmp_map: dict[str, str]
    docker_parent: NotRequired[dict[str, str]]
    pve_parent: NotRequired[dict[str, str]]
    k8s_parent: NotRequired[dict[str, str]]


def _persist_gateways(conn: sqlite3.Connection, gateway: str, gateway6: str) -> None:
    if gateway:
        db.set_setting(conn, "gateway", gateway)
    if gateway6:
        db.set_setting(conn, "gateway6", gateway6)
    conn.commit()


def _with_auto_prefixes(settings: Settings, conn: sqlite3.Connection, subnets: list[str]) -> list[str]:
    """W30: IPv6-Praefixe des Scanner-Hosts automatisch mitscannen (NETZ_IPV6_AUTO_PREFIX, Standard an).

    Der Telekom-/Provider-Praefix kann wechseln; so muss er nicht in NETZ_SUBNETS gepflegt werden. Bereits
    abgedeckte Netze werden nicht doppelt aufgenommen. Das Praefix steht danach im Internet-Panel."""
    prefixes = discover.local_ipv6_prefixes() if getattr(settings, "ipv6_auto_prefix", True) else []
    old = db.get_setting(conn, "lan_prefix6") or ""
    if ",".join(prefixes) != old:
        db.set_setting(conn, "lan_prefix6", ",".join(prefixes))
        conn.commit()  # W31: nicht ueber die folgende Netzsuche gesperrt halten
        if prefixes:
            log.info("IPv6: %s Praefix(e) vom Scanner-Host erkannt und mitgescannt", len(prefixes))
    nets = []
    for sn in subnets:
        with suppress(ValueError):
            nets.append(ipaddress.ip_network(sn, strict=False))
    out = list(subnets)
    for p in prefixes:
        pn = ipaddress.ip_network(p)
        if not any(n.version == 6 and (pn.subnet_of(n) or n.subnet_of(pn)) for n in nets):  # type: ignore[arg-type]
            out.append(p)
    return out


def gather_raw(
    settings: Settings, conn: sqlite3.Connection
) -> tuple[list[str], list[dict[str, Any]], dict[str, str], dict[str, list[str]], str, str]:
    """Stufe 1: Subnetze, Erkennung, OUI-Tabelle, NDP-Tabelle, Gateways (persistiert gateway/gateway6)."""
    subnets = settings.subnet_list or discover.local_subnets()
    subnets = _with_auto_prefixes(settings, conn, subnets)
    found = discover.discover(subnets, settings.scan_timeout) if subnets else []
    oui_table = load_oui_table(settings)
    v6_addrs = ipv6.by_mac(discover.neigh6_table())  # W29: alle Adressen je MAC, nicht nur die erste
    gateway = topology.gateway_ip()
    gateway6 = topology.gateway_ip6()
    _persist_gateways(conn, gateway, gateway6)
    return subnets, found, oui_table, v6_addrs, gateway, gateway6


def endpoints_for(settings: Settings, gateway: str) -> list[str]:
    endpoints: list[str] = []
    if settings.fritz_url:
        endpoints.append(settings.fritz_url)
    elif gateway:
        endpoints.append(f"http://{gateway}:49000")
    endpoints += [u.strip() for u in settings.fritz_urls.split(",") if u.strip()]
    # dieselbe FRITZ!Box (gleicher Host) nur einmal abfragen - der erste Eintrag gewinnt (Hauptgeraet vorn)
    unique: list[str] = []
    hosts_seen: set[str] = set()
    for ep in endpoints:
        host = (urlparse(ep if "://" in ep else "http://" + ep).hostname or ep).lower()
        if host in hosts_seen:
            log.debug("TR-064: Endpunkt %s doppelt (Host %s schon in der Liste) - uebersprungen", ep, host)
            continue
        hosts_seen.add(host)
        unique.append(ep)
    endpoints = unique
    for ep in endpoints:
        norm = ep if "://" in ep else "http://" + ep
        if norm.startswith("https://") and urlparse(norm).netloc.endswith(":49000"):
            log.warning(
                "TR-064: %s nutzt https auf Port 49000 \u2014 der HTTPS-Port der FRITZ!Box ist 49443; bitte URL auf https://\u2026:49443 aendern (http://\u2026:49000 geht auch)",
                ep,
            )
    return endpoints


def fetch_web_portforwards(endpoint: str, settings: Settings, verify: bool) -> dict[str, Any]:
    """Experimentell (Kai 2026-12-10): Portfreigaben aus der FRITZ!Box-Weboberflaeche. Darf den Scan nie
    abbrechen - jeder Fehler wird eine einzelne Warnung (ohne Sitzungskennung), die Felder bleiben leer."""
    try:
        res = fritz_web.fetch_portforwards(endpoint, settings.fritz_user, settings.fritz_pass, verify=verify)
    except fritz_web.FritzWebError as exc:
        log.warning("FRITZ!Box-Weboberfläche (experimentell): Portfreigaben nicht gelesen - %s", exc)
        return {}
    except Exception as exc:  # noqa: BLE001 - experimentelle Quelle, Format nicht garantiert
        log.warning("FRITZ!Box-Weboberfläche (experimentell): unerwartetes Antwortformat (%s)", type(exc).__name__)
        return {}
    fw = res.get("web_forwards", [])
    log.info(
        "FRITZ!Box-Weboberfläche (experimentell): %s Portfreigaben von %s Geräten gelesen",
        len(fw),
        len({f["mac"] or f["device"] for f in fw}),
    )
    return res


def fetch_tr064_stage(
    settings: Settings, endpoints: list[str], conn: sqlite3.Connection
) -> tuple[list[dict[str, Any]], set[str], dict[str, dict[str, Any]]]:
    """Stufe 2: TR-064-Hosts + WAN + WLAN je Endpunkt lesen; WAN/Router-Detail landen in den Settings."""
    all_tr064: list[dict[str, Any]] = []
    wan_endpoints: set[str] = set()
    wlan_by_mac: dict[str, dict[str, Any]] = {}
    web_done = False
    configured = bool(settings.fritz_url or settings.fritz_urls.strip() or settings.fritz_user or settings.fritz_pass)
    if endpoints and configured and not (settings.fritz_user and settings.fritz_pass):
        missing = " und ".join(
            n for n, v in (("Benutzer", settings.fritz_user), ("Passwort", settings.fritz_pass)) if not v
        )
        log.warning(
            "TR-064 übersprungen: %s fehlt (Einstellungen → TR-064 bzw. NETZ_FRITZ_USER/NETZ_FRITZ_PASS)",
            missing,
        )
    if endpoints and settings.fritz_user and settings.fritz_pass:
        tr064_verify = not getattr(settings, "tr064_insecure_tls", False)
        if not tr064_verify:
            log.warning(
                "TR-064: NETZ_TR064_INSECURE_TLS=1 - TLS-Zertifikatspruefung deaktiviert (selbstsigniertes FRITZ!Box-Zertifikat); nur im eigenen LAN verwenden (MITM-Risiko)"
            )
        for ep in endpoints:
            try:
                hosts = tr064.fetch_hosts_with_fallback(
                    ep, settings.fritz_user, settings.fritz_pass, verify=tr064_verify
                )
                host_part = urlparse(ep if "://" in ep else "http://" + ep).hostname or ep
                for h in hosts:
                    h["endpoint"] = host_part
                all_tr064.extend(hosts)
                log.info("TR-064: %s Hosts von %s gelesen", len(hosts), ep)
                # W13/Backlog #112 #2: WLAN-Geraete (Rate/Band/Signal) pro Endpunkt sammeln
                for wmac, w in tr064.fetch_wlan_devices_with_fallback(
                    ep, settings.fritz_user, settings.fritz_pass, verify=tr064_verify
                ).items():
                    w["endpoint"] = host_part
                    wlan_by_mac[wmac] = w
                if wlan_by_mac:
                    log.info("TR-064: %s WLAN-Geraete gelesen", len(wlan_by_mac))
                wan = tr064.fetch_wan_with_fallback(ep, settings.fritz_user, settings.fritz_pass, verify=tr064_verify)
                if wan:
                    log.info(
                        "TR-064 WAN %s (%s): externe IP %s, Status %s",
                        host_part,
                        wan["service"].split(":")[-2],
                        wan["wan_ip"] or "-",
                        wan["status"] or "-",
                    )
                    db.set_setting(conn, "wan_ip", wan["wan_ip"])
                    db.set_setting(conn, "wan_status", wan["status"])
                    # W12/Backlog #112 #1: Router-Detail (DeviceInfo, Sync-Raten, Port-Forwards) als JSON-Setting
                    rd = tr064.fetch_router_detail_with_fallback(
                        ep, settings.fritz_user, settings.fritz_pass, verify=tr064_verify
                    )
                    # Experimentell: Freigaben aus der Weboberflaeche - nur beim Internet-Router, einmal pro Scan
                    if getattr(settings, "fritz_web_portforwards", False) and not web_done:
                        web_done = True
                        rd.update(fetch_web_portforwards(ep, settings, tr064_verify))
                    if any(rd.values()):
                        db.set_setting(conn, "router_detail", json.dumps(rd, ensure_ascii=False))
                    # Router-Endpunkt merken: darueber wird der Internet-Knoten mit dem Router verbunden
                    wan_endpoints.add(host_part)
                    conn.commit()
            except tr064.TR064Error as exc:
                log.warning(
                    "TR-064 nicht erreichbar (%s): %s%s%s", ep, exc, tr064_401_hint(exc), tr064_tls_hint(exc, ep)
                )
    if wan_endpoints:
        db.set_setting(conn, "wan_endpoint", ",".join(sorted(wan_endpoints)))
        conn.commit()
    elif endpoints and settings.fritz_user and settings.fritz_pass:
        # SF-8: WAN-Abruf fehlgeschlagen -> Werte vom letzten Lauf nicht stehenlassen
        db.set_setting(conn, "wan_ip", "")
        db.set_setting(conn, "wan_status", "")
        db.set_setting(conn, "wan_endpoint", "")
        db.set_setting(conn, "router_detail", "")
        conn.commit()
    return all_tr064, wan_endpoints, wlan_by_mac


def port_plan_for(settings: Settings) -> list[int]:
    port_plan = ports.port_list(settings.port_top, settings.ports)
    if not settings.ports.strip() and settings.port_top > 0:
        # Wenige zusaetzliche Ports, die die Einordnung entscheiden (z. B. 62078 iOS, 8009 Cast, 1400 Sonos)
        port_plan = sorted(set(port_plan) | set(categorize.FINGERPRINT_PORTS))
    return port_plan


PORTSCAN_DEVICE_WORKERS = 4  # W29: Geraete parallel (je Geraet zusaetzlich bis zu 64 Verbindungen in scan_ports)


def _scan_many(jobs: list[tuple[dict[str, Any], str, str]], port_plan: list[int], timeout: float) -> None:
    """W29: mehrere Geraete parallel scannen; jobs = (Geraet, Zieladresse, Schluessel fuer das Ergebnis)."""
    if not jobs:
        return
    with ThreadPoolExecutor(max_workers=min(PORTSCAN_DEVICE_WORKERS, len(jobs))) as ex:
        futs = {ex.submit(ports.scan_ports, target, port_plan, timeout): (d, key) for d, target, key in jobs}
        for fut, (d, key) in futs.items():
            d[key] = fut.result()


def scan_ports_stage(settings: Settings, live: list[dict[str, Any]], port_plan: list[int]) -> None:
    """Stufe 3: offene Ports der gefundenen Geraete (W29: mehrere Geraete parallel)."""
    _scan_many([(d, d["ip"], "ports") for d in live], port_plan, settings.scan_timeout)


def names_mdns_stage(settings: Settings, live: list[dict[str, Any]]) -> tuple[dict[str, str], dict[str, Any]]:
    """Stufe 4: Hostnamen (DNS/mDNS-PTR) und mDNS-Dienstsuche."""
    hostnames = names.resolve_all([d["ip"] for d in live], use_mdns=settings.mdns_enabled)
    mdns_map = mdns.browse() if settings.mdns_enabled else {}
    if mdns_map:
        log.info("mDNS: %s Geräte mit Diensten", len(mdns_map))
    return hostnames, mdns_map


def snmp_stage(settings: Settings, live: list[dict[str, Any]], gateway: str) -> dict[str, str]:
    """Stufe 5: SNMP-CAM/LLDP der Switches -> MAC-zu-Switch."""
    snmp_map: dict[str, str] = {}
    if settings.snmp_enabled and not settings.snmp_community.strip():
        log.info("SNMP übersprungen: keine Community gesetzt (NETZ_SNMP_COMMUNITY, seit v1.6.0 ohne Standardwert)")
    elif settings.snmp_enabled:
        custom = [s.strip() for s in settings.snmp_switches.split(",") if s.strip()]
        targets = custom or [d["ip"] for d in live if any(p["port"] == 161 for p in d.get("ports", []))]
        if targets:
            # C-9: MACs der Switches selbst und des Gateways duerfen nicht als "am Switch haengend" gelten
            arp_now = discover.arp_table()
            exclude = {arp_now.get(t, "") for t in targets}
            if gateway:
                exclude.add(arp_now.get(gateway, ""))
            exclude.discard("")
            cam = snmp.cam_map(targets, settings.snmp_community, exclude_macs=exclude)
            lldp = snmp.lldp_map(targets, settings.snmp_community)
            snmp_map = {**lldp, **cam}
            if lldp:
                log.info("LLDP-MIB: %s Nachbarn zusaetzlich erkannt", len(lldp))
    return snmp_map


def docker_stage(
    settings: Settings, live: list[dict[str, Any]]
) -> tuple[list[Device], dict[str, str], list[str], bool]:
    """Stufe 5b: Docker-Hosts (NETZ_DOCKER_HOSTS oder offene Ports 2375/2376) read-only abfragen.

    Liefert (Container-Devices, {Container-MAC: Host-MAC}, zusaetzliche Container-Subnetze, API erreichbar).
    """
    return docker.docker_stage(settings, live)


def pve_stage(settings: Settings, live: list[dict[str, Any]]) -> tuple[list[Device], dict[str, str], list[str]]:
    """Stufe 5c: Proxmox-VE-Hosts (NETZ_PVE_URLS) read-only abfragen, VMs/CTs als Geraete liefern.

    Liefert (Gast-Devices, {Gast-MAC: PVE-Host-MAC}, SDN-Subnetze als CIDRs).
    """
    return pve.pve_stage(settings, live)


def _attach_wlan(d: dict[str, Any], ctx: Ctx) -> None:
    if d.get("mac") in ctx["wlan_by_mac"]:
        d["wlan"] = json.dumps(ctx["wlan_by_mac"][d["mac"]], ensure_ascii=False)


def _attach_mesh(d: dict[str, Any], ctx: Ctx, mesh_nodes: dict[str, dict[str, Any]]) -> None:
    if ctx["mesh_info"] is None:
        return
    mac = d.get("mac", "")
    node = mesh_nodes.get(mac, {})
    link = (ctx["mesh_info"].get("links") or {}).get(mac)
    payload: dict[str, Any] = {}
    metadata = {key: node.get(key, "") for key in ("model", "manufacturer", "firmware") if node.get(key)}
    if metadata:
        payload["node"] = metadata
    if link:
        payload["link"] = link
    d["mesh"] = json.dumps(payload, ensure_ascii=False)
    d["mesh_updated_at"] = ctx.get("mesh_fetched_at") or db.utcnow()


def _reachable_now(d: dict[str, Any]) -> bool:
    """W19: im aktuellen Scan per ping/TCP erreicht (unabhaengig vom TR-064-Active-Flag)."""
    src = str(d.get("source", ""))
    return "ping" in src or "tcp" in src


def _is_default_hostname(name: str, ip: str) -> bool:
    """W19/W26: AVM/Windows-Platzhalter (PC-<IP> oder PC-<MAC>) -> PTR/mDNS bevorzugen (Logik in names.py)."""
    return names.is_placeholder_name(name, ip)


def _resolve_name_and_status(d: dict[str, Any], ctx: Ctx) -> None:
    """W19: Hostname (PTR/mDNS schlaegt Default-Namen PC-<IP>) und Online-Status
    (lokaler ping/TCP-Treffer schlaegt veraltetes TR-064 Active=0)."""
    if d.get("ip"):
        resolved = ctx["hostnames"].get(d["ip"], "")
        # W26: einen Platzhalter nicht durch einen anderen ersetzen (PTR der Box liefert oft selbst PC-<IP>)
        if not d.get("hostname") or (
            resolved and _is_default_hostname(d["hostname"], d["ip"]) and not _is_default_hostname(resolved, d["ip"])
        ):
            d["hostname"] = resolved
    if "tr064_active" in d:
        d["status"] = "online" if (d["tr064_active"] or _reachable_now(d)) else "offline"
    else:
        d["status"] = "online"


def _finalize_device(
    d: dict[str, Any],
    ctx: Ctx,
    mesh_parents: dict[str, Any],
    mesh_roles: dict[str, str],
    fixed: set[str],
    lan_ports: dict[str, tuple[str, str]],
    mesh_nodes: dict[str, dict[str, Any]],
) -> None:
    """Pro Geraet: MAC normalisieren, IPv6/Hersteller/Hostname/Status/VPN/Kategorie/Layout setzen."""
    if not d.get("mac"):
        return
    d["mac"] = netutil.normalize_mac_key(d["mac"])
    _assign_ip6(d, ctx)
    d["vendor"] = oui.lookup(d["mac"], ctx["oui_table"])
    if not d["vendor"]:
        d["vendor"] = oui.lookup_online(d["mac"], ctx["settings"], ctx["conn"], ctx["oui_budget"])
    _attach_wlan(d, ctx)  # W13: WLAN-Details (TR-064) als JSON an das Geraet haengen
    _attach_mesh(d, ctx, mesh_nodes)
    _resolve_name_and_status(d, ctx)
    if d.get("pve"):
        # E-9: Status kommt aus der PVE-API (running/stopped), nicht aus dem lokalen Scan
        d["status"] = "online" if d["pve"].get("status") == "running" else "offline"
    d["subnet"] = ""
    if d.get("ip"):
        try:
            addr = ipaddress.ip_address(d["ip"])
            d["subnet"] = next((sn for sn in ctx["subnets"] if addr in ipaddress.ip_network(sn, strict=False)), "")
        except ValueError:
            pass
    # VPN-Client? Entweder TR-064 InterfaceType "VPN" (IPSec) oder IP im konfigurierten VPN-Pool
    # (Default "off" = keine Annahme; "auto" = FRITZ!-Konvention letzte Oktett >= 201 im Gateway-/24;
    # WireGuard-Peers erscheinen nicht in TR-064, daher ggf. Pool explizit setzen)
    if not d.get("vpn"):
        d["vpn"] = topology.is_vpn_ip(d.get("ip", ""), ctx["vpn_pool_eff"], ctx["gateway"])
    # TR-064 liefert "Ethernet", "802.11" oder "HomePlug" (vor v1.6.0 wurde nur "wlan"/"lan" erkannt)
    d["connection"] = topology.conn_type(d.get("tr064_type", ""))
    link = ctx["mesh_info"]["parents"].get(d["mac"]) if ctx["mesh_info"] else None
    d["category"], d["category_reason"] = categorize.classify(
        is_container=bool(d.get("is_container")),
        guest=str((d.get("pve") or {}).get("type", "")),
        hostname=d.get("hostname", ""),
        vendor=d.get("vendor", ""),
        ports=d.get("ports", []),
        mac=d["mac"],
        is_gateway=bool(d.get("ip")) and d.get("ip") in (ctx["gateway"], ctx["gateway6"]),
        mesh_role=mesh_roles.get(d["mac"], ""),
        mdns=ctx["mdns_map"].get(d.get("ip", "")),
        connection=link["conn"] if link else d["connection"],
    )
    layout = db.get_layout(ctx["conn"], d["mac"]) or {}
    manual = (
        (layout.get("connected_to") if layout.get("connected_manual") else ctx.get("docker_parent", {}).get(d["mac"]))
        or ctx.get("pve_parent", {}).get(d["mac"])
        or ctx.get("k8s_parent", {}).get(d["mac"])
    )
    d["layout"] = {
        "connected_to": topology.resolve_connected_to(
            d["mac"],
            d.get("ip", ""),
            snmp_map=ctx["snmp_map"],
            tr064_parent=ctx["tr064_parent"],
            tr064_type=d.get("tr064_type", ""),
            mesh_parent=mesh_parents,
            gateway=topology.gateway_for(d.get("ip", ""), ctx["gateway"], ctx["gateway6"]),
            gateway6=ctx["gateway6"],
            manual=manual,
        )
    }
    if manual or d["mac"] in ctx["snmp_map"]:
        fixed.add(d["mac"])
    elif link:
        # Die Mesh-Verbindung ist die tatsaechliche Anbindung (auch fuer Geraete am Repeater)
        if link["conn"] in ("lan", "wlan"):
            d["connection"] = link["conn"]
        d["link_port"] = link["port"]
        if link["conn"] == "lan":
            lan_ports[d["mac"]] = (d["layout"]["connected_to"], link["port"])


def _assign_ip6(d: dict[str, Any], ctx: Ctx) -> None:
    """W29: stabile IPv6-Adressen (global/ULA) und Zahl der temporaeren Adressen setzen (app/scanner/ipv6.py)."""
    mac = d["mac"]
    timeout = ctx["settings"].scan_timeout
    observed = list(ctx["v6_addrs"].get(mac, []))
    observed += [a for a in (d.get("ip6", ""), d.get("ip", "")) if _is_v6(a)]
    stored = db.get_ip6_addrs(ctx["conn"], mac)

    def ping(a: str) -> bool:
        return discover.ping_host(a, timeout)

    stable, temp = ipv6.classify(ctx["conn"], mac, observed, stored, ping=ping)
    # W44 (Review-Runde 21, Punkt 5): fuer Pods keine DNS-AAAA-Abfrage des Pod-Namens (Privacy)
    if not stable and d.get("hostname") and not mac.startswith("k8s:"):
        # Fallback: DNS-AAAA des Hostnamens (z. B. FRITZ!Box-DNS), per ping6 verifizieren
        cand = names.resolve_aaaa(d["hostname"])
        if (
            cand
            and any(discover.in_net(cand, ipaddress.ip_network(sn, strict=False)) for sn in ctx["subnets"] if ":" in sn)
            and discover.ping_host(cand, timeout)
        ):
            stable, temp = ipv6.classify(ctx["conn"], mac, [*observed, cand], stored, dns=[cand], ping=ping)
    d["ip6_addrs"] = stable
    d["ip6_temp"] = temp
    d["ip6"] = ipv6.primary(stable)
    # W30 (Paket 4): Geraet nur mit IPv6 - als IP gilt die stabile Hauptadresse, nie eine temporaere
    if _is_v6(d.get("ip", "")) and d["ip"] not in stable:
        d["ip"] = d["ip6"]


def finalize(devices: list[dict[str, Any]], ctx: Ctx) -> list[dict[str, Any]]:
    """Stufe 6: alle Geraete finalisieren, dann Geraete hinter gemeinsamem Switch-Port umhaengen."""
    mesh_parents = mesh_parent_map(ctx["mesh_info"], devices, ctx["gateway"]) if ctx["mesh_info"] else {}
    mesh_roles = mesh_role_map(ctx["mesh_info"])
    mesh_nodes = mesh_node_map(ctx["mesh_info"])
    fixed: set[str] = set()
    lan_ports: dict[str, tuple[str, str]] = {}
    for d in devices:
        _finalize_device(d, ctx, mesh_parents, mesh_roles, fixed, lan_ports, mesh_nodes)
    if lan_ports:
        moved = topology.assign_behind_switch(devices, lan_ports, fixed)
        if moved:
            log.info("Mesh: %s Geraete einem Switch am selben LAN-Port zugeordnet", moved)
    return devices


class ScanCancelled(Exception):
    """W15: Abbruch angefordert - kein Fehler; run_once setzt den Zustand zurueck."""


def release_writes(conn: sqlite3.Connection | None) -> None:
    """W31: offene Schreibtransaktion des Scanners sofort abschliessen.

    SQLite erlaubt nur einen Schreiber. Bleibt eine Transaktion ueber Netzwerkzugriffe (Ping, TR-064,
    Portscan) offen, wartet die Weboberflaeche beim Speichern bis zum busy_timeout (30 s) und scheitert dann
    mit "database is locked" - in 2.8.0 schon beim Start (lan_prefix6 ohne Commit)."""
    if conn is not None and conn.in_transaction:
        conn.commit()


def check_cancel(conn: sqlite3.Connection | None) -> None:
    """Review Runde 6: zwischen den Pipeline-Stufen pruefen, ob "Abbrechen" geklickt wurde.

    W31: schliesst vorher offene Schreibvorgaenge ab - zwischen den Stufen haelt der Scanner keine Sperre."""
    release_writes(conn)
    if conn is not None and (db.get_scan_state(conn) or {}).get("cancel_requested"):
        raise ScanCancelled()


def _merge_pve_guests(devices: list[dict[str, Any]], pve_devs: list[Device], hostnames: dict[str, str]) -> None:
    """PVE-Gaeste in die Geraeteliste uebernehmen: bekannte MAC anreichern, sonst als neues Geraet anhaengen."""
    by_mac = {d.get("mac"): d for d in devices if d.get("mac")}
    existing_ips = {d.get("ip") for d in devices if d.get("ip")}
    added = 0
    for pd in pve_devs:
        cur = by_mac.get(pd.get("mac", ""))
        if cur is None:
            if not pd.get("ip") or pd["ip"] not in existing_ips:
                devices.append(dict(pd))
                added += 1
            continue
        # MAC schon per ARP/Scan bekannt: vorhandenes Geraet anreichern statt Duplikat
        ip, known = cur.get("ip", ""), cur.get("hostname", "")
        ptr = hostnames.get(ip, "")
        if (not known or _is_default_hostname(known, ip)) and (not ptr or _is_default_hostname(ptr, ip)):
            # W39: Name aus Proxmox statt FRITZ!Box-Platzhalter; ein echter DNS-Name gewinnt weiterhin (W19)
            cur["hostname"] = pd.get("hostname", "") or known
        cur["pve"] = pd["pve"]
        cur["pve_host"] = pd.get("pve_host", "")
        cur["pve_host_mac"] = pd.get("pve_host_mac", "")
        if not ip:
            cur["ip"] = pd.get("ip", "")
            cur["ip_hint"] = pd.get("ip_hint", "")
    if added:
        log.info("Proxmox VE: %s VMs/CTs als Geraete uebernommen", added)


def collect_devices(settings: Settings, conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Pipeline: sammeln -> zusammenfuehren -> anreichern -> finalisieren (Q-3).

    Zwischen den Stufen greift ein angeforderter Abbruch (ScanCancelled), nicht erst am Ende.
    """
    subnets, found, oui_table, v6_addrs, gateway, gateway6 = gather_raw(settings, conn)
    check_cancel(conn)
    endpoints = endpoints_for(settings, gateway)
    all_tr064, _wan_endpoints, wlan_by_mac = fetch_tr064_stage(settings, endpoints, conn)
    check_cancel(conn)
    vpn_pool_eff = effective_vpn_pool(settings, endpoints)
    if vpn_pool_eff != (getattr(settings, "vpn_pool", "off") or "off"):
        log.info(
            "VPN-Pool: NETZ_VPN_POOL=off, aber TR-064 konfiguriert -> 'auto' (FRITZ!-Konvention: letzte Oktett >= 201 im Gateway-/24)"
        )
    mesh_info = fetch_mesh_info(settings, endpoints)
    mesh_fetched_at = db.utcnow() if mesh_info is not None else ""
    tr064_hosts = {h["mac"]: h for h in all_tr064 if h.get("mac")}
    tr064_parent: dict[str, str] = {}
    for h in all_tr064:
        if h.get("mac") and h.get("endpoint"):
            tr064_parent[h["mac"]] = h["endpoint"]

    devices = merge_sources(found, tr064_hosts, conn)
    # IPv6 bei grossen Netzen (/64): SLAAC/EUI-64-Kandidaten pro bekannter MAC per ping6 testen
    # (uebersprungen, wenn die EUI-64-Adresse schon in der NDP-Tabelle steht)
    have_eui = {m: a for m, lst in v6_addrs.items() for a in lst if ipv6.is_eui64(a, m)}
    for m, a in discover.v6_slaac_probe(
        subnets, {d.get("mac", "") for d in devices}, settings.scan_timeout, base=have_eui
    ).items():
        lst = v6_addrs.setdefault(m, [])
        if a not in lst:
            lst.append(a)
    # W19: per ping/TCP erreichbare Geraete bleiben live, auch wenn TR-064 Active=0 sagt
    live = [d for d in devices if d.get("ip") and (d.get("tr064_active", True) or _reachable_now(d))]
    check_cancel(conn)
    scan_ports_stage(settings, live, port_plan_for(settings))
    check_cancel(conn)
    # W19: PTR/mDNS auch fuer TR-064-inaktive Geraete mit IP (Default-Namen ersetzen)
    hostnames, mdns_map = names_mdns_stage(settings, [d for d in devices if d.get("ip")])
    check_cancel(conn)
    snmp_map = snmp_stage(settings, live, gateway)
    check_cancel(conn)
    container_devs, docker_parent, docker_subnets, docker_api_ok = docker_stage(settings, live)
    if container_devs:
        existing_ips = {d.get("ip") for d in devices if d.get("ip")}
        added = [dict(d) for d in container_devs if d.get("ip") not in existing_ips]
        if added:
            log.info("Docker: %s Container als Geraete uebernommen", len(added))
        devices.extend(added)
    # Backlog #112 #17: Docker-API nicht erreichbar -> Bridge-Netze des lokalen Hosts per ARP/Ping
    bridge_devs, bridge_subs = docker.bridge_fallback_stage(
        settings,
        docker_api_ok,
        {str(d["ip"]) for d in devices if d.get("ip")},
        {str(d["mac"]) for d in devices if d.get("mac")},
    )
    if bridge_devs:
        devices.extend(bridge_devs)
        scan_ports_stage(settings, bridge_devs, port_plan_for(settings))
    check_cancel(conn)
    pve_devs, pve_parent, pve_subnets = pve_stage(settings, live)
    check_cancel(conn)
    _merge_pve_guests(devices, pve_devs, hostnames)
    # W40 (Backlog #112 #15): Kubernetes-Cluster read-only abfragen, Pods als Geraete
    k8s_devs, k8s_parent, k8s_nodeports = k8s.k8s_stage(settings, devices)
    if k8s_devs:
        existing_ips = {d.get("ip") for d in devices if d.get("ip")}
        added = [dict(d) for d in k8s_devs if d.get("ip") not in existing_ips]
        if added:
            log.info("Kubernetes: %s Pods als Geraete uebernommen", len(added))
        devices.extend(added)
    if k8s_nodeports:
        log.info("Kubernetes: NodePort-Services: %s", ", ".join(k8s_nodeports))
    check_cancel(conn)
    extra_subnets = [s for s in docker_subnets + pve_subnets + bridge_subs if s and s not in subnets]
    ctx: Ctx = {
        "settings": settings,
        "conn": conn,
        "subnets": subnets + extra_subnets,
        "v6_addrs": v6_addrs,
        "oui_table": oui_table,
        "oui_budget": {"left": settings.oui_online_max},
        "wlan_by_mac": wlan_by_mac,
        "gateway": gateway,
        "gateway6": gateway6,
        "vpn_pool_eff": vpn_pool_eff,
        "mesh_info": mesh_info,
        "mesh_fetched_at": mesh_fetched_at,
        "tr064_parent": tr064_parent,
        "hostnames": hostnames,
        "mdns_map": mdns_map,
        "snmp_map": snmp_map,
        "docker_parent": docker_parent,
        "pve_parent": pve_parent,
        "k8s_parent": k8s_parent,
    }
    ipv6.prune(conn)
    out = finalize(devices, ctx)
    check_cancel(conn)
    ports6_stage(settings, out, port_plan_for(settings), conn)
    return out


def ipv6_forward_signatures(router_detail_json: str | None) -> dict[str, str]:
    """W29: je MAC eine Signatur der IPv6-relevanten Freigaben (Ports, an/aus, Exposed Host IPv6, Praefix offen).

    Aendert sie sich, wird der IPv6-Portscan des Geraets sofort faellig."""
    try:
        rd = json.loads(router_detail_json or "{}")
    except ValueError:
        return {}
    items: dict[str, list[str]] = {}
    for f in rd.get("web_forwards") or []:
        if isinstance(f, dict) and f.get("family") == "ipv6" and f.get("mac"):
            items.setdefault(str(f["mac"]).lower(), []).append(
                f"{f.get('proto', '')}|{f.get('ext', '')}|{f.get('int', '')}|{bool(f.get('enabled', True))}"
            )
    for f in rd.get("web_devices") or []:
        if isinstance(f, dict) and f.get("mac") and (f.get("exposed_ipv6") or f.get("fw_open_for_prefix")):
            items.setdefault(str(f["mac"]).lower(), []).append(
                f"flags|{bool(f.get('exposed_ipv6'))}|{bool(f.get('fw_open_for_prefix'))}"
            )
    return {m: hashlib.sha256("\n".join(sorted(v)).encode()).hexdigest()[:16] for m, v in items.items()}


def _ports6_due(meta: dict[str, str], target: str, fwd: str, hours: int, now: datetime) -> bool:
    if hours <= 0 or not meta.get("ts") or meta.get("target") != target or meta.get("fwd", "") != fwd:
        return True
    try:
        last = datetime.fromisoformat(meta["ts"])
    except ValueError:
        return True
    if last.tzinfo is None:
        last = last.replace(tzinfo=UTC)
    return now - last >= timedelta(hours=hours)


def ports6_stage(
    settings: Settings, devices: list[dict[str, Any]], port_plan: list[int], conn: sqlite3.Connection | None = None
) -> None:
    """W29: offene Ports auf der stabilen globalen IPv6-Adresse (aus dem LAN geprueft, nicht von aussen).

    Nur online-Geraete mit stabiler globaler Adresse; temporaere Adressen werden nie gescannt. Eigener Abstand
    (NETZ_IPV6_PORTSCAN_HOURS, Standard 6 h); sofort faellig bei neuer Zieladresse oder geaenderten
    IPv6-Freigaben. Nicht faellige/offline Geraete bekommen kein "ports6" - Ports und Zeitpunkt bleiben stehen.
    Kein Ziel mehr bzw. Scan abgeschaltet: gespeicherte IPv6-Ports werden geleert."""
    enabled = bool(getattr(settings, "ipv6_portscan", True))
    hours = int(getattr(settings, "ipv6_portscan_hours", 6))
    release_writes(conn)  # W31: der IPv6-Portscan dauert - keine Sperre halten
    sigs = ipv6_forward_signatures(db.get_setting(conn, "router_detail") if conn is not None else None)
    now = datetime.now(UTC)
    jobs: list[tuple[dict[str, Any], str, str]] = []
    for d in devices:
        mac = d.get("mac", "")
        target = next((a for a in d.get("ip6_addrs") or [] if ipv6.addr_kind(a) == "global"), "") if enabled else ""
        meta = db.get_ports6_meta(conn, mac) if conn is not None else {"ts": "", "target": "", "fwd": ""}
        fwd = sigs.get(mac, "")
        if not target:
            if meta.get("target") or conn is None:
                d["ports6"] = []
                d["ports6_meta"] = {"target": "", "fwd": ""}
            continue
        if d.get("status") != "online" or not _ports6_due(meta, target, fwd, hours, now):
            continue
        d["ports6_meta"] = {"target": target, "fwd": fwd}
        jobs.append((d, target, "ports6"))
    _scan_many(jobs, port_plan, settings.scan_timeout)
    if jobs:
        log.info("IPv6: Ports auf %s globalen Adressen geprueft", len(jobs))
