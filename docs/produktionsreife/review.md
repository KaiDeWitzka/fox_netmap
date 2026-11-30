# review.md — Review-Runde 1

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/oui-lokal-2c98f8`, Draft-PR #145, Diff `main..vibe/oui-lokal-2c98f8` (Commit `3f61590`)
- **Umfang:** OUI-Online-Treffer automatisch in die lokale OUI-Datei `data/oui.txt` uebernehmen (`app/scanner/oui.py::append_oui_entry` + Aufruf in `lookup_online`); `pipeline.load_oui_table` merged Seed + `data/oui.txt` (vorher nur erste vorhandene Datei); 3 Regressionstests in `tests/test_scanner.py`; Doku (CHANGELOG [Unreleased], README(.en), `docs/04-datenschutz.md`, 6 Handbuecher)
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (ruff check/format, mypy + `mypy --strict app`, pytest+cov, npm ci + ui_dom_check, eslint 0 errors, prettier --check, pip-audit); Vorher-rot-Nachweis: 3 neue Tests schlagen auf `main` fehl, nach Fix gruen
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

offen

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6 „ohne staerkeres Modell"); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 2

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/tr064-bulk-hosts-2c98f8` (auf W10-Branch #148), Draft-PR #149, Diff `vibe/doku-backlog-2c98f8..vibe/tr064-bulk-hosts-2c98f8` (Commit `d5938cb`)
- **Umfang:** TR-064-Hostliste per Bulk-Call `X_AVM-DE_GetHostListPath` (Backlog #112 #3): `_soap_call` -> `_soap_call_root` refactored, `_parse_host_list`, Bulk-first mit Fallback auf `GetGenericHostEntry` in `fetch_hosts`; 2 Regressionstests + 1 angepasster Fallback-Test in `tests/test_scanner.py`; CHANGELOG
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (478 pytest, ruff, mypy --strict, UI-DOM, eslint 0 errors, prettier, pip-audit); Vorher-rot: 2 neue Tests failen ohne Fix
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

offen

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 3

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/tr064-router-detail-2c98f8`, Draft-PR #151, Diff `main..vibe/tr064-router-detail-2c98f8` (Commit `c5ff7e1`)
- **Umfang:** TR-064 Router-Detail Pack 1 (Backlog #112 #1): `fetch_router_detail` in `app/scanner/tr064.py` (IGD GetInfo, WANCommonInterfaceConfig, Port-Forwards Cap 256), `router_detail`-Setting in `pipeline.py`, `/api/meta` + `MetaResponse`, UI `showRouterDetail` (app.js) + i18n 6 Sprachen + `tests/ui/router_detail.mjs`; 2 tr064-Regressionstests + META_KEYS; CHANGELOG + 6 Handbuecher
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (480 pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit); Vorher-rot: 2 neue Tests failen auf main
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

offen

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 4

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/tr064-wlan-2c98f8`, Draft-PR #152, Diff `main..vibe/tr064-wlan-2c98f8` (Commits `7270cfe`, `38f8b0e`)
- **Umfang:** TR-064 WLAN pro Geraet (Backlog #112 #2): `fetch_wlan_devices`/`_parse_wlan_list` in `app/scanner/tr064.py` (Bulk + Fallback, Cap 256), `wlan_by_mac` in `pipeline.py` + `_attach_wlan`, Spalte `devices.wlan` (db.py Migration + upsert COALESCE), `DeviceDetail.wlan` + Parse in `routers/devices.py`, UI Detail-Panel (app.js) + i18n 6 Sprachen, Fixtures (api_devices_sample.json, devs_fixture.mjs, DEVICE_ROW_KEYS); 2 tr064-Tests + UI-Check wlan_detail.mjs; CHANGELOG + 6 Handbuecher
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (482 pytest, ruff inkl. C901, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit); Vorher-rot: 2 neue WLAN-Tests failen auf main
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

offen

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 6

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/scan-cancel-2c98f8`, Draft-PR #157, Diff `main..vibe/scan-cancel-2c98f8` (Commit `a48e72f`)
- **Umfang:** Scan abbrechen (W15): `scan_state.cancel_requested` (db.py Migration), `POST /api/scan/cancel` (routers/scan.py, 409 wenn keiner läuft), `ScanCancelled` + `_check_cancel` in run.py (Abbruch nach Erkennung und vor Schreiben, sauberer Reset), UI-Button `btn-scan-cancel` (index.html/app.js, nur bei scanning=1) + i18n 6 Sprachen; Tests (test_scanner_loop, test_api, test_routes_inventory, scan_indicator.mjs); CHANGELOG + 6 Handbücher
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit)
# review.md — Review-Runde 5

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/loglevel-2c98f8`, Draft-PR #156, Diff `main..vibe/loglevel-2c98f8` (Commit `c77dbdb`)
- **Umfang:** NETZ_LOG_LEVEL/log_level (config.py, settings_schema, validation, logsetup.apply_log_level/get_logger level, run.py, web.py, settings PATCH sofort wirksam), tr064.py Fallback-Meldungen auf DEBUG, UI Select st-loglevel + i18n 6 Sprachen, compose/.env, README, Env-Referenz regeneriert, 6 Handbuecher; Tests test_logging/test_settings_api/settings_form; CHANGELOG
- **Prüfbefehle:** `bash scripts/gate.sh` gruen (489 pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

offen

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.

# review.md — Review-Runde 7

- **Status:** `in_review` (Nacharbeit nach `changes_requested` umgesetzt 2026-11-30: #159 auf main gemerged + in den Branch gemerged, `fritz_url`-Assertions umgedreht, Teilstring-Vergleich durch exakten Vergleich ersetzt; Claude reviewt erneut)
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

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.
- Nacharbeit nach Merge von #159 (`main` 1a1ddc4, TR-064-Fix): `fritz_url` ist kein Legacy-Alias mehr (`LEGACY_SETTING_ALIASES` nur noch `subnet`, plus `_dedupe_fritz_urls`) -> Assertions in `tests/test_migrations.py` umgedreht (`fritz_url` bleibt stehen, `fritz_urls` exakt geprueft); Teilstring-Vergleich `"http://fritz.box" in urls` durch exakten Vergleich `== "http://fritz2.box"` ersetzt (CodeQL wieder gruen). `main` per Merge-Commit in den Branch geholt (Konflikt nur in STAND.md).

# review.md — Review-Runde 9

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/scan-cancel-logfix-2c98f8`, Draft-PR folgt, Diff `main..vibe/scan-cancel-logfix-2c98f8`
- **Umfang:** Fix nach Kai's Log-Meldung: nach Scan-Cancel loggte `main()` in `app/scanner/run.py` ERROR „Scan-Fehler“ + Traceback (KeyError auf `summary["seen"]`, weil `run_once` bei Cancel nur `{"cancelled": True}` liefert). `main()` erkennt `cancelled` jetzt und loggt keinen Fehler. 1 Regressionstest in test_scanner_loop.py (vorher rot: KeyError -> Scan-Fehler im Log). CHANGELOG [Unreleased].
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (pytest, ruff, mypy --strict, UI-DOM, eslint, prettier, pip-audit)
# review.md — Review-Runde 8

- **Status:** `in_review`
- **Autor (Vibe):** Branch `vibe/docker-subrows-bridge-2c98f8`, Draft-PR folgt, Diff `main..vibe/docker-subrows-bridge-2c98f8`
- **Umfang:** W17 = Backlog #112 #16 + #17. #16 (UI): Container (Kategorie `Container` mit `connected_to`) als Unterzeilen direkt unter ihrem Host in der Tabelle — `renderTable` in app.js sortiert Kinder nach dem Host ein (class `sub-row`, ↳-Einrueckung in styles.css, aria-label `row.subOf` in 6 Sprachen); fehlt der Host im gefilterten Ergebnis, bleibt die Zeile flach. #17 (Scanner/Settings): `NETZ_DOCKER_BRIDGE_SCAN`/`docker_bridge_scan` (config.py, settings_schema.py, SettingsPatch, .env.example, compose) — erreicht die Docker-API keinen Host, scannt `docker.bridge_fallback_stage` die lokalen Bridge-Netze (`DEFAULT_BRIDGE_SUBNETS` = 172.17.0.0/24–172.31.0.0/24, Docker-Default-Pool, je /24 wg. Sweep-Cap) per `discover.discover` und uebernimmt neue Hosts inkl. Port-Scan (pipeline.py); `docker_stage` liefert jetzt ein 4-Tupel inkl. `api_reachable`. Doku: 6 Handbuecher Abschnitt 4, 05-betrieb.md (Env-Tabelle regeneriert), 03-sicherheit.md 2.18, CHANGELOG. Tests: test_docker.py (3 neue #17-Tests, 4-Tupel-Anpassung), UI-Check tests/ui/container_subrows.mjs.
- **Pruefbefehle:** `bash scripts/gate.sh` gruen (pytest, ruff, mypy --strict, UI-DOM ALL PASSED, eslint 0 errors, prettier, pip-audit, env-table check)
- **Offene Fragen:** keine

## Antwort des Reviewers (Claude)

offen

## Ergebnis (Vibe)

- Solo-Session: Diff kalt neu gelesen (Advisor-Ersatz lt. UEBERGABE 9.6); keine unabhaengige Pruefung moeglich — Claude reviewt diese Runde.
