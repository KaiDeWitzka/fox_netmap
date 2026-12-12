"""W26 Onlinehilfe: app/static/help/ muss exakt docs/02-benutzerhandbuch.*.md spiegeln.

Das Docker-Image kopiert nur app/ (Dockerfile), deshalb liegen die Handbuch-Dateien doppelt:
Quelle ist docs/, gespiegelt wird nach app/static/help/ - dieser Test haelt sie synchron.
"""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
HELP = REPO / "app" / "static" / "help"

LANGS = ["", ".en", ".es", ".fr", ".it", ".pt"]


def test_help_mirror_matches_docs():
    for suffix in LANGS:
        src = DOCS / f"02-benutzerhandbuch{suffix}.md"
        dst = HELP / f"02-benutzerhandbuch{suffix}.md"
        assert src.exists(), f"Quelle fehlt: {src}"
        assert dst.exists(), f"Spiegelung fehlt: {dst} (docs/ -> app/static/help/ kopieren)"
        assert dst.read_text(encoding="utf-8") == src.read_text(encoding="utf-8"), f"veraltet: {dst} != {src}"


def test_help_images_mirrored_and_present():
    """Handbuch-Welle: jedes im Handbuch verlinkte Bild liegt in docs/ und identisch in app/static/help/.

    Die Onlinehilfe laedt relative Bildpfade unter /static/help/ (fixHelpLinks in app.js); fehlt die
    Spiegelung, bleibt das Bild im Container leer.
    """
    import re

    seen = set()
    for suffix in LANGS:
        text = (DOCS / f"02-benutzerhandbuch{suffix}.md").read_text(encoding="utf-8")
        for ref in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", text):
            assert not ref.startswith(("http:", "https:", "/")), f"Bild nicht relativ (Onlinehilfe): {ref}"
            seen.add(ref)
    assert seen, "Handbuch ohne Bilder?"
    for ref in sorted(seen):
        src, dst = DOCS / ref, HELP / ref
        assert src.is_file(), f"Bild fehlt in docs/: {ref}"
        assert dst.is_file(), f"Bild fehlt in app/static/help/: {ref}"
        assert dst.read_bytes() == src.read_bytes(), f"Bild veraltet: {dst}"
    extra = {p.relative_to(HELP).as_posix() for p in (HELP / "img").glob("*")} - seen
    assert not extra, f"ungenutzte Bilder in app/static/help/img/ (Image unnoetig gross): {sorted(extra)}"
