"""Compose-/Dockerfile-Regression (Release 1.7.0): docker compose parst strikt - doppelte Keys und
GitHub-Actions-Syntax `${{...}}` in der Compose brechen den CI-Docker-Job (PR #115)."""

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
COMPOSE = REPO / "docker-compose.yml"
DOCKERFILE = REPO / "Dockerfile"


class _StrictLoader(yaml.SafeLoader):
    pass


def _no_duplicate_keys(loader, node, deep=False):
    keys = []
    for k, _v in node.value:
        key = loader.construct_object(k, deep=deep)
        assert key not in keys, f"doppelter YAML-Key {key!r} in docker-compose.yml"
        keys.append(key)
    return loader.construct_mapping(node, deep)


_StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_duplicate_keys)


def _compose_env_keys() -> set[str]:
    doc = yaml.load(COMPOSE.read_text(encoding="utf-8"), Loader=_StrictLoader)  # noqa: S506 - SafeLoader-abgeleitet, nur Dup-Key-Check
    env = doc["x-netz-env"]
    return {k for k in env if k.startswith("NETZ_")}


def test_compose_strict_yaml_no_duplicates_no_actions_syntax():
    text = COMPOSE.read_text(encoding="utf-8")
    assert "${{" not in text, "GitHub-Actions-Syntax ${{...}} in docker-compose.yml (compose parst das nicht)"
    yaml.load(text, Loader=_StrictLoader)  # noqa: S506 - wirft bei doppelten Keys


def test_compose_env_covers_all_settings():
    from app.settings_schema import FIELDS

    known = {"NETZ_" + k.upper() for k in FIELDS} | {"NETZ_SQLITE_JOURNAL", "NETZ_FORWARDED_ALLOW_IPS"}
    env_keys = _compose_env_keys()
    assert known <= env_keys, f"in Compose fehlen: {sorted(known - env_keys)}"


def test_dockerfile_base_images_pinned_by_digest():
    text = DOCKERFILE.read_text(encoding="utf-8")
    froms = re.findall(r"^FROM\s+(\S+)", text, re.M)
    assert froms, "keine FROM-Zeilen gefunden"
    for image in froms:
        assert "@sha256:" in image, f"Basis-Image nicht per Digest gepinnt: {image}"


def test_dockerfile_scanner_binaries_survive_autoremove():
    """Regression v1.9.2: apt autoremove hatte iproute2 (ip -> /usr/sbin/ip) aus dem Image entfernt,
    weil es im Basis-Image evtl. als Abhaengigkeit 'auto' markiert war -> WARN 'ip route nicht ausfuehrbar'."""
    text = DOCKERFILE.read_text(encoding="utf-8")
    # 1) Pakete explizit installieren
    for pkg in ("iputils-ping", "iproute2", "snmp"):
        assert re.search(rf"\b{pkg}\b", text), f"{pkg} fehlt im Dockerfile"
    # 2) libcap2-bin wird per dpkg --force-depends gepurged (apt purge wuerde iproute2 als
    #    Reverse-Dependency mit entfernen; KEIN autoremove danach - der wuerde libcap2 entfernen)
    assert "dpkg --purge --force-depends libcap2-bin" in text
    assert "apt-get autoremove" not in text and "apt autoremove" not in text, (
        "autoremove-Befehl fehlt nicht (entfernt libcap2 -> ip kaputt)"
    )
    # 3) Build-Zeit-Verifikation: RUN bricht ab, wenn ein Binary fehlt
    assert re.search(r"for b in ip ping snmpwalk arping; do", text), "Binary-Check-RUN fehlt"
    assert "exit 1" in text, "Binary-Check-RUN bricht nicht ab"
    # 4) setcap-/purge-Flow: dpkg --purge --force-depends (kein Cascade auf iproute2)
    assert "setcap cap_net_raw+ep" in text
    assert "purge -y" not in text, "apt purge -y entfernt iproute2 als Reverse-Dependency"


def test_ci_docker_job_checks_runtime_binaries():
    """CI-Runtime-Pruefung: der docker-Job muss das gebaute Image auf ip/ping/snmpwalk pruefen."""
    ci = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "Runtime-Binaries pruefen" in ci
    assert "for b in ip ping snmpwalk arping" in ci
    assert "docker run --rm --entrypoint /bin/sh" in ci


