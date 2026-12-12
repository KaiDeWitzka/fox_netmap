"""IPv6-Adressen je Geraet (W29, Backlog #112 #14): stabil vs. temporaer, global vs. ULA.

Kai (2026-12-12): Temporaere Adressen (Privacy Extensions, RFC 8981) werden nur gezaehlt, nicht
gespeichert. Gespeichert werden nur stabile globale Adressen und stabile ULAs.

Die NDP-Tabelle sagt nicht, ob eine fremde Adresse temporaer ist. Deshalb gilt eine Adresse als stabil, wenn
- ihre Interface-ID aus der MAC abgeleitet ist (EUI-64), oder
- ihre Interface-ID klein ist (obere 32 Bit null, z. B. ``::10`` oder ``::1:2``): manuell vergeben oder
  DHCPv6; eine zufaellige 64-Bit-ID faellt dort mit Wahrscheinlichkeit 2^-32 hinein, oder
- der Hostname per DNS (AAAA) genau auf sie zeigt, oder
- sie laenger als TEMP_MAX_DAYS beobachtet wird und jetzt auf ping6 antwortet. Temporaere Adressen sind
  hoechstens 7 Tage gueltig (temp_valid_lft unter Linux, ebenso Windows/macOS), danach verschwinden sie.
  Zufaellige, aber stabile Adressen (RFC 7217, z. B. Windows, macOS, Android) erscheinen daher erst nach
  gut einer Woche.

Fuer die Altersbestimmung merkt sich fox_netmap von nicht bestaetigten Adressen nur einen HMAC (Schluessel
pro Installation), nie die Adresse selbst; Eintraege verfallen nach SEEN_TTL_DAYS ohne Beobachtung.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import secrets
import sqlite3
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta

from .. import db

TEMP_MAX_DAYS = 7  # laengste Gueltigkeit temporaerer Adressen (RFC 8981, Linux/Windows/macOS-Standard)
KEEP_HOURS = 48  # gespeicherte stabile Adresse bleibt so lange, wenn sie gerade nicht in der NDP-Tabelle steht
SEEN_TTL_DAYS = 9  # Merkliste (HMAC) aufraeumen

_GLOBAL = ipaddress.ip_network("2000::/3")
_ULA = ipaddress.ip_network("fc00::/7")


def addr_kind(addr: str) -> str:
    """'global' (2000::/3), 'ula' (fc00::/7) oder '' (Link-Local, Multicast, ungueltig, IPv4)."""
    try:
        a = ipaddress.ip_address(addr)
    except ValueError:
        return ""
    if a.version != 6:
        return ""
    if a in _GLOBAL:
        return "global"
    if a in _ULA:
        return "ula"
    return ""


def normalize(addr: str) -> str:
    try:
        return str(ipaddress.IPv6Address(addr.split("%", 1)[0]))
    except ValueError:
        return ""


def is_eui64(addr: str, mac: str) -> bool:
    """Interface-ID = modifizierte EUI-64 der MAC (ff:fe in der Mitte, U/L-Bit gekippt)."""
    try:
        m = bytes(int(x, 16) for x in mac.split(":"))
        a = ipaddress.IPv6Address(addr)
    except ValueError:
        return False
    if len(m) != 6:
        return False
    iid = bytes([m[0] ^ 0x02, m[1], m[2], 0xFF, 0xFE, m[3], m[4], m[5]])
    return a.packed[8:] == iid


def is_low_iid(addr: str) -> bool:
    """Interface-ID mit oberen 32 Bit = 0 (manuell/DHCPv6, nicht zufaellig erzeugt)."""
    try:
        return ipaddress.IPv6Address(addr).packed[8:12] == b"\x00\x00\x00\x00"
    except ValueError:
        return False


def by_mac(neigh6: dict[str, str]) -> dict[str, list[str]]:
    """NDP-Tabelle (Adresse -> MAC) zu MAC -> alle globalen/ULA-Adressen (ohne Link-Local)."""
    out: dict[str, list[str]] = {}
    for raw, mac in (neigh6 or {}).items():
        addr = normalize(raw)
        if mac and addr and addr_kind(addr):
            lst = out.setdefault(mac.lower(), [])
            if addr not in lst:
                lst.append(addr)
    return out


def primary(stable: Iterable[str]) -> str:
    """Anzeigeadresse fuer Spalte/Suche: erste stabile globale, sonst erste stabile ULA, sonst ''."""
    lst = list(stable)
    return next((a for a in lst if addr_kind(a) == "global"), next((a for a in lst if addr_kind(a) == "ula"), ""))


def _key(conn: sqlite3.Connection) -> bytes:
    k = db.get_setting(conn, "ip6_hash_key")
    if not k:
        k = secrets.token_hex(32)
        db.set_setting(conn, "ip6_hash_key", k)
    return bytes.fromhex(k)


def _h(key: bytes, mac: str, addr: str) -> str:
    return hmac.new(key, f"{mac}|{addr}".encode(), hashlib.sha256).hexdigest()


def _ts(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S")


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts).replace(tzinfo=UTC)


def classify(
    conn: sqlite3.Connection,
    mac: str,
    observed: Iterable[str],
    stored: Iterable[str],
    dns: Iterable[str] = (),
    ping: Callable[[str], bool] | None = None,
    now: datetime | None = None,
) -> tuple[list[str], int]:
    """Stabile Adressen (sortiert, global vor ULA) und Zahl der temporaeren Adressen eines Geraets.

    observed: in diesem Scan gesehene Adressen (NDP, SLAAC-Probe, DNS). stored: bisher gespeicherte stabile
    Adressen. Ohne Beobachtung bleibt die gespeicherte Liste unveraendert (Geraet offline/stumm).
    """
    now = now or datetime.now(UTC)
    obs = [a for a in dict.fromkeys(normalize(x) for x in observed) if a and addr_kind(a)]
    old = [a for a in dict.fromkeys(normalize(x) for x in stored) if a and addr_kind(a)]
    if not obs:
        return _sort(old), 0
    key = _key(conn)
    dns_set = {normalize(x) for x in dns}
    stable: list[str] = []
    temp = 0
    for a in obs:
        h = _h(key, mac, a)
        row = conn.execute("SELECT first_seen FROM ip6_seen WHERE h = ?", (h,)).fetchone()
        first = row["first_seen"] if row else _ts(now)
        if row:
            conn.execute("UPDATE ip6_seen SET last_seen = ? WHERE h = ?", (_ts(now), h))
        else:
            conn.execute("INSERT INTO ip6_seen (h, first_seen, last_seen) VALUES (?,?,?)", (h, first, _ts(now)))
        aged = now - _parse(first) > timedelta(days=TEMP_MAX_DAYS)
        if is_eui64(a, mac) or is_low_iid(a) or a in dns_set or a in old or (aged and ping is not None and ping(a)):
            stable.append(a)
        else:
            temp += 1
    # gespeicherte stabile Adressen, die gerade fehlen, noch KEEP_HOURS behalten
    for a in old:
        if a in stable:
            continue
        row = conn.execute("SELECT last_seen FROM ip6_seen WHERE h = ?", (_h(key, mac, a),)).fetchone()
        if row and now - _parse(row["last_seen"]) <= timedelta(hours=KEEP_HOURS):
            stable.append(a)
    conn.commit()  # W31: Merkliste sofort festschreiben - danach folgen Netzwerkzugriffe (ping6, Portscan)
    return _sort(stable), temp


def prune(conn: sqlite3.Connection, now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    conn.execute("DELETE FROM ip6_seen WHERE last_seen < ?", (_ts(now - timedelta(days=SEEN_TTL_DAYS)),))
    conn.commit()  # W31


def _sort(addrs: Iterable[str]) -> list[str]:
    return sorted(set(addrs), key=lambda a: (addr_kind(a) != "global", int(ipaddress.IPv6Address(a))))
