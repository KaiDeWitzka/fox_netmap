# fox_netmap – Betrieb (Runbook)

Stand: November 2026 · App-Version: `app/__init__.py` bzw. `/api/meta`

Runbook für Backup, Upgrade, Rollback, Monitoring und die vollständige Referenz aller
Umgebungsvariablen. Verwandte Doku: [Sicherheitskonzept](03-sicherheit.md) (inkl.
Bedrohungsmodell und Restrisiken), [Architektur](06-architektur.md),
[Datenschutzhinweis](04-datenschutz.md), [Benutzerhandbuch](02-benutzerhandbuch.md),
[Technikerhandbuch](07-technikerhandbuch.md) (geführter Einstieg für Installation und Anbindungen).

## 1. Dienste und Daten

- Zwei Compose-Services aus einem Image: `netmap` (Web/API, Port 8399, Bridge-Netz) und
  `netmap-scanner` (`network_mode: host`, nur Cap `NET_RAW`), beide als UID/GID 10001.
- Alle Daten liegen im Volume `./data` (Container `/data`): `netmap.db` (SQLite, WAL),
  `netmap.log` (rotierend, 1 MB × 3), `exports/`, ggf. `initial-admin-password.txt`.
- Dateirechte: `umask 0o077` (S-17) — neue Dateien sind `0600`, Besitzer UID 10001. Secrets
  (`fritz_pass`, `snmp_community`, `notify_*_token`) liegen im Klartext in `netmap.db`,
  geschützt durch die Dateirechte; die API liefert sie nie aus (S-8).

## 2. Backup (WAL-sicher)

Ohne laufenden Schreibzugriff (Scanner gestoppt) reicht ein Datei-Copy des ganzen Verzeichnisses:

```bash
docker compose stop netmap-scanner
cp -a data "data-backup-$(date +%F-%H%M)" # auf dem Host; Rechte bleiben erhalten (0600)
docker compose start netmap-scanner
```

Online-Backup ohne Downtime (SQLite-Backup-API, konsistent auch mit WAL):

```bash
docker compose exec netmap python -c "import sqlite3; s=sqlite3.connect('/data/netmap.db'); d=sqlite3.connect('/data/netmap-backup.db'); s.backup(d); d.close(); s.close()"
docker compose cp netmap:/data/netmap-backup.db ./netmap-backup.db
docker compose exec netmap rm /data/netmap-backup.db
```

Prüfen:
`python3 -c "import sqlite3; print(sqlite3.connect('netmap-backup.db').execute('PRAGMA integrity_check').fetchone())"`
→ `('ok',)`.

- Backups enthalten MACs, Hostnamen und Anwesenheitsprofile (personenbeziehbar, siehe
  [Datenschutzhinweis §3](04-datenschutz.md)) — dieselbe Vertraulichkeit wie das Original,
  Rechte `0600`.
- Restore-Test: Backup in ein leeres Datenverzeichnis legen, `docker compose up -d`, Health
  prüfen (`docker compose ps`, `GET /api/health`).

## 3. Upgrade

1. Fertiges Image: `docker compose pull && docker compose up -d`; lokaler Build:
   `docker compose up -d --build`.
2. Compose-Änderungen (Env, Ports, Command) brauchen immer ein Recreate: `docker compose up -d`
   (ein `restart` allein reicht nicht).
3. Migrationen laufen automatisch beim Start (`db.init_db`): Schema idempotent, Alias-Migration
   `subnet`→`subnets` (Q-16; `fritz_url` bleibt seit 2026-11-30 Hauptgerät), doppelte `fritz_urls` entfernt, Token-Hashing idempotent (2.12),
   Dedupe nicht-destruktiv (nur `ip:`-Platzhalter, K-3).
4. Danach prüfen: `docker compose ps` (healthy?), `curl -s http://localhost:8399/api/health`,
   Log: `docker compose logs netmap | tail -50`.
5. Daten in `./data` bleiben erhalten — **`docker compose down -v` löscht sie!**

## 4. Rollback

