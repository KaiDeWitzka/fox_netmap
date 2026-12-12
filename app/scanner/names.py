import ipaddress
import logging
import re
import socket
import struct
import time
from concurrent.futures import ThreadPoolExecutor

log = logging.getLogger("fox_netmap")

MDNS_V4 = ("224.0.0.251", 5353)
MDNS_V6 = ("ff02::fb", 5353, 0, 0)


def resolve_hostname(ip: str) -> str:
    try:
        name, _, _ = socket.gethostbyaddr(ip)
        return name.split(".")[0]
    except socket.herror, socket.gaierror, OSError, TimeoutError:
        log.debug("Reverse-DNS fuer %s ohne Treffer", ip)  # SF-8: erwartbar, nur DEBUG
        return ""


def resolve_aaaa(hostname: str) -> str:
    """AAAA-Adresse eines Hostnamens per DNS (z. B. FRITZ!Box-DNS fuer bekannte Geraete), ohne Link-Local."""
    if not hostname:
        return ""
    try:
        infos = socket.getaddrinfo(hostname, None, socket.AF_INET6)
    except socket.herror, socket.gaierror, OSError, TimeoutError:
        log.debug("AAAA fuer %s ohne Treffer", hostname)  # SF-8: erwartbar, nur DEBUG
        return ""
    for info in infos:
        addr = str(info[4][0])
        if addr and not addr.lower().startswith("fe80:"):
            return addr
    return ""


def ptr_name(ip: str) -> str | None:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return None
    if addr.version == 4:
        return ".".join(reversed(str(addr).split("."))) + ".in-addr.arpa"
    return ".".join(reversed(addr.exploded.replace(":", ""))) + ".ip6.arpa"


def _encode_name(name: str) -> bytes:
    out = b""
    for label in name.rstrip(".").split("."):
        raw = label.encode("ascii", "ignore")
        out += bytes([len(raw)]) + raw
    return out + b"\x00"


def _decode_name(data: bytes, offset: int) -> tuple[str, int]:
    labels: list[str] = []
    end = offset
    jumped = False
    hops = 0  # Schutz gegen Zeiger-Schleifen in manipulierten Paketen (v1.6.0)
    while offset < len(data):
        length = data[offset]
        if length == 0:
            offset += 1
            if not jumped:
                end = offset
            break
        if length & 0xC0 == 0xC0:
            hops += 1
            if offset + 1 >= len(data) or hops > 16:
                break
            ptr = ((length & 0x3F) << 8) | data[offset + 1]
            if not jumped:
                end = offset + 2
            offset = ptr
            jumped = True
            continue
        labels.append(data[offset + 1 : offset + 1 + length].decode("ascii", "ignore"))
        offset += 1 + length
    return ".".join(labels), end


def parse_mdns_answers(data: bytes) -> list[tuple[str, str]]:
    """Liefert (owner, ptr-name)-Paare. S-11: der Aufrufer prueft, dass der Eigentuemer zur Frage passt."""
    if len(data) < 12:
        return []
    _, _, qd, an, _, _ = struct.unpack(">HHHHHH", data[:12])
    offset = 12
    for _ in range(qd):
        _, offset = _decode_name(data, offset)
        offset += 4
    answers: list[tuple[str, str]] = []
    for _ in range(an):
        if offset + 10 > len(data):
            break
        owner, offset = _decode_name(data, offset)
        rtype, _rclass, _ttl, rdlen = struct.unpack(">HHIH", data[offset : offset + 10])
        offset += 10
        if rtype == 12 and offset + rdlen <= len(data):
            name, _ = _decode_name(data, offset)
            if name:
                answers.append((owner, name))
        offset += rdlen
    return answers


_MDNS_NAME_RE = re.compile(r"[^A-Za-z0-9._-]")


def _sanitize_mdns_name(name: str) -> str:
    # S-11: nur druckbare Zeichen aus [A-Za-z0-9._-], begrenzte Laenge
    return _MDNS_NAME_RE.sub("", name)[:63]


def resolve_hostname_mdns(ip: str, timeout: float = 1.0) -> str:
    name = ptr_name(ip)
    if not name:
        return ""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return ""
    family = socket.AF_INET if addr.version == 4 else socket.AF_INET6
    group = MDNS_V4 if addr.version == 4 else MDNS_V6
    query = struct.pack(">HHHHHH", 0, 0x0100, 1, 0, 0, 0) + _encode_name(name) + struct.pack(">HH", 12, 1)
    try:
        sock = socket.socket(family, socket.SOCK_DGRAM)
    except OSError:
        log.debug("mDNS-PTR-Socket fuer %s nicht verfuegbar", ip, exc_info=True)  # SF-8: nur DEBUG
        return ""
    sock.settimeout(timeout)
    try:
        if addr.version == 6:
            sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_HOPS, 255)
        sock.sendto(query, group)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                data, src = sock.recvfrom(9000)
            except TimeoutError, OSError:
                break
            # S-11: nur Antworten, deren Eigentuemer zur PTR-Frage passt; bei IPv4 muss die Quelle das Ziel sein
            if addr.version == 4 and src[0] != ip:
                continue
            for owner, ptr in parse_mdns_answers(data):
                if owner.rstrip(".").lower() != name.rstrip(".").lower():
                    continue
                host = _sanitize_mdns_name(ptr.rstrip("."))
                if not host:
                    continue
                if host.endswith(".local"):
                    return host[: -len(".local")]
                return host.split(".")[0]
    except OSError:
        log.debug("mDNS-PTR-Abfrage fuer %s fehlgeschlagen", ip, exc_info=True)  # SF-8: nur DEBUG
        return ""
    finally:
        sock.close()
    return ""


# W19/W26: FRITZ!Box-/Windows-Platzhalternamen. PC-<IP> (PC-192-168-178-100) und PC-<MAC>
# (PC-AA-00-00-00-00-47), jeweils optional mit Domain (.fritz.box). Die Box vergibt sie, wenn ein Geraet per
# DHCP keinen Namen schickt; ihr DNS liefert sie auch als PTR zurueck.
_PC_MAC_NAME = re.compile(r"^PC-[0-9A-F]{2}(?:-[0-9A-F]{2}){5}(?:\.|$)", re.IGNORECASE)


def is_placeholder_name(name: str, ip: str) -> bool:
    n = name.strip().upper()
    if _PC_MAC_NAME.match(n):
        return True
    return bool(ip) and n.startswith("PC-") and ip.replace(".", "-") in n


def resolve_all(ips: list[str], workers: int = 32, use_mdns: bool = False, mdns_timeout: float = 1.0) -> dict[str, str]:
    with ThreadPoolExecutor(max_workers=workers) as pool:
        result = dict(zip(ips, pool.map(resolve_hostname, ips), strict=True))
    if use_mdns:
        # W26: auch nachfragen, wenn PTR nur einen Platzhalter liefert (FRITZ!Box-DNS: pc-....fritz.box)
        missing = [ip for ip, name in result.items() if not name or is_placeholder_name(name, ip)]
        if missing:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for ip, name in zip(
                    missing, pool.map(lambda i: resolve_hostname_mdns(i, mdns_timeout), missing), strict=True
                ):
                    if name:
                        result[ip] = name
    return result
