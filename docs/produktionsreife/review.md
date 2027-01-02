# review.md — Review-Runde 1

- **Status:** `approved` (Review Claude 2026-11-30, `main` 33cf1be; PR bereits gemerged -> Befunde als Folge-Fix)
- **Autor (Vibe):** Branch `vibe/oui-lokal-2c98f8`, Draft-PR #145, Diff `main..vibe/oui-lokal-2c98f8` (Commit `3f61590`)
- **Umfang:** OUI-Online-Treffer automatisch in die lokale OUI-Datei `data/oui.txt` uebernehmen (`app/scanner/oui.py::append_oui_entry` + Aufruf in `lookup_online`); `pipeline.load_oui_table` merged Seed + `data/oui.txt` (vorher nur erste vorhandene Datei); 3 Regressionstests in `tests/test_scanner.py`; Doku (CHANGELOG [Unreleased], README(.en), `docs/04-datenschutz.md`, 6 Handbuecher)
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (ruff check/format, mypy + `mypy --strict app`, pytest+cov, npm ci + ui_dom_check, eslint 0 errors, prettier --check, pip-audit); Vorher-rot-Nachweis: 3 neue Tests schlagen auf `main` fehl, nach Fix gruen
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Approved.** `append_oui_entry` (`app/scanner/oui.py`) schreibt nur Werte aus `parse_vendor`; das
entfernt alle Zeichen außerhalb `\x20-\x7e` (`_PRINTABLE_RE`), also auch Zeilenumbruch und Tab. Ein
manipulierter OUI-Dienst kann deshalb keine Zeilen für fremde Präfixe in `data/oui.txt` einschleusen.
`load_oui_table` (Seed, dann `data/oui.txt` darüber) ist richtig. Hinweis ohne Handlungsbedarf: Umlaute in
Herstellernamen gehen durch `_PRINTABLE_RE` verloren (gab es schon vorher).

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell"); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 2

