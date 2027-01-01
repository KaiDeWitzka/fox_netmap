# fox_netmap – Sicherheitskonzept

Stand: November 2026 (App-Version: `app/__init__.py` bzw. `/api/meta`). Dieses Dokument beschreibt die umgesetzten Schutzmaßnahmen, ihren Bezug zum
BSI IT-Grundschutz und die bekannten Restrisiken. Es wird mit jedem sicherheitsrelevanten
Release fortgeschrieben.

## 1. Schutzbedarf und Bedrohungsmodell

fox_netmap inventarisiert das lokale Netz (IP, MAC, Hersteller, Hostnamen, offene Ports,
Online-Historie). Diese Daten sind für Angreifer wertvoll (Aufklärung) und teilweise
personenbeziehbar (Geräte lassen sich Personen zuordnen, Anwesenheit über Online-Historie).
Schutzbedarf: **normal bis hoch** für Vertraulichkeit, normal für Integrität und Verfügbarkeit.

Betrachtete Angreifer:

| Angreifer                  | Beispiel                                                                            | Relevante Maßnahmen                                     |
| -------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Gerät im eigenen Netz      | kompromittiertes IoT-Gerät setzt einen präparierten mDNS-/DHCP-Hostnamen            | Ausgabe-Escaping, CSP                                   |
| Fremde Webseite            | bindet die UI per iframe ein (Clickjacking) oder liest Embed-Token über den Referer | `frame-ancestors`, `X-Frame-Options`, `Referrer-Policy` |
| Netzteilnehmer ohne Zugang | probiert Passwörter durch                                                           | Login-Drosselung, PBKDF2                                |
| Dritter Online-Dienst      | liefert manipulierte Herstellernamen (OUI-Lookup)                                   | Ausgabe-Escaping, CSP                                   |

## 2. Umgesetzte Maßnahmen

**Öffentliche Endpunkte (ohne Anmeldung, S-10):** `GET /api/health` (liefert nur
`{"status": "ok"}`, keine Metadaten), `POST /api/login`, `GET /api/categories`, `/embed` (nur mit
gültigem Token), die statischen Dateien und `/login`. Die Token-Pfade (`/api/devices`,
`/api/device/{mac}`, `/api/export/*`, `/api/meta`, `/api/sites`, `/api/scan/status`) brauchen eine
Sitzung **oder** einen gültigen Embed-Token — `/api/meta` liefert WAN-IP, Gateway und Version und
ist deshalb nicht öffentlich. Das Router-Detail darin (Seriennummer, Port-Forwards mit internen Clients
und Ports) gibt es nur mit Sitzung; beim Zugriff per Embed-Token ist `router_detail` leer. `/docs` und `/openapi.json` sind abgeschaltet (D-3, siehe
`docs/entscheidungen.md`).

### 2.1 Ausgabe-Escaping (seit v1.4.1)

Alle Werte, die aus dem Netz oder von Benutzern stammen (Hostname, Hersteller, Notiz,
Dienstname, Ereignistexte, Kategorien), werden in `app/static/app.js` über `esc()` HTML-codiert
oder per `textContent` gesetzt. Links in der Detailansicht werden über `safeUrl()` auf `http(s)`
beschränkt. Regel für Beiträge: **kein `innerHTML` ohne `esc()`.** Der UI-Test
`tests/ui_dom_check.mjs` prüft das mit typischen XSS-Payloads.

### 2.2 HTTP-Security-Header (seit v1.4.1)

Gesetzt durch `app/security.py` auf **allen** Antworten (auch 401/303):

| Header                       | Wert                                                                                                                                                                                                      | Zweck                                                                      |
| ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `Content-Security-Policy`    | `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'` | Zweite Verteidigungslinie gegen XSS; kein Inline-JS, keine fremden Skripte |
| `X-Frame-Options`            | `DENY` (nicht bei `/embed`)                                                                                                                                                                               | Clickjacking-Schutz für ältere Browser                                     |
| `Referrer-Policy`            | `no-referrer`                                                                                                                                                                                             | Embed-Token in der URL fließt nicht an verlinkte Seiten ab                 |
| `X-Content-Type-Options`     | `nosniff`                                                                                                                                                                                                 | Kein MIME-Sniffing                                                         |
| `Permissions-Policy`         | Kamera, Mikrofon, Standort, Payment, USB aus                                                                                                                                                              | Minimalprinzip                                                             |
| `Cross-Origin-Opener-Policy` | `same-origin`                                                                                                                                                                                             | Isolation gegenüber geöffneten Fenstern                                    |

`style-src 'unsafe-inline'` ist nötig, weil Cytoscape und die Spaltenbreiten der Tabelle
Inline-Styles setzen. Styles können kein JavaScript ausführen; das Restrisiko ist gering.

**Embed:** Nur `/embed` darf eingebettet werden. Erlaubte Einbetter steuert
`NETZ_EMBED_ANCESTORS` (CSP-Syntax, Default `*` = alle, für Kompatibilität mit bestehenden
Einbettungen). Empfehlung: auf die eigenen Seiten einschränken, z. B.
`NETZ_EMBED_ANCESTORS="https://wiki.example.org https://home.example.org"`.

### 2.3 Login-Drosselung (seit v1.4.1)

- 5 Fehlversuche je Kombination **Client-IP + Benutzer** in 15 Minuten → diese IP wird für
  diesen Benutzer 15 Minuten gesperrt.
