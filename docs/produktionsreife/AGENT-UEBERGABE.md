<!-- Übergabe an den ausführenden Agenten (neuer Chat). Stand: 2026-12-01, fox_netmap v2.0.0. -->

# AGENT-UEBERGABE — fox_netmap / foxhole (Stand 2026-12-04)

**Neuer Chat, erste Nachricht an den Agenten:** `Lies docs/produktionsreife/AGENT-UEBERGABE.md und docs/produktionsreife/UEBERGABE.md (§9 Arbeitsprotokoll). Arbeite danach.`

## 1. Repos und Pfade

- `KaiDeWitzka/fox_netmap` — App (Python/FastAPI + statische UI), lokal `/workspace/github__KaiDeWitzka__fox_netmap`, **public**, main = `6b094ce` (`__version__` 2.0.3 seit Bump #186, **aber kein Tag/Release v2.0.3** – letztes Release v2.0.2; danach Redesign #187–#193 unter `[Unreleased]`). Kampagnen-Doku in `docs/produktionsreife/` (UEBERGABE.md, checkliste.html, STAND.md, ARCHIV.md, review.md). Stand-Angaben vor Nutzung gegen `git log` und `app/__init__.py` prüfen.
- `KaiDeWitzka/foxhole` — Runtipi-App-Store, lokal `/workspace/github__KaiDeWitzka__foxhole`, **public**, main = `e7a86f3` (fox_netmap gepinnt auf `2.0.2@sha256:e905d646…`, tipi_version 21; Store-Logo „Netz-Fuchs“ #83).
- Release-Flow ist repo → foxhole direkt (kein Test-Store dazwischen). `knucklebones`, `coding_vorlage`, `kais_wpvep` privat. **Scope: nur fox_netmap** (fox_orgtool nicht im fox_netmap-Kontext erwähnen).
- Tags: `v1.9.0` … `v1.9.7`, `v2.0.0` … `v2.0.2` (annotiert, deref = jeweiliger Merge-Commit auf main). Tags setzen Kai bzw. Vibe (siehe §5).

## 2. Grundregeln (stehend, von Kai)

- **ÜBERGABE §9.1:** Agent pusht/mergt/taggt **nie** auf main — außer Kai weist es explizit an („merge ist durch", „bitte auf X.Y.Z taggen", „Kannst du den Release durchziehen?"). Normale Arbeit: Branch + Draft-PR; Kai approved und merged im UI und löscht den Arbeits-Branch danach (App-Token kann nicht mergen; Ruleset verlangt 1 Human-Approval bei App-PRs). Der Agent löscht nie Branches selbst.
- Sprache **Deutsch**, Commit-Messages Conventional Commits; in Code-Identifikatoren ae/oe/ue, in Strings echte Umlaute; Trailer `Co-authored-by: KaiDeWitzka <KaiDeWitzka@users.noreply.github.com>`.
- **Keine echten Netzwerkdaten** committen — nur Platzhalter (`<pve-ip>`) und TEST-NET (192.0.2.0/24, 2001:db8::/64, 10.0.0.0/24 in Fixtures).
- Design-Guides (emilkowalski/skills) nur für UI/Animation; BSI Grundschutz + DSGVO + WCAG 2.1 AA bedenken; alles in GitHub dokumentieren; bei jedem Merge Doku + CHANGELOG aktualisieren; gehärtetes Image aktuell halten.
- Repos bleiben privat, bis Kai freigibt (fox_netmap + foxhole sind public).

## 3. Architektur-Kurzmap (wo eine Änderung hingehört)

- **Version** nur in `app/__init__.py` (`__version__`); `release.yml` prüft `v<__version__> == Tag` → **Bump-PR muss vor dem Tag mergen**.
- **Settings:** Single Source `FIELDS` in `app/settings_schema.py` → `app/config.py` (`Settings`, pydantic, env_prefix `NETZ_`, `env_ignore_empty=True`) → `SettingsPatch` in `app/routers/settings.py` (Test erzwingt Patch == patchable FIELDS) → `validation.validate_patch(data, current=...)` (deutsche Fehlermeldungen; Querfeldprüfungen mit Ist-Zustand). GET maskiert Secrets als `{"configured": bool}`. UI: `app/static/index.html` (Fieldsets `st-group`), `app.js` (load/save/Secret-Clear/validateSettings), `i18n.js` (6 Sprachen; neue Keys als `I18N_EXTRAxx`-Block am Ende + `Object.assign`-Loop; Paritätstest `tests/ui/i18n_parity.mjs`). Compose `docker-compose.yml` (`${VAR:-}`), `.env.example`, `scripts/gen_env_table.py` regeneriert die Env-Tabelle in `docs/05-betrieb.md` (`--check` im Gate).
- **Scanner:** `app/scanner/pipeline.py` (`collect_devices`, Stadien: discover → TR-064 → merge → ports → mDNS/DNS → SNMP → docker → **pve** → finalize; `Ctx` als TypedDict, `docker_parent`/`pve_parent` für „verbunden mit“). Module: `docker.py` (Engine API read-only), `pve.py` (PVE API read-only: nodes, qemu/lxc, config net0..net31, agent IPs, SDN vnets/subnets; Token-Auth `PVEAPIToken`-Header, Secret nie geloggt). `categorize.py` (`CATEGORIES`, `classify(..., is_container=, guest=)` → CT = `Container`/`pve:ct`, VM = `Server/NAS`/`pve:vm`). `run.py` hält den Import-Anker für monkeypatch in Tests.
- **Binaries:** `app/netutil.py::find_bin/resolve_bin` (PATH + `/usr/sbin` etc. — App-User-PATH hat oft kein sbin); `docker/entrypoint.sh` hängt sbin an PATH an (`export PATH="$PATH:…/sbin:/bin"`).
- **Dockerfile-Falle (v1.9.2 gefixt):** `iproute2` hängt von `libcap2-bin` ab — `apt-get purge` entfernte iproute2 als Reverse-Dependency. Jetzt `dpkg --purge --force-depends libcap2-bin`, **kein autoremove**, plus Build-RUN-Check (bricht ab, wenn ip/ping/snmpwalk fehlen) und CI-Runtime-Check im `docker`-Job. Regressionstests in `tests/test_compose.py`.
- **Gate:** `bash scripts/gate.sh` = ruff check/format, `mypy --strict app`, pytest+cov ≥ 84, UI-DOM (`node tests/ui_dom_check.mjs`, laedt alle `tests/ui/*.mjs`), eslint, prettier (explicit MD-Liste), pip-audit. foxhole: `bun test` (61).
- **UI nach Redesign (2026-12-04, #187–#193):** Farben nur ueber Tokens in `styles.css` (`:root` dunkel, `html[data-theme="light"]` hell: `--bg --panel --fg --muted --border --line --accent --accent-strong --primary --primary-fg --danger --danger-strong --ok`, Radien, `--ease-out`, `--font-sans/--font-mono`); `tests/test_design_tokens.py` rechnet alle Kontrastpaare nach – neue Farbe = neues Token, nicht ins CSS streuen. Kartenfarben in `MAP_PALETTES` (app.js), `bg` muss `--bg` entsprechen. Schriften Inter + JetBrains Mono selbst gehostet unter `app/static/fonts/` (OFL, THIRD_PARTY.md). Kopfzeile: `.hdr-bar` + `.filter-bar`, Menues Export/Konto per `setupMenus()` (Disclosure, Esc), Kartenwerkzeuge `.map-tools` in `#view-map`; Einstellungen-Navigation `setupSettingsNav()` (aus legend/h2); Tabellen-Startbreiten `DEFAULT_COL_WIDTHS`. Element-IDs sind stabil (Tests). Animation nur nach emilkowalski-Guides (ease-out < 300 ms, `scale(0.97)`, aus bei reduced motion). UI-Harness: Option `storage` setzt `localStorage` vor dem Laden der Skripte.
- **Rulesets (Rollout erledigt, geprüft 2026-12-01):** fox_netmap 28378316 (main: Checks test 3.12/3.13, docker, scan, CodeQL python/javascript, code_scanning CodeQL errors/high; squash/rebase only) + 28378326 (Tags `~ALL`, deletion/update verboten). foxhole 28407214 „Protect main“ (deletion, non_fast_forward, linear history, PR squash/rebase, dismiss stale reviews, `require_extra_approval_for_unattributed_changes`, Checks `test` + `scan` (gitleaks) strict, code_scanning CodeQL errors/high) + 28379713 „Protect tags“ (`~ALL`, deletion/update verboten).
- **foxhole-CI:** `test.yml` (`bun test`), `gitleaks.yml` (Job `scan`, v8.24.3 mit SHA-256), CodeQL Default Setup (Actions + JS/TS), `renovate.yml` (täglich). Alle Workflows `permissions: contents: read` und Actions per SHA gepinnt; `__tests__/workflows.test.ts` erzwingt beides.

## 4. Arbeitsablauf (Stand 2026-12-01)

1. Branch `vibe/<kurz-slug>-<session>` von `origin/main`.
2. Änderungen + Tests; `bash scripts/gate.sh` grün (Exit-Code prüfen, nicht nur grep!); Doku (CHANGELOG `[Unreleased]`, betroffene docs, ggf. 6 Handbücher) aktualisieren.
3. Commit (Deutsch, Conventional, Co-authored-by), push, **Draft-PR** mit ausgefülltem `.github/PULL_REQUEST_TEMPLATE.md` (Titel/Body via Datei + `--title "$(cat …)" --body-file …`).
4. PR-URL an Kai melden, CI beobachten (`gh pr checks <nr>`); bei Fehlern Log lesen (`gh run view <id> --job <jobid> --log`), fixen, pushen.
5. **Release** (nur auf explizite Anweisung): Bump-PR (`__version__`, CHANGELOG `[Unreleased]` → `[X.Y.Z] – <datum>`) → Kai merged → annotierten Tag `vX.Y.Z` auf dem Merge-Commit (`git tag -a … -F <msgfile>`, `git push origin vX.Y.Z`, `git ls-remote` deref prüfen) → Release-Workflow grün prüfen → GitHub-Release-Assets (sbom.cdx.json, sbom.spdx.json, trivy-report.txt) + GHCR-Digest (Registry-API, anonymous token) verifizieren; bei Image-Änderungen Layer-Check (tar-Liste auf `usr/sbin/ip` etc.).
6. foxhole nachziehen (Image-Pin `X.Y.Z@sha256:<index-digest>`, config.json per `bun scripts/update-config.ts apps/fox_netmap/config.json X.Y.Z` (bumped tipi_version+1 + updated_at — Runtipi-Update-Erkennung läuft über tipi_version, NICHT über version/updated_at), ggf. neue Formularfelder), `bun test`, PR. Runtipi: Kai macht „Update App Stores“. **Den foxhole-PR macht genau ein Agent** (bei v1.9.7 gab es doppelt #61/#62). Renovate ist für `ghcr.io/kaidewitzka/fox_netmap` abgeschaltet und kümmert sich nur um die Fremd-Apps (filezilla, jlesage-firefox, psitransfer, whoami).

## 5. Sandbox-Quirks (wichtig!)

- Mutierende `gh api -X PUT/POST/DELETE` ist **blockiert**; `gh pr create/edit/comment`, `gh issue comment`, `gh pr checks/view`, `gh run …` gehen. `gh pr create` manchmal „Network requests via httpie are not allowed“ → retry.
- **/tmp wird zwischen Commands geleert** — Body/Title-Dateien per heredoc schreiben und im SELBEN Befehl an `gh` übergeben.
- Shell ist **sh (dash)**, kein bash; keine assoziativen Arrays.
- **Backticks in Inline-Strings werden ausgeführt** — Nachrichten immer via heredoc-Datei.
- Meine Ausgabe kodiert `· … → „ “` nicht zuverlässig — in Dateien per Python `\uXXXX` oder Regex-Wildcards; **Umlaute passen**.
- App-Token: keine Merges, keine Ruleset-/Tag-Delete-APIs. **Tag-Push liefert in der Claude-Sandbox HTTP 403** (Proxy) — Tags setzen Kai (UI) oder Vibe.
- GraphQL ist gesperrt → `gh api` per REST nutzen (auch PR-Body-Änderungen per `gh api -X PATCH repos/…/pulls/<nr>`, falls `gh pr edit` scheitert). GHCR und Docker Hub sind aus der Sandbox nicht erreichbar → Digest aus dem Run-Log des Release-Workflows lesen.
- DNS-Tests, die echte Namensauflösung brauchen, schlagen lokal fehl; in CI prüfen.

## 6. Bekannte Fallen / Lessons

- Dockerfile: siehe §3 (purge-Cascade, kein autoremove).
- PATH ohne sbin → `find_bin` + Entrypoint-PATH (v1.9.0).
- OUI-Online: HTTP 429/5xx leert das Budget (`budget["left"]=0`) + `warn_once` ohne Traceback (v1.8.1).
- Ruleset „Protect tags“ mit `refs/tags/V*` matcht nie lowercase `v*` (fnmatch case-sensitive) — korrekt: `refs/tags/*`.
- App-geöffnete PRs brauchen 1 Human-Approval (Ruleset `require_extra_approval_for_unattributed_changes`).
- Renovate (foxhole): schreibt mit Secret `RENOVATE_TOKEN` (Fine-grained PAT von Kai, nur foxhole; mit `GITHUB_TOKEN` erstellte PRs starten keine Workflows). `postUpgradeTasks` nutzt `{{newValue}}`, weil `{{newVersion}}` bei reinen Digest-Updates leer ist; `RENOVATE_ALLOWED_COMMANDS` lässt nur `update-config.ts` und `bun install && bun run test` zu. Test `tipiBumpedForImageChange` macht jeden PR rot, der ein Image ändert, ohne `tipi_version` zu bumpen.
- PRs mit Merge-Konflikt starten keine `pull_request`-Workflows: fehlt ein Check, zuerst `mergeable_state` prüfen.
- **Squash-Merge + CHANGELOG:** Ein Branch, der vor einem Release abzweigt, landet mit seinem `[Unreleased]`-Eintrag nach dem Release-Merge unter der neuen Versionsnummer (passiert mit #187 → `[2.0.3]`, in #189 korrigiert). Nach jedem Merge pruefen, ob neue Eintraege unter `[Unreleased]` stehen.
- **Gestapelte PRs** (Etappe N auf Branch N-1): nach Squash-Merge des Vorgaengers Konflikt in jeder geaenderten Datei; per Merge-Commit `origin/main` nachziehen, eigene Seite nur nach Hunk-Pruefung uebernehmen (main kann Neues mitbringen). „Update branch“ im GitHub-Web-Editor kann CHANGELOG-Eintraege ersetzen statt ergaenzen (#193) – danach Diff gegen den eigenen Commit pruefen. Besser: erst mergen, dann die naechste Etappe von `main`.
- `ci.yml` hat `concurrency: ci-${{ github.ref }}` mit `cancel-in-progress`: ein „cancelled“-Lauf heisst meist, dass ein neuerer Lauf derselben Ref laeuft (z. B. nach „Update branch“); `gh run rerun` des alten Laufs wird ebenfalls abgebrochen – auf den neuen Kopf-Commit warten.
- GHCR-Digest: anonymous token (`ghcr.io/token?scope=repository:…:pull`), dann HEAD/GET manifest mit Accept-Headern, `docker-content-digest` lesen.

## 7. Offenes / Backlog

- **Release v2.0.3 unvollstaendig:** Bump #186 ist gemergt (`c9dc09d`, `__version__` 2.0.3, CHANGELOG `[2.0.3]`), Tag und GitHub-Release fehlen; foxhole steht auf 2.0.2. Entscheidung Kai: v2.0.3 nachtaggen (auf `c9dc09d`) oder direkt naechste Version mit Redesign. Tag-Push geht aus der Claude-Sandbox nicht (403).
- **Redesign erledigt** (Go von Kai, 2026-12-04): Etappen 1–4 #188–#191, Logo #187 + foxhole #83, Startbreiten #192, Einstellungen-Navigation #193. Vorlage: Design-Leinwand „fox_netmap – Designvorschlag & Logo“ (claude.ai-Artefakt). Bewusste Abweichungen: Kanten gerade, Detail-Gruppen statt Tabs, Einstellungen als breite Seitenleiste statt Modal.
- Issue **#112** (Backlog-Tracking, offen): umgesetzt #1–3 (TR-064 Bulk-Hostliste, WLAN-Details, Geräteinfos; mit #168 korrigiert: Liste per GET von derselben Box, `<List><Item>`, Band aus `X_AVM-DE_FrequencyBand`, Signal als Qualität 0–100 %), #12/#13 (Docker-Scan, Proxmox VE inkl. SDN), #16/#17 (Container-Ansicht rekursiv, Bridge-Fallback nur für vorhandene Bridges; mit #168 korrigiert). Offen: #14 IPv6, #15 Kubernetes.
- `review.md`: alle 9 Runden `approved` (Re-Review durch Vibe, #174).
- **`RENOVATE_TOKEN` läuft am 2027-11-30 ab** — vorher erneuern (gleiche Rechte: Contents/Issues/Pull requests RW, Dependabot alerts R, nur foxhole). Sonst scheitert Renovate still.
- filezilla-Digest-Update 3.69.6 von Hand umgesetzt (foxhole #68); Renovate raeumt seinen alten Branch `renovate/linuxserver-filezilla-3.69.6` beim naechsten Lauf selbst ab.
- README-Danke-Bereich (MSW) in fox_netmap PR #136 gemerged.
- Nächste Feature-Ideen (mit Kai abstimmen): PVE-Knotendetails (`/nodes/{n}/status`), Guest-OS via `agent/get-osinfo`, `/cluster/resources`.
