import ipaddress
import logging
import re
import socket
import subprocess
from concurrent import futures
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .. import netutil
from ..logsetup import reset_run_warnings, warn_once
from . import topology

log = logging.getLogger("fox_netmap")

PROBE_PORTS = [80, 443, 22, 445, 8080]
MAX_SWEEP_HOSTS = 1024
SWEEP_NET_LIMIT = 2048


def parse_ip_addr(text: str, version: int = 4) -> list[str]:
    nets = []
    pat = r"inet6 ([0-9a-fA-F:]+/\d+)" if version == 6 else r"inet (\d+\.\d+\.\d+\.\d+/\d+)"
    for line in text.splitlines():
        if "scope host" in line:
            continue
        m = re.search(pat, line)
        if m:
            nets.append(str(ipaddress.ip_network(m.group(1), strict=False)))
    return nets


# W30: Schnittstellen, deren Netze nicht zum Heimnetz gehoeren (Container, virtuelle Bruecken)
_V6_SKIP_IF = ("lo", "docker", "br-", "veth", "virbr", "cni", "flannel", "podman")


def parse_ipv6_prefixes(text: str) -> list[str]:
    """W30: Praefixe der globalen IPv6-Adressen des Scanner-Hosts aus `ip -o -6 addr show scope global`.

    Container-/Bruecken-Schnittstellen und Link-Local fallen weg; laengere Praefixe (z. B. /128 aus DHCPv6)
    werden auf /64 gekuerzt, damit das On-Link-Netz gescannt wird. Reihenfolge stabil, ohne Doppelte."""
    out: list[str] = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 4 or "inet6" not in parts:
            continue
        ifname = parts[1].rstrip(":").split("@", 1)[0]
        if ifname.startswith(_V6_SKIP_IF):
            continue
        try:
            iface = ipaddress.IPv6Interface(parts[parts.index("inet6") + 1])
        except ValueError, IndexError:
            continue
        if iface.ip.is_link_local:
            continue
        plen = min(iface.network.prefixlen, 64)
        net = str(ipaddress.IPv6Network((int(iface.ip), plen), strict=False))
        if net not in out:
            out.append(net)
    return out


