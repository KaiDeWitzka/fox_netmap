# Kampagnenstand – Produktionsreife fox_netmap

- **Stand:** 2026-12-29, `main` 6d6e00a (v2.8.4 + W38 #260, W39 #262/#263, W40 #269/#270/#271, W41 #272).
  **W42 in Arbeit** auf `vibe/w42-pod-readonly-fbf092` (Review-Runde 21 Punkt 3, Vorgabe Kai 2026-12-29:
  Pods nur lesend anzeigen — UI ohne Eingabefelder/Loeschen/Zuordnung, Karte nicht verschiebbar,
  Klick mit lesender Detailansicht; Server lehnt Schreibzugriffe auf Pods mit HTTP 403 ab).
  **Offen aus Runde 21:** Punkte 1+2 (Muss), 4, 5, 6 + Nits — Details in `review.md`, Go von Kai
  ausstehend; Empfehlung Claude: v2.9.0 erst nach den Punkten 1–3.
- **W41-Befund und Fix:** Drei Ursachen in der Node-Zuordnung aus #271: (1) bei Dual-Stack-Nodes ging die
  IPv4-`InternalIP` verloren (nur die letzte Adresse je Node blieb erhalten), (2) alle Pods wurden dem zuletzt
  gefundenen Node zugeordnet statt ihrem eigenen (`spec.nodeName`), (3) der Abgleich lief gegen die veraltete
  `live`-Liste (Snapshot vor dem Proxmox-Merge) und nur gegen das primaere `ip`-Feld. Fix in `app/scanner/k8s.py`
  (`node_internal_ips` liefert alle Adressen, neu `pod_parent_map`) + `pipeline.py` (aktueller Geraetestand statt
  `live`), Parent-MAC normalisiert. 6 Regressionstests vorher rot (u. a. Ende-zu-Ende: Pod am Gateway statt am
  Node), Gate gruen (704 pytest, Coverage 91,2 %). Review-Runde 21 in `review.md` offen (Claude).
- **Nächste Welle:** keine ohne Go von Kai. Nach Merge von W41: Kai prueft nach einem Scan die Log-Zeile
  „Kubernetes: … Pods einem Node im Geraetestand zugeordnet“ und die Tabelle (Pods als Unterzeilen unter `<k3s-host>`);
  Release v2.9.0 (W40 + W41) nur auf Anweisung von Kai.
- **Grundlage:** `docs/produktionsreife/UEBERGABE.md` Abschnitte 9, 10 und 13 (= Abschnitte 9–11 der Vorlage
  `coding_vorlage`); Präzedenz: Chat-Anweisung von Kai > UEBERGABE > AGENT-UEBERGABE.

- **Review-Runde 21 beantwortet (Claude, 2026-12-29): `Nacharbeit`.** W41 ist bestätigt; 2 Muss- und 4 Soll-Punkte betreffen
  den W40-Code, Details in `review.md`. Vorgaben Kai: Pods werden nur angezeigt, nicht bearbeitet, und lösen keinen
  Neugerät-Alarm aus. Empfehlung: v2.9.0 erst nach den Punkten 1 bis 3.

## Offene Fragen

- **W41, beantwortet (Kai 2026-12-29):** `kubectl get nodes -o wide` meldet am Node `<k3s-host>` genau eine
  INTERNAL-IP `<k3s-ip>` (Single-Stack) — dieselbe IP, die der Scan als Geraet `<k3s-host>` fuehrt. Damit
  matcht #272 die Pods nach Merge + Deploy + neuem Scan unter `<k3s-host>` ein. Nachweis im Log ueber die Zeile
  „Kubernetes: … Pods einem Node im Geraetestand zugeordnet“ — die existiert nur im W41-Code und dient
  zugleich als Deploy-Marker, solange die Versionsnummer noch 2.8.4 zeigt.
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

1. Nach Merge von W41: `STAND.md` lesen, Log-/Tabellenpruefung durch Kai abwarten, Go fuer die nächste Welle einholen.
2. Je Welle: Gate (`bash scripts/gate.sh`) → Advisor bzw. `review.md` → ein Commit → STAND/ARCHIV/Checkliste.

## Wellen (je eine Zeile; Details in `ARCHIV.md`)

| Welle   | Ergebnis                                                                                                                                | Commit                                  |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| W0–W8   | Kampagne Produktionsreife, 114/114 Punkte, ZK-13 APPROVED                                                                               | `1d633f1` (#115)                        |
| W9      | OUI-Online-Treffer lokal in `data/oui.txt`                                                                                              | `8d9a105` (#145)                        |
| W10     | Doku-Backlog, Issue #112 nachgezogen                                                                                                    | PR #148 geschlossen, in W11             |
| W11     | TR-064-Hostliste per Bulk-Call                                                                                                          | `87d1abc` (#149)                        |
| W12     | TR-064 Router-Detail Pack 1                                                                                                             | `f25a2b7` (#151)                        |
| W13     | WLAN pro Gerät                                                                                                                          | `863ba1b` (#152)                        |
| W14     | `NETZ_LOG_LEVEL`-Schalter                                                                                                               | `92ce4ab` (#156)                        |
| W15     | Scan abbrechen                                                                                                                          | `df0ce0e` (#157)                        |
| W16     | Regressionstests Settings-Persistenz                                                                                                    | `4a31096` (#158)                        |
| W17     | Container-Unterzeilen + `NETZ_DOCKER_BRIDGE_SCAN`                                                                                       | `9d13d4d` (#160)                        |
| W18     | Scan-Cancel ohne ERROR/Traceback                                                                                                        | `1e059a3` (#161)                        |
| W19     | Platzhalternamen gegen PTR/mDNS, ping schlägt TR-064 `Active=0`                                                                         | `98d690c` (#197)                        |
| W20     | Router-Ports lokal/Internet, FRITZ!Box-Dienste                                                                                          | `5250457` (#214)                        |
| W21/21b | `release.yml` idempotent / Portfreigaben aus der Box-Oberfläche                                                                         | `d708e7f` / `8d87a73`                   |
| W22     | Internet-Ports als Tabelle                                                                                                              | `c3af3da` (#220)                        |
| W23     | Nacharbeit Runde 14                                                                                                                     | `4a1543a` (#222)                        |
| W24     | Regressionstest `release.yml`                                                                                                           | `e481f03` (#223)                        |
| W25     | pf-table ohne Überlauf                                                                                                                  | `6b3688a` (#225)                        |
| W26/26b | Platzhalter `PC-<MAC>` / Onlinehilfe                                                                                                    | `79276f6` / `6b3ab48`                   |
| W27     | einheitliche Port-Tabelle Internet/Router                                                                                               | `6b3ab48` (#229)                        |
| W28/28b | Web-Freigaben als pf-table / Benutzer- und Technikerhandbuch                                                                            | `ef40fcc` / `d071d78`                   |
| W29     | IPv6-Adressen je Gerät + IPv6-Portscan                                                                                                  | `208c3e1` (#233)                        |
| W30     | IPv6 am Anschluss, Präfix automatisch, Geräte nur mit IPv6                                                                              | `21a5506` (#234)                        |
| W31     | Hotfix „database is locked“ (v2.8.1)                                                                                                    | `09afda6` (#236)                        |
| W32     | W19-Teilfixe abgesichert, Handbücher: eine Sitzung je Kennung                                                                           | `baaf0f3` (#240)                        |
| W33     | Nacharbeit Runde 18 (Fokusfalle, marked, Screenreader-Text)                                                                             | `3776d82` (#242)                        |
| W34     | Doku-Hygiene: Konfliktreste + Gate-Test, STAND/ARCHIV/Checkliste                                                                        | #247 (Draft-PR)                         |
| W35     | UI-DOM-Check: Module ohne run()-Export fallen nicht mehr durch                                                                          | `f422110` (#250)                        |
| W36     | Nacharbeit Runde 20: Fokusfallen-Test beweist, ESC bei Fokus auf body, update_vendor/vendor_version für marked                          | `142c3b9` (#253)                        |
| W37     | UI-Nits: Kopfzeile 1440 px, Theme persistiert, Sprachwahl lokal                                                                         | `7cb476d` (#255)                        |
| W38     | Befundkatalog/Wellenplan nach `befunde-und-wellen.md` ausgelagert                                                                       | `9d94df6` (#260)                        |
| W39     | PVE-Gast-IPs/Namen, Geister-Geraete, Kategorien; Release v2.8.4                                                                         | `1fa060e` (#262), `5e7afad` (#263)      |
| W40     | Kubernetes-Erkennung (#269), K8s-Settings (#270), Pods→Node-Mapping (#271)                                                              | `521e993`/`e0ead96`/`f7c6d0e`           |
| W41     | Fix K8s-Node-Zuordnung: Dual-Stack, pod-eigener Node, aktueller Geraetestand                                                            | `6d6e00a` (#272)                        |
| W42     | Pods nur lesend (Runde 21 Punkt 3): UI ohne Edit/Loeschen/Zuordnung, Karte fix, Server 403                                              | Branch `vibe/w42-pod-readonly-fbf092`   |
| W43     | Keine Neugeraet-Alarme fuer Pods (Runde 21 Punkt 4, Vorgabe Kai)                                                                        | Branch `vibe/w43-pod-alarm-fbf092`      |
| W44     | K8s-Robustheit (Runde 21 P.1+2+4+5): CA-Datei sicher, kubeconfig-Fehler ohne Scan-Abbruch, beendete Pods aus, kein AAAA fuer Pods       | Branch `vibe/w44-k8s-robustheit-fbf092` |
| W45     | K8s-Doku (Runde 21 P.6) + Nits: Technikerhandbuch §18 de/en, 6 Handbuecher + Help, Sicherheit/Datenschutz, Token-Warnung, PyYAML direkt | Branch `vibe/w45-k8s-doku-fbf092`       |
