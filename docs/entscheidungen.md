# Entscheidungsvermerke der Produktionsreife-Kampagne (W7/W8)

Vermerke zu Befunden, die bewusst **nicht** im Code umgesetzt werden (UEBERGABE Abschnitt 7.7,
Q-13/Q-12/Q-16). Verhalten aendert sich dadurch nicht.

## Q-13 – Benennung (Kategorien, Logger, Präfix) bleibt, wie sie ist

- **Fakt:** Kategorien (`Router`, `Drucker`, `Mobilgerät`, …) sind gespeicherte deutsche
  Anzeigetexte in `devices.category`; eine Umbenennung oder Umstellung auf sprachneutrale IDs
  verlangt eine Datenmigration plus Änderungen an API, UI und allen sechs Handbüchern.
  Logger heißen teils `fox_netmap.*`, teils `netmap.*`; das Env-Präfix ist `NETZ_`.
- **Entscheidung (W7):** In dieser Kampagne nur dokumentieren. Sprachneutrale Kategorie-IDs mit
  Übersetzungsetiketten sind eine eigene Kampagne (Datenmigration + UI + Doku), kein Nebenprodukt
  der Produktionsreife.
- **Konvention für neuen Code:** neue Module/Funktionen auf Englisch, neue Log-Namen unter
  `fox_netmap.*`, neue Env-Variablen mit `NETZ_`-Präfix.

## Q-12 – `/api/rooms` bleibt vorerst erhalten

- **Fakt:** Von 26 API-Routen hat nur `/api/rooms` keinen Bezug in `app/static` (das Frontend
  nutzt Räume nur als Filter-Query und PATCH-Feld). `/api/health` dient dem Docker-HEALTHCHECK.
- **Entscheidung (W7):** Route bleibt (API-Stabilität für externe Nutzer); sie ist in
  `tests/test_routes_inventory.py::test_no_unreferenced_routes` als bewusst gehalten
  (KEEP-Liste) dokumentiert. Ersatz durch eine Raumliste im Frontend bzw. Entfernung ist für
  eine kommende größere Version vorgesehen.

## Q-16 – Doppelpfade `subnet`/`subnets` und `fritz_url`/`fritz_urls`

- **Wahrheitsquelle (Dokumentation):** Umgebung ist der Startwert, die Datenbank ist die
  Laufzeitüberschreibung (`effective_settings` in `app/config.py`).
- **Umgesetzt in W7:** Datenbank-Altzeilen `subnet`/`fritz_url` werden beim Start automatisch
  auf die kanonischen `subnets`/`fritz_urls` migriert und gelöscht
  (`db._migrate_setting_aliases`, Test `test_settings_schema.py::test_legacy_alias_migrated`).
- **Noch offen (bewusst):** die Env-Aliase `NETZ_SUBNET` und `NETZ_FRITZ_URL` bleiben als
  deprecated kompatibel (`Settings.subnet`/`fritz_url` in `app/config.py`); sie werden in einer
  größeren Version zusammen mit der Datenmigration entfernt.
- **Nachtrag 2026-11-30 (Kai, TR-064-Fehler):** `fritz_url` ist **kein** Alias mehr. Die
  Oberfläche hat weiterhin das Feld „TR-064 Hauptgerät“, das in `fritz_url` speichert, und der
  Scanner fragt es zuerst ab. Die Migration verschob es bei jedem Start nach `fritz_urls`; nach dem
  nächsten Speichern stand es doppelt da und die FRITZ!Box wurde doppelt abgefragt. Jetzt: nur
  `subnet` → `subnets` wird migriert, `fritz_url` bleibt; `init_db` entfernt doppelte Einträge in
  `fritz_urls` (auch solche gleich `fritz_url`), der Scanner fragt jeden Host nur einmal ab. Tests:
  `tests/test_tr064_settings.py`, `tests/test_settings_schema.py::test_legacy_alias_migrated`.

## D-3 – `/docs` und `/openapi.json` werden abgeschaltet (W8)

- **Fakt:** FastAPI registriert `/docs` und `/openapi.json` standardmäßig — hinter dem Login
  geschützt, aber bei `NETZ_AUTH_ENABLED=false` öffentlich erreichbar.
- **Entscheidung (W8):** `docs_url=None, openapi_url=None` in `app/web.py::create_app`. Die Doku
  liegt versioniert im Repo unter `docs/`; eine automatisch generierte API-Doku ohne Review ist
  kein Mehrwert. Nachweis: `tests/test_docs.py::test_docs_url_disabled`.

## E-8 – Containerlandschaft-Scan über die Docker Engine API, read-only (Backlog #112 #12)

