# Kampagnenstand – Produktionsreife fox_netmap

- **W39 (Kai-Go 2026-12-26)** auf `vibe/pve-gast-ips-dnf9`, Basis `main` d0c121a (v2.8.3): IPs und Namen der
  Proxmox-Gäste, Grund für fehlende IP, Geister-Geräte `ip:<IPv6>`, Kategorie der PVE-Gäste
  (Kai-Go 2026-12-27), Testsuite nur noch gegen localhost. PR #262. W38 ist durch #260 belegt.
- **Stand:** 2026-12-14, `main` e3e65b8 (v2.8.1 + W32 #240, W33 #242, Dependabot #243–#245). **W34 in Arbeit** auf
  `vibe/w34-doku-hygiene-4981f3` (Kai-Go 2026-12-14): Konfliktreste aus #242 in `STAND.md`/`CHANGELOG.md`
  entfernt + Gate-Test, `STAND.md` gekürzt (Verlauf nach `ARCHIV.md`), Checkliste und `review.md` nachgezogen.
  Review-Runde 20 (W33) beantwortet (Kai-Go): `Nacharbeit`, drei Soll-Punkte.
- **W38 (Kai-Go 2026-12-22):** Befundkatalog und Wellenplan aus `UEBERGABE.md` nach
  `befunde-und-wellen.md` ausgelagert (2358 → rund 1030 Zeilen), Draft-PR. Abschnitt 10 folgt per
  Sync aus `coding_vorlage`, sobald Kai ihn anweist.
- **Nächste Welle:** keine ohne Go von Kai. Vorschlag **W35** = Nacharbeit Runde 20 (Test der Fokusfalle, ESC mit
  Fokus auf `body`, `update_vendor.mjs`-Regexe + `vendor_version.mjs` für `marked`).
- **Dependabot:** #244 uv 0.13.15 im Image und #245 setup-uv 10.4.2 am 2026-12-14 gemerged (`e3e65b8`); nach dem
  nächsten Release Image-Digest + Trivy prüfen. Offen: #246 Python-Minor/Patch (fastapi 0.165.2 u. a.), CI grün.
- **Grundlage:** `docs/produktionsreife/UEBERGABE.md` Abschnitte 9, 10 und 13 (= Abschnitte 9–11 der Vorlage
  `coding_vorlage`); Präzedenz: Chat-Anweisung von Kai > UEBERGABE > AGENT-UEBERGABE.

## Offene Fragen

- Release v2.8.2 (W32–W34 unter `[Unreleased]`) nur auf Anweisung von Kai.
- UI-Nits durch W37 erledigt: Kopfzeile einzeilig bis 1440 px (Kopf-Buttons nowrap, Suche schrumpft auf
  120 px), Theme-Wechsel im Konto-Menü persistiert serverseitig, Sprachwahl im Konto-Menü ist lokal
  (nur Settings-Formular ändert die globale Sprache).
- Backlog #112: #14 IPv6-Reste (Alarme bei geänderten IPv6-Ports, IPv6 aus PVE/Docker, Namen per IPv6,
  MyFRITZ-IPv6-Freigaben ohne Beispieldaten), #15 Kubernetes. Die Tabelle im Issue ist seit W29/W30 nicht
  nachgezogen.
- Lokal: Der UI-DOM-Check braucht Node ≥ 22 (jsdom 31/undici); mit Node 20 scheitert `undici` beim Laden.

## Entscheidungen (Kurzform)

- E-3 = C (TR-064 HTTPS→HTTP-Rückfall bleibt, Restrisiko in `03-sicherheit.md` §4); E-1, E-2, E-4 bis E-7 nach
  Empfehlung. OUI-Online bleibt opt-in (Kai, 2026-11-29). Details in `docs/entscheidungen.md` und `ARCHIV.md`.
- **W34, Neufund NF-1:** Neue Funde heißen hier `NF-<n>`, weil `N-1` bis `N-6` schon Befund-IDs des Katalogs sind.
  NF-1 = Konfliktmarker auf `main` nach #242, vom Gate nicht erkannt (prettier formt sie zu `> > > …` und
  `\=======` um).
- **W34, review.md:** Überschriften der Runden 1–9 trugen doppelte Ziffern („Runde 11“ … „99“); korrigiert. Die
  Namen 10b/11b bleiben, weil sie in Commits und PR-Titeln stehen.

