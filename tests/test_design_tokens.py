"""Redesign Etappe 1 (Kai, 2026-12-04): Design-Tokens und selbst gehostete Schriften.

Prueft die Farb-Tokens beider Themes direkt aus styles.css gegen WCAG 2.1 AA (Text >= 4,5:1,
Rahmen/Grafik >= 3:1), dass Schriften nur aus /static/fonts kommen (keine Anfragen an Dritte)
und dass Kartenfarben und PDF-Hintergrund dieselben Tokens nutzen.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "app" / "static"
CSS = (STATIC / "styles.css").read_text(encoding="utf-8")
JS = (STATIC / "app.js").read_text(encoding="utf-8")

REQUIRED = (
    "--bg", "--panel", "--fg", "--muted", "--border", "--line", "--accent", "--accent-strong",
    "--primary", "--primary-fg", "--danger", "--danger-strong", "--ok",
)  # fmt: skip


def _block(selector: str) -> str:
    start = CSS.index(selector + " {")
    return CSS[start : CSS.index("}", start)]


def _tokens(selector: str) -> dict[str, str]:
    return {k: v.strip().lower() for k, v in re.findall(r"(--[\w-]+):\s*([^;]+);", _block(selector))}


def _lum(hexc: str) -> float:
    h = hexc.lstrip("#")
    vals = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a: str, b: str) -> float:
    l1, l2 = sorted([_lum(a), _lum(b)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


THEMES = {"dark": ":root", "light": 'html[data-theme="light"]'}


def test_tokens_in_beiden_themes_vollstaendig():
    for name, sel in THEMES.items():
        tok = _tokens(sel)
        missing = [k for k in REQUIRED if not re.fullmatch(r"#[0-9a-f]{6}", tok.get(k, ""))]
        assert not missing, (name, missing)
    root = _tokens(":root")
    for k in ("--font-sans", "--font-mono", "--radius", "--radius-lg", "--ease-out"):
        assert k in root, k


def test_token_kontraste_wcag_aa():
    text_pairs = [("--fg", "--bg"), ("--fg", "--panel"), ("--muted", "--bg"), ("--muted", "--panel"),
                  ("--accent", "--bg"), ("--accent", "--panel"), ("--danger", "--bg"), ("--danger", "--panel"),
                  ("--primary-fg", "--primary")]  # fmt: skip
    ui_pairs = [("--border", "--bg"), ("--border", "--panel"), ("--ok", "--bg"), ("--ok", "--panel")]
    for name, sel in THEMES.items():
        t = _tokens(sel)
        for a, b in text_pairs:
            assert _contrast(t[a], t[b]) >= 4.5, (name, a, b, round(_contrast(t[a], t[b]), 2))
        for a, b in ui_pairs:
            assert _contrast(t[a], t[b]) >= 3.0, (name, a, b, round(_contrast(t[a], t[b]), 2))
        # weisse Schrift auf --accent-strong (aktive Knoepfe, Speichern) und --danger-strong (Fehlerbanner)
        assert _contrast("#ffffff", t["--accent-strong"]) >= 4.5, name
        assert _contrast("#ffffff", t.get("--danger-strong", t["--danger"])) >= 4.5, name


def test_fehlerbanner_lesbar():
    # Vorher: weisse Schrift auf --danger (#fca5a5) im dunklen Theme, ~1,9:1
    alert = re.search(r"#app-alert \{([^}]*)\}", CSS)
    assert alert and "var(--danger-strong)" in alert.group(1) and "color: #fff" in alert.group(1)


def test_schriften_nur_lokal_und_vollstaendig():
    faces = re.findall(r"@font-face\s*\{([^}]*)\}", CSS)
    assert len(faces) == 4, len(faces)
    for f in faces:
        assert "font-display: swap" in f
        urls = re.findall(r"url\(([^)]+)\)", f)
        assert len(urls) == 1, f
        url = urls[0].strip("'\"")
        assert url.startswith("/static/fonts/") and url.endswith(".woff2"), url
        assert (STATIC / url.removeprefix("/static/")).is_file(), url
    assert "fonts.googleapis" not in CSS and "fonts.gstatic" not in CSS
    assert (STATIC / "fonts" / "LICENSE-Inter.txt").is_file()
    assert (STATIC / "fonts" / "LICENSE-JetBrainsMono.txt").is_file()
    third = (ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8")
    assert "Inter" in third and "JetBrains Mono" in third and "OFL-1.1" in third


def test_schrift_tokens_genutzt():
    body = re.search(r"\nbody \{([^}]*)\}", CSS)
    assert body and "var(--font-sans)" in body.group(1)
    log = re.search(r"#log-view \{([^}]*)\}", CSS)
    assert log and "var(--font-mono)" in log.group(1)


def test_kartenfarben_und_pdf_nutzen_token_hintergrund():
    for name, sel in THEMES.items():
        bg = _tokens(sel)["--bg"]
        m = re.search(name + r':\s*\{\s*bg:\s*"(#[0-9a-f]{6})"', JS)
        assert m and m.group(1) == bg, (name, m and m.group(1), bg)
    assert "mapPalette().bg" in JS
    assert '"#f8fafc" : "#0f172a"' not in JS
