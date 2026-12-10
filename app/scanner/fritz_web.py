"""Experimentell (Kai 2026-12-10): Portfreigaben aus der FRITZ!Box-Weboberflaeche lesen.

TR-064 (WANIPConnection GetGenericPortMappingEntry) liefert nur selbststaendige Portfreigaben (UPnP/
TR-064 AddPortMapping); in der Oberflaeche angelegte Freigaben und alle IPv6-Freigaben fehlen dort.
Dieses Modul meldet sich deshalb wie der Browser an und liest die Seite "Internet > Freigaben >
Portfreigaben" (data.lua, page=portoverview, getestet mit FRITZ!OS 8.51).

- Nur auf ausdrueckliche Einstellung (NETZ_FRITZ_WEB_PORTFORWARDS, Default aus) und nur gegen den
  Internet-Router (WAN-Endpunkt), mit denselben Zugangsdaten und derselben TLS-Pruefung wie TR-064.
- Anmeldung nach AVMs dokumentiertem Verfahren login_sid.lua?version=2 (PBKDF2-SHA256); das alte
  MD5-Verfahren wird nicht genutzt. Nach dem Lesen wird die Sitzung immer abgemeldet.
- data.lua ist keine offizielle AVM-Schnittstelle: Format kann sich mit FRITZ!OS-Updates aendern.
- Nur lesend. Die Sitzungskennung (SID) erscheint nie in Logs oder Fehlermeldungen.
- Datensparsam: externe Adressen (WAN-IP, globale IPv6-Adressen aus "adrlist") werden nicht uebernommen.
"""

import hashlib
import json
import logging
import re
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urlparse

import httpx

log = logging.getLogger("fox_netmap.fritz_web")

LOGIN_PATH = "/login_sid.lua?version=2"
DATA_PATH = "/data.lua"
TIMEOUT = 10.0
LOGIN_MAX_BYTES = 64 * 1024
DATA_MAX_BYTES = 2 * 1024 * 1024
MAX_DEVICES = 256
MAX_RULES_PER_DEVICE = 256
MAX_RULES = 1024
# PBKDF2-Iterationen nach oben begrenzen: eine gefaelschte Gegenstelle darf netmap nicht beliebig rechnen lassen
MAX_ITERATIONS = 1_000_000
NO_SID = "0000000000000000"

_SID_RE = re.compile(r"^[0-9a-f]{16}$")
_HEX_RE = re.compile(r"^[0-9a-fA-F]{2,256}$")
_PORT_RE = re.compile(r"^\d{1,5}$")
_MAC_RE = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$")


class FritzWebError(Exception):
    """Fehler beim Lesen der Weboberflaeche. Die Meldung enthaelt nie die Sitzungskennung."""


def web_base_from_endpoint(endpoint: str) -> tuple[str, bool]:
    """Basis-URL der Weboberflaeche aus einem TR-064-Endpunkt ableiten (gleicher Host, Standardport).

    https://box:49443 -> https://box (verschluesselt); http://box:49000 oder box:49000 -> http://box.
    Rueckgabe: (Basis-URL, verschluesselt)."""
    norm = endpoint.strip() if "://" in endpoint else "http://" + endpoint.strip()
    p = urlparse(norm)
    host = p.hostname or ""
    if not host:
        raise FritzWebError("FRITZ!Box-Adresse fehlt")
    if ":" in host:  # IPv6-Literal
        host = f"[{host}]"
    https = p.scheme == "https"
    return (f"{'https' if https else 'http'}://{host}", https)


def pbkdf2_response(challenge: str, password: str) -> str:
    """Antwort auf eine login_sid.lua-Challenge "2$<iter1>$<salt1>$<iter2>$<salt2>" (AVM Technical Note
    "Session-ID", Verfahren ab FRITZ!OS 7.24)."""
    parts = challenge.split("$")
    if len(parts) != 5 or parts[0] != "2":
        raise FritzWebError(
            "FRITZ!Box bietet kein PBKDF2-Anmeldeverfahren an (FRITZ!OS zu alt?) - MD5 wird nicht genutzt"
        )
    _, it1, salt1, it2, salt2 = parts
    if not (it1.isdigit() and it2.isdigit() and _HEX_RE.match(salt1) and _HEX_RE.match(salt2)):
        raise FritzWebError("ungültige Anmelde-Challenge")
    n1, n2 = int(it1), int(it2)
    if not (1 <= n1 <= MAX_ITERATIONS and 1 <= n2 <= MAX_ITERATIONS):
        raise FritzWebError("ungültige Anmelde-Challenge (Iterationen)")
    hash1 = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt1), n1)
    hash2 = hashlib.pbkdf2_hmac("sha256", hash1, bytes.fromhex(salt2), n2)
    return f"{salt2}${hash2.hex()}"