1. Vorheriges Image pinnen: `image: ghcr.io/kaidewitzka/fox_netmap:<alter-Tag>` in der Compose,
   dann `docker compose up -d`.
2. Hat die neue Version das DB-Schema erweitert, vor dem Downgrade das letzte Backup der
   `netmap.db` zurückspielen (Abschnitt 2).
3. `docker compose down` (ohne `-v`!) — Daten bleiben liegen.

## 5. Monitoring und Healthcheck

- `GET /api/health` → `{"status": "ok"}` — öffentlich, ohne Metadaten (S-10); Version und
  Metadaten erst mit Login in `GET /api/meta`.
- Docker-HEALTHCHECK: Web prüft `/api/health`, Scanner prüft die Scan-Schleife; `docker compose
ps` zeigt `healthy`/`unhealthy`. Ab 3 aufeinanderfolgenden Scanfehlern meldet der Healthcheck
  `unhealthy` (SF-2).
- `GET /api/scan/status` (Login/Token): letzter/nächster Scan, `last_error`,
  `consecutive_failures`.
- Log: `docker compose logs -f netmap-scanner`, UI-Tab **Log** bzw. `GET /api/logs`.

## 6. Netzwerk und Ports

- Der Container hört auf `0.0.0.0:8399` (`NETZ_HOST`/`NETZ_PORT`); Host-Port per `NETMAP_PORT`.
- Empfehlung: Reverse Proxy mit HTTPS davor (z. B. nginx/Caddy/Traefik). Nur wenn der Proxy
  vertrauenswürdig ist: `NETZ_FORWARDED_ALLOW_IPS=<Proxy-IPs>` setzen — dann wertet uvicorn
  `X-Forwarded-For` aus (S-13); sonst sieht fox_netmap nur die Proxy-IP und die Login-Sperre
  greift faktisch global (siehe [Sicherheitskonzept §2.3](03-sicherheit.md)).
- `/docs` und `/openapi.json` sind abgeschaltet (D-3) — die Doku liegt in `docs/`.

## 7. Umgebungsvariablen

Vollständige Referenz, generiert aus `app/settings_schema.py` (Defaults aus `app/config.py`,
env-only-Variablen aus `.env.example`). Nach Schema-Änderungen neu generieren:

```bash
uv run python scripts/gen_env_table.py          # schreibt die Tabelle unten neu
uv run python scripts/gen_env_table.py --check  # prueft die Aktualitaet (Gate/Test)
```