def test_dockerfile_arping_with_net_raw_capability():
    """MAC-Konflikt (2026-11-30): arping (iputils) prueft, wer eine IP gerade hat - braucht NET_RAW per
    Datei-Capability wie ping (Bounding-Set des Scanners: nur NET_RAW, kein NET_ADMIN)."""
    text = DOCKERFILE.read_text(encoding="utf-8")
    assert re.search(r"\biputils-arping\b", text), "iputils-arping fehlt im Dockerfile"
    assert 'setcap cap_net_raw+ep "$(readlink -f "$(command -v arping)")"' in text
    ci = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "arping hat NET_RAW ohne root im Scanner-Kontext" in ci
    assert "operation not permitted" in ci
    compose = (REPO / "docker-compose.yml").read_text(encoding="utf-8")
    assert "NET_ADMIN" not in compose.split("cap_add:", 1)[1].split("environment:", 1)[0], "kein NET_ADMIN noetig"


def test_python_version_consistent_across_image_ci_and_tools():
    """Kai 2026-12-06: Ausgeliefert wird genau eine Python-Version (Basis-Image). CI testet diese Version
    plus die naechste als Vorwarnung; Release-Workflow, ruff/mypy-Ziel und requires-python folgen dem Image.
    Sonst laeuft z. B. die Matrix einer Version hinterher, die gar nicht mehr ausgeliefert wird."""
    text = DOCKERFILE.read_text(encoding="utf-8")
    pys = re.findall(r"^FROM\s+python:(\d+)\.(\d+)-slim@sha256:[0-9a-f]{64}\b", text, re.M)
    assert pys, "kein gepinntes python:<x.y>-slim im Dockerfile"
    assert len(set(pys)) == 1, f"Build- und Runtime-Stage nutzen verschiedene Python-Versionen: {pys}"
    major, minor = (int(x) for x in pys[0])
    image = f"{major}.{minor}"
    nxt = f"{major}.{minor + 1}"

    ci = yaml.safe_load((REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    matrix = ci["jobs"]["test"]["strategy"]["matrix"]["python-version"]
    assert matrix == [image, nxt], f"CI-Matrix {matrix} != [Image-Version {image}, naechste {nxt}]"

    rel = (REPO / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert re.findall(r'python-version:\s*"([\d.]+)"', rel) == [image], "release.yml testet nicht die Image-Version"

    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    assert f'requires-python = ">={image}"' in pyproject
    assert f'target-version = "py{major}{minor}"' in pyproject
    assert f'python_version = "{image}"' in pyproject


def test_runtime_image_has_no_system_pip():
    """Regression 2026-12-06 (Python 3.14): pip im Basis-Image bringt eigene Kopien von urllib3, msgpack und
    setuptools mit (pip/_vendor) - Trivy meldet sie als HIGH, obwohl die App sie nie nutzt. Die App laeuft aus
    dem fertigen venv der Build-Stage; zur Laufzeit wird kein pip gebraucht -> in der Runtime-Stage entfernen
    (samt ensurepip-Bundle) und im Build sowie in CI pruefen, dass es weg ist."""
    text = DOCKERFILE.read_text(encoding="utf-8")
    runtime = text.split(" AS runtime", 1)[1]
    assert "pip uninstall -y" in runtime, "System-pip wird in der Runtime-Stage nicht entfernt"
    assert "ensurepip" in runtime, "ensurepip-Bundle (pip-Wheel) bleibt im Runtime-Image"
    assert '! /usr/local/bin/python3 -c "import pip"' in runtime, "Build prueft nicht, dass pip entfernt ist"
    ci = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert '/usr/local/bin/python3 -c "import pip"' in ci, "CI-Runtime-Check prueft nicht auf entferntes pip"


def test_scanner_waits_for_healthy_web():
    """W31: der Scanner startet erst, wenn die Weboberflaeche healthy ist (Startreihenfolge nach Update)."""
    doc = yaml.load(COMPOSE.read_text(encoding="utf-8"), Loader=_StrictLoader)  # noqa: S506 - SafeLoader-abgeleitet
    scanner = doc["services"]["netmap-scanner"]
    assert scanner["depends_on"] == {"netmap": {"condition": "service_healthy"}}
