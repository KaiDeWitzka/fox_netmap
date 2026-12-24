# Accessibility (BITV 2.0 / WCAG 2.1 AA)

Status: 2026-12-24. This document summarises the legal framework and the
implementation status of fox_netmap.

## 1. Legal framework (checked online 2026-12-24)

- **BITV 2.0** (in force since 25 May 2019, last amended 24 Oct 2023) applies to
  federal public bodies and implements EU Directive 2016/2102. Under § 3 (2)
  BITV 2.0, conformity is **presumed** if the harmonised standard **EN 301 549**
  in the version cited in the Official Journal of the EU is met.
- Currently cited version: **EN 301 549 V3.2.1** (Implementing Decision (EU)
  2021/1339) → binding for web content: **WCAG 2.1, Level AA**.
- **Outlook:** EN 301 549 **V4.1.1** was published on 2 Sep 2026 and references
  **WCAG 2.2 AA** for web; the presumption of conformity only arises once cited in
  the Official Journal (expected December 2026). WCAG 2.2 is backwards compatible
  with 2.1 AA. Recommendation: develop new features against WCAG 2.2 AA.
- BITV obligations beyond EN 301 549: **accessibility statement** (§ 7 BITV),
  **feedback mechanism**, conciliation reference (§ 16 BGG), home page with
  **German Sign Language and Easy Language** (§ 4 BITV).

## 2. Implementation status in fox_netmap

Requirement 15 in `docs/01-anforderungen.md` mandates BITV 2.0 / WCAG 2.1 AA.

| Area         | Status                                                                       | Evidence                                                                    |
| ------------ | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Contrast     | contrast tokens: text ≥ 4.5:1, borders/focus ≥ 3:1                           | `tests/test_a11y_css.py` (7 tests, green)                                   |
| Keyboard     | table rows via Enter, device links as buttons, columns movable via Alt+arrow | `docs/01-anforderungen.md` item 15, UI tests                                |
| Live regions | `role=status` / `role=alert` for status messages                             | `app/static/index.html` (47 ARIA/role attributes, 92 ARIA usages in `app/`) |
| Semantics    | tablist, `scope=col`, `aria-label`, skip link, visible login labels          | `app/static/index.html`                                                     |

## 3. Open items / not covered

- **No real screen reader run** in CI; a manual BITV test (BIK test alliance) is
  still pending.
- **Accessibility statement + feedback mechanism** (§ 7 BITV) not yet built into the
  app – relevant when operated productively by a public body.
- DGS / Easy Language: not part of the app.
- **WCAG 2.2 AA:** switch once EN 301 549 V4.1.1 is cited in the Official Journal.

## 4. Operating note

fox_netmap typically runs locally/on your own network (Runtipi) and is therefore
not directly subject to BITV; once publicly reachable, sections 1–3 apply.
