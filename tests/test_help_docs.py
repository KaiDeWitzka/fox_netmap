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