def local_ipv6_prefixes() -> list[str]:
    try:
        text = subprocess.run(  # noqa: S603 - festes Systemprogramm, keine Nutzereingabe
            [netutil.resolve_bin("ip"), "-o", "-6", "addr", "show", "scope", "global"],
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        warn_once("bin:ip6-addr", "ip -6 addr nicht ausfuehrbar (%s) - IPv6-Praefix unbekannt", type(exc).__name__)
        return []
    return parse_ipv6_prefixes(text)


def binaries_available() -> bool:
    """SF-1: Sind die noetigen Systemprogramme vorhanden? Fehlt z. B. ping, ist eine leere
    Erkennung ein Werkzeugfehler und kein leeres Netz."""
    return bool(netutil.find_bin("ping")) and bool(netutil.find_bin("ip"))


def local_subnets() -> list[str]:
    out: list[str] = []
    for args, ver in (
        ([netutil.resolve_bin("ip"), "-o", "-4", "addr", "show", "scope", "global"], 4),
        ([netutil.resolve_bin("ip"), "-o", "-6", "addr", "show", "scope", "global"], 6),
    ):
        try:
            text = subprocess.run(args, capture_output=True, text=True, timeout=10).stdout  # noqa: S603 - feste Systemprogramme (ip/ping), keine Nutzereingabe
        except (OSError, subprocess.SubprocessError) as exc:
            warn_once("bin:ip", "ip-Kommando nicht ausfuehrbar (%s) - lokale Subnetze unbekannt", type(exc).__name__)
            continue
        out += parse_ip_addr(text, ver)
    return out


def parse_arp(text: str) -> dict[str, str]:
    table = {}
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 4 and parts[3] != "00:00:00:00:00:00":
            table[parts[0]] = parts[3].lower()
    return table


def arp_table() -> dict[str, str]:
    try:
        with open("/proc/net/arp", encoding="utf-8") as fh:
            return parse_arp(fh.read())
    except OSError as exc:
        warn_once("proc:arp", "/proc/net/arp nicht lesbar (%s) - ARP-MACs fehlen", type(exc).__name__)
        return {}


# Nachbar-Zustaende, bei denen der Kernel die MAC zuletzt NICHT bestaetigt hat (Eintrag kann veraltet sein)
UNCONFIRMED_ARP_STATES = frozenset({"STALE", "DELAY", "PROBE"})


def parse_neigh4(text: str) -> dict[str, tuple[str, str]]:
    """`ip -4 neigh show` -> {ip: (mac, zustand)}; FAILED/INCOMPLETE und Null-MACs werden verworfen."""
    table: dict[str, tuple[str, str]] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts or "lladdr" not in parts:
            continue
        idx = parts.index("lladdr") + 1
        if idx >= len(parts):
            continue
        mac = parts[idx].lower()
        state = parts[-1].upper()
        if mac != "00:00:00:00:00:00" and state not in ("FAILED", "INCOMPLETE"):
            table[parts[0]] = (mac, state)
    return table


def neigh4_table() -> dict[str, tuple[str, str]]:
    """ARP-Tabelle mit Zustand (REACHABLE/STALE/...) - /proc/net/arp kennt den Zustand nicht."""
    try:
        out = subprocess.run(  # noqa: S603 - resolved via netutil (PATH + sbin), kontrolliert
            [netutil.resolve_bin("ip"), "-4", "neigh", "show"], capture_output=True, text=True, timeout=10
        ).stdout
        return parse_neigh4(out)
    except (OSError, subprocess.SubprocessError) as exc:
        warn_once("bin:ip-neigh4", "ip -4 neigh nicht ausfuehrbar (%s) - ARP ohne Zustand", type(exc).__name__)
        return {}


def arp_table_with_state() -> dict[str, tuple[str, str]]:
    """{ip: (mac, zustand)} aus `ip -4 neigh`; Fallback /proc/net/arp mit leerem Zustand (= unbekannt)."""
    table = neigh4_table()
    if table:
        return table
    return {ip: (mac, "") for ip, mac in arp_table().items()}


# arping nur fuer MAC-Konflikte: hoechstens so viele Ziele pro Scan (je ~2 s)
ARP_PROBE_MAX = 16
ARP_PROBE_TIMEOUT_S = 2
_ARPING_REPLY = re.compile(r"reply from (\S+) \[([0-9A-Fa-f:]{17})\]")


def parse_arping(text: str, ip: str) -> set[str]:
    """iputils-arping-Ausgabe -> MACs, die fuer genau diese IP geantwortet haben."""
    macs: set[str] = set()
    for m in _ARPING_REPLY.finditer(text):
        mac = netutil.normalize_mac(m.group(2))
        if m.group(1) == ip and mac:
            macs.add(mac)
    return macs


def _onlink_dev(ip: str) -> str | None:
    """Interface, ueber das ip direkt (ohne Router) erreichbar ist - sonst None (ARP sieht nur L2)."""
    out = subprocess.run(  # noqa: S603 - resolved via netutil (PATH + sbin), kontrolliert
        [netutil.resolve_bin("ip"), "-4", "route", "get", ip], capture_output=True, text=True, timeout=5
    ).stdout
    parts = out.split()
    if not parts or "via" in parts or parts[0] in ("local", "broadcast", "unreachable") or "dev" not in parts:
        return None
    idx = parts.index("dev") + 1
    return parts[idx] if idx < len(parts) else None


def arp_probe(ip: str) -> set[str] | None:
    """Fragt per ARP-Broadcast, wer JETZT auf ip antwortet (arping -b, nur NET_RAW, aendert keinen Cache).

    Rueckgabe: Menge der antwortenden MACs (leer = keine Antwort) oder None, wenn nicht pruefbar
    (Ziel hinter Router, arping fehlt oder darf nicht senden).
    """
    try:
        ipaddress.IPv4Address(ip)
        dev = _onlink_dev(ip)
        if dev is None:
            return None
        cmd = [
            netutil.resolve_bin("arping"),
            "-b",  # bei Broadcast bleiben: bei echtem IP-Konflikt antworten beide Geraete
            "-c",
            "2",
            "-w",
            str(ARP_PROBE_TIMEOUT_S),
            "-I",
            dev,
            ip,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=ARP_PROBE_TIMEOUT_S + 3)  # noqa: S603
    except ValueError:
        return None
    except (OSError, subprocess.SubprocessError) as exc:
        warn_once(
            "bin:arping",
            "arping nicht ausfuehrbar (%s) - MAC-Konflikte nach ARP-Zustand entschieden",
            type(exc).__name__,
        )
        return None
    if res.returncode not in (0, 1):
        warn_once("bin:arping", "arping fehlgeschlagen (Exit %s): %s", res.returncode, (res.stderr or "").strip()[:200])
        return None
    return parse_arping(res.stdout, ip)


def parse_neigh6(text: str) -> dict[str, str]:
    table = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts or "lladdr" not in parts:
            continue
        mac = parts[parts.index("lladdr") + 1].lower()
        state = parts[-1] if parts else ""
        if mac != "00:00:00:00:00:00" and state not in ("FAILED", "INCOMPLETE"):
            table[parts[0]] = mac
    return table


def neigh6_table() -> dict[str, str]:
    try:
        out = subprocess.run(  # noqa: S603 - resolved via netutil (PATH + sbin), kontrolliert
            [netutil.resolve_bin("ip"), "-6", "neigh", "show"], capture_output=True, text=True, timeout=10
        ).stdout
        return parse_neigh6(out)
    except (OSError, subprocess.SubprocessError) as exc:
        warn_once("bin:ip-neigh", "ip -6 neigh nicht ausfuehrbar (%s) - NDP-Tabelle leer", type(exc).__name__)
        return {}


def ip_sort_key(s: str) -> tuple[int, int]:
    """Sortierschluessel, der gemischte IPv4/IPv6-Listen erlaubt (v4 vor v6, dann numerisch)."""
    a = ipaddress.ip_address(s)
    return (a.version, int(a))


def v6_by_mac(neigh6: dict[str, str]) -> dict[str, str]:
    """MAC -> globale IPv6-Adresse aus der NDP-Tabelle (Link-Local fe80:: ausgenommen)."""
    out: dict[str, str] = {}
    for ip6, mac in (neigh6 or {}).items():
        if mac and not ip6.lower().startswith("fe80:"):
            out.setdefault(mac.lower(), ip6)
    return out


def eui64_candidates(mac: str, net: ipaddress.IPv6Network) -> list[str]:
    """SLAAC/EUI-64-Kandidat einer MAC in einem IPv6-Subnetz: ff:fe in die Mitte, U/L-Bit kippen."""
    try:
        m = bytes(int(x, 16) for x in mac.split(":"))
        if len(m) != 6:
            return []
        iid = bytes([m[0] ^ 0x02, m[1], m[2], 0xFF, 0xFE, m[3], m[4], m[5]])
        addr = ipaddress.IPv6Address(int(net.network_address) | int.from_bytes(iid, "big"))
        return [str(addr)]
    except ValueError:
        return []


def ping6_all_nodes(timeout: float = 2.0) -> list[str]:
    """ping6 ff02::1 (all nodes am Link): antwortende v6-Hosts, fuellt anschliessend die NDP-Tabelle."""
    try:
        result = subprocess.run(  # noqa: S603 - festes Systemprogramm, keine Nutzereingabe
            [netutil.resolve_bin("ping"), "-6", "-c", "2", "-W", str(max(1, round(timeout))), "ff02::1"],
            capture_output=True,
            text=True,
            timeout=timeout + 8,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        warn_once(
            "bin:ping6",
            "ping -6 nicht ausfuehrbar (%s) - ff02::1-Multicast liefert keine Antworten",
            type(exc).__name__,
        )
        return []
    return sorted({m.group(1).lower() for m in re.finditer(r"from\s+([0-9a-fA-F:]+)", result.stdout)})


def v6_slaac_probe(
    subnets: list[str], macs: Any, timeout: float = 1.0, base: dict[str, Any] | None = None, workers: int = 16
) -> dict[str, str]:
    """MAC -> globale v6-Adresse via SLAAC/EUI-64: Kandidaten pro bekannter MAC in grossen v6-Netzen per ping6 testen."""
    out = {k.lower(): v for k, v in (base or {}).items()}
    nets6 = []
    for sn in subnets or []:
        try:
            n = ipaddress.ip_network(sn, strict=False)
        except ValueError:
            continue
        if isinstance(n, ipaddress.IPv6Network) and n.num_addresses > SWEEP_NET_LIMIT:
            nets6.append(n)
    if not nets6:
        return out
    jobs = []
    for mac in macs or []:
        m = (mac or "").lower()
        if not m or m.startswith("ip:") or m in out:
            continue
        for n in nets6:
            for cand in eui64_candidates(m, n):
                jobs.append((m, cand))
    found = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(ping_host, cand, timeout): (mac, cand) for mac, cand in jobs}
        for fut in futures.as_completed(futs):
            mac, cand = futs[fut]
            try:
                if fut.result() and mac not in out:
                    out[mac] = cand
                    found += 1
            except Exception:  # TL-1: erwartbarer Sondenfehler, nur DEBUG mit Stack
                log.debug("ping6-SLAAC-Probe fehlgeschlagen", exc_info=True)
    if found:
        log.info("IPv6: %s SLAAC/EUI-64-Adresse(n) per ping6 bestaetigt", found)
    return out


def in_net(ip: str, net: ipaddress.IPv4Network | ipaddress.IPv6Network) -> bool:
    try:
        return ipaddress.ip_address(ip) in net
    except ValueError:
        return False


def ping_host(ip: str, timeout: float) -> bool:
    try:
        ver = ipaddress.ip_address(ip).version
    except ValueError:
        return False
    flag = "-6" if ver == 6 else "-4"
    try:
        result = subprocess.run(  # noqa: S603 - festes Systemprogramm, keine Nutzereingabe
            [netutil.resolve_bin("ping"), flag, "-c", "1", "-W", str(max(1, int(timeout))), ip],
            capture_output=True,
            timeout=timeout + 2,
        )
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError) as exc:
        # SF-1/SF-8/TL-1: fehlendes ping-Binaer einmal je Lauf als WARNING, Details nur DEBUG
        warn_once("bin:ping", "ping nicht ausfuehrbar (%s) - Ping-Sweeps liefern keine Ergebnisse", type(exc).__name__)
        log.debug("ping_host(%s) fehlgeschlagen", ip, exc_info=True)
        return False