def _read(response: httpx.Response, limit: int, label: str) -> bytes:
    if response.status_code >= 400:
        raise FritzWebError(f"{label}: HTTP {response.status_code}")
    body = bytearray()
    for chunk in response.iter_bytes():
        body.extend(chunk)
        if len(body) > limit:
            raise FritzWebError(f"{label}: Antwort zu groß")
    return bytes(body)


def _session_info(raw: bytes) -> dict[str, str]:
    try:
        root = ET.fromstring(raw)  # noqa: S314 - Antwort der eigenen Box, Groesse begrenzt (LOGIN_MAX_BYTES)
    except ET.ParseError as exc:
        raise FritzWebError("Anmeldung: ungültige Antwort") from exc
    if root.tag != "SessionInfo":
        raise FritzWebError("Anmeldung: unerwartete Antwort")
    return {k: (root.findtext(k) or "").strip() for k in ("SID", "Challenge", "BlockTime")}


def _post(client: httpx.Client, url: str, data: dict[str, str], limit: int, label: str) -> bytes:
    try:
        with client.stream("POST", url, data=data) as response:
            return _read(response, limit, label)
    except httpx.HTTPError as exc:
        # Nur den Fehlertyp nennen: die Formulardaten (Passwort-Antwort, SID) duerfen nicht ins Log
        raise FritzWebError(f"{label}: Verbindungsfehler ({type(exc).__name__})") from exc


def _login(client: httpx.Client, base: str, user: str, password: str) -> str:
    url = base + LOGIN_PATH
    try:
        with client.stream("GET", url) as response:
            info = _session_info(_read(response, LOGIN_MAX_BYTES, "Anmeldung"))
    except httpx.HTTPError as exc:
        raise FritzWebError(f"Anmeldung: Verbindungsfehler ({type(exc).__name__})") from exc
    block = int(info["BlockTime"]) if info["BlockTime"].isdigit() else 0
    if block > 0:
        # Brute-Force-Schutz der Box aktiv: nicht weiter anklopfen, sonst verlaengert sich die Sperre
        raise FritzWebError(f"Anmeldung gesperrt (FRITZ!Box-Schutz nach Fehlversuchen, noch {block} s)")
    resp = pbkdf2_response(info["Challenge"], password)
    info = _session_info(_post(client, url, {"username": user, "response": resp}, LOGIN_MAX_BYTES, "Anmeldung"))
    sid = info["SID"].lower()
    if not _SID_RE.match(sid) or sid == NO_SID:
        raise FritzWebError(
            "Anmeldung abgelehnt (Benutzer/Passwort prüfen; der Benutzer braucht das Recht „FRITZ!Box Einstellungen“)"
        )
    return sid


def _logout(client: httpx.Client, base: str, sid: str) -> None:
    try:
        _post(client, base + LOGIN_PATH, {"logout": "1", "sid": sid}, LOGIN_MAX_BYTES, "Abmeldung")
    except FritzWebError as exc:
        log.debug("FRITZ!Box-Weboberfläche: %s", exc)


def _txt(v: Any, n: int) -> str:
    return v.strip()[:n] if isinstance(v, str) else ""


def _port(v: Any) -> str:
    s = _txt(v, 8)
    return s if _PORT_RE.match(s) and 0 < int(s) <= 65535 else ""


def _range(start: Any, end: Any) -> str:
    a, b = _port(start), _port(end)
    if not a:
        return ""
    return f"{a}-{b}" if b and b != a else a


