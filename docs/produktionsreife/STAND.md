# Kampagnenstand – Produktionsreife fox_netmap

- **Stand:** 2027-01-02, `main` `8e53bd8` (#283 gemerged). W47 ist abgeschlossen; Release **v2.11.0** wird auf `vibe/release-2.11.0-d2a6c3` vorbereitet.
- **W46 / Review-Runde 26:** Mesh-Zusatzfelder aus dem vorhandenen FRITZ!Mesh-JSON: letzte/maximale RX/TX-Raten, RX/TX-dBm, `primary_freq`-Band, `phymodes`-Standard, Modell/Hersteller/Firmware und bewertete Verbindungen zum aktuellen Elternknoten. Eigener Parser ohne neue Dependency; `devices.mesh` → Detail-API → escaped Panel in sechs Sprachen; `/api/devices` bleibt kompakt.
- **Review-Stand:** Runde 26 ist validiert; Runde 27 einschließlich Nit 1 ist von Claude **APPROVED** (`f55c3cc`, `acc31b8`). Kai hat #283 als `8e53bd8` gemerged.
- **Aktuelle Nachweise:** Main-CI, Main-Scan, CodeQL und Gitleaks auf `8e53bd8` grün. Gate: 732 pytest, Coverage 91,35 %, UI-DOM, eslint 0 Errors, prettier und pip-audit. SBOM/Trivy-Artefakte sind valide; keine fixbaren HIGH/CRITICAL-Befunde, der Rohbericht enthält ungefixte HIGH und den dokumentierten mittleren Pillow-Befund. Rückweg: v2.10.0-Digest `sha256:10acfe39…` abrufbar; v2.10.0-TestClient mit v2.11.0-migrierter Test-DB erfolgreich (Health/Devices HTTP 200).
- **Grundlage:** `docs/produktionsreife/UEBERGABE.md` Abschnitte 9, 10 und 13 (= Abschnitte 9–11 der Vorlage `coding_vorlage`); Präzedenz: Chat-Anweisung von Kai > UEBERGABE > AGENT-UEBERGABE.

## Offene Fragen

- Backlog #112: #14 IPv6-Reste (Alarme bei geänderten IPv6-Ports, IPv6 aus PVE/Docker, Namen per IPv6, MyFRITZ-IPv6-Freigaben ohne Beispieldaten), #15 Kubernetes. Die Tabelle im Issue ist seit W29/W30 nicht nachgezogen.
- Lokal: Der UI-DOM-Check braucht **Node ≥ 22** (jsdom 31/undici); mit Node 20 scheitert `undici` beim Laden.

## Entscheidungen (Kurzform)

- Raten bleiben als kbit/s im JSON und werden erst in der UI in bit/s umgerechnet; RX/TX und RCPI werden auf die Sicht des Kindgeräts normalisiert.
- `phymodes` bezeichnen unterstützte Fähigkeiten, nicht zwingend die ausgehandelte Verbindung.
- Uplinks: aktiv > LAN > kleinere maximale RX/TX-Rate; höchstens 32 Kandidaten zum aktuellen Elternknoten, nur bekannte PHY-Modi.
- Erfolgreicher Mesh-Abruf ersetzt alte Werte auch durch `{}`; fehlgeschlagener/deaktivierter Abruf erhält den letzten Stand.
- **W47:** `mesh_updated_at` folgt denselben Freshness-Regeln. Bestandswerte werden aus `last_seen` (Fallback `first_seen`) datiert. Nach Kai-Entscheidung zu Nit 1 heißt die RX/TX-Rate immer „Letzte Mesh-Rate“ – unabhängig vom Gerätestatus und auch in der Uplink-Liste; `d.meshRateLastKnown` und die Statusabfrage entfallen. Maximalrate und Mesh-Datenstand bleiben. Der manuelle JSON-Download verwendet `YYYY-MM-DD_HH-MM-SS_netmap.json` in UTC.
- E-3 = C (TR-064 HTTPS→HTTP-Rückfall bleibt, Restrisiko in `03-sicherheit.md` §4); E-1, E-2, E-4 bis E-7 nach Empfehlung. OUI-Online bleibt opt-in (Kai, 2026-11-29). Details in `docs/entscheidungen.md` und `ARCHIV.md`.
- **W34, Neufund NF-1:** Neue Funde heißen `NF-<n>`, weil `N-1` bis `N-6` bereits Befund-IDs sind. NF-1 waren Konfliktmarker auf `main` nach #242, die der Gate nicht erkannte.
- **W34, review.md:** Doppelte Ziffern in den Überschriften der Runden 1–9 wurden korrigiert; die Namen 10b/11b bleiben wegen Commits und PR-Titeln erhalten.
- Kein Home-Assistant-Code und keine `fritzconnection`-Abhängigkeit. Release v2.11.0 ausschließlich auf ausdrückliche Anweisung von Kai; keine neue Welle ohne Go.

## Fortsetzungsschritte

1. Release v2.11.0: Bump-PR und CI prüfen; Kai merged im UI. Danach annotierten Tag pushen sowie Release-Workflow, SBOM/Trivy-Assets und GHCR-Digest verifizieren.
2. Danach foxhole mit Image-Digest und `tipi_version` nachziehen. Keine neue Welle ohne explizites Go.
3. Je Welle: Gate (`bash scripts/gate.sh`) → Advisor bzw. `review.md` → ein Commit → STAND/ARCHIV/Checkliste.

## Wellen (je eine Zeile; Details in `ARCHIV.md`)

| Welle   | Ergebnis                                                                                                                                | Commit                             |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------- |
| W0–W8   | Kampagne Produktionsreife, 114/114 Punkte, ZK-13 APPROVED                                                                               | `1d633f1` (#115)                   |
| W9      | OUI-Online-Treffer lokal in `data/oui.txt`                                                                                              | `8d9a105` (#145)                   |
| W10     | Doku-Backlog, Issue #112 nachgezogen                                                                                                    | PR #148 geschlossen, in W11        |
| W11     | TR-064-Hostliste per Bulk-Call                                                                                                          | `87d1abc` (#149)                   |
| W12     | TR-064 Router-Detail Pack 1                                                                                                             | `f25a2b7` (#151)                   |
| W13     | WLAN pro Gerät                                                                                                                          | `863ba1b` (#152)                   |
| W14     | `NETZ_LOG_LEVEL`-Schalter                                                                                                               | `92ce4ab` (#156)                   |
| W15     | Scan abbrechen                                                                                                                          | `df0ce0e` (#157)                   |
| W16     | Regressionstests Settings-Persistenz                                                                                                    | `4a31096` (#158)                   |
| W17     | Container-Unterzeilen + `NETZ_DOCKER_BRIDGE_SCAN`                                                                                       | `9d13d4d` (#160)                   |
| W18     | Scan-Cancel ohne ERROR/Traceback                                                                                                        | `1e059a3` (#161)                   |
| W19     | Platzhalternamen gegen PTR/mDNS, ping schlägt TR-064 `Active=0`                                                                         | `98d690c` (#197)                   |
| W20     | Router-Ports lokal/Internet, FRITZ!Box-Dienste                                                                                          | `5250457` (#214)                   |
| W21/21b | `release.yml` idempotent / Portfreigaben aus der Box-Oberfläche                                                                         | `d708e7f` / `8d87a73`              |
| W22     | Internet-Ports als Tabelle                                                                                                              | `c3af3da` (#220)                   |
| W23     | Nacharbeit Runde 14                                                                                                                     | `4a1543a` (#222)                   |
| W24     | Regressionstest `release.yml`                                                                                                           | `e481f03` (#223)                   |
| W25     | pf-table ohne Überlauf                                                                                                                  | `6b3688a` (#225)                   |
| W26/26b | Platzhalter `PC-<MAC>` / Onlinehilfe                                                                                                    | `79276f6` / `6b3ab48`              |
| W27     | einheitliche Port-Tabelle Internet/Router                                                                                               | `6b3ab48` (#229)                   |
| W28/28b | Web-Freigaben als pf-table / Benutzer- und Technikerhandbuch                                                                            | `ef40fcc` / `d071d78`              |
| W29     | IPv6-Adressen je Gerät + IPv6-Portscan                                                                                                  | `208c3e1` (#233)                   |
| W30     | IPv6 am Anschluss, Präfix automatisch, Geräte nur mit IPv6                                                                              | `21a5506` (#234)                   |
| W31     | Hotfix „database is locked“ (v2.8.1)                                                                                                    | `09afda6` (#236)                   |
| W32     | W19-Teilfixe abgesichert, Handbücher: eine Sitzung je Kennung                                                                           | `baaf0f3` (#240)                   |
| W33     | Nacharbeit Runde 18 (Fokusfalle, marked, Screenreader-Text)                                                                             | `3776d82` (#242)                   |
| W34     | Doku-Hygiene: Konfliktreste + Gate-Test, STAND/ARCHIV/Checkliste                                                                        | `ce0f907` (#247)                   |
| W35     | UI-DOM-Check: Module ohne run()-Export fallen nicht mehr durch                                                                          | `f422110` (#250)                   |
| W36     | Nacharbeit Runde 20: Fokusfallen-Test, ESC bei Fokus auf body, marked-Versionsprüfung                                                   | `142c3b9` (#253)                   |
| W37     | UI-Nits: Kopfzeile 1440 px, Theme persistiert, Sprachwahl lokal                                                                         | `7cb476d` (#255)                   |
| W38     | Befundkatalog/Wellenplan nach `befunde-und-wellen.md` ausgelagert                                                                       | `9d94df6` (#260)                   |
| W39     | PVE-Gast-IPs/Namen, Geister-Geraete, Kategorien; Release v2.8.4                                                                         | `1fa060e` (#262), `5e7afad` (#263) |
| W40     | Kubernetes-Erkennung (#269), K8s-Settings (#270), Pods→Node-Mapping (#271)                                                              | `521e993`/`e0ead96`/`f7c6d0e`      |
| W41     | Fix K8s-Node-Zuordnung: Dual-Stack, pod-eigener Node, aktueller Geraetestand                                                            | `6d6e00a` (#272)                   |
| W42     | Pods nur lesend (Runde 21 Punkt 3): UI ohne Edit/Loeschen/Zuordnung, Karte fix, Server 403                                              | `2a952fc` (#275)                   |
| W43     | Keine Neugeraet-Alarme fuer Pods (Runde 21 Punkt 4, Vorgabe Kai)                                                                        | `7d5dad9` (#276)                   |
| W44     | K8s-Robustheit (Runde 21 P.1+2+4+5): CA-Datei sicher, kubeconfig-Fehler ohne Scan-Abbruch, beendete Pods aus, kein AAAA fuer Pods       | `2d2a6f9` (#277)                   |
| W45     | K8s-Doku (Runde 21 P.6) + Nits: Technikerhandbuch §18 de/en, 6 Handbuecher + Help, Sicherheit/Datenschutz, Token-Warnung, PyYAML direkt | `d0d6782` (#278)                   |
| W46     | Mesh-Linkmetriken, Knoten-Metadaten und Uplink-Details; Runde 26 approved und gemerged                                                  | `4c3b9d4` (#280)                   |
| W47     | Mesh-Datenstand, einheitliche letzte Mesh-Rate und datumsbasierter JSON-Download; Runde 27 approved und gemerged                        | `8e53bd8` (#283)                   |