## Fortsetzungsschritte

1. Nach Merge von W34: `STAND.md` lesen, Go von Kai für W35 abwarten.
2. Je Welle: Gate (`bash scripts/gate.sh`) → Advisor bzw. `review.md` → ein Commit → STAND/ARCHIV/Checkliste.

## Wellen (je eine Zeile; Details in `ARCHIV.md`)

| Welle   | Ergebnis                                                                                                       | Commit                           |
| ------- | -------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| W0–W8   | Kampagne Produktionsreife, 114/114 Punkte, ZK-13 APPROVED                                                      | `1d633f1` (#115)                 |
| W9      | OUI-Online-Treffer lokal in `data/oui.txt`                                                                     | `8d9a105` (#145)                 |
| W10     | Doku-Backlog, Issue #112 nachgezogen                                                                           | PR #148 geschlossen, in W11      |
| W11     | TR-064-Hostliste per Bulk-Call                                                                                 | `87d1abc` (#149)                 |
| W12     | TR-064 Router-Detail Pack 1                                                                                    | `f25a2b7` (#151)                 |
| W13     | WLAN pro Gerät                                                                                                 | `863ba1b` (#152)                 |
| W14     | `NETZ_LOG_LEVEL`-Schalter                                                                                      | `92ce4ab` (#156)                 |
| W15     | Scan abbrechen                                                                                                 | `df0ce0e` (#157)                 |
| W16     | Regressionstests Settings-Persistenz                                                                           | `4a31096` (#158)                 |
| W17     | Container-Unterzeilen + `NETZ_DOCKER_BRIDGE_SCAN`                                                              | `9d13d4d` (#160)                 |
| W18     | Scan-Cancel ohne ERROR/Traceback                                                                               | `1e059a3` (#161)                 |
| W19     | Platzhalternamen gegen PTR/mDNS, ping schlägt TR-064 `Active=0`                                                | `98d690c` (#197)                 |
| W20     | Router-Ports lokal/Internet, FRITZ!Box-Dienste                                                                 | `5250457` (#214)                 |
| W21/21b | `release.yml` idempotent / Portfreigaben aus der Box-Oberfläche                                                | `d708e7f` / `8d87a73`            |
| W22     | Internet-Ports als Tabelle                                                                                     | `c3af3da` (#220)                 |
| W23     | Nacharbeit Runde 14                                                                                            | `4a1543a` (#222)                 |
| W24     | Regressionstest `release.yml`                                                                                  | `e481f03` (#223)                 |
| W25     | pf-table ohne Überlauf                                                                                         | `6b3688a` (#225)                 |
| W26/26b | Platzhalter `PC-<MAC>` / Onlinehilfe                                                                           | `79276f6` / `6b3ab48`            |
| W27     | einheitliche Port-Tabelle Internet/Router                                                                      | `6b3ab48` (#229)                 |
| W28/28b | Web-Freigaben als pf-table / Benutzer- und Technikerhandbuch                                                   | `ef40fcc` / `d071d78`            |
| W29     | IPv6-Adressen je Gerät + IPv6-Portscan                                                                         | `208c3e1` (#233)                 |
| W30     | IPv6 am Anschluss, Präfix automatisch, Geräte nur mit IPv6                                                     | `21a5506` (#234)                 |
| W31     | Hotfix „database is locked“ (v2.8.1)                                                                           | `09afda6` (#236)                 |
| W32     | W19-Teilfixe abgesichert, Handbücher: eine Sitzung je Kennung                                                  | `baaf0f3` (#240)                 |
| W33     | Nacharbeit Runde 18 (Fokusfalle, marked, Screenreader-Text)                                                    | `3776d82` (#242)                 |
| W34     | Doku-Hygiene: Konfliktreste + Gate-Test, STAND/ARCHIV/Checkliste                                               | #247 (Draft-PR)                  |
| W35     | UI-DOM-Check: Module ohne run()-Export fallen nicht mehr durch                                                 | `f422110` (#250)                 |
| W36     | Nacharbeit Runde 20: Fokusfallen-Test beweist, ESC bei Fokus auf body, update_vendor/vendor_version für marked | `142c3b9` (#253)                 |
| W37     | UI-Nits: Kopfzeile 1440 px, Theme persistiert, Sprachwahl lokal                                                | Branch `vibe/w37-ui-nits-1ddfa2` |
