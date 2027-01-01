# Kampagnenstand – Produktionsreife fox_netmap

- **Stand:** 2027-01-01, `main` `74eaf2c` (v2.9.0, W40–W45 gemerged). Zu Beginn keine offenen PRs.
- **W46 in Arbeit:** Branch `vibe/mesh-details-d2a6c3`, explizites Go von Kai am 2027-01-01.
  FRITZ!Mesh-Zusatzfelder aus dem vorhandenen JSON: aktuelle/maximale RX/TX-Raten, RX/TX-dBm,
  `primary_freq`-Band, `phymodes`-Standard, Modell/Hersteller/Firmware und bewertete Uplink-Kandidaten.
- **Umsetzung:** eigener Parser ohne neue Dependency; `devices.mesh` als JSON; Scanner → SQLite →
  `GET /api/device/{mac}` → escaped Detail-Panel in sechs Sprachen. `/api/devices` bleibt ohne `mesh` kompakt.
  Bestehende `parents`-Topologie und TLS-/SSRF-/Größenlimits bleiben erhalten.
- **Nachweise:** Vorher rot: 7 Python-Fehlschläge + 5 UI-Fehlschläge; drei Zusatztests für Master-Fallback,
  Uplink-Limit und PHY-Filter ebenfalls vorher rot. Danach 726 pytest, `mypy --strict app` und alle UI-DOM-Checks grün.
  Vollständiges `scripts/gate.sh` grün: 726 pytest, Coverage 91,42 %, prettier und pip-audit; eslint 0 Errors.
- **Review:** Runde 26 in `review.md` offen. Kein unabhängiger Advisor verfügbar; Diff kalt selbst gelesen,
  Claude-Review über die Datei gemäß Multi-KI-Protokoll ausstehend.

## Entscheidungen (dieses Feature)

- Raten bleiben als kbit/s im JSON und werden erst in der UI in bit/s umgerechnet.
- `phymodes` bezeichnen unterstützte Fähigkeiten, nicht zwingend die ausgehandelte Verbindung.
- Uplinks: aktiv > LAN > kleinere maximale RX/TX-Rate; höchstens 32 Kandidaten, nur bekannte PHY-Modi.
- Kein Home-Assistant-Code, keine `fritzconnection`-Abhängigkeit, keine Versionerhöhung, kein Merge/Release.

## Offene Fragen

- Praxisvalidierung an einer echten FRITZ!Box nach dem Merge durch Kai; der Agent scannt keine echten Netze.
- CI-Ergebnis nach dem Draft-PR abwarten; Review-Antwort in `review.md` einlesen.

## Fortsetzungsschritte

1. Diff nach dem grünen Gate erneut kalt lesen und die Review-Datei finalisieren.
2. Unmittelbar vor dem Push W-/Review-Nummer gegen `origin/main` und offene PRs vergeben, dann ein Commit,
   Push des Arbeits-Branches und Draft-PR. Kai merged und entscheidet über Release/foxhole.

## Wellen (Kurzform)

| Welle   | Ergebnis                                                                  | Commit/Branch              |
| ------- | ------------------------------------------------------------------------- | -------------------------- |
| W40–W45 | Kubernetes-Erkennung, Pod-Readonly/Alarme/Robustheit/Doku; Release v2.9.0 | `74eaf2c` (`main`)         |
| W46     | Mesh-Linkmetriken, Knoten-Metadaten und Uplink-Details                    | `vibe/mesh-details-d2a6c3` |

Ältere Wellen- und Entscheidungsdetails bleiben in `ARCHIV.md`, `review.md` und der Git-History.