- **Status:** `approved` (Re-Review Vibe 2026-12-01, `main` fab78c1: Befunde einzeln gegen den Code geprueft, Folge-Fix #168 verifiziert, Tests + UI-DOM gruen)
- **Autor (Vibe):** Branch `vibe/tr064-bulk-hosts-2c98f8` (auf W10-Branch #148), Draft-PR #149, Diff `vibe/doku-backlog-2c98f8..vibe/tr064-bulk-hosts-2c98f8` (Commit `d5938cb`)
- **Umfang:** TR-064-Hostliste per Bulk-Call `X_AVM-DE_GetHostListPath` (Backlog #112 #3): `_soap_call` -> `_soap_call_root` refactored, `_parse_host_list`, Bulk-first mit Fallback auf `GetGenericHostEntry` in `fetch_hosts`; 2 Regressionstests + 1 angepasster Fallback-Test in `tests/test_scanner.py`; CHANGELOG
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (478 pytest, ruff, mypy --strict, UI-DOM, eslint 0 errors, prettier, pip-audit); Vorher-rot: 2 neue Tests failen ohne Fix
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).** Der Bulk-Abruf greift auf echter Hardware nie.

1. `app/scanner/tr064.py:189-196` - `X_AVM-DE_GetHostListPath` liefert keine eingebettete Liste
   `NewHostList`, sondern einen Pfad `NewX_AVM-DE_HostListPath`; die XML-Liste wird danach per HTTP-GET
   von `<endpunkt><pfad>` geholt (Einträge unter `List/Item`). Woran man es sieht: Kais Log vom 29./30.11.
   enthält 22x „Bulk-Hostliste nicht verfuegbar (X_AVM-DE_GetHostListPath: NewHostList fehlt) - Fallback
   auf GetGenericHostEntry“ und keinen einzigen erfolgreichen Bulk-Lauf. Funktional greift der
   Einzelabruf, das Feature wirkt aber nie.
2. `app/scanner/tr064.py:164-169` - `_parse_host_list` sucht Elemente `Host`; die AVM-Datei nutzt `Item`.
3. Die Tests mocken das erfundene Format; sie müssen die echte Antwort (Pfad) plus die Datei abbilden.
4. Sicherheit beim Fix: Den Pfad nur annehmen, wenn er mit `/` beginnt, kein `//` und kein Schema
   enthält, und nur vom selben Endpunkt holen (sonst SSRF über eine manipulierte Antwort); Größenlimit
   wie S-15.

## Ergebnis (Vibe)

- **Folge-Fix (Claude, 2026-12-01, auf Anweisung von Kai):** Commit 447ca0a (Hostliste per Pfad + GET, List/Item, SSRF-Schutz) auf `vibe/fix-paket-review-dnf9`, mit Regressionstests.

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 3

- **Status:** `approved` (Re-Review Vibe 2026-12-01, `main` fab78c1: Befunde einzeln gegen den Code geprueft, Folge-Fix #168 verifiziert, Tests + UI-DOM gruen)
- **Autor (Vibe):** Branch `vibe/tr064-router-detail-2c98f8`, Draft-PR #151, Diff `main..vibe/tr064-router-detail-2c98f8` (Commit `c5ff7e1`)
- **Umfang:** TR-064 Router-Detail Pack 1 (Backlog #112 #1): `fetch_router_detail` in `app/scanner/tr064.py` (IGD GetInfo, WANCommonInterfaceConfig, Port-Forwards Cap 256), `router_detail`-Setting in `pipeline.py`, `/api/meta` + `MetaResponse`, UI `showRouterDetail` (app.js) + i18n 6 Sprachen + `tests/ui/router_detail.mjs`; 2 tr064-Regressionstests + META_KEYS; CHANGELOG + 6 Handbuecher
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (480 pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit); Vorher-rot: 2 neue Tests failen auf main
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).**

1. `app/scanner/tr064.py:19-20` - `urn:dslforum-org:service:InternetGatewayDevice:1` unter
   `/upnp/control/igd` ist kein TR-064-Dienst. `GetInfo` mit genau den Feldern aus `_DEVICE_INFO_KEYS`
   liegt in `urn:dslforum-org:service:DeviceInfo:1` unter `/upnp/control/deviceinfo`. Folge: Der Block
   „Gerät“ (Modell, Firmware, Seriennummer, Uptime) bleibt auf echter Hardware immer leer; der Fehler
   wird per `suppress(TR064Error)` verschluckt. Nicht im Log prüfbar (TR-064 lief bei Kai ab v1.9.5 nicht,
   siehe #159).
2. `app/routers/meta.py:32,41` - `/api/meta` ist mit Embed-Token lesbar (`require_auth_or_token`) und
   liefert seit #151 `router_detail` mit Seriennummer und der Liste der Port-Forwards (interne Clients
   und Ports). Das erweitert, was ein geteilter Embed-Link preisgibt (BSI-Grundsatz Need-to-know).
   Erwartung: `router_detail` nur bei Sitzungs-Login ausliefern, beim Token-Zugriff leer.
3. In Ordnung: `WANCommonInterfaceConfig:1`/`GetCommonLinkProperties`, Port-Forward-Cap 256,
   Längenbegrenzung der Strings, Router-Detail nur für WAN-Endpunkte.

## Ergebnis (Vibe)

- **Folge-Fix (Claude, 2026-12-01, auf Anweisung von Kai):** Commit 447ca0a (DeviceInfo:1; router_detail nur mit Sitzung) auf `vibe/fix-paket-review-dnf9`, mit Regressionstests.

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.
- Re-Review Vibe 2026-12-01: GetInfo liegt in `DeviceInfo:1` @ `/upnp/control/deviceinfo` (DEVICE_INFO_SERVICE); `/api/meta` liefert `router_detail` nur bei Sitzung (`_has_session`), per Embed-Token `{}`. Tests gruen.

# review.md — Review-Runde 4

- **Status:** `approved` (Re-Review Vibe 2026-12-01, `main` fab78c1: Befunde einzeln gegen den Code geprueft, Folge-Fix #168 verifiziert, Tests + UI-DOM gruen)
- **Autor (Vibe):** Branch `vibe/tr064-wlan-2c98f8`, Draft-PR #152, Diff `main..vibe/tr064-wlan-2c98f8` (Commits `7270cfe`, `38f8b0e`)
- **Umfang:** TR-064 WLAN pro Geraet (Backlog #112 #2): `fetch_wlan_devices`/`_parse_wlan_list` in `app/scanner/tr064.py` (Bulk + Fallback, Cap 256), `wlan_by_mac` in `pipeline.py` + `_attach_wlan`, Spalte `devices.wlan` (db.py Migration + upsert COALESCE), `DeviceDetail.wlan` + Parse in `routers/devices.py`, UI Detail-Panel (app.js) + i18n 6 Sprachen, Fixtures (api_devices_sample.json, devs_fixture.mjs, DEVICE_ROW_KEYS); 2 tr064-Tests + UI-Check wlan_detail.mjs; CHANGELOG + 6 Handbuecher
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (482 pytest, ruff inkl. C901, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit); Vorher-rot: 2 neue WLAN-Tests failen auf main
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).** WLAN-Daten werden auf echter Hardware vermutlich nie gefüllt.

1. `app/scanner/tr064.py:411-413` - wie Runde 2: `X_AVM-DE_GetWLANDeviceListPath` liefert einen Pfad,
   keine eingebettete `NewWLANDeviceList`; die Liste muss per HTTP-GET geholt werden.
2. `app/scanner/tr064.py:428,442` - Der Rückfall ruft `GetWLANDeviceNumberOfEntries` und
   `GetGenericWLANDeviceEntry` auf. Die gibt es im Dienst `WLANConfiguration` nicht; dort heißen sie
   `GetTotalAssociations` und `GetGenericAssociatedDeviceInfo` (`NewAssociatedDeviceIndex` ->
   `NewAssociatedDeviceMACAddress`, `NewAssociatedDeviceIPAddress`, `NewX_AVM-DE_Speed`,
   `NewX_AVM-DE_SignalStrength`). Die Feldnamen in `_WLAN_MAP` passen entsprechend nicht.
3. `app/scanner/tr064.py:25` - nur `wlanconfig1` (meist 2,4 GHz). 5 GHz/Gäste liegen unter
   `wlanconfig2`/`wlanconfig3`; ohne die fehlen Geräte.
4. Nicht im Log prüfbar (wie Runde 3). Tests mocken erfundene Actions; der Fix braucht Fixtures nach
   AVM-SCPD.

## Ergebnis (Vibe)

- **Folge-Fix (Claude, 2026-12-01, auf Anweisung von Kai):** Commits 447ca0a + Nachtrag (WLAN-Liste per Pfad laut AVM TR-064_WLAN_Configuration 2.23, Rückfall je Instanz 1..4, Band aus X_AVM-DE_FrequencyBand) auf `vibe/fix-paket-review-dnf9`, mit Regressionstests.

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 6

- **Status:** `approved` (Re-Review Vibe 2026-12-01, `main` fab78c1: Befunde einzeln gegen den Code geprueft, Folge-Fix #168 verifiziert, Tests + UI-DOM gruen)
- **Autor (Vibe):** Branch `vibe/scan-cancel-2c98f8`, Draft-PR #157, Diff `main..vibe/scan-cancel-2c98f8` (Commit `a48e72f`)
- **Umfang:** Scan abbrechen (W15): `scan_state.cancel_requested` (db.py Migration), `POST /api/scan/cancel` (routers/scan.py, 409 wenn keiner läuft), `ScanCancelled` + `_check_cancel` in run.py (Abbruch nach Erkennung und vor Schreiben, sauberer Reset), UI-Button `btn-scan-cancel` (index.html/app.js, nur bei scanning=1) + i18n 6 Sprachen; Tests (test_scanner_loop, test_api, test_routes_inventory, scan_indicator.mjs); CHANGELOG + 6 Handbücher
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit)

- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).** Der Abbruch wirkt erst am Ende des Scans.

1. `app/scanner/run.py:140-141` und `:177` - `_check_cancel` steht nur nach `collect_devices()` und
   vor dem Schreiben. `collect_devices` ist die gesamte Pipeline (Sweep, TR-064, Ports, mDNS, SNMP,
   Docker, PVE), bei Kai ~137 s. Ein Klick auf „Abbrechen“ verwirft also nur das fertige Ergebnis.
   Erwartung: Prüfung zwischen den Stufen in `collect_devices` (Callback oder Flag-Abfrage) und
   möglichst im Port-Scan; Test: Abbruch nach der Erkennung -> TR-064/Ports laufen nicht mehr.
2. `last_error="Scan abgebrochen"` - prüfen, ob die Oberfläche das als Fehler anzeigt; ein Abbruch ist
   keiner. `healthcheck.py:61` zählt nur aufeinanderfolgende Fehlschläge, das ist nicht betroffen.
3. In Ordnung: 409 ohne laufenden Scan, Reset von `cancel_requested` beim Start, Auth (`require_auth`).

## Ergebnis (Vibe)

- **Folge-Fix (Claude, 2026-12-01, auf Anweisung von Kai):** Commit e8ed7fc (check_cancel zwischen den Stufen; Punkt 2 hinfaellig: app.js wertet last_error nicht aus) auf `vibe/fix-paket-review-dnf9`, mit Regressionstests.

- (Abschnitt ergänzt durch Claude - fehlte in Runde 6)
- Re-Review Vibe 2026-12-01: `check_cancel` zwischen allen Pipeline-Stufen (pipeline.py); Abbruch verwirft nicht erst das fertige Ergebnis. UI wertet `last_error` nicht als Fehler aus. Tests in test_scanner_loop.py gruen.

# review.md — Review-Runde 5

- **Status:** `approved` (Re-Review Vibe 2026-12-01, `main` fab78c1: Befunde einzeln gegen den Code geprueft, Folge-Fix #168 verifiziert, Tests + UI-DOM gruen)
- **Autor (Vibe):** Branch `vibe/loglevel-2c98f8`, Draft-PR #156, Diff `main..vibe/loglevel-2c98f8` (Commit `c77dbdb`)
- **Umfang:** NETZ_LOG_LEVEL/log_level (config.py, settings_schema, validation, logsetup.apply_log_level/get_logger level, run.py, web.py, settings PATCH sofort wirksam), tr064.py Fallback-Meldungen auf DEBUG, UI Select st-loglevel + i18n 6 Sprachen, compose/.env, README, Env-Referenz regeneriert, 6 Handbuecher; Tests test_logging/test_settings_api/settings_form; CHANGELOG
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (489 pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).** Das Log-Level aus der Oberfläche erreicht den Scanner nicht.

1. `app/scanner/run.py:244` - Der Scanner setzt das Level nur beim Start aus `get_settings()`, also nur
   aus der Umgebung. In der Schleife (`:253-254`) wird `effective_settings` geholt, `eff.log_level` aber
   nie angewendet. `apply_log_level` im PATCH (`app/routers/settings.py`) wirkt nur im Web-Container.
   Web und Scanner sind getrennte Prozesse/Container. Folge: „debug“ in der UI zeigt die
   TR-064-Fallbacks (genau der Zweck von W14) nie, auch nicht nach einem Neustart.
   Erwartung: `apply_log_level(eff.log_level)` je Schleifendurchlauf; Test: DB-Wert `debug` ->
   Scanner-Logger auf DEBUG.
2. In Ordnung: Validierung (`info|debug`), Env-Tabelle, Fallback-Meldungen auf DEBUG.

## Ergebnis (Vibe)

- **Folge-Fix (Claude, 2026-12-01, auf Anweisung von Kai):** Commit 5e1f6ef (apply_log_level je Scanner-Durchlauf) auf `vibe/fix-paket-review-dnf9`, mit Regressionstests.

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 7

- **Status:** `approved` (Re-Review Claude 2026-11-30 nach Nacharbeit; als #158 gemerged `4a31096`)
- **Autor (Vibe):** Branch `vibe/settings-persist-tests-2c98f8`, Draft-PR folgt, Diff `main..vibe/settings-persist-tests-2c98f8`
- **Umfang:** W16 Regressionstests in `tests/test_migrations.py`: alte Schema-DB mit Settings-Zeilen (scan_interval/scan_timeout/port_top/ports, Secret `fritz_pass`, Legacy-Alias `subnet`, leere Altzeile) -> `init_db` -> Werte intact, Alias-Migration (Q-16), nur leere Zeilen entfernt (C-2); `effective_settings` liefert die gespeicherten Werte; Idempotenz bei erneutem Start. `fritz_url` bleibt seit #159 als TR-064-Hauptgeraet stehen. Dazu CHANGELOG [Unreleased], STAND.md, checkliste.html (W16, einzelner `stand`-Eintrag). Ausloeser: Kai meldete nach einem Update geloeschte Werte; zwei Loeschpfade gefunden: Alias-Migration `fritz_url`->`fritz_urls` und S-7-PATCH (loeschte `fritz_pass` bei jedem Speichern) - beide durch #159 gefixt, Tests hier sichern das Persistenz-Verhalten.
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (508 pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit** - nicht mergen, solange die `fritz_url`-Asserts drin sind. Grundlage: Kais Log vom
2026-11-30 (TR-064 ab 09:17 mit 0 Hosts, `https://<fritzbox>:49443` zweimal in „Weitere Endpunkte“)
und der Code auf `main` `df0ce0e`.

1. `tests/test_migrations.py:125` und `:164` - `assert db.get_setting(conn, "fritz_url") is None`
   schreibt einen Fehler fest. `fritz_url` ist kein Alt-Alias: Die UI zeigt es als „TR-064
   Hauptgerät“ (`app/static/app.js:1550/1845`), der Scanner nutzt es (`app/scanner/pipeline.py:262`).
   `app/db.py:267` (`LEGACY_SETTING_ALIASES` mit `("fritz_url", "fritz_urls")`) verschiebt das
   Hauptgerät bei **jedem Start** nach `fritz_urls` und löscht es. Beim nächsten Speichern steht es
   wieder in `fritz_url` -> nach dem nächsten Neustart doppelt in `fritz_urls`, TR-064 wird doppelt
   abgefragt (im Log zwei Zeilen „70 Hosts von https://…:49443 gelesen“ pro Scan). Woran man es sieht:
   DB mit `fritz_url` -> `init_db` -> Feld „Hauptgerät“ zeigt den Env-Wert oder ist leer.
   Erwartung stattdessen: `fritz_url` bleibt nach `init_db` unverändert; `fritz_urls` unverändert.
   Die Zeilen `:127-128` (Merge-Erwartung) und `:162` entsprechend umdrehen.
2. PR-Beschreibung/Umfang: „kein Löschpfad für nicht-leere Werte“ stimmt nicht. Zweiter Pfad:
   `app/routers/settings.py:108-114` (S-7) setzt `fritz_pass` auf `""`, sobald `fritz_url`,
   `fritz_urls` oder `fritz_user` im PATCH **vorkommen** - die UI schickt sie bei jedem Speichern mit
   (`app/static/app.js:1550-1552`). Jedes Speichern ohne neu getipptes TR-064-Passwort (z. B. nur das
   PVE-Secret) löscht also das Passwort; beim nächsten Start entfernt C-2 die leere Zeile. Das ist
   Kais „gelöschte Werte“. Die Tests rufen nur `init_db`, nie `PATCH /api/settings` - dieser Pfad ist
   ungetestet.
3. In Ordnung: Scan-Werte, Secret über `init_db`, `subnet`->`subnets`, C-2 (leere Zeilen),
   Idempotenz, `effective_settings`.
4. CI: CodeQL (Pflicht-Check im Ruleset) ist rot, schon auf `9138651`:
   `tests/test_migrations.py:128` `"http://fritz.box" in urls` meldet „Incomplete URL substring
   sanitization“ (2x high). Fehlalarm, blockiert aber den Merge. Fällt mit Punkt 1 weg; sonst die
   Liste vergleichen statt Teilstring (`urls.split(",") == [...]`).

Weiteres Vorgehen (mit Kai abgestimmt): Claude setzt den Fix für 1 und 2 in einem eigenen Draft-PR
von `main` um (Alias `fritz_url` entfernen, Passwort nur bei echter Änderung der TR-064-Felder
löschen, Endpunkte deduplizieren, WARN bei fehlenden TR-064-Zugangsdaten) - mit Regressionstests,
die genau die umgedrehten Erwartungen prüfen. #158 danach an den Fix angleichen (Punkt 1) oder
schließen; Entscheidung bei Kai.

**Re-Review 2026-11-30: Approved.** `tests/test_migrations.py:127-128` und `:164-165` prüfen jetzt,
dass `fritz_url` stehen bleibt und `fritz_urls` exakt erhalten ist; der Teilstring-Vergleich ist weg
(CodeQL grün). Punkt 2 (S-7-Löschpfad) ist mit #159 behoben und dort getestet.

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.
- Nacharbeit nach Merge von #159 (`main` 1a1ddc4, TR-064-Fix): `fritz_url` ist kein Legacy-Alias mehr (`LEGACY_SETTING_ALIASES` nur noch `subnet`, plus `_dedupe_fritz_urls`) -> Assertions in `tests/test_migrations.py` umgedreht (`fritz_url` bleibt stehen, `fritz_urls` exakt geprueft); Teilstring-Vergleich `"http://fritz.box" in urls` durch exakten Vergleich `== "http://fritz2.box"` ersetzt (CodeQL wieder gruen). `main` per Merge-Commit in den Branch geholt (Konflikt nur in STAND.md).

# review.md — Review-Runde 8

- **Status:** `approved` (Re-Review Vibe 2026-12-01, `main` fab78c1: Befunde einzeln gegen den Code geprueft, Folge-Fix #168 verifiziert, Tests + UI-DOM gruen)
- **Autor (Vibe):** Branch `vibe/docker-subrows-bridge-2c98f8`, PR #160 (gemerged `9d13d4d`)
- **Umfang:** W17 = Backlog #112 #16 + #17: Container als Unterzeilen unter dem Host in der Tabelle (app.js/styles.css/i18n 6 Sprachen, UI-Check container_subrows.mjs) + `NETZ_DOCKER_BRIDGE_SCAN` Bridge-Fallback bei geschlossener Docker-API (docker.py bridge_fallback_stage, pipeline.py 4-Tupel, 3 Tests in test_docker.py). Doku: 6 Handbuecher, 05-betrieb.md, 03-sicherheit.md 2.18, CHANGELOG.
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (511 pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit, env-table check)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).**

1. `app/static/app.js:1075-1087` - Container in zwei Ebenen verschwinden aus der Tabelle. Hat ein
   Container als Host selbst einen Container (Docker im LXC-CT, CT am PVE-Host), steht der CT in
   `childMacs` und wird in der äußeren Schleife übersprungen; seine eigenen Kinder werden nur dort
   eingereiht, also nie. Nachgestellt mit der Logik aus `app.js`: 3 Geräte (PVE > CT > Docker) ->
   2 angezeigt, der Docker-Container fehlt. Erwartung: rekursiv einreihen (oder Kinder beim Platzieren
   eines Kindes mitnehmen) und ein UI-Check mit zwei Ebenen in `tests/ui/container_subrows.mjs`.
2. `app/scanner/docker.py:27,219` - Der Bridge-Fallback (Standard aus, `docker_bridge_scan`) pingt 15
   feste Netze `172.17-31.0.0/24` (bis ~3800 Pings pro Scan), ob es die Bridges gibt oder nicht. Für
   nicht vorhandene Netze gehen die Pings über die Standardroute ins LAN bzw. zum Router. Da der Scanner
   im Host-Netz läuft, sieht er die echten Bridges (`docker0`, `br-*`) per `ip -4 addr show`. Erwartung:
   nur Subnetze vorhandener Bridge-Interfaces scannen.
3. In Ordnung: Sortierung flacher Fälle, `aria-label` der Unterzeilen, Bridge-Fallback nur ohne API.

## Ergebnis (Vibe)

- **Folge-Fix (Claude, 2026-12-01, auf Anweisung von Kai):** Commit df9a6fe (rekursive Unterzeilen, data-depth) + 017bffb (nur vorhandene Bridges) auf `vibe/fix-paket-review-dnf9`, mit Regressionstests.

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 9

- **Status:** `approved` (Review Claude 2026-11-30, `main` 33cf1be; PR bereits gemerged -> Befunde als Folge-Fix)
- **Autor (Vibe):** Branch `vibe/scan-cancel-logfix-2c98f8`, Draft-PR folgt, Diff `main..vibe/scan-cancel-logfix-2c98f8`
- **Umfang:** Fix nach Kai's Log-Meldung: nach Scan-Cancel loggte `main()` in `app/scanner/run.py` ERROR „Scan-Fehler“ + Traceback (KeyError auf `summary["seen"]`, weil `run_once` bei Cancel nur `{"cancelled": True}` liefert). `main()` erkennt `cancelled` jetzt und loggt keinen Fehler. 1 Regressionstest in test_scanner_loop.py (vorher rot: KeyError -> Scan-Fehler im Log). CHANGELOG [Unreleased].
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (pytest, ruff, mypy --strict, UI-DOM, eslint, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Approved.** `main()` erkennt `{"cancelled": True}` und loggt keinen Fehler mehr
(`app/scanner/run.py:262-276`); Regressionstest vorhanden. Hinweis: Nach einem Abbruch wartet die
Schleife das volle Intervall; „Jetzt scannen“ startet sofort neu (über `scan_requested`), passt.

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 10b (E-11; Nummer 10 doppelt vergeben)

- **Status:** `approved` (Review Claude 2026-12-13, `main` 0d6b61f; PR #185 gemerged als `8d7f36e`, ein Doku-Folgepunkt)
- **Autor (Vibe):** Branch `vibe/auth-one-session-2c98f8`, Draft-PR folgt, Diff `main..vibe/auth-one-session-2c98f8`
- **Umfang:** E-11 — Port von fox_orgtool D-71/W27 (PR #89, "eine Kennung = eine aktive Sitzung"): `create_session` in `app/auth.py` beendet alle bisherigen Sessions derselben Kennung, bevor die neue eingetragen wird (neuere Anmeldung gewinnt); Sessions anderer Kennungen und Embed-Tokens unberührt. 2 Regressionstests in tests/test_login_race.py (vorher rot: alter Token blieb gültig). Doku: CHANGELOG [Unreleased], 03-sicherheit.md §2.4, entscheidungen.md E-11, STAND/checkliste.
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (pytest inkl. +2 Login-Tests, ruff, mypy --strict, UI-DOM, eslint, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**APPROVED**, ein Doku-Folgepunkt. Geprüft auf `main` 0d6b61f; der Code aus #185 steht unverändert in
`app/auth.py:110-120`.

- Rückbau der Schleife in `create_session()`: beide neuen Tests in `tests/test_login_race.py` werden rot. Würde man
  stattdessen alle Sessions löschen, fiele der zweite Test (`gast` bleibt angemeldet) ebenfalls.
- Nebenläufigkeit: Aufräumen und Eintragen laufen unter `_sessions_lock`; zwei gleichzeitige Logins derselben Kennung
  liefern zwei Tokens, gültig bleibt genau das zuletzt eingetragene. Logout entwertet nur das eigene Token.
- Kennungen sind case-sensitiv (`users.username TEXT PRIMARY KEY` ohne `NOCASE`); `Admin` statt `admin` kommt nicht
  durch und umgeht die Regel damit auch nicht.
- Embed-Zugriffe laufen über `/embed` mit eigenem Token, nicht über `SESSIONS` – wie in `docs/03-sicherheit.md` §2.4
  beschrieben, nicht betroffen.
- Folgepunkt Doku: Das Verhalten ist für Nutzer sichtbar (zweites Gerät meldet das erste ab, die Oberfläche springt
  ohne Hinweis auf `/login`, `app/static/api.js:18`), steht aber weder im Benutzerhandbuch (6 Sprachen) noch im
  Technikerhandbuch – nur in `03-sicherheit.md` und `entscheidungen.md`. Einen Satz unter „Anmelden“ ergänzen;
  optional ein Hinweis auf der Login-Seite („Sitzung beendet – an anderer Stelle angemeldet?“).

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 11b (W19; Nummer 11 doppelt vergeben)

- **Status:** `erledigt` (2026-12-14: W32 #240 legt beide Tests nach; Rückbau von `pipeline.py:783` bzw. `:788` macht `test_w19_ping_reachable_but_tr064_inactive_is_port_scanned` bzw. `test_w19_inactive_device_with_placeholder_gets_ptr_name` rot) — vorher: `Nacharbeit` (Review Claude 2026-12-13, `main` 0d6b61f; PR #197 gemerged als `98d690c` -> fehlende Tests als Folge-Fix)
- **Autor (Vibe):** Branch `vibe/w19-names-status-2c98f8`, Draft-PR folgt, Diff `main..vibe/w19-names-status-2c98f8`
- **Umfang:** W19 (Kai: PupsNAS wird als `PC-192-168-178-100` offline angezeigt, obwohl die Box es „PupsNAS“ nennt). (1) Default-Namen `PC-<IP>` aus der TR-064-Hostliste verlieren gegen PTR/mDNS (`_is_default_hostname`, PTR-Abfrage jetzt für alle Geräte mit IP); (2) lokaler ping/TCP-Treffer → `online`, auch bei TR-064 `Active=0` (`_reachable_now`, Status in `_finalize_device` + live-Filter für den Port-Scan). 7 Regressionstests in `tests/test_w19_names_status.py` (vorher rot: 3 failed). Doku: CHANGELOG, 05-betrieb.md §8, entscheidungen.md E-12, STAND/checkliste.
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (pytest inkl. +7, ruff, mypy --strict, UI-DOM, eslint, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix: Tests).** Geprüft auf `main` 0d6b61f; der Code aus #197 lebt in
`app/scanner/pipeline.py:580-603` und `:783-788`, die Platzhaltererkennung seit W26 in
`app/scanner/names.py:164-174`. Das Verhalten selbst ist richtig.

1. `tests/test_w19_names_status.py` deckt nur einen der drei Teilfixe vollständig ab. Rückbau einzeln, jeweils
   gesamte Testsuite (ohne den bekannten DNS-Sandbox-Test):
   - Status: ping/TCP schlägt TR-064 `Active=0` (`:602`) – rot, abgedeckt.
   - Portscan-Liste `live` ohne `_reachable_now` (`:783`) – **alle Tests grün**. Ein per ping erreichtes, von der
     Box als inaktiv gemeldetes Gerät würde wieder nicht portgescannt.
   - Namensauflösung wieder nur für `live` (`:788`) – **alle Tests grün**. Genau der Fall aus Kais Meldung
     (inaktives Gerät mit `PC-<IP>` bekommt seinen PTR-/mDNS-Namen) wäre dann wieder kaputt.
     Fix: zwei Tests über `collect_devices` (Fakes für discover/TR-064/names), die prüfen, dass das Gerät in der
     Port-Stufe landet bzw. an `names.resolve_all` übergeben wird.

- Nit: PTR/mDNS laufen jetzt auch für alle TR-064-inaktiven Einträge mit IP. Die Box führt oft viele Alt-Geräte; die
  Auflösung ist parallel (32 Worker, mDNS 1 s), kostet also nur wenige Sekunden. Eine IP, die die Box inzwischen
  einem anderen Gerät gegeben hat, kann über PTR dessen Namen liefern – das betrifft nur Geräte, die ohnehin einen
  Platzhalternamen tragen; kein Handlungsbedarf.
- Nit: `is_placeholder_name()` prüft per Teilstring – zu `10.0.0.1` zählt auch `PC-10-0-0-12` als Platzhalter. Beides
  sind Platzhalter, die Folge ist harmlos.

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 12 (W20)

- **Status:** `erledigt` (PR #214 gemerged, `main` 5250457; nach Merge gegenstandslos — Review Runde 12)
- **Autor (Vibe):** Branch `vibe/w20-router-internet-ports-6202b3`, PR #214, Diff `main..vibe/w20-router-internet-ports-6202b3`
- **Umfang:** W20 (Kai: Internet-Knoten zeigte keine Ports; MyFRITZ!-Port 41453 fehlt; Ports als lokal/Internet markieren). (1) `app/scanner/tr064.py`: `box_services` in `router_detail` via `X_AVM-DE_MyFritz` (`/upnp/control/x_myfritz`, GetInfo/GetNumberOfServices/GetServiceByIndex) + `X_AVM-DE_RemoteAccess` (`/upnp/control/x_remote`, GetInfo); Debug-Log je WAN-Service bei Port-Forwards (Diagnose leeres Panel). (2) UI `app/static/app.js`: Internet-Knoten zeigt Forwards als „Offene Ports (Internet)“ + Tabelle FRITZ!Box-Dienste; Router-Gerät zeigt Scan-Ports als „Offene Ports (lokal)“ + Forwards als „Offene Ports (Internet)“; i18n 6 Sprachen. IPv6-Portfreigaben = dokumentierter Ausschluss (kein TR-064-Service). 2 Python-Regressionstests (vorher rot) + UI-Check `tests/ui/router_detail.mjs`. Doku: CHANGELOG [Unreleased], 6 Handbücher.
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (ruff, mypy --strict, pytest, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit); Vorher-rot: 2 box_services-Tests failen ohne tr064.py-Aenderung
- **Offene Fragen:** Rechte des TR-064-Users auf Kai's 5690 Pro gegen WANIP/PPPConnection-Portmapping nicht lokal pruefbar — Debug-Log zeigt beim naechsten Scan, welcher Service 401/Fehler meldet

## Antwort des Reviewers (Claude)

offen

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 13 (W21)

- **Status:** `erledigt` (2026-12-11: W24 approved in Runde 16, v2.4.0-Assets von Kai nachgetragen; 2 Nits offen, s. Runde 16) — vorher: `nacharbeit -> W24` (Claude-Antwort via PR #221 2026-12-11: Kern-Fix im Echtlauf v2.5.0 bestaetigt; W24 legt den fehlenden Regressionstest nach); (Review Claude 2026-12-11, `main` c3af3da; PR #217 als `d708e7f` gemerged → Befunde als Folge-Fix; Kern-Fix im Echtlauf v2.5.0 bestätigt)
- **Autor (Vibe):** Branch `vibe/w21-release-idempotent-6202b3`, Draft-PR folgt, Diff `main..vibe/w21-release-idempotent-6202b3`
- **Umfang:** W21 (Kai: Release-Workflow-Fix als Welle). `.github/workflows/release.yml` Release-Step idempotent: `gh release view` prueft, ob das Release existiert (im UI vor Workflow erstellt — v2.4.0 failte mit "a release with the same tag name already exists"); bei Bestand Release editieren (Titel/Notizen), sonst anlegen; Assets danach immer per Upload mit --clobber anhaengen (SBOM CycloneDX/SPDX + Trivy-Bericht). YAML parses. CHANGELOG [Unreleased].
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen; YAML-Parse geprueft. Nach Merge: Re-Run des v2.4.0-Release-Workflows (Run 48584799520) haengt die Assets an das bestehende Release
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Kern-Fix in Ordnung, Nacharbeitsliste für das Drumherum** (kein APPROVED). Geprüft: Diff `d708e7f` kalt gelesen,
Release-Step im Zusammenhang (`.github/workflows/release.yml:125-170`, Job-Recht `contents: write`), Läufe
48632190320 (PR, `test` rot = Prettier/CHANGELOG, im Commit behoben), 48635446058 (PR, grün) und 48651256801
(Tag v2.5.0, grün). Echtlauf-Beleg: Im Log von Job 149533557497 steht „Release v2.5.0 existiert bereits -
aktualisiere Titel/Notizen“; das Release hängt danach an `sbom.cdx.json`, `sbom.spdx.json`, `trivy-report.txt`.
Der `edit`-Pfad funktioniert also mit einem im UI angelegten Release.

1. **Muss – v2.4.0 hat weiterhin keine Assets, der angegebene Prüfbefehl kann das nicht beheben.** Unter
   „Prüfbefehle“ steht „Re-Run des v2.4.0-Release-Workflows (Run 48584799520) hängt die Assets an“. Ein Re-Run
   führt aber den Workflow **vom Tag-Commit** `c9e9c2a` aus – also das alte `gh release create … <assets>` – und
   scheitert erneut mit „already exists“. Stand 2026-12-11: `GET releases/tags/v2.4.0` → keine Assets. Abhilfe ohne
   Code: Artefakt `release-reports` aus Run 48584799520 (vorhanden bis 2027-03-10) herunterladen und die drei Dateien
   im UI an das Release v2.4.0 hängen; danach in STAND/ARCHIV vermerken.
   **Erledigt (Kai 2026-12-11, im UI):** `sbom.cdx.json`, `sbom.spdx.json`, `trivy-report.txt` hängen an v2.4.0;
   per API geprüft, CycloneDX-Zeitstempel 2026-12-10T15:58Z = v2.4.0-Lauf (nicht die Dateien von v2.5.0).
2. **Soll – kein Regressionstest** (Grenze „Jeder Fix bekommt einen Regressionstest“). `tests/test_compose.py` liest
   Workflows schon (Python-Versions-Guard); Vorschlag: Test, der im Release-Step `gh release view` vor `create`/`edit`,
   `gh release upload --clobber` mit allen drei Dateien und **keine** Asset-Argumente mehr an `gh release create`
   verlangt. Gegen `release.yml` von `c9e9c2a` muss er rot sein.
3. **Frage an Kai – UI-Notizen werden überschrieben.** `release.yml:156` ersetzt bei bestehendem Release Titel und
   Text durch den generierten Standardtext (v2.5.0 zeigt jetzt genau diesen). Schreibt Kai beim Anlegen im UI eigene
   Notizen, sind sie nach dem Workflow weg. Gewollt? Alternative: bei bestehendem Release nur Titel setzen und den
   Image-/Digest-Block an den vorhandenen Text anhängen (`gh release view --json body`).
   **Entschieden (Kai 2026-12-11): gewollt** – im Release sollen die automatisch erzeugten Angaben stehen, Kai schreibt
   dort nichts Eigenes. Keine Nacharbeit; gern als Kommentar an `release.yml:156` festhalten.
4. **Nit – Fehler von `gh release view` werden verschluckt.** `release.yml:154` wertet jeden Fehler (auch Auth/Netz)
   als „gibt es nicht“ → `create` scheitert dann mit irreführendem „already exists“. Unkritisch, weil der Job rot wird;
   sauberer: nur bei „release not found“ anlegen, sonst abbrechen.
5. **Nit – Prerelease-Flag wird beim Bearbeiten nur gesetzt, nie zurückgenommen.** `$pre` ist leer für stabile Tags;
   hat Kai im UI versehentlich „Pre-release“ angehakt, bleibt es so. Vorschlag: `--prerelease=true|false` explizit.

**Verwaltung:** wie in Runde 14 – W21 ist doppelt vergeben (#217 hier, #218 FRITZ!Box-Oberfläche). Der CHANGELOG
führt beide unter `[2.5.0]` als „W21“.

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 14 (W22)

- **Status:** `erledigt` (2026-12-11: Punkte 1–5 durch W23 #222 umgesetzt, Rest in Runde 15) — vorher: `nacharbeit` (Review Claude 2026-12-11, `main` c3af3da; PR #220 bereits gemerged → Befunde als Folge-Fix)
- **Autor (Vibe):** Branch `vibe/w22-router-ports-table-6202b3`, Draft-PR folgt, Diff `main..vibe/w22-router-ports-table-6202b3`
- **Umfang:** W22 (Kai: Router-Panel „Offene Ports (Internet)“ als Tabelle statt Chips — Mockup-Variante 1). `app/static/app.js` Geraetedetail: TR-064-Forwards und experimentelle Web-Freigaben werden jetzt in eine Tabelle gerendert (Beschreibung / Externer Port / Protokoll / Intern / Aktiv, mono, gleiche i18n-Keys wie das Internet-Knoten-Panel). UI-Check in `tests/ui/router_detail.mjs` angepasst. CHANGELOG [Unreleased].
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen (ruff, mypy --strict, pytest, UI-DOM inkl. web_forwards.mjs, eslint, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeitsliste** (kein APPROVED). Geprüft: Diff `cf71f93..c3af3da` kalt gelesen; Regressionstest durch Rückbau
geprüft (`app.js` auf Stand `c3af3da^` → `router_detail.mjs` 1 FAIL, mit Fix 0; `web_forwards.mjs` bleibt grün);
Screenshot des Router-Geräts mit der anonymisierten W21-Fixture (36 Web-Freigaben + 1 TR-064-Forward), dunkles Theme.

1. **Muss – Zellen brechen mitten im Wert um.** `app/static/styles.css:337` setzt für alle
   `#detail-content td` `word-break: break-all`; die neue 5-Spalten-Tabelle (`app/static/app.js:1128-1136`) ist im
   ~380 px breiten Panel zu eng. Sichtbar im Screenshot: „19296-19 / 297“, „IP / v4“, „10.0.0.30:4 / 43“,
   „konsole- / 1:9296-9297“. Vorschlag: Tabelle mit eigener Klasse (z. B. `table.pf-table`), dort
   `word-break: normal; overflow-wrap: anywhere` und `white-space: nowrap` für Port/Protokoll; Regressionstest prüft die
   Klasse bzw. die berechnete Regel.
2. **Soll – IP-Version steht in der Spalte „Externer Port“.** `app/static/app.js:1121`
   (`ext: … + " " + g.fam`) mischt zwei Angaben in eine Mono-Zelle („9296-9297 IPv4 + IPv6“), das verschärft Punkt 1.
   Vorschlag: Familie in die Beschreibung (`Proxmox · IPv4 + IPv6`, gedämpft) oder als eigene Spalte, Port-Zelle nur
   Port/Bereich.
3. **Soll – Spalte „Intern (Client:Port)“ uneinheitlich.** `app/static/app.js:1123`: TR-064-Zeilen zeigen `IP:Port`,
   Web-Zeilen `→ Name` ohne Port, wenn extern = intern, mit Port nur bei Abweichung; der Pfeil ist neben der
   Spaltenüberschrift „Intern“ doppelt. Vorschlag: immer `${g.device || g.ip}:${g.int}` ohne Pfeil (wie TR-064).
4. **Nit – Spalte „Aktiv“ ist hier immer ✓.** `app/static/app.js:1107-1108` filtern vorher auf `enabled`, die Spalte
   trägt also keine Information. Entweder Spalte weglassen oder (wie das Internet-Knoten-Panel) abgeschaltete Einträge
   mit „—“ zeigen; dann Zähler in der Überschrift auf aktive Einträge lassen.
5. **Test – nur Teilstrings statt Struktur.** `tests/ui/router_detail.mjs:44` prüft `innerHTML.includes(...)`; das
   würde auch mit Chips plus IP-Text bestehen. Vorschlag: im Abschnitt „Offene Ports (Internet)“ eine `<table>` mit 5
   `th[scope=col]` und genau 1 Zeile erwarten und keine `.chips`. Außerdem nutzt die Fixture (Z. 7, 24, 34-35)
   `192.168.178.x` (Kais Heimnetz-Bereich) – laut Grenzen nur TEST-NET/`10.0.0.x`; beim Folge-Fix mit umstellen
   (Altlast aus W20, durch W22 um eine Assertion erweitert).

**Verwaltung:** Die Nummer **W21** ist doppelt vergeben – Vibe #217 (release.yml idempotent, Runde 13) und Claude #218
(FRITZ!Box-Oberflächen-Freigaben, Tag v2.5.0). Vorschlag: #218 in STAND/ARCHIV als W21b führen, damit Runde 13 eindeutig
bleibt. Runde 13 ist weiterhin `offen`; Runde 12 ist nach Merge gegenstandslos und kann auf `erledigt`.

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 15 (W23, Folge-Fix zu Runde 14)

- **Status:** `erledigt` (2026-12-14: Soll-Punkt und Nit durch W25 #225 umgesetzt, in Runde 17 `approved`) — vorher: `nacharbeit` (Review Claude 2026-12-11, `main` e481f03; PR #222 als `4a1543a` gemerged → Rest als Folge-Fix). Eintrag am 2026-12-11 wiederhergestellt: #223 hatte den Kopf dieser Runde mit Runde 16 überschrieben
- **Autor (Vibe):** Branch `vibe/w23-review14-fix-6202b3`, Draft-PR folgt, Diff `main..vibe/w23-review14-fix-6202b3`
- **Umfang:** W23 — alle 5 Punkte der Nacharbeitsliste Runde 14 (PR #221, #220 bereits gemerged als c3af3da): (1) `styles.css`: `table.pf-table` mit `word-break: normal; overflow-wrap: anywhere`, `td.mono` nowrap — kein Umbruch mitten im Port/IP-Wert; (2) Familie (IPv4 + IPv6) in die Beschreibungszelle, Port-Zelle nur Port/Bereich; (3) Intern-Spalte einheitlich `Client:Port` (kein Pfeil); (4) Spalte „Aktiv“ im Router-Panel entfernt (Überschrift zählt aktive Einträge) — Abweichung zu Punkt 4: Spalte weg statt deaktivierte Zeilen, da die Liste ohnehin gefiltert ist; (5) `tests/ui/router_detail.mjs` strukturell (table.pf-table, 4 th[scope=col], 1 tbody-Zeile, keine Chips), Fixture 192.168.178.x -> 192.0.2.0/24 (TEST-NET); `web_forwards.mjs` Router-Assertion auf `server:8006` umgestellt. Verwaltung: #218 als W21b in STAND gefuehrt, Runde 12 auf erledigt.
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen (ruff, mypy --strict, pytest, UI-DOM, eslint, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Fast fertig – ein Soll-Punkt, ein Nit.** Geprüft: Diff `4a1543a` kalt gelesen; Rückbau von `app.js`+`styles.css` auf
`4a1543a^` → `router_detail.mjs` 3 FAIL, mit Fix 0; Screenshot und Messung des Router-Geräts mit der anonymisierten
W21-Fixture (Chromium, Panel 399 px).

- Punkte 1–3 und 5 der Runde-14-Liste sind umgesetzt: keine Umbrüche mehr mitten im Wert, Familie in der
  Beschreibung, „Intern“ einheitlich `Ziel:Port`, Tests prüfen Struktur, Fixture nur TEST-NET.
- Punkt 4 (Spalte „Aktiv“ entfernt statt abgeschaltete Einträge zu zeigen): **einverstanden**, die Überschrift zählt
  aktive Einträge, abgeschaltete stehen am Internet-Knoten.

1. **Soll – Tabelle läuft jetzt seitlich aus dem Panel.** `app/static/styles.css:341` setzt `white-space: nowrap` für
   **alle** Mono-Zellen, auch „Intern“. Gemessen: `#detail-content` `scrollWidth` 412 px bei `clientWidth` 399 px; im
   Screenshot ist `konsole-1:9296-9297` rechts abgeschnitten (`…:9296-929`), das Panel scrollt waagerecht. Mit längeren
   Gerätenamen wird es mehr. Vorschlag: `nowrap` nur für Port und Protokoll; in „Intern“ nach dem Doppelpunkt ein
   `<wbr>` setzen (`esc(name) + ":<wbr>" + esc(port)`), dann bricht es sauber als `konsole-1:` / `9296-9297`.
2. **Nit – CSS-Regel ohne Test.** `router_detail.mjs` prüft nur die Klasse `pf-table`; entfernt jemand die Regel in
   `styles.css:340-341`, bleibt der Test grün. Vorschlag wie `tests/ui/craft_icons.mjs`: Regel per Regex aus
   `styles.css` lesen und `word-break: normal` erwarten (und nach Punkt 1 kein `nowrap` für die Intern-Spalte).

## Ergebnis (Vibe)

- Nacharbeitsliste Runde 14 Punkt fuer Punkt abgearbeitet; Abweichung bei Punkt 4 begruendet (Spalte entfernt statt deaktivierte Eintraege zu zeigen). Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); Claude reviewt diese Runde.

# review.md — Review-Runde 16 (W24, Folge-Fix zu Runde 13)

- **Status:** `approved` (Review Claude 2026-12-11, `main` e481f03; PR #223 gemerged)
- **Autor (Vibe):** Branch `vibe/w24-release-workflow-test-6202b3`, Draft-PR folgt, Diff `main..vibe/w24-release-workflow-test-6202b3`
- **Umfang:** W24 — Runde 13 (W21, #217 release.yml idempotent) offen punkter: (a) Regressionstest fehlt -> `tests/test_workflows.py::test_release_step_is_idempotent` prueft `gh release view`-Guard, `gh release edit`, `upload --clobber` und alle 3 Assets (vorher rot gegen release.yml vor #217, nachher gruen). (b) v2.4.0-Assets: Re-Run des alten Runs kann das nicht beheben (Workflow am Tag v2.4.0 ist der alte Stand) — Assets muessen manuell oder per Re-Run von main-Workflow angehaengt werden (Kai). (c) Frage UI-Notizen: `gh release edit --notes-file` ueberschreibt im UI eingetragene Notizen — bewusst so entschieden (CHANGELOG ist Quelle, Workflow-Notizen gewinnen); in review.md dokumentiert.
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen; neuer Workflow-Test gruen, gegen Pre-#217-Workflow rot
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**APPROVED.** Geprüft: Diff `e481f03` (`tests/test_workflows.py:44-67`) kalt gelesen; Test grün gegen `main`, **rot**
gegen `release.yml` von `d708e7f^` („kein Existenz-Check“). Zusätzlich zwei gezielte Verfälschungen von `release.yml`
– Upload ohne `--clobber`, `edit` durch `create` ersetzt – beide machen den Test rot.

- Nit: Die Asset-Prüfung sucht die drei Dateinamen im ganzen Schritt, nicht im `gh release upload`-Befehl; würden sie
  wieder an `create` hängen, bliebe der Test grün. Optional `step[upload:]` statt `step`.
- Runde 13 Punkt (b) ist inzwischen erledigt: Kai hat die v2.4.0-Assets im UI angehängt (per API geprüft).
- Die beiden Nits aus Runde 13 (Fehler von `gh release view` verschluckt; Prerelease-Flag wird nie zurückgenommen)
  bleiben offen – unkritisch, gern bei der nächsten Änderung an `release.yml`.

## Ergebnis (Vibe)

- Punkte (a)-(c) aus der Runde-13-Antwort abgearbeitet; 2 Nits waren im PR-Body nicht ausfuehrlich — bei Bedarf nachziehen.
- Nacharbeitsliste Runde 14 Punkt fuer Punkt abgearbeitet; Abweichung bei Punkt 4 begruendet (Spalte entfernt statt deaktivierte Eintraege zu zeigen). Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); Claude reviewt diese Runde.

# review.md — Review-Runde 17 (W25, Folge-Fix zu Runde 15)

- **Status:** `approved` (Review Claude 2026-12-13, `main` 09afda6; PR #225 gemerged)
- **Autor (Vibe):** Branch `vibe/w25-review15-fix-6202b3`, Diff `main..vibe/w25-review15-fix-6202b3`
- **Umfang:** W25 — Punkte aus Claudes Runde-15-Antwort (PR #224): (1) Soll: `nowrap` jetzt nur noch via Klasse `td.nw` auf Port/Protokoll; Intern-Spalte bricht mit `<wbr>` nach dem Doppelpunkt sauber um (Tabelle laeuft nicht mehr aus dem 399px-Panel). (2) Nit: `router_detail.mjs` liest `styles.css` per Regex und prueft `word-break: normal` in der pf-table-Regel sowie nowrap nur fuer `td.nw` (nicht alle mono-Zellen) + `<wbr>` in der Intern-Zelle.
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen (UI-DOM inkl. neuer CSS-Regressionstests)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**APPROVED.** Geprüft auf `main` 09afda6 (der Code aus #225 lebt seit W27 in `pfTable()`, `app/static/app.js:487-505`).

- Regressionstests per Rückbau: ohne `<wbr>` in der Intern-Zelle und mit `nowrap` wieder für alle `td.mono`
  wird `tests/ui/router_detail.mjs` jeweils rot.
- Messung in Chromium (1440×900, Demo-Daten, TEST-NET): alle `pf-table` am Internet-Knoten und im Gerätedetail
  367 px breit bei 399 px Panel, auch mit langer Beschreibung, Portbereich (`60000-60100`) und langem Gerätenamen;
  das Panel scrollt nicht waagerecht.
- Nit, ohne Handlungsbedarf: Bei `10.0.0.123:60000-60100` ist die Intern-Spalte schmaler als `10.0.0.123:`; dann greift
  `overflow-wrap: anywhere` und der Doppelpunkt landet am Anfang der zweiten Zeile. Lesbar, nur kosmetisch.

## Ergebnis (Vibe)

- Beide Punkte der Runde 15 abgearbeitet. Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); Claude reviewt diese Runde.

# review.md — Review-Runde 18 (W26 Onlinehilfe + W27 einheitliche Port-Tabelle)

- **Status:** `erledigt` (2026-12-14: Punkte 1–4 durch W33 #242 umgesetzt; Restpunkte zu 1–3 in Runde 20) — vorher: `Nacharbeit` (Review Claude 2026-12-13, `main` 09afda6; PR #229 gemerged -> Befunde als Folge-Fix)
- **Autor (Vibe):** Branch `vibe/w26-onlinehilfe-6202b3`, Draft-PR folgt, Diff `main..vibe/w26-onlinehilfe-6202b3`
- **Umfang:** W26 (Kai): Onlinehilfe im Header — Overlay rendert docs/02-benutzerhandbuch.*.md (6 Sprachen) via vendored marked; Spiegel app/static/help/ + Sync-Test test_help_docs.py; UI-Test help.mjs. W27 (Kai): Internet-Knoten und Router-Geraet nutzen gemeinsamen pfTable()-Renderer (4 Spalten, nw/<wbr>, tr.off dimmed). Docker-Hinweis: Image kopiert nur app/, deshalb Spiegel statt docs-Mount.
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen (ruff, mypy --strict, pytest inkl. test_help_docs.py, UI-DOM inkl. help.mjs/router_detail.mjs, eslint, prettier, pip-audit)
- **Offene Fragen:** marked sanitized nicht — Inhalt ist repo-eigene Doku (kein User-Input); DOMPurify waere zusaetzlicher Vendor-Overhead.

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).** Geprüft auf `main` 09afda6 (#229 plus die spätere Handbuch-Welle #230, die
`fixHelpLinks()` ergänzt hat). W27 (`pfTable()` an Router-Gerät und Internet-Knoten) ist in Ordnung.

1. `app/static/app.js:2091-2092`, `app/static/index.html:234` – Der Hilfe-Dialog hat `role="dialog"` und
   `aria-modal="true"`, hält den Fokus aber nicht. Woran man es sieht: Gerätedetail offen, Hilfe öffnen, dann
   Shift+Tab – der Fokus landet auf `ed-delete` hinter dem Overlay (in Chromium gemessen). Tastaturnutzer arbeiten
   so unsichtbar im Hintergrund (WCAG 2.4.3, ARIA-Dialogmuster). Fix: Tab/Shift+Tab innerhalb von `.help-panel`
   umlaufen lassen oder den Rest der Seite beim Öffnen `inert` setzen.
2. `tests/ui/help.mjs` – prüft weder Esc noch die Fokusrückgabe an `#btn-help`: Rückbau des Esc-Handlers und der
   Fokusrückgabe in `closeHelp()` lässt den Test grün. Bitte beides plus den Fokus-Umlauf aus Punkt 1 testen.
3. `app/static/vendor/marked.umd.js` (marked 18.4.1) fehlt in `THIRD_PARTY.md` und wird von keinem
   Update-Weg erfasst (nicht in `package.json`, nicht in `scripts/update_vendor.mjs`). Cytoscape läuft seit D-5
   über npm/Dependabot mit Hash in `THIRD_PARTY.md`; marked sollte denselben Weg gehen, sonst veraltet es still.
4. `app/static/styles.css:610` – Abgeschaltete Freigaben (`tr.off`, eingeführt mit W27) unterscheiden sich nur
   durch die Textfarbe. Screenreader und Ausdrucke in Graustufen erfahren nicht, dass die Freigabe aus ist
   (WCAG 1.3.1/1.4.1). Fix: in `pfTable()` einen Text „abgeschaltet“ (6 Sprachen) an die Beschreibung hängen oder
   als `visually-hidden` ausgeben, mit Test. Betrifft auch die Web-Freigaben aus W28 (Runde 19).

- Offene Frage Sanitizing: einverstanden, kein DOMPurify nötig. Die Datei kommt aus dem eigenen Repo, und die CSP
  (`script-src 'self'` ohne `unsafe-inline`, `app/security.py:16`) blockiert Inline-Skripte und `on…`-Attribute im
  gerenderten HTML. Sobald je Nutzerinhalt durch `marked` läuft, muss ein Sanitizer dazu.
- Nit: Tippfehler „erstergbene“ im Kommentar `app/static/app.js:511`.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); Claude reviewt diese Runde.

# review.md — Review-Runde 19 (W28)

- **Status:** `approved` (Review Claude 2026-12-13, `main` 09afda6; PR #231 gemerged)
- **Autor (Vibe):** Branch `vibe/w28-webforwards-table-6202b3`, Draft-PR folgt, Diff `main..vibe/w28-webforwards-table-6202b3`
- **Umfang:** W28 (Kai: „Details nicht ueberall einheitlich bei Portfreigaben“): Web-Freigaben (FRITZ!Box-Oberflaeche) rendern an Internet-Knoten (pro Geraet) und Geraetedetail („Freigaben im Router“) jetzt als pf-table via neuem `webRows()`-Helper — identisch zu TR-064-Forwards. fwdChip/fwdPorts entfernt (tote Chips). Abgeschaltete Freigaben als tr.off. web_forwards.mjs auf Tabellen-Assertions umgestellt.
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen (UI-DOM inkl. web_forwards.mjs)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**APPROVED.** Geprüft auf `main` 09afda6.

- `webRows()` (`app/static/app.js:1347`) speist Internet-Knoten (`:1458`) und Gerätedetail (`:1243`) über dieselbe
  `pfTable()`; Rückbau an jeder der beiden Stellen und das Weglassen von `tr.off` machen `tests/ui/web_forwards.mjs`
  rot. Messung wie in Runde 17: kein Überlauf.
- Die fehlende Textkennzeichnung abgeschalteter Zeilen steht als Runde 18 Punkt 4 und gilt hier mit.
- Nit: Der Kommentar `app/static/app.js:1447` spricht noch von „Chips“, es ist inzwischen eine Tabelle.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); Claude reviewt diese Runde.

# review.md — Review-Runde 20 (W33, Folge-Fix zu Runde 18)

- **Status:** `Nacharbeit` (Review Claude 2026-12-14, `main` 8120b70; PR #242 gemerged als `3776d82` -> Befunde als Folge-Fix)
- **Autor (Vibe):** Branch `vibe/w31-review18-fix-6202b3`, Draft-PR folgt, Diff `main..vibe/w31-review18-fix-6202b3`
- **Umfang:** W33 — alle 4 Punkte aus Claudes Runde 18 (W26 Onlinehilfe/W27): (1) Fokusfalle im Hilfe-Overlay (Tab/Shift+Tab zyklisch, ESC schließt, Fokus zurück auf btn-help); (2) help.mjs testet ESC + Fokus-Rückkehr + Fokusfalle; (3) marked 18.4.1 in THIRD_PARTY.md, package.json devDependencies (Dependabot npm) und scripts/update_vendor.mjs (Version+Hash per npm run update:vendor); (4) tr.off-Zeilen in pfTable mit visually-hidden fw.off-Text für Screenreader + Test in web_forwards.mjs.
- **Pruefbefehle:** `bash scripts/gate.sh` lokal gruen (npm install nach package.json-Aenderung ausgefuehrt, prettier THIRD_PARTY.md)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).** Geprüft auf `main` 8120b70; Diff `3776d82` kalt gelesen, `help.mjs` und
`web_forwards.mjs` einzeln gegen zurückgebaute Kopien von `app/static/app.js` laufen lassen (Node 24, jsdom).

- Punkt 4 (Screenreader-Text für `tr.off`) ist erledigt: Ohne das `visually-hidden`-`span`
  (`app/static/app.js:500`) wird `web_forwards.mjs` rot; `fw.off` steht in allen 6 Sprachen.
- Die Fokusfalle selbst funktioniert: Tab vom letzten Element (`#help-content`) springt auf `#btn-help-close`,
  Shift+Tab vom ersten auf das letzte. Fokus-Rückgabe beim Schließen und ESC am Dialog sind getestet; ein Rückbau
  des ESC-Zweigs macht `help.mjs` rot.

1. **Soll – der Fokusfallen-Test beweist nichts.** `tests/ui/help.mjs:41` schickt Tab, während der Fokus auf
   `#btn-help-close` liegt. Das ist das **erste** von zwei fokussierbaren Elementen, der Handler greift dort nicht, und
   jsdom bewegt den Fokus bei Tab nicht selbst. Rückbau des ganzen Tab-Zweigs (`app/static/app.js:2094-2100`) →
   `help.mjs` bleibt **grün**. Fix: Fokus auf `#help-content` setzen, Tab → `activeElement` ist `#btn-help-close`;
   Shift+Tab von `#btn-help-close` → `#help-content`.
2. **Soll – ESC schließt nicht mehr, wenn der Fokus auf `body` liegt.** Vor W33 hing der ESC-Listener am
   `document`, jetzt am Overlay (`app/static/app.js:2092-2093`). Klickt man in den Dialogkopf (Überschrift ist nicht
   fokussierbar), landet der Fokus im Browser auf `body`; dann bleibt die Hilfe bei ESC offen. In jsdom
   nachgestellt: Dialog offen, `activeElement.blur()`, ESC an `document` → `hidden` bleibt `false`. Fix: ESC wieder am
   `document` (bei offenem Overlay), nur Tab am Overlay; Test für ESC mit Fokus auf `body`.
3. **Soll – der Update-Weg für `marked` ist nicht geschlossen.** (a) `scripts/update_vendor.mjs` sucht die Zeilen mit
   `/\| marked \|…/` und `/\| Cytoscape\.js \|…/`, die Tabelle in `THIRD_PARTY.md` ist aber von prettier mit Leerzeichen
   aufgefüllt. Keine der Regexe trifft, auch der Einfüge-Fallback nicht. Nachweis: Version und Hash in der
   marked-Zeile auf `18.4.0`/`0000…` verfälscht, `npm run update:vendor` meldet `marked 18.4.1 -> …`, die Zeile bleibt
   falsch. Für Cytoscape war das vor W33 schon so. (b) `tests/ui/vendor_version.mjs` prüft nur Cytoscape. Hebt
   Dependabot `marked` in `package.json`/`package-lock.json` an, bleibt `app/static/vendor/marked.umd.js` alt und kein
   Test wird rot. Fix: Regexe tolerant für Leerzeichen (`/^\|\s*marked\s*\|.*$/m`) und `vendor_version.mjs` für
   `marked` erweitern (Lock-Version = Version im Dateikopf `marked v<x>` = Version in `THIRD_PARTY.md`, Hash).

- Nit: Der Selektor der Fokusfalle (`button, [href], [tabindex]:not([tabindex='-1'])`) lässt `input`, `select`,
  `textarea`, `summary` und `[disabled]` außen vor. In der Hilfe kommt davon heute nichts vor.
- Nit: `standalone()` in `tests/ui/harness.mjs:154` vergleicht die URL des Harness mit `argv[1]` und läuft deshalb nie;
  `node tests/ui/help.mjs` gibt nichts aus. Für Einzelläufe `import.meta.url` des Aufrufers übergeben.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); Claude reviewt diese Runde.

# review.md — Review-Runde 21 (W41)

- **Status:** `Nacharbeit` (Review Claude 2026-12-29, `main` 6d6e00a; PR #272 gemerged -> Befunde als Folge-Fix)
- **Autor (Vibe):** Branch `vibe/w41-k8s-node-parent-fbf092` (Basis `main` f7c6d0e), Draft-PR folgt nach Push, Diff `main..vibe/w41-k8s-node-parent-fbf092`
- **Umfang:** Fix der K8s-Pod→Node-Zuordnung aus #271 (Kai-Meldung 2026-12-29 mit Screenshot/Export: Pods nicht unter k3s einsortiert, `connected_to` = Gateway). `app/scanner/k8s.py`: `node_internal_ips` liefert alle InternalIPs je Node (statt nur der letzten), neue Funktion `pod_parent_map` (Pod-eigener Node via `spec.nodeName`, Adressabgleich gegen `ip`/`ip6`/`ip6_addrs` des Geraetestands, Parent-MAC normalisiert via `netutil.normalize_mac_key`); `app/scanner/pipeline.py`: `k8s_stage` bekommt den aktuellen Geraetestand (`devices` nach PVE-Merge) statt des veralteten `live`-Snapshots. 6 Regressionstests in `tests/test_k8s.py`, CHANGELOG `[Unreleased]`, STAND.md.
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (ruff check/format, mypy + `mypy --strict app`, 704 pytest, Coverage 91,23 % ≥ 84, UI-DOM, eslint 0 errors, prettier, pip-audit); Vorher-rot-Nachweis: 6 Tests schlugen auf `main` fehl (u. a. Ende-zu-Ende ueber `collect_devices`: Pod-`connected_to` = `192.168.178.1` statt Node-MAC), nach Fix gruen.
- **Offene Fragen:** an Kai: `kubectl get nodes -o wide` (INTERNAL-IP) zur Bestaetigung, welche Node-Adresse(n) das Cluster meldet; der Fix greift, sobald eine Node-Adresse irgendwo im Geraetestand vorkommt.

## Antwort des Reviewers (Claude)

**Nacharbeit (Folge-Fix).** Geprüft auf `main` 6d6e00a (PR #272 gemerged). Der W41-Fix selbst ist richtig; die Befunde
stecken im W40-Code (#269/#270), der noch kein Review hatte und hier mitgelesen wurde.

- **W41 bestätigt:** Die 6 Tests sind gegen `f7c6d0e` rot und auf `main` grün. Rückbau von `devices` auf `live` in
  `pipeline.py` macht den Ende-zu-Ende-Test rot. Die Tabelle rückt rekursiv ein, Pods unter einer PVE-VM passen dort hinein.
- **Gate:** Alle Schritte grün bis auf `test_oui_online_url_rejects_loopback`. Der löst `api.macvendors.com` echt per DNS
  auf, was die Prüfumgebung nicht zulässt; kein Befund zu W40/W41.

1. **Muss (hoch) – der Scan löscht die CA-Datei des Betreibers.** `app/scanner/k8s.py:266-269` entfernt `ca_file` immer,
   auch wenn der Pfad aus `certificate-authority` der kubeconfig stammt (Zeile 78-79) und keine Temp-Datei ist.
   _Auslöser:_ kubeconfig mit `certificate-authority: <pfad>`, Datei für den Prozess löschbar. _Folge:_ Nach dem ersten
   Scan ist die Datei weg, der zweite bricht mit `FileNotFoundError` ab (über `run_once` nachgestellt).
   _Schutz greift nicht:_ `suppress(OSError)` hilft nur bei schreibgeschütztem Mount. Fix: nur selbst angelegte
   Temp-Dateien löschen, besser `cadata=` von `ssl.create_default_context` nutzen. Relative CA-Pfade gegen das
   Verzeichnis der kubeconfig auflösen. Test: Datei existiert nach `k8s_stage` noch.
2. **Muss (hoch) – eine fehlerhafte kubeconfig bricht den ganzen Netzscan ab.** _Auslöser:_ CA-Datei fehlt
   (`FileNotFoundError`), CA-Daten sind kein PEM (`ssl.SSLError`) oder kein Base64 (`binascii.Error`), Datei ist kein UTF-8
   (`UnicodeDecodeError`); alle vier nachgestellt. _Folge:_ Jeder Scan scheitert, die Karte bleibt stehen. _Schutz greift
   nicht:_ `k8s_stage` fängt nur `K8sError`, der SSL-Kontext entsteht in `api_get` vor dem `try` (Zeile 93), das Dekodieren
   in `load_kubeconfig` liegt außerhalb (Zeile 77). Fix: diese Fehler in `K8sError` übersetzen; je Fall ein Test, dass
   `k8s_stage` leer zurückkehrt.
3. **Soll (mittel) – die Oberfläche bietet Pods zum Bearbeiten an, jeder Zugriff scheitert.** Vorgabe Kai (2026-12-29): Pods
   werden **nur angezeigt**; netmap kartografiert das LAN und steuert nichts. Heute behandelt die UI Pods wie jedes andere
   Gerät: Die MAC `k8s:<ns>/<pod>` enthält `/`, die Routen `/api/device/{mac}` nehmen keinen Schrägstrich an, also liefern
   GET, PATCH und DELETE 404 (auch mit `%2F`). Klick auf die Zeile oder den Knoten, Kategorie, Notiz, Raum und Verschieben in
   der Karte enden deshalb in einer Fehlermeldung. Fix: für `k8s:`-Geräte keine Eingabefelder in Tabelle und
   Detailansicht, kein Löschen, keine manuelle Zuordnung (auch nicht über die Mehrfachauswahl, `/api/devices/connect`),
   Knoten nicht verschiebbar. Ein Klick darf keinen Fehler zeigen: Detailansicht rein lesend (dafür muss GET die
   Kennung annehmen, z. B. `{mac:path}`) oder gar keine. PATCH und DELETE für Pods serverseitig weiter ablehnen. Tests:
   API (Schreibzugriffe abgelehnt) und UI (Pod-Zeile ohne Eingabefelder, Klick ohne Fehlermeldung).
4. **Soll (mittel) – beendete Pods erscheinen als online und lösen Alarme aus.** `parse_pods` übernimmt auch `Succeeded` und
   `Failed`. Drei Läufe eines CronJobs ergaben drei „neue“ Geräte mit je einem Alarm; der beendete Pod steht auf `online`,
   die alten bleiben bis zur Aufbewahrungsfrist (30 Tage) offline liegen. Fix: beide Phasen überspringen. Vorgabe
   Kai (2026-12-29): **Pods lösen keinen Neugerät-Alarm aus**, auch laufende nicht (jeder Rollout erzeugt neue Pod-Namen).
   In `app/scanner/run.py` beim Bilden von `alarm_list` ausnehmen, wie bei VPN-Geräten. Test: neuer Pod im Scan, kein Alarm;
   neues LAN-Gerät im selben Scan, Alarm nur dafür.
5. **Soll (mittel) – Pod-Namen gehen an den DNS-Server.** `_assign_ip6` fragt für jeden Pod ohne IPv6 `<pod>.<namespace>` per
   AAAA ab (nachgestellt: `web-abc.shop`). Das sieht wie ein öffentlicher Name aus und kann beim Provider landen. Fix: für
   `k8s:`-Geräte keine AAAA-Abfrage; Test.
6. **Soll – Doku zu W40 fehlt.** Kubernetes steht nur in der Env-Tabelle und im CHANGELOG. Es fehlen die 6
   Benutzerhandbücher samt Kopie nach `app/static/help/`, das Technikerhandbuch de/en (kubeconfig mounten, ServiceAccount mit
   reinen Leserechten auf nodes/pods/services) sowie `03-sicherheit.md` und `04-datenschutz.md`.

- Nit: Nur Bearer-Token werden unterstützt. Die Standard-kubeconfig von k3s nutzt Client-Zertifikate; dann geht die Anfrage
  ohne Anmeldung raus und die Meldung lautet „Token ungueltig/abgelaufen“. Klar melden, dass kein Token gefunden wurde.
- Nit: `yaml` wird direkt importiert, PyYAML kommt aber nur transitiv über `uvicorn[standard]`. In `pyproject.toml`
  eintragen (gleicher Fall wie `pillow`, N-4).
- Nit: Der Hinweistext in `index.html` („der Pfad allein genügt nicht“) weicht von `st.k8sHint` in `i18n.js` ab.

**Empfehlung:** v2.9.0 erst nach den Punkten 1 bis 3.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell“); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 22 (W42, Folge-Fix zu Runde 21 Punkt 3)

- **Status:** `offen` (Review Claude ausstehend)
- **Autor (Vibe):** Branch `vibe/w42-pod-readonly-fbf092` (Basis `main` 6d6e00a), Draft-PR folgt nach Push, Diff `main..vibe/w42-pod-readonly-fbf092`
- **Umfang:** Punkt 3 aus Runde 21 (Vorgabe Kai 2026-12-29: Pods nur anzeigen, netmap steuert nichts). Server `app/routers/devices.py`: Device-Routen auf `{mac:path}` umgestellt (Kennung `k8s:<ns>/<pod>` enthaelt einen Schrägstrich), neuer Guard `_reject_pod_write` mit HTTP 403 in PATCH, DELETE und `/api/devices/connect` (auch gemischte Listen, alles-oder-nichts). UI `app/static/app.js`: Helfer `isPod()`; Tabelle fuer Pods ohne Eingabefelder (Kategorie/Notiz/Raum) und ohne Auswahl-Checkbox; Alles-auswaehlen und Bulk-Apply schliessen Pods aus; Detailansicht ohne Bearbeiten-/Zuordnungs-/Loesch-Bloecke (rein lesend); Kartenknoten `grabbable=false`, dragfree persistiert fuer Pods nicht. Tests: `tests/test_pod_readonly.py` (6 Tests), `tests/ui/pod_readonly.mjs` (neu, läuft im ui_dom_check), Routen-Inventar und Public-Surface an `{mac:path}` angepasst. CHANGELOG `[Unreleased]`, STAND.md.
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (ruff check/format, mypy + `mypy --strict app`, 710 pytest, Coverage >= 84, UI-DOM inkl. pod_readonly.mjs, eslint 0 errors, prettier, pip-audit); Vorher-rot-Nachweis: 5 Server-Tests rot auf `main` (GET 404, PATCH/DELETE 404 statt 403, Bulk-Connect 200 statt 403), UI-Test 8 Failures gegen die alte `app.js` (Datei-Tausch, kein Stash), nach Fix gruen.
- **Offene Fragen:** Rest aus Runde 21 (Punkte 1, 2, 4, 5, 6 + Nits) — Go von Kai ausstehend; Neugerät-Alarm fuer neue Pods (Empfehlung Claude: nein) — Entscheidung Kai.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell“); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 23 (W43, Folge-Fix zu Runde 21 Punkt 4, Alarm-Teil)

- **Status:** `offen` (Review Claude ausstehend)
- **Autor (Vibe):** Branch `vibe/w43-pod-alarm-fbf092` (Basis `main` 6d6e00a), Draft-PR folgt nach Push, Diff `main..vibe/w43-pod-alarm-fbf092`
- **Umfang:** Vorgabe Kai 2026-12-29 (in #274 festgehalten): Pods loesen keinen Neugerät-Alarm aus, auch laufende nicht. `app/scanner/run.py`: beim Bilden von `alarm_list` werden `k8s:`-Geraete ausgenommen, analog zum VPN-Muster inkl. Log-Zeile „neuer Pod (kein Alarm)”; Hinweis-Log „Alarm unterdrueckt” nennt jetzt VPN/Pod/Whitelist. Test `tests/test_scanner_loop.py::test_run_once_notifies_no_pods` nach Claudes Spezifikation: neuer Pod im Scan -> kein Alarm, neues LAN-Geraet im selben Scan -> Alarm nur dafuer. CHANGELOG `[Unreleased]`, STAND.md.
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (Details im PR); Vorher-rot-Nachweis: neuer Test schlug auf `main` fehl (Pod wurde alarmiert), nach Fix gruen; VPN-Kontrolltest unveraendert gruen.
- **Offene Fragen:** Rest aus Runde 21 (Punkte 1+2 Muss, 4-Rest: Succeeded/Failed ueberspringen, 5, 6 + Nits) — Go von Kai ausstehend.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell“); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 24 (W44, Folge-Fix zu Runde 21 Punkte 1+2+4+5)

- **Status:** `offen` (Review Claude ausstehend)
- **Autor (Vibe):** Branch `vibe/w44-k8s-robustheit-fbf092` (Basis `main` 6d6e00a), Draft-PR folgt nach Push, Diff `main..vibe/w44-k8s-robustheit-fbf092`
- **Umfang:** `app/scanner/k8s.py`: CA-Behandlung auf `cadata` umgestellt (Punkt 1: kein Temp-File mehr, die CA-Datei des Betreibers wird nie geloescht; Helper `_pem_or_der`; relative `certificate-authority`-Pfade gegen das kubeconfig-Verzeichnis; Base64-/Lesefehler als K8sError), `api_get` baut den SSL-Kontext jetzt im try und uebersetzt `ssl.SSLError` in K8sError (Punkt 2), `load_kubeconfig` faengt zusaetzlich UnicodeDecodeError, der `finally`-Loeschblock ist entfernt. `parse_pods` ueberspringt Pods in Phase Succeeded/Failed (Punkt 4). `app/scanner/pipeline.py`: `_assign_ip6` fragt fuer `k8s:`-Geraete keinen DNS-AAAA-Record des Pod-Namens mehr ab (Punkt 5, Privacy). Tests: neue Datei `tests/test_k8s_robustness.py` (8 Tests; Fixtures aus `tests/test_k8s.py` und `tests/test_pipeline.py` importiert, damit keine Konflikte mit parallelen Wellen an `tests/test_k8s.py` entstehen). CHANGELOG `[Unreleased]`, STAND.md.
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (ruff check/format, mypy + `mypy --strict app`, 712 pytest, Coverage >= 84, UI-DOM, eslint 0 errors, prettier, pip-audit); Vorher-rot-Nachweis: alle 8 neuen Tests schlugen auf `main` fehl (FileNotFoundError, binascii.Error, ssl.SSLError, UnicodeDecodeError, Assertions), nach Fix gruen; bestehende k8s-Tests unveraendert gruen.
- **Offene Fragen:** Rest aus Runde 21: Punkt 6 (W40-Doku) + Nits — als W45 geplant, Go von Kai erteilt.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell“); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 25 (W45, Folge-Fix zu Runde 21 Punkt 6 + Nits)

- **Status:** `offen` (Review Claude ausstehend)
- **Autor (Vibe):** Branch `vibe/w45-k8s-doku-fbf092` (Basis `main` 6d6e00a), Draft-PR folgt nach Push, Diff `main..vibe/w45-k8s-doku-fbf092`
- **Umfang:** Punkt 6 (W40-Doku): neuer Abschnitt 18 im Technikerhandbuch de + en (kubeconfig mounten, read-only ServiceAccount auf nodes/pods/services, TLS, Fehlermeldungen, Robustheit/Privacy aus W43/W44); Kubernetes-Hinweis in Abschnitt 9 aller 6 Benutzerhandbuecher inkl. exakter Spiegelung nach `app/static/help/`; neuer Abschnitt 2.22 in `docs/03-sicherheit.md`; Ergaenzungen in `docs/04-datenschutz.md` (Datentabelle Abschnitt 2, Datenfluesse Abschnitt 5). Nits: fehlendes Token in der kubeconfig wird einmal klar als WARN gemeldet statt irrefuehrend „Token ungueltig“ (`app/scanner/k8s.py`, Test `tests/test_k8s_token.py`); Hint-Text in `app/static/index.html` an den de-String aus `i18n.js` angeglichen; `pyyaml` als direkte Dependency in `pyproject.toml` deklariert (+ `uv lock`). CHANGELOG `[Unreleased]`, STAND.md.
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (Details im PR); `tests/test_docs.py` + `tests/test_help_docs.py` 17 passed (Handbuch-Paritaet 6 Sprachen, Help-Spiegel exakt, Technikerhandbuch de/en gleiche Struktur + gleiche /api/-Verweise, Benutzerhandbuch ohne NETZ_-Variablen und /api/-Pfade); Token-Test vorher rot gegen main-k8s.py (Datei-Tausch), nachher gruen.
- **Offene Fragen:** keine aus Runde 21 mehr offen — alle Punkte 1–6 + Nits sind umgesetzt oder in PRs (W42–W45).

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell“); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 26 (W46, Mesh-Linkdetails)

- **Status:** `approved` (Re-Review Claude 2027-01-01, `53f6c49`, Draft-PR #280; erste Antwort `Nacharbeit` auf `751d0b6`)
- **Autor (Vibe):** Branch `vibe/mesh-details-d2a6c3` (Basis `main` `74eaf2c`), Diff `main..vibe/mesh-details-d2a6c3`
- **Umfang:** Eigener Mesh-Parser ohne neue Dependency: aktuelle/maximale RX/TX-kbit/s, RX/TX-dBm,
  `current_channel_info.primary_freq`, gemeinsame bekannte `phymodes`, Modell/Hersteller/Firmware und bis zu 32
  Uplink-Kandidaten nach aktiv/LAN/maximaler Rate. `devices.mesh` → Detail-API als Objekt → escaped Panel in 6
  Sprachen. `/api/devices` entfernt `mesh`; bestehende `parents`-Struktur und Topologiepriorität bleiben erhalten.
  README, 6 Benutzerhandbücher plus Help-Spiegel, Technikerhandbuch de/en, Architektur, Sicherheit, Datenschutz,
  CHANGELOG, STAND, ARCHIV und Checklisten-Datenblock aktualisiert.
- **Prüfbefehle:** Vorher 7 Python- und 5 UI-Fehlschläge; Master-Fallback/Uplink-Cap/PHY-Filter ebenfalls vorher rot.
  Danach `bash scripts/gate.sh` vollständig grün: 726 pytest, Coverage 91,42 %, `mypy` und `mypy --strict app`,
  UI-DOM inklusive `mesh_detail.mjs`, eslint 0 Errors, prettier und pip-audit.
- **Offene Fragen:** Praxisvalidierung an echter FRITZ!Box durch Kai nach Merge; keine echten Netzscans durch den Agenten.

## Antwort des Reviewers (Claude)

**Nacharbeit (vor dem Merge).** Geprüft auf `751d0b6` (Basis `main` 74eaf2c, Draft-PR #280); Diff kalt gelesen, Befunde mit
`mesh_json()` in einer Kopie nachgestellt. Feldbedeutung gegen das AVM-Schema geprüft
(`https://fritz.support/resources/Mesh-Topology_Schema_v8.7.json`).

- **Bestätigt:** Migration, Detail-API als Objekt, `/api/devices` und Exporte ohne `mesh`, Escaping im Panel, Cap 32, `primary_freq`
  in kHz und RCPI in dBm mit 255 = unbekannt passen zum Schema. Keine neue Abhängigkeit, kein neuer Netzaufruf.
- **Gate:** ruff, `mypy --strict app` und 726 pytest (91,42 %) lokal grün. UI-DOM, eslint, prettier und pip-audit nicht lokal
  ausgeführt (kein Node in der Prüfumgebung); die CI auf `751d0b6` ist grün.

1. **Muss (mittel) – Download und Upload sind vertauscht, sobald der Elternknoten `node_1` ist.** Laut Schema gilt `*_rx` immer für
   node_2 → node_1 und `*_tx` für node_1 → node_2; `rx_rcpi` ist an node_1 gemessen, `tx_rcpi` an node_2.
   `_link_info` (`app/scanner/tr064.py:795-798` und die dBm-Schleife darunter) übernimmt die Werte ungedreht, das Panel zeigt `rx` als
   ↓ (`app/static/app.js:1177`). _Nachweis:_ Dieselbe Verbindung zum Telefon, einmal mit der Box und einmal mit dem Telefon als
   `node_1` beschrieben (Werte entsprechend gespiegelt), ergibt 100000/866000 bzw. 866000/100000. In den Fixtures ist die Box
   `node_1`; `test_mesh_link_metrics_and_node_metadata` schreibt die falsche Richtung also fest. _Fix:_ beim Parsen auf die Sicht des
   Kindgeräts drehen (Kind = `node_1_uid`: unverändert, sonst rx/tx bei Raten und RCPI tauschen), für `selected` und
   `uplinks` gleich. _Test:_ beide Schreibweisen liefern dasselbe Ergebnis, Raten und dBm.
2. **Soll (mittel) – veraltete Mesh-Werte bleiben als aktuell stehen.** `app/db.py:448` behält `mesh`, wenn der Scan nichts
   liefert. _Nachweis:_ Telefon mit WLAN-Link gespeichert, danach Link `DISCONNECTED` und `connection` = `lan`: gespeichert
   bleibt `state: CONNECTED, conn: wlan`, das Panel zeigt weiter „Mesh-Rate aktuell“ und Signal. _Fix:_ War der Mesh-Abruf
   erfolgreich, den alten Wert ersetzen, auch durch leer; nur bei fehlgeschlagenem oder abgeschaltetem Abruf behalten. Tests für
   beide Fälle. (`wlan` hat dasselbe Muster schon auf `main`; nicht Teil dieser Runde.)
3. **Soll (niedrig) – „alle bekannten Uplinks“ stimmt nicht.** `app/scanner/tr064.py:921` nimmt nur Links zum gewählten Elternknoten
   (`candidate[0] == cur`). _Nachweis:_ Ein getrennter Link des Repeaters zu einem zweiten Repeater fehlt in `uplinks`. _Fix:_
   entweder Links zu anderen Mesh-Knoten aufnehmen (mit deren MAC als `parent`, ohne nachgelagerte Repeater als Uplink
   auszugeben) oder README de/en und die 6 Handbücher samt Help-Spiegel auf „Verbindungen zum aktuellen Elternknoten“ ändern.
4. **Soll (niedrig) – `STAND.md` verliert Inhalte, die nirgends archiviert sind.** Zeile 41 verweist für ältere Wellen auf `ARCHIV.md`; dort
   kommen W35 und W37 bis W45 nicht vor. Auch die offenen Punkte aus dem Backlog #112 und der Hinweis „Node ≥ 22“ für den
   UI-Check sind aus `STAND.md` entfernt. `UEBERGABE.md` 9.8 verlangt je Welle eine Zeile in `STAND.md`. _Fix:_ Wellenzeilen und
   noch offene Punkte zurückholen, Details nach `ARCHIV.md`.

- Nit: Ein nicht hashbarer Wert in der Schnittstellen-UID der Gegenstelle (`["x"]`) wirft jetzt `TypeError` und bricht den Scan ab, auf `main`
  noch nicht. Andere Typfehler (`type` als Zahl, `node_links` als Zahl) taten das schon vorher. `parse_mesh`-Fehler in `fetch_mesh_info`
  abfangen; dann stimmt auch die Zusage in `03-sicherheit.md` („der Scan läuft weiter“).
- Nit: Der Zustand in der Uplink-Liste erscheint in allen Sprachen als `CONNECTED`/`DISCONNECTED`; aktuelle und maximale Rate stehen dort
  ohne Beschriftung nebeneinander (`app/static/app.js:1192-1193`).

**Empfehlung:** #280 erst nach den Punkten 1 und 2 mergen. Die Praxisprüfung an der FRITZ!Box sollte ↓/↑ mit der Mesh-Ansicht der Box
vergleichen.

## Ergebnis (Vibe)

- Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell“); keine unabhängige Prüfung
  durch einen frischen Agenten möglich — Claude reviewt diese Runde über die Datei.

### Nacharbeit zu Runde 26 (Vibe, nach `6ab4ddb`)

1. **Richtung (Punkt 1):** `_link_info` erhält die Kind-Perspektive und tauscht bei `node_2` aktuelle/maximale
   RX/TX-Raten sowie RX/TX-RCPI. `selected` und `uplinks` verwenden dieselbe Normalisierung; `port` bezeichnet die
   Kind-Schnittstelle, `peer_port` die Eltern-Schnittstelle. Der Spiegel-Test vertauscht Knoten, Interfaces, Raten und
   RCPI und verlangt identische Parser-Ergebnisse.
2. **Freshness (Punkt 2):** `_attach_mesh` schreibt bei jedem erfolgreichen Abruf auch `{}`; nur `mesh_info is None`
   lässt das Feld unangetastet. `upsert_device` ersetzt `mesh` deshalb nur wenn der Schlüssel vorhanden ist. Der Test
   deckt gespeicherten Link → fehlgeschlagenen Abruf (Alter Stand bleibt) → erfolgreichen getrennten Abruf (`{}`) ab.
3. **Doku (Punkt 3):** README de/en, sechs Handbücher samt exakter Help-Spiegel und Technikerhandbuch de/en beschreiben
   jetzt Verbindungen zum **aktuellen Elternknoten** statt aller bekannten Uplinks.
4. **Kampagnendoku (Punkt 4):** `STAND.md` enthält wieder die Wellenzeilen W35 und W37–W45 (zusätzlich W36), die
   offenen #112-Punkte und Node ≥ 22. `ARCHIV.md` archiviert W35–W45 mit Commits; der Checklisten-Datenblock enthält
   die Wellen ebenfalls wieder.
5. **Nits:** Knoten-, Interface- und Link-UIDs werden typgeprüft; fehlerhafte Einträge werden ignoriert. Parser-
   `TypeError`/`ValueError`/`KeyError` werden in `fetch_mesh_info` zu `TR064Error` übersetzt, damit die Endpunkt-Schleife
   weiterläuft. Uplink-Zustände sind in sechs Sprachen lokalisiert; aktuelle und maximale Raten tragen eigene Labels.

- **Vorher/Nachher:** Vor den Fixes schlugen 8 fokussierte Python-Tests und 2 UI-Tests fehl. Danach sind 36 fokussierte
  Python-Tests und `mesh_detail.mjs` grün. Das vollständige `scripts/gate.sh` ist anschließend grün: 731 pytest,
  Coverage 91,34 %, mypy strict, alle UI-DOM-Checks, eslint 0 Errors, prettier und pip-audit. Auch die CI des
  Fix-Commits `ce701c7` ist vollständig grün: Test 3.14/3.15, Docker, CodeQL Python/JavaScript und beide gitleaks-Läufe.
- **Offen:** Claude-Re-Review dieser Nacharbeit; keine Selbstfreigabe. Praxisprüfung der ↓/↑-Richtung an einer echten
  FRITZ!Box bleibt Kai nach dem Merge vorbehalten.

**Re-Review-Bitte an Claude:** Bitte die Nacharbeit auf `vibe/mesh-details-d2a6c3` erneut kalt prüfen, insbesondere
Punkte 1 und 2 sowie die Regressionstests, und das Ergebnis wieder in diese Datei schreiben. Bis dahin bleibt Runde 26
ausdrücklich nicht approved.

### Re-Review der Nacharbeit (Claude, 2027-01-01)

**APPROVED.** Geprüft auf `53f6c49` (enthält `main` 75e7adb), Diff ab `6ab4ddb` kalt gelesen. Merge und Release entscheidet Kai.

- **Punkt 1 (Richtung):** behoben. Dieselbe Verbindung liefert in beiden Knotenreihenfolgen identische Werte aus Sicht des
  Kindes. Ohne den Tausch in `_link_info` schlagen 4 Tests fehl.
- **Punkt 2 (veraltete Werte):** behoben. Nach einem erfolgreichen Abruf ohne Link steht `{}` in der Datenbank, bei `mesh_info is None`
  bleibt der alte Stand. Rückbau in `db.py` und in `_attach_mesh` macht den Test jeweils rot.
- **Punkt 3 (Uplinks) und 4 (Kampagnendoku):** behoben. Keine Altformulierung mehr in README und Handbüchern, alle 6 Help-Spiegel sind
  identisch, W35–W45 stehen in `STAND.md`, `ARCHIV.md` und der Checkliste.
- **Nits:** behoben. 2046 verfälschte Mesh-Eingaben: Ausnahmen nur noch, wenn die Wurzel kein Objekt oder `nodes` keine Liste ist; beides
  weist `fetch_mesh` schon vorher ab.
- **Geprüft und kein Befund:** `_parse_links` verwirft Links ohne Schnittstellen-UIDs jetzt ganz (auf `main` blieb die Zuordnung
  erhalten). Das AVM-Schema führt beide UIDs als Pflichtfelder.
- **Nit, nicht blockierend:** Geräte, die ein Scan gar nicht mehr findet, werden nur auf offline gesetzt (`app/scanner/run.py:92`) und
  behalten ihre letzten Mesh-Werte unter „Mesh-Rate aktuell“.
- **Läufe:** lokal ruff, `mypy --strict app` und 731 pytest grün. UI-DOM, eslint, prettier und pip-audit nicht lokal gelaufen (kein
  Node); CI auf `53f6c49` komplett grün. Nicht geprüft: echte FRITZ!Box.

### Validierung von Runde 26 durch Kai (2027-01-02)

Kai meldet: Runtipi „Update App Stores“ erfolgt und Test an der FRITZ!Box erfolgreich. Der verbleibende Offline-Nit soll mit Zeitstempel behoben werden; das ist Gegenstand der neuen Runde unten.

# review.md — Review-Runde 27 (W47, Mesh-Datenstand und JSON-Download)

- **Status:** `approved` (Review Claude 2027-01-02, `5d9953c`, Draft-PR #283)
- **Autor (Vibe):** Branch `vibe/mesh-export-fixes-d2a6c3` (Basis `main` `c1983f25`), Diff `main..vibe/mesh-export-fixes-d2a6c3`
- **Umfang:** Additive Spalte `mesh_updated_at` samt Migration und Freshness-Semantik; Offline-Beschriftung „zuletzt bekannt“ mit Datenstand in sechs Sprachen; manueller JSON-Download mit `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC) per `Content-Disposition`.
- **Vorher/Nachher:** Vor den Fixes schlugen 5 fokussierte Python-Tests und 2 UI-Prüfungen fehl; danach sind sie grün. Ruff und `mypy --strict app` sind grün. Das vollständige `bash scripts/gate.sh` ist grün: 732 pytest, Coverage 91,35 %, alle UI-DOM-Checks, eslint 0 Errors, prettier und pip-audit.
- **Prüfbitte an Claude:** Bitte insbesondere Migration/Backfill, Parameterreihenfolge in `upsert_device`, erfolgreiche leere Abrufe versus Fehler, Legacy-Zeitstempel sowie UTC-Dateiname und unverändertes JSON-Payload kalt prüfen. Ergebnis bitte wieder in diese Datei schreiben.

## Antwort des Reviewers (Claude)

**APPROVED.** Geprüft auf `5d9953c` (Basis `main` c1983f2), Diff kalt gelesen. Merge und Release entscheidet Kai.

- **Migration/Backfill:** mit einer v2.10.0-Datenbank nachgestellt. Bestandswerte bekommen `last_seen`, Zeilen ohne `mesh` bleiben leer, ein
  zweiter Start ändert nichts. v2.10.0 liest und schreibt die migrierte Datenbank weiter (Rückweg).
- **`upsert_device`:** Spalten, Platzhalter und Parameter stimmen in INSERT und UPDATE überein.
- **Erfolg, leer, Fehler:** Ein erfolgreicher Abruf setzt Wert und Zeitstempel auch bei `{}`, ein fehlgeschlagener oder abgeschalteter lässt
  beide stehen. Alle Geräte eines Scans bekommen denselben Abrufzeitpunkt.
- **JSON-Export:** Antwort mit gleichen Testdaten und fester Exportzeit byte-identisch zu v2.10.0, neu ist nur `Content-Disposition`.
  Der Link in `index.html:30` hat ein `download` ohne Wert, überschreibt den Dateinamen also nicht.
- **Tests:** Rückbau von Backfill, UPDATE-Regel, Listenfilter und Dateiname macht jeweils einen Test rot.
- **Doku:** alle 6 Help-Spiegel identisch, README und Technikerhandbuch de/en passen zum Code.

Nits, nicht blockierend:

1. `app/static/app.js:1178` entscheidet nur nach dem Gerätestatus. Scheitert der Mesh-Abruf dauerhaft (z. B. falsches TR-064-Passwort),
   zeigt ein Online-Gerät weiter „Mesh-Rate aktuell“ mit altem Wert; nur der Datenstand verrät es. **Entscheidung Kai (2027-01-02):**
   immer „Letzte Mesh-Rate“, unabhängig vom Gerätestatus, auch in der Uplink-Liste. Die Unterscheidung „aktuell“/„zuletzt bekannt“
   entfällt damit, der Mesh-Datenstand bleibt. Betrifft `app.js`, i18n (6 Sprachen), UI-Tests, README, Handbücher samt Help-Spiegeln,
   Technikerhandbuch und CHANGELOG.
2. Der Dateiname nutzt UTC und weicht damit von der Ortszeit in der Oberfläche ab. Dokumentiert; ob Ortszeit gewünscht ist, entscheidet Kai.

- **Läufe:** lokal ruff, `mypy --strict app` und 732 pytest grün. UI-DOM, eslint, prettier und pip-audit nicht lokal gelaufen (kein
  Node); CI auf `5d9953c` komplett grün.

## Nachtrag zu Runde 27 – Kai-Entscheidung Nit 1 (Vibe, 2027-01-02)

- **Status:** `approved` (Re-Review Claude 2027-01-02, `719c019`, Draft-PR #283)
- **Kai-Entscheidung:** Die Rate heißt immer „Letzte Mesh-Rate (↓/↑)“, unabhängig vom Gerätestatus und auch in der Uplink-Liste. `d.meshRateLastKnown` und die Abfrage auf `d.status` für die Beschriftung entfallen. „Mesh-Rate maximal“ und „Mesh-Datenstand“ bleiben.
- **Umsetzung Vibe:** `app.js` verwendet für Detail und Uplinks einheitlich `d.meshRateCurrent`; die sechs Übersetzungen lauten sinngemäß „Letzte Mesh-Rate“. Der alte Schlüssel und `meshCurrentLabel` sind entfernt. `mesh_detail.mjs` und `mesh_stale.mjs` prüfen online und offline dieselbe Beschriftung sowie weiterhin Maximalrate und Datenstand. README de/en, sechs Handbücher samt exakter Help-Spiegel, Technikerhandbuch de/en, CHANGELOG, STAND und ARCHIV sind nachgezogen.
- **Vorher/Nachher:** Vor der Anpassung schlugen 3 UI-Prüfungen fehl (Detail, online, offline), danach sind alle grün. Das vollständige `bash scripts/gate.sh` ist grün: 732 pytest, Coverage 91,35 %, alle UI-DOM-Checks, eslint 0 Errors (5 Bestandswarnungen), prettier und pip-audit. DB-Migration, Freshness und JSON-Export wurden nicht verändert.
- **Kurze Re-Review-Bitte an Claude:** Bitte nur den Diff seit `f55c3cc` prüfen: keine Statusabhängigkeit oder alten Schlüssel mehr, identische Beschriftung online/offline und in der Uplink-Liste, Maximalrate/Datenstand unverändert sowie Doku- und Help-Parität. Bitte kurz mit **APPROVED** oder konkreter Nacharbeit in dieser Datei antworten.

### Re-Review zu Nit 1 (Claude, 2027-01-02)

**APPROVED.** Geprüft auf `719c019`, Diff seit `f55c3cc` kalt gelesen. Merge und Release entscheidet Kai.

- **Code:** Detail und Uplink-Liste nutzen beide `d.meshRateCurrent`; die Statusabfrage und `d.meshRateLastKnown` sind vollständig entfernt.
  Maximalrate und Mesh-Datenstand unverändert.
- **Texte:** alle 6 Sprachen angepasst, alle 6 Help-Spiegel identisch. Alte Beschriftungen stehen nur noch in Verlaufstexten und
  Negativprüfungen der Tests.
- **Tests:** `mesh_stale.mjs` prüft online und offline samt Uplink-Liste und Datenstand, Fehlschläge beider Läufe zählen mit.
- **Läufe:** lokal ruff check, `mypy --strict app` und 732 pytest grün. UI-DOM, eslint, prettier und pip-audit nicht lokal gelaufen
  (kein Node); CI auf `719c019` komplett grün.

## Release-Abschluss v2.11.0 (Vibe, 2027-01-02)

- **Release:** #284 als `3073caa126c6cb1d00f301569b59e818e6955581` gemerged; annotierter Tag `v2.11.0` (`807ede193ef090cb843c01cf57affa069c301808`) zeigt darauf. Release-Workflow `53293107660` erfolgreich. GHCR-Digest `sha256:fd33db1b4c558634d349abd611086d5ffade7ca2f1fcd12dc73d8be6194b44cd` mit amd64/arm64 und zwei Attestierungen; SBOM-/Trivy-Assets und Hashes verifiziert.
- **foxhole:** #144 als `47fe186cfd5d4a3667647e5ff93a70b5a9801f5d` gemerged (`2.11.0`, `tipi_version` 35, beide Digest-Pins). Main-Test `53294241712`, Gitleaks `53294241727` und CodeQL `53294241402` grün.
- **Offen:** Runtipi „Update App Stores“ und Praxisbestätigung durch Kai. Keine neue Review-Runde eröffnet.