- **Fakt:** Container sind ohne Engine-API nicht zuverlässig erkennbar: Port 2375/2376 zeigt nur
  den Docker-Host, nicht die Container. Bridge-Scans (172.16.0.0/12) finden Container-IPs nur im
  selben L2-Segment. Der Docker-Socket (`/var/run/docker.sock`) im Scanner-Container wäre
  root-äquivalent am Host und wird **nicht** gemountet.
- **Entscheidung:** Scan über die Engine-API (2376/TLS bevorzugt, 2375 fallback), ausschließlich
  read-only Endpunkte (`/version`, `/info`, `/containers/json?all=1`, `/networks`), optional
  `Authorization: Bearer` via `NETZ_DOCKER_TOKEN` (secret, nie geloggt). Hosts entweder explizit
  (`NETZ_DOCKER_HOSTS`) oder auto-detektiert über offene Ports 2375/2376 im Port-Scan.
  `NETZ_DOCKER_ENABLED` default **aus** (API ist root-äquivalent am Host; Doku-Warnung in
  `docs/03-sicherheit.md`). Container werden als Geräte mit synthetischer MAC `ip:<ip>`,
  Kategorie `Container`, „verbunden mit" = Docker-Host. Host-Network-Container werden übersprungen.
- **Später:** Proxmox VE über eigene API (Backlog #13), Kubernetes als eigener Punkt (Backlog #15).

## E-9 – Proxmox VE über die REST-API, read-only, API-Token statt Passwort (Backlog #112 #13)

- **Fakt:** VMs und Container (CTs) auf Proxmox VE sind per ARP/Port-Scan nicht zuverlässig von anderen Geräten
  unterscheidbar; die PVE-API liefert dagegen verlässliche Namen, VMIDs, MAC-Adressen und Typen. Ein PVE-API-Token
  kann admin-äquivalent sein; Passwörter sollen nicht gespeichert werden (Grundschutz/DSGVO: minimale Credentials,
  keine Klartext-Passwörter in der DB).
- **Entscheidung:** Anbindung über die PVE-REST-API (`https://host:8006/api2/json`), ausschließlich read-only GETs
  (`nodes`, `nodes/{n}/qemu`, `nodes/{n}/lxc`, `nodes/{n}/{qemu|lxc}/{vmid}/config` fuer MAC/IP aus `net0`,
  `nodes/{n}/qemu/{vmid}/agent/network-get-interfaces` fuer die IP via QEMU-Guest-Agent, Fallback ARP-Tabelle;
  seit W39 auch `nodes/{n}/lxc/{vmid}/interfaces`, Cloud-Init `ipconfigN` und `cluster/sdn/ipams/pve/status`;
  SDN: `cluster/sdn/vnets` + `cluster/sdn/vnets/{vnet}/subnets` (Subnetz-CIDRs inkl. Gateway/SNAT - Rolle braucht
  ggf. zusaetzlich `SDN.Audit`; ohne SDN-Rechte fail-safe mit warn_once),
  Authentifizierung per API-Token im `PVEAPIToken`-Header.
  Neue Einstellungen in einem eigenen Abschnitt "Proxmox VE": `NETZ_PVE_ENABLED` (default **aus**), `NETZ_PVE_URLS`
  (kommagetrennt, Default-Port 8006), `NETZ_PVE_USER` (`user@realm`), `NETZ_PVE_TOKEN_ID` (`user@realm!name`),
  `NETZ_PVE_TOKEN_SECRET` (Secret, nie geloggt, in der UI write-only), `NETZ_PVE_INSECURE_TLS` (WARN beim Scan,
  MITM-Risiko). Validierung in `app/validation.py::validate_patch` inkl. Querfeldprüfung gegen den Ist-Zustand
  (aktiv nur mit kompletter Konfiguration); URLs mit `user:pass@` werden abgelehnt (S-8). Doku:
  `docs/03-sicherheit.md` §2.19. Scanner-Stage umgesetzt: `app/scanner/pve.py` (Stage 5c nach Docker), VMs/CTs als Geräte mit MAC aus der
  Config (sonst synthetischer Schlüssel `pve:<node>:<vmid>`), CT = Kategorie `Container`, VM = `Server/NAS`, Status
  aus der PVE-API (running/stopped), Anbindung an den PVE-Host; alle NICs (`net0..net31`) plus cores/memory/ostype
  pro Gast im Detail; SDN-Subnetze landen zusaetzlich als Scan-Subnetze (wie Docker-Bridge-Subnetze); 17 Tests in
  `tests/test_pve.py`.
- **Später:** Kubernetes (Backlog #15), verschachtelte Container-Ansicht (#16), Docker-Bridge-Fallback (#17).

## E-10 – MAC-Konflikte ARP vs TR-064: arping statt ARP-Cache löschen (Kai, 2026-11-30)

- **Anlass:** Log "MAC-Konflikt bei <ip>: ARP … vs TR-064 … -> ARP gewinnt", obwohl der ARP-Eintrag
  veraltet war. Linux hält `STALE`-Einträge lange (`gc_thresh1`), `/proc/net/arp` zeigt den Zustand
  nicht, und die Tabelle wurde vor dem Ping-Sweep gelesen.
- **Verworfen:** ARP-Eintrag löschen (`ip neigh del`) und neu pingen. Braucht `NET_ADMIN` (seit v1.5.0
  bewusst entfernt) und ändert im `network_mode: host` den ARP-Cache des Docker-Hosts.
- **Entscheidung:** ARP per `ip -4 neigh` mit Zustand, erst nach dem Sweep gelesen. Reihenfolge im
  Konflikt: inaktiver TR-064-Eintrag verliert; `arping -b` (nur `NET_RAW` per Datei-Capability wie
  ping, nur für Konflikt-IPs, höchstens 16 pro Scan, nur direkt erreichbare Ziele) entscheidet; MAC nur
  aus der Historie verliert; ARP `STALE`/`DELAY`/`PROBE` verliert gegen aktives TR-064; sonst ARP mit
  WARN. Antworten beide MACs → WARN „IP-Konflikt“. Tests: `tests/test_arp_konflikt.py`,
  `tests/test_compose.py::test_dockerfile_arping_with_net_raw_capability`.

## E-11 – Eine Kennung = eine aktive Sitzung (Port fox_orgtool D-71/W27, PR #89; Kai, 2026-12-04)

- **Fakt:** Bisher konnte dieselbe Kennung beliebig viele parallele Sessions haben (jede Anmeldung bekam ein eigenes Cookie) — geteilte Kennung = alle haben gleichzeitig vollen Zugriff.
- **Entscheidung:** Wie fox_orgtool W27/D-71 (`create_session` beendet alle bisherigen Sessions derselben Kennung, neuere gewinnt). Sessions anderer Kennungen und Embed-Tokens bleiben unberührt. Nachweis: `tests/test_login_race.py` (+2: alte Session derselben Kennung → 401 nach Re-Login; andere Kennung bleibt gültig).

## E-12 – Ping/TCP schlägt TR-064 Active=0; Default-Namen verlieren gegen PTR/mDNS (W19; Kai, 2026-12-05)

- **Fakt:** In der FRITZ!Box hatte ein NAS einen eigenen Namen (z. B. „HeimNAS“), netmap zeigte `PC-<IP>` und
  offline — TR-064-Hostliste liefert den gemeldeten Namen (`PC-<IP>`) und `Active=0` (Standby), obwohl das
  Gerät auf Ping antwortete.
- **Entscheidung:** Lokaler Ping/TCP-Treffer → online (Active=0 nur bei reinen TR-064-/ARP-Einrägen ohne Ping);
  Default-Namen `PC-<IP>` werden durch PTR/mDNS ersetzt. Nachweis: `tests/test_w19_names_status.py` (7 Tests).
- **Nachtrag W26 (Kai, 2026-12-12):** Auch `PC-<MAC>` (z. B. `PC-AA-00-00-00-00-47`, die Box bildet ihn aus der
  MAC, wenn per DHCP kein Name kommt) gilt als Platzhalter. Weil der DNS der FRITZ!Box diese Namen auch als PTR
  liefert, fragt `names.resolve_all` bei einem Platzhalter-PTR zusätzlich mDNS; ein Platzhalter ersetzt nie einen
  anderen. Nachweis: `tests/test_w26_pc_mac_names.py`.

## D-4 – Barrierefreiheits-Doku für fox_netmap und fox_orgtool (2026-12-24, Kai: „eigenes Dokument, auch prüfen und ggf. verfassen“)

- **Verhalten:** eigenes Dokument je Repo (`docs/08-barrierefreiheit.md`/`.en.md` hier, `docs/12-barrierefreiheit.*` in fox_orgtool); Rechtsstand online geprüft (BITV 2.0 → EN 301 549 V3.2.1 → WCAG 2.1 AA verbindlich; EN 301 549 V4.1.1 mit WCAG 2.2 ab Sep 2026, Amtsblatt expected Dez 2026)
- **Umsetzungsstand netmap:** Anforderung 15 in 01-anforderungen.md; test_a11y_css.py (7 Tests), ARIA/Skip-Link/Tastatur in app/static/index.html; offen: Screenreader-Test, BITV-Erklärung/Feedback-Mechanismus
