"""W8 (D-1/D-3/D-4/D-10/N-6): Doku-Regressionstests - die Doku muss zum Code passen (befunde-und-wellen.md Abschnitt 8, W8)."""

import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HANDBUECHER = [REPO / "docs" / f"02-benutzerhandbuch{suffix}.md" for suffix in ("", ".en", ".fr", ".es", ".it", ".pt")]


def _load_gen_env_table():
    spec = importlib.util.spec_from_file_location("gen_env_table", REPO / "scripts" / "gen_env_table.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _without_codefences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def test_readme_has_no_stale_version():
    """D-1: README pinnt keine konkrete Release-Version mehr (Platzhalter statt :X.Y.Z, keine 'Aktuell'-Zeile)."""
    for name in ("README.md", "README.en.md"):
        text = (REPO / name).read_text(encoding="utf-8")
        assert not re.search(r"fox_netmap:\d+\.\d+\.\d+", text), f"{name}: gepinnte Vollversion"
        assert "1.6.4" not in text, f"{name}: veraltete Version 1.6.4"
        assert "Aktuell:" not in text and "Current:" not in text, f"{name}: 'Aktuell'-Zeile steht noch"
        assert "fox_netmap:latest" in text, f"{name}: :latest-Beispiel fehlt"


def test_changelog_has_unreleased_section():
    """D-3: CHANGELOG hat einen [Unreleased]-Abschnitt (CONTRIBUTING verlangt Eintraege dort)."""
    text = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## \[Unreleased\]$", text, re.M)


def test_env_reference_covers_all_settings():
    """D-4: generierte Env-Referenz in docs/05-betrieb.md deckt jedes NETZ_* aus .env.example und settings_schema."""
    gen = _load_gen_env_table()
    doc = (REPO / "docs" / "05-betrieb.md").read_text(encoding="utf-8")
    assert gen.START in doc and gen.END in doc
    assert gen.render_block().rstrip("\n") in doc, "Env-Tabelle driftet - bitte scripts/gen_env_table.py ausfuehren"
    section = doc.split(gen.START, 1)[1].split(gen.END, 1)[0]
    env_keys = set()
    for line in (REPO / ".env.example").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(NETZ_[A-Z0-9_]+)=", line.strip())
        if m:
            env_keys.add(m.group(1))
    schema_keys = {"NETZ_" + k.upper() for k in gen.FIELDS}
    for key in sorted(env_keys | schema_keys):
        assert f"`{key}`" in section, f"{key} fehlt in der Env-Referenz (docs/05-betrieb.md)"


def test_ops_docs_exist():
    """D-10: Runbook (Backup/Upgrade/Rollback + Env-Referenz) und Architektur existieren."""
    betrieb = (REPO / "docs" / "05-betrieb.md").read_text(encoding="utf-8")
    arch = (REPO / "docs" / "06-architektur.md").read_text(encoding="utf-8")
    for kw in ("## 2. Backup", "## 3. Upgrade", "## 4. Rollback", "## 7. Umgebungsvariablen"):
        assert kw in betrieb, kw
    for kw in ("## 1. Komponenten", "Datenfluss", "Sicherheitsgrenzen", "Teststrategie"):
        assert kw in arch, kw


def test_security_doc_names_global_lockout_and_forwarded_for():
    """N-6: Sicherheitskonzept nennt in 2.3 die globale Sperre hinter einem Proxy und die X-Forwarded-For-Regel."""
    text = (REPO / "docs" / "03-sicherheit.md").read_text(encoding="utf-8")
    sec = text.split("### 2.3", 1)[1].split("### 2.4", 1)[0]
    assert "X-Forwarded-For" in sec
    assert re.search(r"global", sec, re.I)
    assert "NETZ_FORWARDED_ALLOW_IPS" in sec


def test_handbooks_same_structure():
    """W8-Abnahme: alle 6 Handbuecher haben dieselben Ueberschriften-Level und dieselben /api/-Verweise."""
    levels, api_sets = [], []
    for path in HANDBUECHER:
        text = _without_codefences(path.read_text(encoding="utf-8"))
        levels.append([len(m) for m in re.findall(r"^(#{1,6}) ", text, re.M)])
        api_sets.append({r.rstrip(".,;:)]}'\"") for r in re.findall(r"/api/[A-Za-z0-9_./{}-]+", text)})
    for path, lv in zip(HANDBUECHER, levels, strict=True):
        assert lv == levels[0], f"{path.name}: andere Ueberschriften-Struktur als das deutsche Handbuch"
    for path, refs in zip(HANDBUECHER, api_sets, strict=True):
        assert refs == api_sets[0], f"{path.name}: andere /api/-Verweise: {sorted(refs ^ api_sets[0])}"


def test_technician_handbooks_same_structure():
    """Handbuch-Welle: Technikerhandbuch de/en mit gleichen Ueberschriften-Levels und gleichen /api/-Verweisen."""
    paths = [REPO / "docs" / "07-technikerhandbuch.md", REPO / "docs" / "07-technikerhandbuch.en.md"]
    levels, api_sets = [], []
    for path in paths:
        text = _without_codefences(path.read_text(encoding="utf-8"))
        levels.append([len(m) for m in re.findall(r"^(#{1,6}) ", text, re.M)])
        api_sets.append({r.rstrip(".,;:)]}'\"") for r in re.findall(r"/api/[A-Za-z0-9_./{}-]+", text)})
    assert levels[1] == levels[0], "07-technikerhandbuch.en.md: andere Ueberschriften-Struktur als die deutsche Fassung"
    assert api_sets[1] == api_sets[0], f"andere /api/-Verweise: {sorted(api_sets[0] ^ api_sets[1])}"


def test_user_handbook_is_for_users():
    """Handbuch-Welle: Das Benutzerhandbuch (auch Onlinehilfe) nennt keine Umgebungsvariablen und keine API-Pfade,
    verweist aber auf das Technikerhandbuch - Technik gehoert dorthin."""
    for path in HANDBUECHER:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\bNETZ_[A-Z_]+", text), f"{path.name}: Umgebungsvariable im Benutzerhandbuch"
        assert "/api/" not in text, f"{path.name}: API-Pfad im Benutzerhandbuch"
        assert "07-technikerhandbuch" in text, f"{path.name}: Verweis aufs Technikerhandbuch fehlt"


# Review-Runde 10b (2026-12-13): E-11 "eine Kennung = eine aktive Sitzung" ist fuer Nutzer sichtbar (das zweite
# Geraet meldet das erste ab) und stand in keinem Handbuch. Je Sprache ein Kernbegriff aus dem Absatz in Abschnitt 2.
EINE_SITZUNG = {
    "02-benutzerhandbuch.md": "nur eine Anmeldung",
    "02-benutzerhandbuch.en.md": "Only one sign-in per user name",
    "02-benutzerhandbuch.es.md": "solo puede tener una sesión activa",
    "02-benutzerhandbuch.fr.md": "Un seul accès est actif",
    "02-benutzerhandbuch.it.md": "un solo accesso",
    "02-benutzerhandbuch.pt.md": "só pode ter uma sessão ativa",
}


def test_handbooks_explain_one_session_per_user():
    for name, phrase in EINE_SITZUNG.items():
        for base in (REPO / "docs", REPO / "app" / "static" / "help"):
            text = (base / name).read_text(encoding="utf-8")
            sec2 = text.split("\n## 2. ", 1)[1].split("\n## 3. ", 1)[0]
            assert phrase in " ".join(sec2.split()), (
                f"{base.name}/{name}: Hinweis auf eine Sitzung je Kennung fehlt in Abschnitt 2"
            )
    for name in ("07-technikerhandbuch.md", "07-technikerhandbuch.en.md"):
        assert "(E-11)" in (REPO / "docs" / name).read_text(encoding="utf-8"), f"{name}: E-11 fehlt"


def test_docs_url_disabled(tmp_path):
    """D-3: /docs und /openapi.json werden nicht registriert - auch nicht bei NETZ_AUTH_ENABLED=false."""
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.web import create_app

    app = create_app(Settings(data_dir=str(tmp_path), auth_enabled=False))
    paths = {getattr(r, "path", "") for r in app.routes}
    assert "/docs" not in paths
    assert "/openapi.json" not in paths
    with TestClient(app) as c:
        assert c.get("/docs").status_code == 404
        assert c.get("/openapi.json").status_code == 404


def test_entscheidungen_nummern_eindeutig() -> None:
    """UEBERGABE 9.7: parallele PRs duerfen keine Nummer doppelt vergeben."""
    text = (REPO / "docs" / "entscheidungen.md").read_text(encoding="utf-8")
    nummern = [int(n) for n in re.findall(r"^#+\s*D-(\d+)\b", text, flags=re.M)]
    doppelt = sorted({n for n in nummern if nummern.count(n) > 1})
    assert not doppelt, f"D-Nummern mehrfach vergeben: {doppelt}"


# Dateien, die die Regel selbst beschreiben, duerfen den Platzhalter nennen
_PLATZHALTER_ERLAUBT = {"CLAUDE.md", "docs/produktionsreife/UEBERGABE.md", "tests/test_docs.py"}


def test_kein_nummern_platzhalter_vor_dem_push() -> None:
    """UEBERGABE 9.7: waehrend der Arbeit steht D-NEU, vor dem Push die echte Nummer."""
    treffer = []
    muster = (
        "*.md",
        "docs/**/*.md",
        "docs/**/*.html",
        "app/**/*.py",
        "app/static/*.js",
        "tests/**/*.py",
        "scripts/*.py",
    )
    for pattern in muster:
        for path in REPO.glob(pattern):
            rel = path.relative_to(REPO).as_posix()
            if rel in _PLATZHALTER_ERLAUBT or "node_modules" in rel:
                continue
            if "D-NEU" in path.read_text(encoding="utf-8", errors="ignore"):
                treffer.append(rel)
    assert not treffer, f"Platzhalter D-NEU noch nicht ersetzt in: {treffer}"


# W34: Konfliktreste nach einem Merge. Prettier formt `>>>>>>> x` zu `> > > > > > > x` und `=======` zu
# `\=======` um; deshalb faellt ein vergessener Marker im Markdown-Gate nicht auf (so auf `main` nach #242).
_KONFLIKT_MUSTER = re.compile(r"^(?:<{7}|>{7})(?: |$)|^[ \t]*(?:> ){6}>(?: |$)|^[ \t]*\\={7}[ \t]*$", re.M)
_KONFLIKT_DATEIEN = (
    "*.md",
    "docs/**/*.md",
    "docs/**/*.html",
    "app/**/*.py",
    "app/static/*.js",
    "app/static/*.css",
    "app/static/*.html",
    "tests/**/*.py",
    "tests/**/*.mjs",
    "scripts/*",
    ".github/**/*.yml",
    "*.toml",
    "*.yml",
    "Dockerfile",
)


def test_keine_konfliktmarker_im_repo() -> None:
    """W34: keine Merge-Konfliktmarker (auch nicht in der von prettier umgeformten Gestalt)."""
    treffer = []
    gesehen: set[Path] = set()
    for pattern in _KONFLIKT_DATEIEN:
        for path in REPO.glob(pattern):
            if path in gesehen or not path.is_file() or "node_modules" in path.parts:
                continue
            gesehen.add(path)
            text = path.read_text(encoding="utf-8", errors="ignore")
            for m in _KONFLIKT_MUSTER.finditer(text):
                zeile = text.count("\n", 0, m.start()) + 1
                treffer.append(f"{path.relative_to(REPO).as_posix()}:{zeile}")
    assert not treffer, f"Merge-Konfliktmarker gefunden: {treffer}"


def test_uebergabe_bleibt_schlank() -> None:
    """W38: Befundkatalog (7) und Wellenplan (8) stehen in befunde-und-wellen.md, damit Agenten beim
    Start nicht ueber 2300 Zeilen laden. In UEBERGABE.md bleiben nur Ueberschriften mit Verweis."""
    uebergabe = (REPO / "docs/produktionsreife/UEBERGABE.md").read_text(encoding="utf-8")
    ausgelagert = (REPO / "docs/produktionsreife/befunde-und-wellen.md").read_text(encoding="utf-8")
    assert len(uebergabe.splitlines()) <= 1100, "UEBERGABE.md waechst wieder: Teile auslagern"
    for kopf in ("## 7. Befundkatalog", "## 8. Wellen und Dateibesitz"):
        assert kopf in uebergabe and kopf in ausgelagert
    assert "](befunde-und-wellen.md#7-befundkatalog)" in uebergabe
    assert "](befunde-und-wellen.md#8-wellen-und-dateibesitz)" in uebergabe
    assert "\n#### " not in uebergabe.split("## 7. Befundkatalog", 1)[1].split("## 9.", 1)[0]


def test_checkliste_punkte_liest_ausgelagerten_katalog() -> None:
    import subprocess
    import sys

    skript = REPO / "scripts/checkliste_punkte.py"
    ok = subprocess.run(
        [sys.executable, str(skript), str(REPO / "docs/produktionsreife/befunde-und-wellen.md")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok.returncode == 0 and "101 Punkte" in ok.stderr
    leer = subprocess.run(
        [sys.executable, str(skript), str(REPO / "docs/produktionsreife/UEBERGABE.md")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert leer.returncode != 0 and "befunde-und-wellen.md" in leer.stderr