def sweep_hosts(net: ipaddress.IPv4Network | ipaddress.IPv6Network, max_hosts: int = MAX_SWEEP_HOSTS) -> list[str]:
    if net.num_addresses > max_hosts * 2:
        return []
    return [str(h) for h in net.hosts()][:max_hosts]


def ping_sweep(subnet: str, timeout: float = 1.0, max_hosts: int = MAX_SWEEP_HOSTS) -> set[str]:
    try:
        net = ipaddress.ip_network(subnet, strict=False)
    except ValueError:
        return set()
    hosts = sweep_hosts(net, max_hosts)
    with ThreadPoolExecutor(max_workers=64) as pool:
        results = list(pool.map(lambda ip: ping_host(ip, timeout), hosts))
    return {ip for ip, ok in zip(hosts, results, strict=True) if ok}


def tcp_probe(ip: str, timeout: float = 0.8, ports: list[int] = PROBE_PORTS) -> bool:
    for p in ports:
        try:
            with socket.create_connection((ip, p), timeout=timeout):
                return True
        except OSError:
            continue
    return False


def tcp_probe_sweep(subnet: str, skip: set[str], timeout: float = 0.8, max_hosts: int = MAX_SWEEP_HOSTS) -> set[str]:
    try:
        net = ipaddress.ip_network(subnet, strict=False)
    except ValueError:
        return set()
    candidates = [h for h in sweep_hosts(net, max_hosts) if h not in skip]
    with ThreadPoolExecutor(max_workers=64) as pool:
        results = list(pool.map(lambda ip: tcp_probe(ip, timeout), candidates))
    return {ip for ip, ok in zip(candidates, results, strict=True) if ok}


