"""W45 (Review-Runde 21, Nit): Fehlendes Token in der kubeconfig wird klar gemeldet.

Standard-kubeconfigs (z. B. k3s) nutzen haeufig Client-Zertifikate statt Bearer-Token.
Ohne Token geht die Anfrage unauthentifiziert raus und wird mit HTTP 401/403 abgelehnt;
statt der irrefuehrenden Meldung "Token ungueltig/abgelaufen" warnt der Scan jetzt einmal
klar, dass kein Token gefunden wurde (Client-Zertifikate werden nicht unterstuetzt).
"""

import logging
from typing import Any

import pytest
import yaml

from app.scanner import k8s
from tests.test_k8s import k8s_server, make_settings  # noqa: F401 - Fixtures werden per Name genutzt


def _kubeconfig_ohne_token(d: Any, port: int) -> str:
    cfg = {
        "current-context": "t",
        "clusters": [{"name": "t", "cluster": {"server": f"http://127.0.0.1:{port}"}}],
        "contexts": [{"name": "t", "context": {"cluster": "t", "user": "t"}}],
        "users": [{"name": "t", "user": {}}],  # kein token, kein client-certificate
    }
    p = d / "config"
    p.write_text(yaml.safe_dump(cfg))
    return str(p)


def test_fehlendes_token_wird_klar_gemeldet(
    tmp_path: Any,
    k8s_server: int,  # noqa: F811
    caplog: pytest.LogCaptureFixture,
) -> None:
    d = tmp_path / "kc"
    d.mkdir()
    kc = _kubeconfig_ohne_token(d, k8s_server)
    with caplog.at_level(logging.WARNING, logger="fox_netmap"):
        devs, _parent, _ports = k8s.k8s_stage(make_settings(k8s_kubeconfig=kc))
    assert [x["hostname"] for x in devs] == ["web-abc.shop"]  # Fixture-Server ignoriert Auth
    assert any("kein Token in der kubeconfig" in r.getMessage() for r in caplog.records)  # vorher: keine solche Warnung