<!-- GEN:ENV-TABLE:START -->
<!-- prettier-ignore -->
| Variable | Typ | Default | Bereich | Flags | Bemerkung |
| --- | --- | --- | --- | --- | --- |
| `NETZ_DATA_DIR` | str | `/data` | - | kein GET, kein PATCH, kein Scanner |  |
| `NETZ_HOST` | str | `0.0.0.0` | - | kein GET, kein PATCH, kein Scanner | Bind-Adresse im Container |
| `NETZ_PORT` | int | 8399 | - | kein GET, kein PATCH, kein Scanner |  |
| `NETZ_SUBNET` | str | (leer) | - | kein GET, kein PATCH, kein Scanner | Alt-Alias von `NETZ_SUBNETS`; DB-Zeilen werden beim Start migriert (Q-16) |
| `NETZ_EMBED_ANCESTORS` | str | `*` | - | kein GET, kein PATCH, kein Scanner | CSP frame-ancestors fuer `/embed` |
| `NETZ_COOKIE_SECURE` | str | `auto` | - | kein GET, kein PATCH, kein Scanner |  |
| `NETZ_AUTH_ENABLED` | bool | `true` | - | kein PATCH, kein Scanner | immer Umgebung (E-2/S-9), nie per PATCH/DB |
| `NETZ_AUTH_USER` | str | `admin` | - | kein PATCH, kein Scanner |  |
| `NETZ_AUTH_PASS` | str | (leer) | - | Secret (GET nur `configured`), kein GET, kein PATCH, kein Scanner |  |
| `NETZ_FRITZ_PASS` | str | (leer) | - | Secret (GET nur `configured`) |  |
| `NETZ_SNMP_COMMUNITY` | str | (leer) | - | Secret (GET nur `configured`) |  |
| `NETZ_NOTIFY_GOTIFY_TOKEN` | str | (leer) | - | Secret (GET nur `configured`) |  |
| `NETZ_NOTIFY_NTFY_TOKEN` | str | (leer) | - | Secret (GET nur `configured`) |  |
| `NETZ_SUBNETS` | str | (leer) | - | - |  |
| `NETZ_SITES` | str | (leer) | - | - |  |
| `NETZ_SCAN_INTERVAL` | int | 900 | 30-86400 | - |  |
| `NETZ_SCAN_TIMEOUT` | float | 1.0 | 0.2-10 | - |  |
| `NETZ_PORT_TOP` | int | 1000 | 0-65535 | - |  |
| `NETZ_PORTS` | str | (leer) | - | - |  |
| `NETZ_IPV6_PORTSCAN` | bool | `true` | - | - | W29: Ports auch auf der stabilen globalen IPv6-Adresse pruefen (aus dem LAN); temporaere Adressen nie |
| `NETZ_IPV6_PORTSCAN_HOURS` | int | 6 | 0-168 | - | W29: Abstand des IPv6-Portscans in Stunden (0 = bei jedem Scan); neue stabile Adresse oder geaenderte IPv6-Freigabe loest ihn sofort aus |
| `NETZ_IPV6_AUTO_PREFIX` | bool | `true` | - | - | W30: IPv6-Praefixe des Scanner-Hosts (ip -6 addr, ohne Container-Bruecken) zusaetzlich zu NETZ_SUBNETS scannen; wechselnde Provider-Praefixe muessen nicht gepflegt werden |
| `NETZ_FRITZ_URL` | str | (leer) | - | - | TR-064-Hauptgeraet (UI-Feld „Hauptgerät“); wird vor `NETZ_FRITZ_URLS` abgefragt, gleicher Host nur einmal |
| `NETZ_FRITZ_URLS` | str | (leer) | - | - | weitere TR-064-Endpunkte, z. B. Repeater; WLAN-Daten werden je Endpunkt gelesen (Geraete am Repeater nur mit Repeater-Eintrag) |
| `NETZ_FRITZ_USER` | str | (leer) | - | - |  |
| `NETZ_FRITZ_MESH` | bool | `true` | - | - |  |
| `NETZ_FRITZ_WEB_PORTFORWARDS` | bool | `false` | - | - |  |
| `NETZ_TR064_INSECURE_TLS` | bool | `false` | - | - |  |
| `NETZ_VPN_POOL` | str | `off` | - | - |  |
| `NETZ_SNMP_ENABLED` | bool | `true` | - | - |  |
| `NETZ_SNMP_SWITCHES` | str | (leer) | - | - |  |
| `NETZ_DOCKER_ENABLED` | bool | `false` | - | - |  |
| `NETZ_DOCKER_HOSTS` | str | (leer) | - | - |  |
| `NETZ_DOCKER_INSECURE_TLS` | bool | `false` | - | - |  |
| `NETZ_DOCKER_TOKEN` | str | (leer) | - | Secret (GET nur `configured`) |  |
| `NETZ_DOCKER_BRIDGE_SCAN` | bool | `false` | - | - | Backlog #112 #17: bei nicht erreichbarer Docker-API (2375/2376) vorhandene Bridge-Netze des lokalen Hosts (docker0, br-<id>) per ARP/Ping scannen; Default aus |
| `NETZ_PVE_ENABLED` | bool | `false` | - | - | Token read-only anlegen (Rolle fox_netmap: VM.Audit+Sys.Audit, ggf. SDN.Audit und VM.GuestAgent.Audit) - Anleitung: Technikerhandbuch 07, Abschnitt 7 'Proxmox VE anbinden' |
| `NETZ_PVE_URLS` | str | (leer) | - | - |  |
| `NETZ_PVE_USER` | str | (leer) | - | - |  |
| `NETZ_PVE_TOKEN_ID` | str | (leer) | - | - |  |
| `NETZ_PVE_TOKEN_SECRET` | str | (leer) | - | Secret (GET nur `configured`) | Secret des API-Tokens; wird nur einmal in PVE angezeigt - Anleitung: Technikerhandbuch 07, Abschnitt 7 'Proxmox VE anbinden' |
| `NETZ_PVE_INSECURE_TLS` | bool | `false` | - | - |  |
| `NETZ_K8S_ENABLED` | bool | `false` | - | - |  |
| `NETZ_K8S_KUBECONFIG` | str | (leer) | - | - |  |
| `NETZ_K8S_CONTEXT` | str | (leer) | - | - |  |
| `NETZ_K8S_INSECURE_TLS` | bool | `false` | - | - |  |
| `NETZ_NOTIFY_WEBHOOK` | str | (leer) | - | - |  |
| `NETZ_NOTIFY_GOTIFY` | str | (leer) | - | - |  |
| `NETZ_NOTIFY_NTFY` | str | (leer) | - | - |  |
| `NETZ_ALARM_WHITELIST` | str | (leer) | - | - |  |
| `NETZ_HISTORY_HOURS` | int | 720 | 1-87600 | - |  |
| `NETZ_DEVICE_RETENTION_DAYS` | int | 30 | 0-3650 | - |  |
| `NETZ_EVENT_RETENTION_DAYS` | int | 90 | 0-3650 | - |  |
| `NETZ_THEME` | str | `dark` | - | - |  |
| `NETZ_LANG` | str | `de` | - | - |  |
| `NETZ_LOG_LEVEL` | str | `info` | - | - | `info`/`debug`; in der Oberflaeche aenderbar, wirkt in Web und Scanner ab dem naechsten Durchlauf (`debug` zeigt z. B. TR-064-Rueckfaelle) |
| `NETZ_AUTO_EXPORT` | bool | `false` | - | - |  |
| `NETZ_AUTO_EXPORT_DIR` | str | `exports` | - | - |  |
| `NETZ_AUTO_EXPORT_INTERVAL_HOURS` | int | 24 | 0-720 | - |  |
| `NETZ_MDNS_ENABLED` | bool | `true` | - | - |  |
| `NETZ_OUI_ONLINE_ENABLED` | bool | `false` | - | - |  |
| `NETZ_OUI_ONLINE_MAX` | int | 10 | 0-200 | - |  |
| `NETZ_OUI_ONLINE_URL` | str | `https://api.macvendors.com` | - | - | nur bei aktiviertem Online-OUI (Datenschutz, Default aus) |
| `NETZ_SQLITE_JOURNAL` | str | `auto` | - | env-only (kein GET/PATCH/Scanner) | SQLite-Journal-Modus (`app/db.py`): `auto` = WAL per Schreibprobe, Fallback `delete` bei `disk I/O error` |

<!-- GEN:ENV-TABLE:END -->

## 8. Status- und Namensregeln beim Scan (W19)

- **online** ist ein Gerät, wenn es im aktuellen Scan per Ping oder TCP-Port erreicht wurde **oder** die
  FRITZ!Box es per TR-064 als aktiv (`Active=1`) meldet. Ein veraltetes `Active=0` der Box (z. B. NAS im
  Standby, antwortet aber auf Ping) schaltet nicht mehr auf offline, solange der Ping/TCP-Treffer da ist.
- **Hostname:** TR-064-Name gewinnt — außer er ist ein Platzhalter der FRITZ!Box im Muster `PC-<IP>`
  (`PC-192-0-2-100`) oder seit W26 `PC-<MAC>` (`PC-AA-00-00-00-00-47`, häufig bei privater WLAN-MAC); dann
  wird der DNS/mDNS-Name (PTR, z. B. `heimnas` aus `heimnas.fritz.box`) bevorzugt. Liefert der DNS der Box selbst
  nur einen Platzhalter, fragt netmap zusätzlich per mDNS (`NETZ_MDNS_ENABLED`); ein Platzhalter ersetzt nie einen
  anderen. In der FRITZ!Box vergebene Gerätenamen erscheinen so auch in netmap.