def _probe_subnet_v4(subnet: str, timeout: float, live: dict[str, str]) -> None:
    """IPv4-Sonde: Ping-Sweep, dann TCP-Probe fuer Hosts ohne ICMP-Antwort (e885216)."""
    pinged = ping_sweep(subnet, timeout)
    log.info("Subnetz %s: %s Hosts antworten auf Ping", subnet, len(pinged))
    for ip in pinged:
        live[ip] = "ping"
    probed = tcp_probe_sweep(subnet, set(pinged), timeout)
    if probed:
        log.info("Subnetz %s: zusaetzlich %s Hosts nur per TCP erreichbar (ICMP blockiert)", subnet, len(probed))
    for ip in probed:
        live.setdefault(ip, "tcp")


def _probe_subnet_v6(
    net: ipaddress.IPv6Network, subnet: str, timeout: float, neigh6: dict[str, str], live: dict[str, str]
) -> dict[str, str]:
    """IPv6-Sonde: NDP + Gateway-Ping + Sweep (kleine Netze) bzw. ff02::1-Multicast (grosse /64).
    Gibt die ggf. nach dem Multicast aktualisierte NDP-Tabelle zurueck."""
    ndp = [ip for ip in neigh6 if in_net(ip, net)]
    for ip in ndp:
        live.setdefault(ip, "ndp")
    gw = topology.gateway_ip6()
    if gw and in_net(gw, net) and ping_host(gw, timeout):
        live.setdefault(gw, "ping")
    if net.num_addresses <= SWEEP_NET_LIMIT:
        pinged = ping_sweep(subnet, timeout)
        log.info("Subnetz %s: %s Hosts antworten auf Ping", subnet, len(pinged))
        for ip in pinged:
            live.setdefault(ip, "ping")
        probed = tcp_probe_sweep(subnet, set(pinged) | set(ndp), timeout)
        if probed:
            log.info("Subnetz %s: zusaetzlich %s Hosts nur per TCP erreichbar", subnet, len(probed))
        for ip in probed:
            live.setdefault(ip, "tcp")
    else:
        replies = ping6_all_nodes(max(2.0, timeout))
        # nach dem Multicast-Ping aktualisierte NDP-Tabelle; Eintraege, die inzwischen auf FAILED stehen, behalten
        # ihre MAC aus der ersten Abfrage - sonst wuerde aus ihnen ein Geraet ohne MAC (ip:2001:db8::...)
        neigh6 = {**neigh6, **neigh6_table()}
        ndp = [ip for ip in neigh6 if in_net(ip, net)]
        # C-8: die nach dem Multicast-Ping neu berechneten NDP-Eintraege ins Ergebnis uebernehmen
        for ip in ndp:
            live.setdefault(ip, "ndp")
        log.info(
            "Subnetz %s: zu gross fuer Sweep (%s Adressen) -> ff02::1-Multicast + NDP + Gateway (%s Multicast-Antworten, %s NDP-Eintraege uebernommen)",
            subnet,
            net.num_addresses,
            len(replies),
            len(ndp),
        )
    return neigh6


