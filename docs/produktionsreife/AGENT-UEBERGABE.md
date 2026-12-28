<!-- Übergabe an den ausführenden Agenten (neuer Chat). Stand: 2026-12-14, fox_netmap v2.8.1. -->

# AGENT-UEBERGABE — fox_netmap / foxhole (Stand 2026-12-14)

**Neuer Chat, erste Nachricht an den Agenten:** `Lies docs/produktionsreife/AGENT-UEBERGABE.md und docs/produktionsreife/UEBERGABE.md (§9 Arbeitsprotokoll). Arbeite danach.`

## 1. Repos und Pfade

- `KaiDeWitzka/fox_netmap` — App (Python/FastAPI + statische UI), lokal `/workspace/github__KaiDeWitzka__fox_netmap`, **public**, main = `e3e65b8` (Version **2.8.1**, dazu W32/W33 unter `[Unreleased]`; letzte Releases v2.7.0 (W26–W28: Onlinehilfe, einheitliche Port-Tabellen, neue Handbücher), v2.8.0 (W29/W30: IPv6 je Gerät, IPv6-Portscan, IPv6 am Anschluss, GHCR `2.8.0@sha256:514013fd…`) und v2.8.1 (W31: Hotfix „database is locked“, Tag auf `09afda6`, GHCR `2.8.1@sha256:c412317d…`)). Kampagnen-Doku in `docs/produktionsreife/` (UEBERGABE.md, checkliste.html, STAND.md, ARCHIV.md, review.md). Stand-Angaben vor Nutzung gegen `git log` und `app/__init__.py` prüfen.
- `KaiDeWitzka/foxhole` — Runtipi-App-Store, lokal `/workspace/github__KaiDeWitzka__foxhole`, **public**, main = `045ba94` (fox_netmap gepinnt auf `2.8.1@sha256:c412317d…`, tipi_version 30, Scanner per `depends_on` erst nach healthy Web, #112).
- Release-Flow ist repo → foxhole direkt (kein Test-Store dazwischen). `knucklebones`, `coding_vorlage`, `kais_wpvep` privat. **Scope: nur fox_netmap** (fox_orgtool nicht im fox_netmap-Kontext erwähnen).
- Tags: `v1.9.0` … `v1.9.7`, `v2.0.0` … `v2.0.2`, `v2.2.2`, `v2.2.3`, `v2.3.0` … `v2.8.1` (`v2.0.3` wurde nie getaggt; deref = jeweiliger Merge-Commit auf main). Zusätzlich gibt es einen Streu-Tag `V2.6.0` (großes V, gleicher Commit wie `v2.6.0`); löschen kann ihn wegen des Tag-Rulesets nur Kai. Tags setzen Kai bzw. Vibe (siehe §5).

## 2. Grundregeln (stehend, von Kai)

- **ÜBERGABE §9.1:** Agent pusht/mergt/taggt **nie** auf main — außer Kai weist es explizit an („merge ist durch", „bitte auf X.Y.Z taggen", „Kannst du den Release durchziehen?"). Normale Arbeit: Branch + Draft-PR; Kai approved und merged im UI und löscht den Arbeits-Branch danach (App-Token kann nicht mergen; Ruleset verlangt 1 Human-Approval bei App-PRs). Der Agent löscht nie Branches selbst.
- Sprache **Deutsch**, Commit-Messages Conventional Commits; in Code-Identifikatoren ae/oe/ue, in Strings echte Umlaute; Trailer `Co-authored-by: KaiDeWitzka <KaiDeWitzka@users.noreply.github.com>`.
- **Keine echten Netzwerkdaten** committen — nur Platzhalter (`<pve-ip>`) und TEST-NET (192.0.2.0/24, 2001:db8::/64, 10.0.0.0/24 in Fixtures).
- Design-Guides (emilkowalski/skills, pbakaus/impeccable) nur für UI/Animation; BSI Grundschutz + DSGVO + WCAG 2.1 AA bedenken; alles in GitHub dokumentieren; bei jedem Merge Doku + CHANGELOG aktualisieren; gehärtetes Image aktuell halten.
- BSI-Anforderungen aus der Stand-der-Technik-Bibliothek
  (<https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek>: Grundschutz++,
  Lieferkettensicherheit, Webserver, Mindeststandard TLS), Zitierweise siehe `UEBERGABE.md` 13.
- Repos bleiben privat, bis Kai freigibt (fox_netmap + foxhole sind public).

## 3. Architektur-Kurzmap (wo eine Änderung hingehört)

- **Version** nur in `app/__init__.py` (`__version__`); `release.yml` prüft `v<__version__> == Tag` → **Bump-PR muss vor dem Tag mergen**.
- **Settings:** Single Source `FIELDS` in `app/settings_schema.py` → `app/config.py` (`Settings`, pydantic, env_prefix `NETZ_`, `env_ignore_empty=True`) → `SettingsPatch` in `app/routers/settings.py` (Test erzwingt Patch == patchable FIELDS) → `validation.validate_patch(data, current=...)` (deutsche Fehlermeldungen; Querfeldprüfungen mit Ist-Zustand). GET maskiert Secrets als `{"configured": bool}`. UI: `app/static/index.html` (Fieldsets `st-group`), `app.js` (load/save/Secret-Clear/validateSettings), `i18n.js` (6 Sprachen; neue Keys als `I18N_EXTRAxx`-Block am Ende + `Object.assign`-Loop; Paritätstest `tests/ui/i18n_parity.mjs`). Compose `docker-compose.yml` (`${VAR:-}`), `.env.example`, `scripts/gen_env_table.py` regeneriert die Env-Tabelle in `docs/05-betrieb.md` (`--check` im Gate).
- **Scanner:** `app/scanner/pipeline.py` (`collect_devices`, Stadien: discover → TR-064 → merge → ports → mDNS/DNS → SNMP → docker → **pve** → finalize; `Ctx` als TypedDict, `docker_parent`/`pve_parent` für „verbunden mit“). Module: `docker.py` (Engine API read-only), `pve.py` (PVE API read-only: nodes, qemu/lxc, config net0..net31, agent IPs, SDN vnets/subnets; Token-Auth `PVEAPIToken`-Header, Secret nie geloggt). `categorize.py` (`CATEGORIES`, `classify(..., is_container=, guest=)` → CT = `Container`/`pve:ct`, VM = `Server/NAS`/`pve:vm`). `run.py` hält den Import-Anker für monkeypatch in Tests.
- **Binaries:** `app/netutil.py::find_bin/resolve_bin` (PATH + `/usr/sbin` etc. — App-User-PATH hat oft kein sbin); `docker/entrypoint.sh` hängt sbin an PATH an (`export PATH="$PATH:…/sbin:/bin"`).
- **Dockerfile-Falle (v1.9.2 gefixt):** `iproute2` hängt von `libcap2-bin` ab — `apt-get purge` entfernte iproute2 als Reverse-Dependency. Jetzt `dpkg --purge --force-depends libcap2-bin`, **kein autoremove**, plus Build-RUN-Check (bricht ab, wenn ip/ping/snmpwalk fehlen) und CI-Runtime-Check im `docker`-Job. Regressionstests in `tests/test_compose.py`.
- **UI nach dem Redesign (v2.2.2):** Design-Tokens (Farben, Radien, Abstände, Schriften) als CSS-Variablen in `app/static/styles.css`, `tests/test_design_tokens.py` verbietet rohe Farbwerte außerhalb der Token-Blöcke. Schriften Inter und JetBrains Mono selbst gehostet (`app/static/fonts/`, keine Anfrage an Dritte). Kopfzeilen-Menüs (Export, Konto, Tabelle „Spalten“) über `setupMenus()` als Disclosure-Muster (`aria-expanded`/`aria-controls`, Esc, Klick außerhalb). Einstellungen mit Seitennavigation `setupSettingsNav()`. Tabelle: Spaltenreihenfolge `fox_table_cols`, Breiten `fox_table_widths` (Startwerte `DEFAULT_COL_WIDTHS`), ausgeblendete Spalten `fox_table_hidden` (Standard `DEFAULT_HIDDEN_COLS`, #202). Karte: Baum-Layout `computeTreePositions()`, Kanten in Automatisch/Hierarchisch per Kantendaten `flow` als `round-taxi` (#201). UI-Tests unter jsdom: `tests/ui/*.mjs` werden von `tests/ui_dom_check.mjs` automatisch gefunden; `tests/ui/harness.mjs` (`makeHarness({devices, storage, …})`, Cytoscape-Stub, `h.cy()`); einzeln per `node -e 'import("./tests/ui/<x>.mjs").then(m=>m.run())'`. Screenshots nur mit TEST-NET-Beispieldaten.
- **Gate:** `bash scripts/gate.sh` = ruff check/format, `mypy --strict app`, pytest+cov ≥ 84, UI-DOM (`node tests/ui_dom_check.mjs`), eslint, prettier (explicit MD-Liste), pip-audit. foxhole: `bun test` (30/30).
- **Rulesets (Rollout erledigt, geprüft 2026-12-01):** fox_netmap 28378316 (main: Checks test 3.14/3.15 (seit 2026-12-06, vorher 3.12/3.13), docker, scan, CodeQL python/javascript, code_scanning CodeQL errors/high; squash/rebase only) + 28378326 (Tags `~ALL`, deletion/update verboten). foxhole 28407214 „Protect main“ (deletion, non_fast_forward, linear history, PR squash/rebase, dismiss stale reviews, `require_extra_approval_for_unattributed_changes`, Checks `test` + `scan` (gitleaks) strict, code_scanning CodeQL errors/high) + 28379713 „Protect tags“ (`~ALL`, deletion/update verboten).
- **foxhole-CI:** `test.yml` (`bun test`), `gitleaks.yml` (Job `scan`, v8.24.3 mit SHA-256), CodeQL Default Setup (Actions + JS/TS), `renovate.yml` (täglich). Alle Workflows `permissions: contents: read` und Actions per SHA gepinnt; `__tests__/workflows.test.ts` erzwingt beides.

## 4. Arbeitsablauf (Stand 2026-12-06)

1. Branch `vibe/<kurz-slug>-<session>` von `origin/main`.
2. Änderungen + Tests; `bash scripts/gate.sh` grün (Exit-Code prüfen, nicht nur grep!); Doku (CHANGELOG `[Unreleased]`, betroffene docs, ggf. 6 Benutzerhandbücher inkl. Kopie in `app/static/help/` und/oder Technikerhandbuch de+en) aktualisieren.
3. Commit (Deutsch, Conventional, Co-authored-by), push, **Draft-PR** mit ausgefülltem `.github/PULL_REQUEST_TEMPLATE.md` (Titel/Body via Datei + `--title "$(cat …)" --body-file …`).
4. PR-URL an Kai melden, CI beobachten (`gh pr checks <nr>`); bei Fehlern Log lesen (`gh run view <id> --job <jobid> --log`), fixen, pushen.
5. **Release** (nur auf explizite Anweisung): Rückweg prüfen (`pruefliste-review.md` Abschnitt 4) → Bump-PR (`__version__`, CHANGELOG `[Unreleased]` → `[X.Y.Z] – <datum>`) → Kai merged → annotierten Tag `vX.Y.Z` auf dem Merge-Commit (`git tag -a … -F <msgfile>`, `git push origin vX.Y.Z`, `git ls-remote` deref prüfen) → Release-Workflow grün prüfen → GitHub-Release-Assets (sbom.cdx.json, sbom.spdx.json, trivy-report.txt) + GHCR-Digest (Registry-API, anonymous token) verifizieren; bei Image-Änderungen Layer-Check (tar-Liste auf `usr/sbin/ip` etc.).
6. foxhole nachziehen (Image-Pin `X.Y.Z@sha256:<index-digest>`, config.json per `bun scripts/update-config.ts apps/fox_netmap/config.json X.Y.Z` (bumped tipi_version+1 + updated_at — Runtipi-Update-Erkennung läuft über tipi_version, NICHT über version/updated_at), ggf. neue Formularfelder), `bun test`, PR. Runtipi: Kai macht „Update App Stores“. **Den foxhole-PR macht genau ein Agent** (bei v1.9.7 gab es doppelt #61/#62). Renovate ist für `ghcr.io/kaidewitzka/fox_netmap` abgeschaltet und kümmert sich nur um die Fremd-Apps (filezilla, jlesage-firefox, psitransfer, whoami).

## 5. Sandbox-Quirks (wichtig!)

- Mutierende `gh api -X PUT/POST/DELETE` ist **blockiert**; `gh pr create/edit/comment`, `gh issue comment`, `gh pr checks/view`, `gh run …` gehen. `gh pr create` manchmal „Network requests via httpie are not allowed“ → retry.
- **/tmp wird zwischen Commands geleert** — Body/Title-Dateien per heredoc schreiben und im SELBEN Befehl an `gh` übergeben.
- Shell ist **sh (dash)**, kein bash; keine assoziativen Arrays.
- **Backticks in Inline-Strings werden ausgeführt** — Nachrichten immer via heredoc-Datei.
- Meine Ausgabe kodiert `· … → „ “` nicht zuverlässig — in Dateien per Python `\uXXXX` oder Regex-Wildcards; **Umlaute passen**.
- App-Token: keine Merges, keine Ruleset-/Tag-Delete-APIs. **Tag-Push liefert in der Claude-Sandbox HTTP 403** (Proxy) — Tags setzen Kai (UI) oder Vibe.
- GraphQL ist gesperrt → `gh api` per REST nutzen (auch PR-Body-Änderungen per `gh api -X PATCH repos/…/pulls/<nr>`, falls `gh pr edit` scheitert). GHCR und Docker Hub sind aus der Sandbox nicht erreichbar → Digest aus dem Run-Log des Release-Workflows lesen.
- PR anlegen per `gh api repos/…/pulls -f title=… -f head=… -f base=main -F draft=true -F body=@<datei>`; Titel/Body ändern per `gh api -X PATCH … --input <json>`. Die Datei immer im selben Befehl frisch schreiben und danach Titel **und** Body prüfen: Eine alte Datei hat bei #233 beides überschrieben, der falsche Titel landete im Squash-Commit.
- DNS-Tests, die echte Namensauflösung brauchen, schlagen lokal fehl; in CI prüfen.

## 6. Bekannte Fallen / Lessons

- Dockerfile: siehe §3 (purge-Cascade, kein autoremove).
- PATH ohne sbin → `find_bin` + Entrypoint-PATH (v1.9.0).
- OUI-Online: HTTP 429/5xx leert das Budget (`budget["left"]=0`) + `warn_once` ohne Traceback (v1.8.1).
- Ruleset „Protect tags“ mit `refs/tags/V*` matcht nie lowercase `v*` (fnmatch case-sensitive) — korrekt: `refs/tags/*`.
- App-geöffnete PRs brauchen 1 Human-Approval (Ruleset `require_extra_approval_for_unattributed_changes`).
- Renovate (foxhole): schreibt mit Secret `RENOVATE_TOKEN` (Fine-grained PAT von Kai, nur foxhole; mit `GITHUB_TOKEN` erstellte PRs starten keine Workflows). `postUpgradeTasks` nutzt `{{newValue}}`, weil `{{newVersion}}` bei reinen Digest-Updates leer ist; `RENOVATE_ALLOWED_COMMANDS` lässt nur `update-config.ts` und `bun install && bun run test` zu. Test `tipiBumpedForImageChange` macht jeden PR rot, der ein Image ändert, ohne `tipi_version` zu bumpen.
- PRs mit Merge-Konflikt starten keine `pull_request`-Workflows: fehlt ein Check, zuerst `mergeable_state` prüfen.
- **Squash-Merge und CHANGELOG:** Zwei parallele PRs mit Einträgen unter `[Unreleased]` kollidieren. Konflikt durch Zusammenführen von `origin/main` in den Arbeits-Branch lösen (Merge-Commit, kein Rebase/Force-Push), beide Einträge behalten.
- **„Update branch“ im GitHub-Web-Editor** hat bei gestapelten PRs schon CHANGELOG-Einträge verloren (#193): danach den Diff von `CHANGELOG.md` prüfen.
- **CI-Concurrency:** `ci.yml` hat `cancel-in-progress`; ein neuer Push bricht den alten Lauf ab, „cancelled“ ist dann kein Fehler.
- **UI-DOM-Check braucht Node ≥ 22:** jsdom 31 zieht `undici`, das unter Node 20 beim Laden mit `TypeError: Cannot read properties of undefined (reading 'bind')` abbricht. CI nutzt die Node-Version des Runners. `node tests/ui/<x>.mjs` allein gibt nichts aus (`standalone()` greift nicht); Einzellauf per `node -e 'import("./tests/ui/<x>.mjs").then(m=>m.run())'`.
- **Konfliktmarker nach Merge:** prettier formt `>>>>>>> x` zu `> > > > > > > x` und `=======` zu `\=======` um; seit W34 findet `tests/test_docs.py::test_keine_konfliktmarker_im_repo` beides.
- **Lokal rot, in CI grün:** `test_oui_online_url_rejects_loopback` braucht echte DNS-Auflösung und scheitert in der Sandbox; die übrigen Gate-Schritte einzeln laufen lassen.
- GHCR-Digest: anonymous token (`ghcr.io/token?scope=repository:…:pull`), dann HEAD/GET manifest mit Accept-Headern, `docker-content-digest` lesen.

## 7. Offenes / Backlog

- Issue **#112** (Backlog-Tracking, offen): umgesetzt #1–3 (TR-064 Bulk-Hostliste, WLAN-Details, Geräteinfos; mit #168 korrigiert: Liste per GET von derselben Box, `<List><Item>`, Band aus `X_AVM-DE_FrequencyBand`, Signal als Qualität 0–100 %), #12/#13 (Docker-Scan, Proxmox VE inkl. SDN), #16/#17 (Container-Ansicht rekursiv, Bridge-Fallback nur für vorhandene Bridges; mit #168 korrigiert). Offen: #14 IPv6, #15 Kubernetes.
- `review.md`: alle Runden bis 19 `approved` oder `erledigt`; Runde 20 (W33) `Nacharbeit` (Review Claude 2026-12-14): Test der Fokusfalle beweist nichts, ESC schließt bei Fokus auf `body` nicht, `update_vendor.mjs` trifft die prettier-gepolsterte Tabelle nicht und `marked` hat keinen Versions-Test. Vorschlag W35.
- **`RENOVATE_TOKEN` läuft am 2027-11-30 ab** — vorher erneuern (gleiche Rechte: Contents/Issues/Pull requests RW, Dependabot alerts R, nur foxhole). Sonst scheitert Renovate still.
- Renovate läuft: erste Fremd-App-Updates #86 (filezilla-Digest) und #87 (whoami v1.12.0) am 06.12. gemerged.
- README-Danke-Bereich (MSW) in fox_netmap PR #136 gemerged.
- Design-Feinschliff nach impeccable erledigt (#204): SVG-Symbole statt ⚙/🌗/↺, Einstellungs-Navigation ohne Seitenbalken; Guard `tests/ui/craft_icons.mjs`.
- Backlog #112 #14 IPv6: Hauptteil mit W29/W30 erledigt (mehrere Adressen je Gerät, IPv6-Portscan, IPv6 am Anschluss, Geräte nur mit IPv6). Offen: Ereignisse/Alarme bei geänderten IPv6-Ports, IPv6-Adressen aus PVE und Docker, Namen per IPv6 (PTR/mDNS), MyFRITZ-IPv6-Freigaben (keine Beispieldaten). Die Tabelle in Issue #112 ist dazu noch nicht nachgezogen.
- Bekannt, noch nicht entschieden: Kopfzeile bricht bei 1440 px um („Konto“ in zweiter Zeile); Konto-Menü: Theme gilt nur bis zum Neuladen, die Sprachwahl dort ändert die Standardsprache für alle.
- Wellennummern doppelt vergeben: W21 (#217 / #218 als W21b), W26 (#227 Namen / #229 Onlinehilfe) und W28 (#231 Web-Freigaben / #230 Handbücher). Zuordnung in `ARCHIV.md`; #233 trägt auf main versehentlich den Betreff „docs(review): Runde 13 …“.
- Nächste Feature-Ideen (mit Kai abstimmen): PVE-Knotendetails (`/nodes/{n}/status`), Guest-OS via `agent/get-osinfo`, `/cluster/resources`; aus TR-064: Geräteklasse der FRITZ!Box als Kategorie-Signal, mehrere MACs eines Repeaters zusammenführen, „Update verfügbar“/„Internet gesperrt“ im Gerätedetail.