- 20 Fehlversuche je **Client-IP** (beliebige Benutzer) in 15 Minuten → IP 15 Minuten gesperrt.
- Antwort während der Sperre: HTTP `429` mit `Retry-After`. Die Login-Seite zeigt einen Hinweis.
- Bewusst **nicht** pro Benutzer allein, damit ein Angreifer den Admin nicht netzweit aussperren kann.
- Erfolgreicher Login setzt den Zähler für IP+Benutzer zurück. Fehlversuche werden mit IP geloggt.
- Zustand nur im Speicher; ein Neustart setzt die Sperren zurück.
- `X-Forwarded-For` wird standardmäßig **nicht** ausgewertet (`proxy_headers` aus, S-13), weil der
  Header fälschbar ist. Nur mit `NETZ_FORWARDED_ALLOW_IPS=<Proxy-IPs>` vertraut uvicorn dem Header
  (`app/__main__.py`).
- Hinter einem Reverse Proxy ohne `NETZ_FORWARDED_ALLOW_IPS` sieht fox_netmap nur die Proxy-IP —
  beide IP-Grenzen greifen dann faktisch **global** für alle Clients hinter dem Proxy: Ein Angreifer
  kann über die Proxy-IP kurzzeitig alle Benutzer sperren (15 Minuten; ein Neustart setzt zurück).
  Wer echte Client-IPs in der Sperre braucht, setzt `NETZ_FORWARDED_ALLOW_IPS` auf die Proxy-IPs.

### 2.4 Passwort-Hash und Sessions (seit v1.5.0)

- PBKDF2-HMAC-SHA256 mit **600.000 Iterationen** (OWASP Password Storage Cheat Sheet), 128-Bit-Salt.
  Format `pbkdf2_sha256$<iterationen>$<salt>$<hash>`. Hashes aus v1.4.x (100.000 Iterationen) bleiben
  gültig und werden beim nächsten erfolgreichen Login automatisch neu berechnet.
- Unbekannte Benutzer werden gegen einen Dummy-Hash geprüft: gleiche Antwortzeit, keine User-Enumeration.
- Sessions: 12 h Laufzeit, abgelaufene Einträge werden bei jedem Login und spätestens minütlich entfernt,
  höchstens 200 gleichzeitig (älteste zuerst verdrängt). Logout entwertet die Session serverseitig.
