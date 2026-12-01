"""Regressionstests fuer CI-Workflows (2026-12-01).

gitleaks: #164 und #166 wurden rot, weil `curl -sL` ohne `-f` eine Fehlerseite von GitHub als
Checksummen-Datei speicherte ("sha256sum: no properly formatted checksum lines found"). Ausserdem
schuetzt eine Checksumme aus derselben Release-Quelle nicht vor einem ausgetauschten Archiv.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GITLEAKS = REPO / ".github" / "workflows" / "gitleaks.yml"


def _install_step() -> str:
    text = GITLEAKS.read_text(encoding="utf-8")
    start = text.index("gitleaks v")
    return text[start : text.index("- name: Secret-Scan", start)]


def test_gitleaks_download_fails_loud_and_retries():
    step = _install_step()
    curls = re.findall(r"^\s*curl .*$", step, flags=re.M)
    assert curls, "kein curl im Installationsschritt"
    for line in curls:
        assert re.search(r"\s-[a-zA-Z]*f", line), f"curl ohne -f (Fehlerseite wird still gespeichert): {line}"
        assert "--retry" in line and "--retry-all-errors" in line, f"curl ohne Wiederholung: {line}"


def test_gitleaks_archive_hash_pinned_in_workflow():
    step = _install_step()
    m = re.search(r'SHA256="?([0-9a-f]{64})"?', step)
    assert m, "SHA-256 des Archivs nicht fest im Workflow hinterlegt"
    assert "gitleaks_${V}_checksums.txt" not in step, "Checksumme nicht aus derselben Release-Quelle laden"
    assert "sha256sum -c" in step


def test_gitleaks_version_and_hash_belong_together():
    # beim Update muessen Version und Hash gemeinsam geaendert werden - der Kommentar sagt es
    step = _install_step()
    assert re.search(r"V=8\.\d+\.\d+", step)
    assert "Version und SHA256 gemeinsam" in step
