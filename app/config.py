import ipaddress
import logging
import sqlite3
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger("fox_netmap")


class Settings(BaseSettings):
    # env_ignore_empty: Compose reicht unsetzte NETZ_* als leere Strings durch (${VAR:-});
    # leer = "nicht gesetzt" (sonst wuerde z. B. NETZ_AUTH_ENABLED="" einen ValidationError
    # beim Start werfen und beide Container crashen - PR #115 CI docker-Job).
    model_config = SettingsConfigDict(env_prefix="NETZ_", env_file=".env", extra="ignore", env_ignore_empty=True)

    data_dir: str = "/data"
    host: str = "0.0.0.0"  # noqa: S104 - Container horcht bewusst auf allen Interfaces; Zugriff ueber Port-Mapping/Reverse-Proxy
    port: int = 8399
    subnets: str = ""
    subnet: str = ""
    sites: str = ""
    scan_interval: int = 900
    scan_timeout: float = 1.0
    port_top: int = 1000
    ports: str = ""
    # W29: Ports auch auf der stabilen globalen IPv6-Adresse pruefen (aus dem LAN, nicht von aussen)
    ipv6_portscan: bool = True
    ipv6_portscan_hours: int = 6  # W29: Abstand des IPv6-Portscans (0 = bei jedem Scan)
    ipv6_auto_prefix: bool = True  # W30: IPv6-Praefixe des Scanner-Hosts automatisch mitscannen
    fritz_url: str = ""
    fritz_urls: str = ""
    fritz_user: str = ""
    fritz_pass: str = ""
    # Mesh-Topologie der FRITZ!Box (TR-064 X_AVM-DE_GetMeshListPath) fuer die Karte nutzen
    fritz_mesh: bool = True
    # Experimentell (Kai 2026-12-10): Portfreigaben aus der FRITZ!Box-Weboberflaeche lesen (data.lua,
    # page=portoverview). TR-064 liefert nur selbststaendige (UPnP-)Freigaben und keine IPv6-Freigaben.
    # Keine offizielle AVM-Schnittstelle, nur lesend, nur gegen den Internet-Router; Default aus.
    fritz_web_portforwards: bool = False
    # TR-064 ueber HTTPS (z. B. NETZ_FRITZ_URL=https://192.168.178.1:49443): TLS-Zertifikatspruefung
    # abschalten, damit das selbstsignierte FRITZ!Box-Zertifikat akzeptiert wird. Default aus (sicher).
    # Risiko bei "an": nur im eigenen LAN aktivieren - dort kann die Verbindung mitgeschnitten bzw.
    # ein Angreifer koennte sich als FRITZ!Box ausgeben (MITM). Wird beim Scan als WARN geloggt.
    tr064_insecure_tls: bool = False
    # VPN-Adresspool zur Kennzeichnung von VPN-Clients (z. B. FRITZ!Box IPSec/WireGuard).
    # Default "off": keine Annahme ueber einen Pool. "auto" = FRITZ!-Konvention (im /24 des
    # Gateways letzte Oktett >= 201); alternativ CIDRs/Bereiche "a-b", kommagetrennt kombinierbar.
    vpn_pool: str = "off"
    snmp_enabled: bool = True
    # Kein Standardwert "public" mehr (v1.6.0): ohne gesetzte Community wird SNMP uebersprungen
    snmp_community: str = ""
    snmp_switches: str = ""
    # Containerlandschaft-Scan ueber die Docker Engine API (E-8): default AUS, die API ist
    # root-aequivalent am Host. Nur read-only Endpunkte, Hosts explizit (NETZ_DOCKER_HOSTS)
    # oder auto-detektiert ueber offene Ports 2375/2376.
    docker_enabled: bool = False
    docker_hosts: str = ""  # "host1:2376,host2" - ohne Port wird 2376 (TLS) dann 2375 (HTTP) versucht
    # TLS-Zertifikatspruefung fuer 2376 abschalten (selbstsigniert); nur im eigenen LAN (MITM-Risiko)
    docker_insecure_tls: bool = False
    docker_token: str = ""  # Bearer-Token fuer API-geschuetzte Daemons; secret, nie geloggt
    # Bridge-Fallback (Backlog #112 #17): bei nicht erreichbarer Docker-API (2375/2376) die
    # bekannten Bridge-Netze des lokalen Hosts per ARP/Ping scannen. Default AUS.
    docker_bridge_scan: bool = False
    # Proxmox VE API (Backlog #112 #13, E-9): default AUS, ein PVE-API-Token kann admin-aequivalent
    # sein. Nur read-only GETs auf Port 8006/HTTPS, Authentifizierung per API-Token - kein Passwort.
    pve_enabled: bool = False
    pve_urls: str = ""  # "https://pve1:8006, https://pve2:8006" - ohne Port wird 8006 angenommen
    pve_user: str = ""  # "user@realm", z. B. "root@pam"
    pve_token_id: str = ""  # "user@realm!tokenname", z. B. "root@pam!fox_netmap"
    pve_insecure_tls: bool = (
        False  # TLS-Zertifikatspruefung abschalten (selbstsigniert); nur im eigenen LAN (MITM-Risiko)
    )
    pve_token_secret: str = ""  # Secret des API-Tokens (PVEAPIToken-Header); secret, nie geloggt
    # Kubernetes API (Backlog #112 #15, W40): default AUS. Read-only GETs gegen den API-Server
    # aus der kubeconfig; Rechte des kubeconfig-Tokens bestimmen die Sichtbarkeit.
    k8s_enabled: bool = False
    k8s_kubeconfig: str = ""  # Pfad zur kubeconfig, z. B. /config/kubeconfig
    k8s_context: str = ""  # optional: Context; sonst current-context der kubeconfig
    k8s_insecure_tls: bool = False  # TLS-Pruefung abschalten (selbstsignierte Cluster-CA); nur eigenes LAN
    auth_enabled: bool = True
    auth_user: str = "admin"
    auth_pass: str = ""
    notify_webhook: str = ""
    notify_gotify: str = ""
    notify_gotify_token: str = ""
    notify_ntfy: str = ""
    notify_ntfy_token: str = ""
    history_hours: int = 720
    device_retention_days: int = 30
    # Ereignisse (online/offline/Ports/neu) nach N Tagen loeschen, 0 = nie (Datenschutz, Speicherbegrenzung, seit v1.6.0)
    event_retention_days: int = 90
    theme: str = "dark"
    lang: str = "de"
    # W14: Log-Level (info|debug) - debug zeigt z. B. TR-064-Fallbacks (Bulk-Call nicht verfuegbar)
    log_level: str = "info"
    auto_export: bool = False
    auto_export_dir: str = "exports"
    auto_export_interval_hours: int = 24
    mdns_enabled: bool = True
    # Privacy by Default (DSGVO Art. 25): MAC-Präfixe gehen nur nach ausdrücklichem Einschalten an Dritte.
    oui_online_enabled: bool = False
    oui_online_max: int = 10
    oui_online_url: str = "https://api.macvendors.com"
    alarm_whitelist: str = ""
    # Erlaubte Einbetter fuer /embed (CSP frame-ancestors), z. B. "https://wiki.example.org 'self'". "*" = alle.
    embed_ancestors: str = "*"
    # Secure-Flag des Session-Cookies: "auto" (bei HTTPS bzw. X-Forwarded-Proto: https), "true" oder "false".
    cookie_secure: str = "auto"

    @property
    def app_version(self) -> str:
        from app import __version__

        return __version__

    @property
    def subnet_list(self) -> list[str]:
        raw = self.subnets or self.subnet
        return [s.strip() for s in raw.split(",") if s.strip()]

    @property
    def site_map(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for part in self.sites.split(";"):
            part = part.strip()
            if not part or ":" not in part:
                continue
            name, _, subs = part.partition(":")
            name = name.strip()
            if not name:
                continue
            for sn in subs.split(","):
                sn = sn.strip()
                if not sn:
                    continue
                out[sn] = name
                try:
                    out[str(ipaddress.ip_network(sn, strict=False))] = name
                except ValueError:
                    continue
        return out

    @property
    def site_names(self) -> list[str]:
        return sorted(set(self.site_map.values()))


@lru_cache
def get_settings() -> Settings:
    return Settings()


def effective_settings(conn: sqlite3.Connection, base: Settings) -> Settings:
    """Fuehrt Umgebung (base) und Datenbank zusammen. Wirft nie: ungueltige oder fuera
    den Grenzen liegende gespeicherte Werte werden mit WARNING geloggt, der Umgebungswert
    bleibt (SF-4). C-2: nur `None` heisst "nicht gesetzt" - ein gespeicherter leerer String
    ueberschreibt die Umgebung. E-2/S-9: `auth_enabled` gewinnt immer die Umgebung."""
    from . import db
    from .settings_schema import FIELDS

    data = base.model_dump()
    for key, field in FIELDS.items():
        if not field.scanner:
            continue
        stored = db.get_setting(conn, key)
        if stored is None:
            continue
        try:
            value = field.cast(stored)
        except ValueError, TypeError:
            log.warning("ungueltiger gespeicherter Wert fuer %s: %r - Umgebungswert bleibt", key, stored)
            continue
        if (field.minimum is not None and value < field.minimum) or (
            field.maximum is not None and value > field.maximum
        ):
            log.warning(
                "gespeicherter Wert fuer %s liegt ausserhalb [%s, %s]: %r - Umgebungswert bleibt",
                key,
                field.minimum,
                field.maximum,
                stored,
            )
            continue
        data[key] = value
    data["auth_enabled"] = base.auth_enabled
    return base.model_copy(update=data)
