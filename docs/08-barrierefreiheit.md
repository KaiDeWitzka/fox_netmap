# Barrierefreiheit (BITV 2.0 / WCAG 2.1 AA)

Stand: 2026-12-24. Dieses Dokument fasst den rechtlichen Rahmen und den
Umsetzungsstand von fox_netmap zusammen.

## 1. Rechtlicher Rahmen (online geprüft 2026-12-24)

- **BITV 2.0** (gültig seit 25.05.2019, zuletzt geändert 24.10.2023) gilt für
  öffentliche Stellen des Bundes und setzt die EU-Richtlinie 2016/2102 um.
  Nach § 3 Abs. 2 BITV 2.0 wird Konformität **vermutet**, wenn die harmonisierte
  Norm **EN 301 549** in der im Amtsblatt der EU genannten Fassung eingehalten wird.
- Derzeit genannte Fassung: **EN 301 549 V3.2.1** (Durchführungsbeschluss (EU)
  2021/1339) → für Webinhalte verbindlich: **WCAG 2.1, Stufe AA**.
- **Ausblick:** EN 301 549 **V4.1.1** wurde am 02.09.2026 veröffentlicht und
  verweist für Web auf **WCAG 2.2 AA**; die Vermutungswirkung entsteht erst mit
  der Nennung im Amtsblatt der EU (erwartet Dezember 2026). WCAG 2.2 ist
  abwärtskompatibel zu 2.1 AA. Empfehlung: neue Features direkt gegen WCAG 2.2 AA
  entwickeln.
- BITV-Zusatzpflichten: **Erklärung zur Barrierefreiheit** (§ 7 BITV),
  **Feedback-Mechanismus**, Schlichtungshinweis (§ 16 BGG), Startseite mit
  **DGS und Leichter Sprache** (§ 4 BITV).

## 2. Umsetzungsstand in fox_netmap

Anforderung 15 in `docs/01-anforderungen.md` fordert BITV 2.0 / WCAG 2.1 AA.

| Bereich       | Stand                                                                                  | Nachweis                                                                        |
| ------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Kontrast      | Kontrast-Tokens: Text ≥ 4,5:1, Rahmen/Fokus ≥ 3:1                                      | `tests/test_a11y_css.py` (7 Tests, grün)                                        |
| Tastatur      | Tabellenzeilen per Enter, Geräte-Links als Buttons, Spalten per Alt+Pfeil verschiebbar | `docs/01-anforderungen.md` Nr. 15, UI-Tests                                     |
| Live-Regionen | `role=status` / `role=alert` für Statusmeldungen                                       | `app/static/index.html` (47 ARIA-/Rolle-Attribute, 92 ARIA-Nutzungen in `app/`) |
| Semantik      | tablist, `scope=col`, `aria-label`, Skip-Link, sichtbare Login-Labels                  | `app/static/index.html`                                                         |

## 3. Offene Punkte / nicht abgedeckt

- **Kein echter Screenreader-Lauf** in CI; ein manueller BITV-Test (BIK-Prüfverbund)
  steht noch aus.
- **Erklärung zur Barrierefreiheit + Feedback-Mechanismus** (§ 7 BITV) noch nicht in
  der App hinterlegt – relevant bei produktivem Betrieb durch eine öffentliche Stelle.
- DGS / Leichte Sprache: nicht Teil der App.
- **WCAG 2.2 AA:** nach Amtsblatt-Referenzierung der EN 301 549 V4.1.1 umstellen.

## 4. Betriebshinweis

fox_netmap läuft typischerweise lokal/im eigenen Netz (Runtipi) und ist damit nicht
direkt BITV-pflichtig; sobald es öffentlich erreichbar ist, gelten die
Abschnitte 1–3.