- **Eine Kennung = eine aktive Sitzung (E-11, Port fox_orgtool D-71/W27 via PR #89):** Jeder erfolgreiche
  Login beendet alle bisherigen Sessions derselben Kennung (neuere Anmeldung gewinnt); Sessions anderer
  Kennungen bleiben unberührt. Sessions liegen im RAM (Neustart = alle Sessions ungültig). Embed-Tokens
  sind davon unberührt und weiterhin parallel möglich.
- Session-Cookie `fox_session`: `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` gemäß
  `NETZ_COOKIE_SECURE` – `auto` (Default) setzt `Secure`, sobald die Anfrage per HTTPS kommt oder ein
  Reverse Proxy `X-Forwarded-Proto: https` meldet; `true`/`false` erzwingen bzw. unterdrücken es.
- Startpasswort: Ohne `NETZ_AUTH_PASS` wird **nur beim ersten Start** ein Zufallspasswort erzeugt und in
  `<data>/initial-admin-password.txt` mit Rechten `0600` abgelegt, nicht im Log. Spätere Starts behalten
  das Passwort. Sobald `NETZ_AUTH_PASS` gesetzt ist, wird die Datei gelöscht.

### 2.5 Container-Härtung (seit v1.5.0)

| Maßnahme                    | Web-Oberfläche (`netmap`)          | Scanner (`netmap-scanner`)                                 |
| --------------------------- | ---------------------------------- | ---------------------------------------------------------- |
| Benutzer                    | UID/GID 10001                      | UID/GID 10001                                              |
| Capabilities (Bounding-Set) | keine                              | nur `NET_RAW` (ping, arping)                               |
| `no-new-privileges`         | ja                                 | nein – ping/arping erhalten `NET_RAW` per Datei-Capability |
| Root-Dateisystem            | schreibgeschützt, `/tmp` als tmpfs | schreibgeschützt, `/tmp` als tmpfs                         |
| Netzwerk                    | Bridge, nur Port 8399              | Host-Netzwerk (nötig für ARP/NDP)                          |
| Healthcheck                 | `GET /api/health`                  | Scan-Schleife darf nicht > 5 min überfällig sein           |

**Dateirechte im Daten-Volume (S-17):** `umask 0o077` beim Start — `netmap.db`, `netmap.log`,
Exporte und `initial-admin-password.txt` sind `0600` (nur Besitzer UID 10001).

Ablauf: Der Container startet als root nur für den Entrypoint (`docker/entrypoint.sh`). Dieser übergibt
Bestandsdaten im Daten-Volume einmalig an UID 10001 (Upgrade von v1.4.x), entfernt alle nicht benötigten
Capabilities aus dem Bounding-Set und startet die Anwendung per `setpriv` als UID 10001. `NET_ADMIN`
wird nicht mehr vergeben. Läuft der Container bereits mit `user:` als Nicht-root, startet die App direkt.
Die CI prüft UID, Capabilities, `NoNewPrivs`, Schreibschutz, ping und arping (Datei-Capability, kein EPERM als UID 10001) im laufenden Compose-Stack. arping fragt nur bei MAC-Konflikten per ARP-Broadcast, wer eine IP gerade hat; es sendet keine unaufgeforderten ARP-Antworten (`-U`/`-A`) und ändert keinen ARP-Cache.

### 2.6 Datenschutz (Privacy by Default, seit v1.5.0)

Die Online-Herstellerabfrage (`NETZ_OUI_ONLINE_ENABLED`) ist standardmäßig **aus**. Eingeschaltet
sendet der Scanner die ersten drei Bytes unbekannter MAC-Adressen an den konfigurierten Dienst
(Default `https://api.macvendors.com`). Wer die Funktion bereits in den Einstellungen gespeichert
hatte, behält seine Wahl. Ohne Online-Abfrage nutzt fox_netmap nur die lokale OUI-Datenbank.

**Gespeicherte Zugangsdaten:** `fritz_pass`, `snmp_community` und die `notify_*_token` liegen im
Klartext in `netmap.db` (Dateirechte `0600`, siehe 2.5) bzw. als Umgebungsvariable; die API liefert
sie nie aus (S-8, siehe 2.8).

### 2.7 Eingabeprüfung

- Login: Benutzername max. 128, Passwort max. 1024 Zeichen (Schutz vor teuren PBKDF2-Läufen).
- Gerätenotiz: max. 2000 Zeichen.
- Einstellungen: Wertebereiche, IP/CIDR-Syntax, Export-Ordner nur relativ im Daten-Volume,
  URLs nur `http(s)` (siehe `validate_patch` in `app/validation.py`, Quelle `app/settings_schema.py`).
- SQL ausschließlich parametrisiert.

### 2.8 Bestehende Maßnahmen (vor v1.4.1)

- Passwortvergleich zeitkonstant (`hmac.compare_digest`).
- `GET /api/settings` liefert **keine Secrets im Klartext** (S-8): Secret-Felder (`fritz_pass`,
  `snmp_community`, `notify_*_token`) nur als `{"configured": true/false}`, `auth_pass` gar nicht;
  ein leerer Wert beim PATCH löscht das Secret serverseitig. URLs mit Zugangsdaten (`user:pass@`)
  werden abgelehnt.
- Embed-Tokens: zufällig (192 Bit), ablauffähig, nur lesend, in der DB nur als Hash (2.12). Der
  Token-Scope (Subnetz/Kategorie-Filter, S-1) gilt für Liste **und** Detail: `/api/device/{mac}`
  außerhalb des Scopes antwortet `404` (nie `403`, damit nichts geleakt wird); eine Filter-Abfrage
  außerhalb des Scopes liefert leere Treffer.
- Die Web-Oberfläche läuft ohne Host-Netzwerk.

### 2.9 Lieferkette (Supply Chain, seit v1.5.1)

| Maßnahme                            | Umsetzung                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Hash-gepinnte Python-Abhängigkeiten | `uv.lock` (exakte Versionen + Hashes); Image und CI installieren nur daraus (`uv sync --frozen` / `uv run --frozen`)                                                                                                                                                                                                                                                                                                                                                                                   |
| Gepinntes Basis-Image               | zweistufiges Dockerfile auf `python:3.14-slim@sha256:…` (kein `apt-get upgrade`, kein System-pip im Runtime-Image)                                                                                                                                                                                                                                                                                                                                                                                     |
| Gepinnte CI-Bausteine               | Alle GitHub Actions und `setup-uv` per Commit-SHA, `npm ci` gegen `package-lock.json`, Python-Matrix 3.14/3.15                                                                                                                                                                                                                                                                                                                                                                                         |
| Trivy ohne `trivy-action`           | `scripts/trivy.sh` startet `ghcr.io/aquasecurity/trivy` per Digest. Hintergrund: Am 19.03.2026 wurden Tags von `trivy-action` und `setup-trivy` sowie das Binary v0.69.4 manipuliert ([GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23), CVE-2026-33634, [BSI-Warnung](https://www.bsi.bund.de/SharedDocs/Cybersicherheitswarnungen/DE/2026/2026-237970-1032.pdf?__blob=publicationFile&v=4)). Ein Digest kann nachträglich nicht umgebogen werden. |
| Schwachstellen-Gate                 | CI (`docker`-Job) und Release brechen bei fixbaren `CRITICAL`/`HIGH`-Befunden ab; `trivy fs` prüft zusätzlich Dockerfile/Compose (Misconfig) und Secrets. Ausnahmen nur begründet in `.trivyignore`                                                                                                                                                                                                                                                                                                    |
| Scan pro Merge                      | `main-scan.yml` läuft bei jedem Push auf `main`: Image bauen, Trivy-Gate (CRITICAL/HIGH mit Fix), SBOM (CycloneDX/SPDX) + Trivy-Bericht als Artefakt (30 Tage), dann Multi-Arch-Push als `:main` / `:sha-<sha>` nach GHCR — nur nach grünem Gate                                                                                                                                                                                                                                                       |
| Nachscan                            | `image-scan.yml` scannt `latest` **und** `main` wöchentlich gegen die aktuelle Schwachstellen-Datenbank                                                                                                                                                                                                                                                                                                                                                                                                |
| SBOM                                | CycloneDX und SPDX (Trivy) je Merge als CI-Artefakt (`main-scan-<sha>`) und je Release als Anhang; zusätzlich BuildKit-SBOM- und Provenance-Attestierung (`mode=max`) am Image in GHCR. Orientierung: BSI TR-03183-2 (SBOM-Formate CycloneDX/SPDX)                                                                                                                                                                                                                                                     |
| Updates                             | Dependabot wöchentlich für pip, npm, Docker, Actions; 7 Tage Cooldown gegen kurzlebige kompromittierte Releases                                                                                                                                                                                                                                                                                                                                                                                        |
| Release-Integrität                  | Image wird nur aus Tags gebaut, die zur App-Version passen, und nur nach grünem Test- und Trivy-Lauf gepusht                                                                                                                                                                                                                                                                                                                                                                                           |
| Doku-Gate                           | `tests/test_docs.py` + `prettier --check` (Markdown) in `scripts/gate.sh`; die Umgebungsvariablen-Referenz wird aus `app/settings_schema.py` generiert (`scripts/gen_env_table.py`)                                                                                                                                                                                                                                                                                                                    |

Nicht genutzt, weil im privaten Repository ohne GitHub Advanced Security nicht verfügbar: Code-Scanning-Upload (SARIF) und GitHub-Artifact-Attestations. Ersatz: Berichte als Artefakt/Release-Anhang und BuildKit-Attestierungen in der Registry.

### 2.10 FRITZ!Box-Mesh-Abfrage (seit v1.6.0)

- Der Pfad der Mesh-Liste kommt aus der SOAP-Antwort der Box. Akzeptiert werden nur relative Pfade; absolute URLs,
  `//host` und Schemata werden abgelehnt (Schutz vor SSRF über eine manipulierte Antwort).
- Abruf nur von der konfigurierten Box, ohne Weiterleitungen, mit Zeitlimit und Größenlimit 5 MB (gestreamt).
- Der Pfad enthält eine Session-ID. Sie wird weder protokolliert noch gespeichert; Fehlermeldungen nennen nur den Statuscode.
- Ungültiges JSON oder ein Fehler führt nur zum Rückfall auf die bisherige Topologie, der Scan läuft weiter.
- Zusatzfelder werden nur geparst und als `mesh`-JSON in `devices.mesh` gespeichert; Roh-JSON wird nicht protokolliert. RCPI-Werte werden nur als plausible negative dBm-Werte übernommen, Raten als nichtnegative kbit/s. Pro Repeater werden höchstens 32 bewertete Verbindungen zum aktuellen Elternknoten gespeichert; nur bekannte PHY-Modi (`n`, `ac`, `ax`, `be`) gelangen in die Detaildaten. Die Ausgabe im Panel ist escaped.

### 2.11 mDNS-Dienstsuche und Einordnung (seit v1.6.0)

- Eine einzelne Anfrage an die mDNS-Gruppe im lokalen Netz (Legacy Unicast, RFC 6762 Abschnitt 6.7), Laufzeit 2 s.
  Abschaltbar mit `NETZ_MDNS_ENABLED=false`.
- Antworten stammen von beliebigen Geräten im Netz und gelten als nicht vertrauenswürdig. Der Parser begrenzt
  Paketgröße (9000 Byte), Paketanzahl (2000), Datensätze je Paket (512), TXT-Werte (64 Zeichen) und
  Namenskompressions-Sprünge (16). Ein Zeiger auf sich selbst führte vorher im Hostnamen-Parser zu einer
  Endlosschleife; das ist behoben und getestet.
- Gespeichert werden nur Kategorie und Begründung (z. B. `svc:_ipp._tcp`), keine Rohdaten. Die Oberfläche gibt beides
  escaped aus (siehe 2.1).
- Zusätzlich zur Portliste werden bis zu 15 eindeutige hohe Ports je Gerät geprüft (TCP-Connect, gleiche Zeitlimits).

### 2.12 Embed-Tokens gehasht (seit v1.6.0)

- Die Datenbank enthält nur `sha256:<Hash>` des Tokens und einen Hinweis aus den ersten 6 Zeichen. Wer die
  Datenbank oder ein Backup liest, kann damit keine Karte abrufen.
- Das Token wird nach dem Erstellen genau einmal angezeigt. Die Liste zeigt nur den Hinweis, gelöscht wird über die
  Hash-ID (`DELETE /api/tokens/{id}`).
- Vorhandene Klartext-Tokens werden beim Start einmalig gehasht (idempotente Migration). Bestehende Links bleiben
  gültig.
- Bei 192 Bit Zufall reicht ein ungesalzener SHA-256; ein Wörterbuchangriff ist nicht möglich.
- Das Klartext-Token wird im Zugriffslog geschwärzt (`token=***`, S-12; `install_access_log_filter` in
  `app/logsetup.py`) — es landet also weder in `netmap.log` noch in Proxy-Logs.

### 2.13 Benachrichtigungen (seit v1.6.0)

- Gotify erhält das App-Token im Header `X-Gotify-Key`, nicht mehr als `?token=` in der URL. So landet es nicht in
  Proxy- oder Zugriffslogs.
- Webhook, ntfy und Gotify folgen keinen Weiterleitungen (`follow_redirects=False`), damit Inhalte nicht an ein
  anderes Ziel gehen.
- Fehler werden protokolliert, aber nur mit Dienstname und Fehlertyp oder HTTP-Status, nie mit URL oder Token.
  Vorher wurden Fehler still verworfen.

### 2.14 SNMP ohne Standard-Community (seit v1.6.0)

- `NETZ_SNMP_COMMUNITY` hat keinen Standardwert mehr; vorher galt `public`. Ohne gesetzte Community fragt der
  Scanner kein Gerät per SNMP ab und vermerkt das im Log.
- Die Einstellungen weisen darauf hin, keine Standard-Community wie `public` zu verwenden.

### 2.18 Docker Engine API: read-only, default aus (Backlog #112 #12, E-8)

- Der Containerlandschaft-Scan nutzt **nur lesende** Endpunkte der Docker Engine API
  (`/version`, `/containers/json?all=1`, `/networks`) auf 2376/TLS (bevorzugt) oder 2375/HTTP.
  Der Docker-Socket wird **nicht** gemountet (root-äquivalent am Host).
- `NETZ_DOCKER_ENABLED` ist default **aus**, weil die Engine-API root-äquivalent am Host ist:
  sie kann Container lesen **und** steuern. Hosts werden nur abgefragt, wenn sie explizit in
  `NETZ_DOCKER_HOSTS` stehen oder der Port-Scan 2375/2376 offen meldet.
- `NETZ_DOCKER_TOKEN` (Bearer) ist ein Secret: nie im Klartext auslieferbar (GET zeigt nur
  `configured`), nie im Log (S-12-Redaction), nur im `Authorization`-Header.
- `NETZ_DOCKER_INSECURE_TLS=1` schaltet die Zertifikatsprüfung ab (selbstsignierte Zertifikate)
  und wird beim Scan als WARN geloggt – nur im eigenen LAN aktivieren (MITM-Risiko), analog
  `NETZ_TR064_INSECURE_TLS`.

### 2.19 Proxmox VE API: read-only, API-Token statt Passwort, default aus (Backlog #112 #13, E-9)

- `NETZ_DOCKER_BRIDGE_SCAN=1` (Backlog #112 #17, default **aus**): erreicht die Docker-API keinen Host (2375/2376 geschlossen), werden die Bridge-Netze des **lokalen** Hosts per ARP/Ping gescannt, und zwar nur die, die als Interface existieren (`docker0`, `br-<id>` aus `ip -o -4 addr show`, je Bridge das /24 um die Bridge-Adresse). Das bleibt lokal (kein Fremdnetz, keine externen Anfragen); fremde Docker-Hosts sind so nicht erreichbar. Bis v1.9.7 wurden 15 feste Netze 172.17–31.0.0/24 gepingt; für nicht vorhandene Bridges gingen diese Pings über die Standardroute ins LAN.
- Die Proxmox-VE-Anbindung nutzt **nur lesende** API-Endpunkte (GET) auf Port 8006/HTTPS
  (`https://host:8006/api2/json`): `nodes`, `nodes/{n}/qemu`, `nodes/{n}/lxc`,
  `nodes/{n}/{qemu|lxc}/{vmid}/config` (MAC/statische IP aus `net0`),
  `nodes/{n}/qemu/{vmid}/agent/network-get-interfaces` (IP via QEMU-Guest-Agent, optional),
  `nodes/{n}/lxc/{vmid}/interfaces` (Laufzeit-IP eines Containers, `VM.Audit`), `cluster/sdn/ipams/pve/status`
  (von PVE per SDN-DHCP vergebene IPs, `SDN.Audit`, nur bei vorhandenem SDN),
  `cluster/sdn/vnets` + `cluster/sdn/vnets/{vnet}/subnets` (SDN-Subnetze; Rolle braucht ggf. zusätzlich `SDN.Audit`).
- MACs und IPs der Gäste kommen aus der VM/CT-Config (auch Cloud-Init), dem Guest-Agent bzw. den
  Container-Schnittstellen; danach aus dem PVE-IPAM und der ARP-Tabelle des Scanner-Hosts.
- Authentifizierung ausschließlich per **API-Token** (`Authorization: PVEAPIToken=<user>@<realm>!<token-id>=<secret>`)
  - es wird **kein Passwort** gespeichert oder übertragen. URLs mit Zugangsdaten (`user:pass@host`) werden in der
    Validierung abgelehnt (S-8).
- `NETZ_PVE_ENABLED` ist default **aus**, weil ein PVE-API-Token admin-äquivalent sein kann. Aktiv nur mit
  kompletter Konfiguration (`NETZ_PVE_URLS`, `NETZ_PVE_USER`, `NETZ_PVE_TOKEN_ID`, `NETZ_PVE_TOKEN_SECRET`) -
  sonst HTTP 422 beim Speichern bzw. WARN + Überspringen beim Scan.
- `NETZ_PVE_TOKEN_SECRET` ist ein Secret: nie im Klartext auslieferbar (GET zeigt nur `configured`), nie im Log
  (S-12-Redaction), nur im `Authorization`-Header.
- `NETZ_PVE_INSECURE_TLS=1` schaltet die Zertifikatsprüfung ab (selbstsignierte PVE-Zertifikate) und wird beim Scan
  als WARN geloggt - nur im eigenen LAN aktivieren (MITM-Risiko), analog `NETZ_TR064_INSECURE_TLS`.
- Anleitung zum Anlegen eines read-only-Tokens (Rolle `fox_netmap` mit `VM.Audit` + `Sys.Audit`, Token mit
  Privilege Separation): [Technikerhandbuch §7](07-technikerhandbuch.md#7-proxmox-ve-anbinden) (de + en).

### 2.20 FRITZ!Box-Weboberfläche: Portfreigaben lesen (experimentell, default aus)

- `NETZ_FRITZ_WEB_PORTFORWARDS` (default **aus**, Abschnitt „Experimentell“): TR-064 liefert nur selbstständige
  (UPnP-)Portfreigaben. Mit dem Schalter liest netmap zusätzlich die Seite _Internet → Freigaben → Portfreigaben_
  der Weboberfläche (`data.lua`, `page=portoverview`). Das ist **keine offizielle AVM-Schnittstelle**; das Format kann
  sich mit FRITZ!OS ändern. Jeder Fehler wird eine einzelne WARN je Scan, der übrige Scan läuft weiter.
- Ziel: **nur** der Internet-Router (WAN-Endpunkt), einmal je Scan, gleicher Host wie TR-064, Standardport der
  Oberfläche (443 bei `https://…:49443`, sonst 80). Keine Repeater, keine fremden Hosts, keine Weiterleitungen
  (`follow_redirects=False`).
- Anmeldung mit den TR-064-Zugangsdaten nach AVMs dokumentiertem Verfahren `login_sid.lua?version=2`
  (PBKDF2-SHA256; das Passwort geht nicht über die Leitung). Das **MD5-Verfahren** älterer FRITZ!OS-Versionen
  wird **nicht** genutzt. Iterationszahlen der Challenge sind nach oben begrenzt. Bei aktiver Sperre der Box
  (`BlockTime` nach Fehlversuchen) wird kein Anmeldeversuch gemacht, damit sich die Sperre nicht verlängert.
- Die Sitzung wird nach dem Lesen **immer** abgemeldet (auch bei Fehlern). Die Sitzungskennung (SID) steht nie in
  Logs, Fehlermeldungen oder der Datenbank. Antwortgrößen (64 KiB Anmeldung, 2 MiB Daten), Geräte (256) und Regeln
  (1024) sind begrenzt; Zeitlimit 10 s je Anfrage.
- Bei `http://`-Endpunkt ist die Sitzung im LAN unverschlüsselt: WARN je Scan mit Hinweis auf `https://…:49443`.
  Die TLS-Prüfung folgt `NETZ_TR064_INSECURE_TLS`.
- Datensparsamkeit (DSGVO Art. 5 Abs. 1 lit. c): gespeichert werden nur Gerätename, MAC, lokale IPv4, Freigabename,
  Protokoll, Ports, IP-Version und an/aus sowie die Warnmerkmale _Exposed Host_ und _IPv6-Präfix offen_. Externe
  Adressen (WAN-IP, globale IPv6-Adressen) und interne Kennungen der Box werden verworfen. Ausgabe wie die übrigen
  Router-Details nur mit Sitzung (`router_detail` in `/api/meta`, nicht über Embed-Tokens).
- Rechte: Der Benutzer braucht in der FRITZ!Box das Recht „FRITZ!Box Einstellungen“ – dasselbe, das TR-064 für
  Portfreigaben ohnehin verlangt. netmap sendet nur lesende Anfragen.

### 2.21 IPv6-Adressen und IPv6-Portscan (W29, Backlog #112 #14)

- **Datensparsamkeit (DSGVO Art. 5 Abs. 1 lit. c, Art. 25):** Temporäre IPv6-Adressen (Privacy Extensions,
  RFC 8981) werden nicht gespeichert, nur gezählt. Gespeichert werden nur stabile globale Adressen und ULAs (EUI-64,
  kleine Interface-ID, DNS-AAAA oder länger als 7 Tage beobachtet und per ping6 bestätigt). Für die Altersprüfung
  liegt in `ip6_seen` nur `HMAC-SHA256(Schlüssel, MAC|Adresse)` mit erster/letzter Sichtung; der Schlüssel wird je
  Installation zufällig erzeugt (Einstellung `ip6_hash_key`, nicht über die API lesbar). Einträge verfallen nach
  9 Tagen ohne Sichtung. Beim Update wird die alte Einzeladresse geleert, weil sie temporär sein konnte.
- **IPv6-Portscan** (`NETZ_IPV6_PORTSCAN`, Default an): nur die erste stabile **globale** Adresse von online-Geräten,
  dieselben Ports und Zeitlimits wie bei IPv4, nur aus dem LAN (on-link). ULAs und temporäre Adressen werden nie
  gescannt. Eigener Abstand `NETZ_IPV6_PORTSCAN_HOURS` (Standard 6 h); neue Zieladresse oder geänderte IPv6-Freigaben bzw. Exposed-Host-/Präfix-Merkmale lösen die Prüfung sofort aus, damit eine neu geöffnete Freigabe nicht bis zum nächsten Abstand unbemerkt bleibt. Das Detail zeigt den Zeitpunkt der letzten Prüfung. Keine Anfrage an Dritte. Ergebnis zeigt, was ein Gerät per IPv6 anbietet; ob es von außen erreichbar
  ist, entscheidet die IPv6-Firewall des Routers. Mit den experimentellen Portfreigaben (2.20) markiert das
  Gerätedetail freigegebene offene Ports und warnt bei Exposed Host bzw. offener Präfix-Firewall.
- **IPv6 am Anschluss (W30):** Über TR-064 (verschlüsselt mit `https://…:49443`, Benutzer mit Recht „App“) liest
  fox_netmap nur die eigene IPv6-WAN-Adresse (`GetAppRemoteInfo`) und den IPv6-Status (`GetInfo` des WAN-Dienstes).
  Beide Antworten enthalten weitere Daten – PPPoE-Benutzername (Zugangskennung), DNS-Server, DynDNS-Domain,
  MyFRITZ-Name –, die per Feldliste verworfen und nie gespeichert oder geloggt werden (Regressionstest). Auch die
  Liste der FRITZ!Box-Dienste (W20) übernimmt den MyFRITZ!-Namen nicht mehr; `/api/meta` entfernt ihn aus
  Altdaten. Der
  unverschlüsselte, nicht authentisierte UPnP-IGD-Dienst (HTTP 49000) wird nicht genutzt. Das LAN-Präfix stammt vom
  Scanner-Host selbst (`ip -6 addr`), nicht von der Box; es wird wie die Router-Details nur mit Sitzung
  ausgeliefert (`lan_prefix6` in `/api/meta`), nicht über Embed-Tokens.
- Restrisiko: Zufällige stabile Adressen (RFC 7217) erscheinen erst nach gut einer Woche; bis dahin fehlen ihre
  IPv6-Ports im Detail. Änderungen der IPv6-Ports erzeugen keine Ereignisse und keine Alarme.

### 2.15 Löschfrist für Ereignisse (seit v1.6.0)

- Ereignisse (neu, online, offline, Ports geändert) werden nach `NETZ_EVENT_RETENTION_DAYS` Tagen gelöscht,
  Standard 90, `0` = nie. Das gilt auch für Geräte, die weiter online sind (DSGVO Art. 5 Abs. 1 lit. e,
  Speicherbegrenzung). Einstellbar auch in der Oberfläche (0–3650).

### 2.16 Mehrfach-Zuordnung (seit v1.6.0)

- `POST /api/devices/connect` verlangt eine Anmeldung und nimmt höchstens 1000 MAC-Adressen an (Ziel höchstens
  64 Zeichen). Doppelte Einträge werden zusammengefasst.
- Alles oder nichts: Ist ein Gerät unbekannt oder das Ziel ungültig, wird nichts geändert (eine Transaktion).
- Das Ziel muss ein vorhandenes Gerät sein, darf nicht selbst markiert sein und darf keinen Kreis erzeugen. Die
  Prüfung folgt der bestehenden Kette über MAC und IP. Dieselbe Prüfung gilt jetzt auch für die Einzelzuordnung
  (`PATCH /api/device/{mac}`), die vorher beliebige Werte annahm.
- Jede Mehrfach-Zuordnung wird mit Anzahl und Ziel protokolliert (OPS.1.1.5).

### 2.17 Kartensymbole ohne fremde Quellen (seit v1.6.1)

- Die Knotensymbole stammen aus Lucide (ISC-Lizenz) und liegen als feste SVG-Pfade in `app/static/icons.js`.
  Es gibt keinen Abruf von CDN, Schrift- oder Symboldienst; die Oberfläche bleibt ohne Internet vollständig.
- Die Symbole werden im Browser als `data:image/svg+xml`-URI erzeugt. Die bestehende CSP erlaubt das bereits
  (`img-src 'self' data: blob:`), sie wurde nicht erweitert. In die URI fließen nur feste Pfade und die
  Farbe aus der eigenen Palette, keine Gerätedaten; ein Einschleusen über Hostnamen ist damit ausgeschlossen.
- Data-URIs gelten als gleiche Herkunft, die Zeichenfläche bleibt sauber: Der Karten-Snapshot für den
  PDF-Export (`cy.png()`) funktioniert weiter (geprüft).
- Der volle Gerätename als Tooltip wird über die Eigenschaft `title` gesetzt, nicht als HTML.
- Lizenzhinweise der Fremdkomponenten: [THIRD_PARTY.md](../THIRD_PARTY.md) (CON.8.A6, APP.6).

### 2.22 Kubernetes API: read-only, default aus, Betreiber-CA bleibt unangetastet (W40, Backlog #112 #15)

- `NETZ_K8S_ENABLED` ist default **aus**. Aktiv nur mit konfigurierter kubeconfig (`NETZ_K8S_KUBECONFIG`),
  sonst WARN + Überspringen beim Scan.
- Es werden **nur lesende** Endpunkte (GET) gegen den API-Server aus der kubeconfig abgefragt:
  `/api/v1/nodes`, `/api/v1/pods`, `/api/v1/services` – kein Schreibzugriff, keine anderen Ressourcen.
- Authentifizierung ausschließlich per **Bearer-Token** aus der kubeconfig; Client-Zertifikate werden
  nicht unterstützt (W45: fehlendes Token wird einmal klar als WARN gemeldet). Das Token steht in der
  kubeconfig-Datei: Volume **read-only** mounten und Dateirechte restriktiv setzen; das Token wird nie
  geloggt (S-12-Redaction greift auch hier).
- `NETZ_K8S_INSECURE_TLS=1` schaltet die Zertifikatsprüfung ab (selbstsignierte Cluster-Zertifikate) und
  wird beim Scan als WARN geloggt – nur im eigenen LAN aktivieren (MITM-Risiko), analog
  `NETZ_PVE_INSECURE_TLS`.
- **W44:** CA-Daten gehen als `cadata` direkt an den TLS-Kontext; die CA-Datei des Betreibers wird nur
  gelesen, **nie verändert oder gelöscht** (vorher löschte ein `finally`-Block sie). Relative
  `certificate-authority`-Pfade werden gegen das kubeconfig-Verzeichnis aufgelöst.
- **W44:** eine fehlerhafte kubeconfig (fehlende CA-Datei, ungültiges Base64, CA-Daten ohne PEM, Datei
  ohne UTF-8) bricht den Netzscan nicht mehr ab – die Stufe meldet das Problem per WARN und liefert leer.
- Pods erscheinen als Geräte (Kategorie „Container“), sind in der Oberfläche nur lesend (W42) und lösen
  keine Neugerät-Alarme aus (W43); beendete Pods werden übersprungen und für Pod-Namen wird kein
  DNS-AAAA-Record abgefragt (W44, Privacy).
- Anleitung zum Anlegen eines read-only-ServiceAccounts:
  [Technikerhandbuch §18](07-technikerhandbuch.md#18-kubernetes-cluster-anbinden-w40) (de + en).

## 3. Bezug zum IT-Grundschutz

| Baustein / Anforderung                                                                                   | Umsetzung                                                                                               |
| -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| APP.3.1.A1 Authentisierung                                                                               | Login mit Drosselung, Passwort-Hashing                                                                  |
| APP.3.1.A14 Schutz vertraulicher Daten                                                                   | keine Secrets in API-Antworten, `no-referrer`                                                           |
| APP.3.1.A21 Sichere HTTP-Konfiguration                                                                   | Security-Header, CSP                                                                                    |
| CON.10.A1 / A6 Webentwicklung: Ausgabe-Kodierung                                                         | `esc()`, `textContent`, UI-Test                                                                         |
| ORP.4.A13 Schutz gegen Brute Force                                                                       | Login-Drosselung                                                                                        |
| ORP.4.A8 Passwortgebrauch / Speicherung                                                                  | PBKDF2 mit 600.000 Iterationen, Startpasswort nicht im Log                                              |
| SYS.1.6.A3 / A8 / A21 Container: Rechte, Ressourcen, Härtung                                             | Nicht-root, minimale Capabilities, Read-only-Root-FS, Healthcheck                                       |
| DSGVO Art. 25 Privacy by Default                                                                         | Online-Herstellerabfrage standardmäßig aus                                                              |
| CON.8 Software-Entwicklung (A6 Bibliotheken aus vertrauenswürdigen Quellen, A20 Prüfung von Komponenten) | Hash-gepinnte Abhängigkeiten, Trivy-Gate, SBOM                                                          |
| OPS.1.1.3 Patch- und Änderungsmanagement                                                                 | Dependabot, wöchentlicher Nachscan, Patch-Releases                                                      |
| SYS.1.6.A6 / A12 Container-Images aus vertrauenswürdigen Quellen, Verteilung                             | Basis-Image per Digest, eigenes Image in GHCR mit Provenance                                            |
| APP.6 Allgemeine Software (Beschaffung, Inventar)                                                        | SBOM je Release, Lizenzhinweise in `THIRD_PARTY.md`                                                     |
| CON.2 Datenschutz, CON.6 Löschen                                                                         | [Datenschutzhinweis](04-datenschutz.md), Gerät löschen, Löschfristen für Geräte, Verlauf und Ereignisse |
| APP.3.1.A14 / CON.8 Schutz gespeicherter Zugangsdaten                                                    | Embed-Tokens nur als Hash, Gotify-Token im Header                                                       |
| OPS.1.1.5 Protokollierung                                                                                | Login-Erfolg/-Fehlschlag mit IP im Log                                                                  |

## 4. Bekannte Restrisiken

| Risiko                                               | Bewertung / geplante Maßnahme                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| ---------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Embed-Token in der URL                               | Nötig, damit ein iframe ohne Login funktioniert. `no-referrer` verhindert den Abfluss über den Referer; im Zugriffslog wird es geschwärzt (S-12); Tokens laufen ab und sind nur lesend. In der DB liegt nur der Hash (2.12)                                                                                                                                                                                                                                                                                           |
| TR-064 HTTPS→HTTP-Fallback (S-2, Entscheidung E-3=C) | Bei jedem TLS-Fehler fällt der TR-064-Abruf (Hosts/WAN/Mesh) auf Klartext-HTTP zurück und loggt **WARN je Lauf mit Port-Hinweis 49443**. Digest-Anmeldedaten gehen dann unverschlüsselt durchs LAN. Das Restrisiko trägt, wer den Downgrade aktiv nutzt (z. B. Port 49000 statt 49443, oder ein Angreifer, der TLS blockiert). Empfehlung: HTTPS auf 49443 mit `NETZ_TR064_INSECURE_TLS=true` (nur eigenes LAN). E-3=C (Kais Wahl, abweichend von Empfehlung B): Fallback bleibt mit WARN je Lauf, kein Code-Eingriff |
| Öffentliche Endpunkte                                | `/api/health` liefert nur `{"status": "ok"}` (S-10); `/api/meta` (WAN-IP, Gateway, Version) braucht Login oder Token; `/docs`/`/openapi.json` sind abgeschaltet (D-3)                                                                                                                                                                                                                                                                                                                                                 |
| SNMPv2c ohne Verschlüsselung                         | Die Community geht im Klartext durchs Netz. Nur Read-only-Community verwenden, SNMPv3 ist nicht umgesetzt                                                                                                                                                                                                                                                                                                                                                                                                             |
| Sessions nur im Speicher                             | Bewusst: Neustart meldet alle ab, keine Session-Daten auf der Platte                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Scanner ohne `no-new-privileges`                     | Nötig für ping; Bounding-Set auf `NET_RAW` begrenzt                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `style-src 'unsafe-inline'` in der CSP               | Nötig für Cytoscape; Styles können kein JavaScript ausführen                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Paket in GHCR privat                                 | Solange das Repository privat ist; Pull nur mit Token (`read:packages`). Für eine Runtipi-App müsste das Paket öffentlich werden                                                                                                                                                                                                                                                                                                                                                                                      |
| FRITZ!Box-Weboberfläche (experimentell, 2.20)        | Inoffizielle Schnittstelle mit Admin-nahem Recht; nur auf ausdrücklichen Schalter, nur lesend, Sitzung sofort abgemeldet. Über `http://` geht die SID im LAN im Klartext – Empfehlung: TR-064 per `https://…:49443`                                                                                                                                                                                                                                                                                                   |
| Fixlose Schwachstellen im Basis-Image                | Werden gemeldet, aber nicht als Gate gewertet (`--ignore-unfixed`); Abhilfe über Dependabot-Digest-Updates                                                                                                                                                                                                                                                                                                                                                                                                            |

## 5. Sicherheitslücken melden

Bitte keine öffentlichen Issues für Sicherheitslücken. Meldung direkt an den Maintainer
(GitHub: @KaiDeWitzka), siehe [SECURITY.md](../SECURITY.md).