def _rule(r: Any, dev: dict[str, Any], source: str) -> dict[str, Any] | None:
    if not isinstance(r, dict):
        return None
    family = _txt(r.get("accesstype"), 8).lower()
    ext = _range(r.get("port"), r.get("endport"))
    if not ext:
        return None
    return {
        "device": dev["device"],
        "mac": dev["mac"],
        "ip": dev["ip"],
        "app": _txt(r.get("app"), 64) or _txt(r.get("description"), 64),
        "proto": _txt(r.get("protocol"), 8).upper(),
        "ext": ext,
        "int": _range(r.get("fwport"), r.get("fwendport")) or ext,
        "family": family if family in ("ipv4", "ipv6") else "",
        "enabled": r.get("activated") is True,
        "source": source,
    }


def parse_portoverview(payload: Any) -> dict[str, list[dict[str, Any]]]:
    """data.lua page=portoverview -> {"web_forwards": [...], "web_devices": [...]}. Unbekannte Felder werden
    ignoriert, fehlende Pflichtstruktur ist ein Fehler (Format geaendert)."""
    data = payload.get("data") if isinstance(payload, dict) else None
    devices = data.get("devices") if isinstance(data, dict) else None
    if not isinstance(devices, list):
        raise FritzWebError("Portfreigaben: unbekanntes Antwortformat (FRITZ!OS geändert oder fehlendes Recht)")
    if len(devices) > MAX_DEVICES:
        log.warning("FRITZ!Box-Weboberfläche: %s Geräte mit Freigaben - auf %s begrenzt", len(devices), MAX_DEVICES)
    forwards: list[dict[str, Any]] = []
    flags: list[dict[str, Any]] = []
    capped = False
    for d in devices[:MAX_DEVICES]:
        if not isinstance(d, dict):
            continue
        mac = _txt(d.get("mac"), 17).lower()
        ip = _txt(d.get("localIpv4"), 15)
        dev = {"device": _txt(d.get("devicename"), 64), "mac": mac if _MAC_RE.match(mac) else "", "ip": ip}
        flag = {
            **dev,
            "exposed_ipv4": d.get("exposed_ipv4") is True,
            "exposed_ipv6": d.get("exposed_ipv6") is True,
            "fw_open_for_prefix": d.get("fw_open_for_prefix") is True,
        }
        if flag["exposed_ipv4"] or flag["exposed_ipv6"] or flag["fw_open_for_prefix"]:
            flags.append(flag)
        for key, source in (("rules", "web"), ("igdrules", "upnp")):
            rules = d.get(key)
            if not isinstance(rules, list):
                continue
            for r in rules[:MAX_RULES_PER_DEVICE]:
                if len(forwards) >= MAX_RULES:
                    capped = True
                    break
                parsed = _rule(r, dev, source)
                if parsed:
                    forwards.append(parsed)
    if capped:
        log.warning("FRITZ!Box-Weboberfläche: mehr als %s Portfreigaben - auf %s begrenzt", MAX_RULES, MAX_RULES)
    return {"web_forwards": forwards, "web_devices": flags}


def fetch_portforwards(
    endpoint: str, user: str, password: str, verify: bool = True, transport: httpx.BaseTransport | None = None
) -> dict[str, list[dict[str, Any]]]:
    """Anmelden, Portfreigaben-Uebersicht lesen, immer abmelden. Wirft FritzWebError (ohne SID)."""
    base, encrypted = web_base_from_endpoint(endpoint)
    if not encrypted:
        log.warning(
            "FRITZ!Box-Weboberfläche über http: Sitzung im LAN unverschlüsselt - TR-064-URL auf https://…:49443 stellen"
        )
    with httpx.Client(timeout=TIMEOUT, verify=verify, follow_redirects=False, transport=transport) as client:
        sid = _login(client, base, user, password)
        try:
            raw = _post(
                client,
                base + DATA_PATH,
                {"xhr": "1", "sid": sid, "lang": "de", "page": "portoverview", "xhrId": "all"},
                DATA_MAX_BYTES,
                "Portfreigaben",
            )
            try:
                payload = json.loads(raw)
            except ValueError as exc:
                raise FritzWebError(
                    "Portfreigaben: keine JSON-Antwort (FRITZ!OS geändert oder fehlendes Recht)"
                ) from exc
            return parse_portoverview(payload)
        finally:
            _logout(client, base, sid)