def _devices_from_live(
    live: dict[str, str],
    arp: dict[str, str],
    neigh6: dict[str, str],
    subnets: list[str],
    arp_states: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Live-Map + ARP/NDP -> Geraete-Liste (inkl. ARP-only-Eintraege im Subnetz-Umfang).

    arp_state (REACHABLE/STALE/... oder "" = unbekannt) nutzt merge_sources fuer MAC-Konflikte und entfernt es.
    """
    states = arp_states or {}
    devices: list[dict[str, Any]] = []
    for ip in sorted(live, key=ip_sort_key):
        source = live[ip]
        v6 = ":" in ip
        mac = neigh6.get(ip) if v6 else arp.get(ip)
        dev: dict[str, Any] = {"ip": ip, "mac": mac, "source": source}
        if mac:
            base = "ndp" if v6 else "arp"
            if source != base and not source.endswith("+" + base):
                dev["source"] = source + "+" + base
            if not v6:
                dev["arp_state"] = states.get(ip, "")
        devices.append(dev)
    arp_only = 0
    for ip, mac in arp.items():
        if ":" in ip:
            continue
        try:
            in_scope = any(in_net(ip, ipaddress.ip_network(sn, strict=False)) for sn in subnets if ":" not in sn)
        except ValueError:
            in_scope = False
        if in_scope and ip not in live:
            arp_only += 1
            devices.append({"ip": ip, "mac": mac, "source": "arp", "arp_state": states.get(ip, "")})
    log.info("ARP: %s Eintraege im Subnetz-Umfang (nur gleiche L2-Schicht sichtbar)", arp_only)
    return devices


def discover(subnets: list[str], timeout: float = 1.0) -> list[dict[str, Any]]:
    """Erkennung je Subnetz: je Sonde eine Funktion (Q-14); Ergebnis identisch zur alten Monolith-Funktion."""
    reset_run_warnings()  # SF-8: Warn-einmal-pro-Lauf ab Scanbeginn
    neigh6 = neigh6_table()
    live: dict[str, str] = {}
    for subnet in subnets:
        try:
            net = ipaddress.ip_network(subnet, strict=False)
        except ValueError:
            log.warning("Subnetz %s ungueltig, uebersprungen", subnet)
            continue
        if isinstance(net, ipaddress.IPv6Network):
            neigh6 = _probe_subnet_v6(net, subnet, timeout, neigh6, live)
        else:
            _probe_subnet_v4(subnet, timeout, live)
    # ARP erst NACH dem Sweep lesen: der Ping hat veraltete Eintraege ggf. neu aufgeloest (Kai, 2026-11-30)
    arp4 = arp_table_with_state()
    arp = {ip: mac for ip, (mac, _state) in arp4.items()}
    arp_states = {ip: state for ip, (_mac, state) in arp4.items()}
    return _devices_from_live(live, arp, neigh6, subnets, arp_states)
