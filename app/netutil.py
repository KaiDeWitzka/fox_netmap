"""Gemeinsame Netz-/MAC-Hilfen (Q-9): eine Normalisierung statt vieler Kopien."""

import ipaddress
import os
import re
import shutil

_HEX = set("0123456789abcdef")

# Standard-Verzeichnisse, in denen Systemprogramme liegen - auch wenn das PATH des
# App-Benutzers (z. B. unter Runtipi/Compose) nur /usr/bin:/bin enthaelt (sbin fehlt dann).
_BIN_DIRS = ("/usr/local/sbin", "/usr/sbin", "/sbin", "/usr/local/bin", "/usr/bin", "/bin")


def find_bin(name: str) -> str | None:
    """Binary per PATH finden, sonst in den ueblichen sbin-Verzeichnissen (ip -> /usr/sbin/ip)."""
    found = shutil.which(name)
    if found:
        return found
    for d in _BIN_DIRS:
        p = os.path.join(d, name)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def resolve_bin(name: str) -> str:
    """Wie find_bin, aber Fallback auf den reinen Namen (subprocess wirft dann FileNotFoundError)."""
    return find_bin(name) or name


def normalize_mac(value: str) -> str | None:
    """Streng: genau 6 aufgefuellte Oktette, kleingeschrieben, ':'-getrennt; sonst None."""
    v = (value or "").strip().lower().replace("-", ":")
    parts = v.split(":")
    if len(parts) != 6 or not all(len(p) == 2 and set(p) <= _HEX for p in parts):
        return None
    return v


def normalize_mac_key(value: str) -> str:
    """Schluessel fuer API-Pfade/DB: echte MAC normalisiert, `ip:<adresse>`-Platzhalter
    (N-3) und IPv6-Platzhalter bleiben unveraendert, sonst Fallback auf lower()."""
    if value.startswith("ip:"):
        return value
    return normalize_mac(value) or value.strip().lower()


def is_mac(value: str) -> bool:
    return normalize_mac(value) is not None


def mac_from_eui64(addr: str) -> str:
    """MAC aus einer IPv6-Adresse mit EUI-64-Interface-ID (…ff:fe…), sonst ''."""
    try:
        iid = ipaddress.IPv6Address(addr).packed[8:]
    except ValueError:
        return ""
    first = iid[0] ^ 0x02
    if iid[3:5] != b"\xff\xfe" or first & 0x01:  # Multicast-Bit gesetzt: keine Geraete-MAC
        return ""
    return ":".join(f"{b:02x}" for b in (first, iid[1], iid[2], iid[5], iid[6], iid[7]))


def oui_prefix(mac: str) -> str:
    m = normalize_mac(mac)
    return m.replace(":", "")[:6].upper() if m else ""


_ENDPOINT_RE = re.compile(r"^[a-zA-Z0-9.\-]+(:\d+)?$")


def looks_like_endpoint(text: str) -> bool:
    t = text.strip()
    return t.startswith(("http://", "https://")) or bool(_ENDPOINT_RE.match(t))
