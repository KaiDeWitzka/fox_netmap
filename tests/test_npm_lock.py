"""Lieferkette der Entwicklungswerkzeuge: bekannte Luecken im npm-Lockfile bleiben draussen.

Die npm-Pakete (eslint, jsdom, cytoscape) laufen nur im Gate und in der CI, nicht im Image. Trotzdem
darf das Lockfile keine Version mit bekannter Luecke festschreiben; sonst holt ein spaeteres
`npm install` aus einem alten Branch sie zurueck.
"""

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Paket -> erste Version ohne die Luecke (Dependabot-Hinweis #1: cross-spawn, Command
# Injection beim Start von Batch-Dateien unter Windows, behoben in 7.1.0)
MINDESTVERSIONEN = {"cross-spawn": (7, 1, 0)}


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(p) for p in text.split("-", 1)[0].split("."))


def test_lockfile_ohne_bekannte_luecken() -> None:
    lock = json.loads((REPO / "package-lock.json").read_text(encoding="utf-8"))
    zu_alt = []
    for pfad, info in lock.get("packages", {}).items():
        name = pfad.rsplit("node_modules/", 1)[-1]
        if name in MINDESTVERSIONEN and _version(info["version"]) < MINDESTVERSIONEN[name]:
            zu_alt.append(f"{pfad} {info['version']}")
    assert not zu_alt, f"Version mit bekannter Luecke im Lockfile: {zu_alt}"


def test_versionsvergleich() -> None:
    assert _version("7.0.6") < (7, 1, 0) <= _version("7.1.2")
    assert _version("8.0.0-rc.1") == (8, 0, 0)
