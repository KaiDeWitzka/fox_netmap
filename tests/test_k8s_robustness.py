"""W44 (Review-Runde 21, Punkte 1+2+4+5): Robustheit der Kubernetes-Erkennung.

Punkt 1 (Muss): Der Scan darf die CA-Datei des Betreibers nicht loeschen; relative
CA-Pfade werden gegen das kubeconfig-Verzeichnis aufgeloest.
Punkt 2 (Muss): Eine fehlerhafte kubeconfig (fehlende CA-Datei, ungueltiges Base64,
CA-Daten ohne PEM, Datei ohne UTF-8) darf den Netzscan nicht abbrechen - k8s_stage
liefert leer statt eine Exception zu werfen.
Punkt 4: Beendete Pods (Succeeded/Failed) werden uebersprungen.
Punkt 5: Fuer k8s:-Geraete keine DNS-AAAA-Abfrage des Pod-Namens (Privacy).

Fixtures (HTTP-Server, Settings) werden aus tests/test_k8s.py importiert, das
Pipeline-Harness aus tests/test_pipeline.py - so entstehen keine Doppelungen und
keine Konflikte mit parallelen Wellen an tests/test_k8s.py.

TEST_CA_PEM ist ein weggeworfenes, nur fuer Tests erzeugtes Selbst signiertes
Zertifikat (openssl req -x509, CN=fox-netmap-test-ca) - kein echtes Zertifikat.
"""

import base64
from typing import Any

import pytest
import yaml

from app.scanner import k8s, pipeline
from tests.test_k8s import k8s_server, make_settings  # noqa: F401 - Fixtures werden per Name genutzt
from tests.test_pipeline import patched_scan  # noqa: F401 - Fixture wird per Name genutzt

TEST_CA_PEM = """-----BEGIN CERTIFICATE-----
MIIDGzCCAgOgAwIBAgIUYi2oxAvyQSBTluycS7s1sUgu2uUwDQYJKoZIhvcNAQEL
BQAwHTEbMBkGA1UEAwwSZm94LW5ldG1hcC10ZXN0LWNhMB4XDTI2MTIyOTEwMTIy
NFoXDTI2MTIzMTEwMTIyNFowHTEbMBkGA1UEAwwSZm94LW5ldG1hcC10ZXN0LWNh
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAzpKrmjqDhvZAgkIHQqhy
IP+rTb71EwF2uqGe56ts4S/GYdI7lDg3d2DkwtE2B1Ca+gsqlfzTg0OVAA1WwaZt
fH5cDaFpCp7/nV0KL8DczSrJWyxuyma9SJpUiXjsU77xKp0oGEiL/6RpYdkQS6Sq
K8TbBpNqd0RPl9/zs/HgfZhMt0vGorJyBGTab37+wzOn9U6nq2qXRWqm63LV3Z3o
fl3msIxRZAwZgDt4az1RKgSyTjXhHxkv6B8OASEJNZXpsMjYaG0T7tZQaWcN1hAy
scq5wnUi1Rc07ZoDHoTbMhoi3MbEQzY8J5Mkfmx6S8+bFmHGGRbu+qgqJGVzKKE2
gwIDAQABo1MwUTAdBgNVHQ4EFgQUitlF/urUOcTpUXXvUllNAdXJuGIwHwYDVR0j
BBgwFoAUitlF/urUOcTpUXXvUllNAdXJuGIwDwYDVR0TAQH/BAUwAwEB/zANBgkq
hkiG9w0BAQsFAAOCAQEAImvskXc/zkj50jMjasPZMI7QSCqIqIp14+q0xt465vAf
whIW5UgAkuMVQ/1q3v90WpBZV1+Oa/l+VbyDR96iaFD3u9OYjWang9wlG1q8Ezzw
EUu1hz561UNl/oNTxRtXbb9nGpGYs5E57CftWQmov0NpN+5kkNS++0lo3wU7VwpE
6Iy44XfSE8aMMzk0aZ/hYGujQQHFa1LcuRltywTyHI4RbLmdt8ZNXvDKmJVgVD5f
Tv9eyJqy3EUxnoZnKfOd8UWt8SAdPO7wxAxAUnuFszaecMJ7u4dyecDoN4VmWAoE
xTMZno9mXjVBQ+vz0f8K4oVugkGubnq41uqLXG25Aw==
-----END CERTIFICATE-----
"""


def _write_kubeconfig(d: Any, port: int, cluster_extra: dict[str, Any]) -> str:
    """kubeconfig in vorhandenem Verzeichnis d mit zusaetzlichen cluster-Feldern."""
    cfg = {
        "current-context": "t",
        "clusters": [{"name": "t", "cluster": {"server": f"http://127.0.0.1:{port}", **cluster_extra}}],
        "contexts": [{"name": "t", "context": {"cluster": "t", "user": "t"}}],
        "users": [{"name": "t", "user": {"token": "x"}}],
    }
    p = d / "config"
    p.write_text(yaml.safe_dump(cfg))
    return str(p)


def test_ca_datei_des_betreibers_bleibt_erhalten(tmp_path: Any, k8s_server: int) -> None:  # noqa: F811
    """Punkt 1: certificate-authority als Dateipfad - die Datei darf nach dem Scan noch existieren."""
    d = tmp_path / "kc"
    d.mkdir()
    ca = d / "ca.pem"
    ca.write_text(TEST_CA_PEM)
    kc = _write_kubeconfig(d, k8s_server, {"certificate-authority": str(ca)})
    devs, _parent, _ports = k8s.k8s_stage(make_settings(k8s_kubeconfig=kc))
    assert [x["hostname"] for x in devs] == ["web-abc.shop"]  # Stage lief durch
    assert ca.exists()  # vorher: das finally in k8s_stage loeschte die Betreiber-Datei


def test_relativer_ca_pfad_gegen_kubeconfig_verzeichnis(tmp_path: Any, k8s_server: int) -> None:  # noqa: F811
    """Punkt 1: relativer certificate-authority-Pfad wird gegen das kubeconfig-Verzeichnis aufgeloest."""
    d = tmp_path / "kc"
    d.mkdir()
    (d / "ca.pem").write_text(TEST_CA_PEM)
    kc = _write_kubeconfig(d, k8s_server, {"certificate-authority": "ca.pem"})
    devs, _parent, _ports = k8s.k8s_stage(make_settings(k8s_kubeconfig=kc))
    assert [x["hostname"] for x in devs] == ["web-abc.shop"]  # vorher: FileNotFoundError (CWD statt kubeconfig-dir)


def test_fehlende_ca_datei_liefert_leer_statt_abbruch(tmp_path: Any, k8s_server: int) -> None:  # noqa: F811
    """Punkt 2: fehlende CA-Datei - k8s_stage liefert leer, der Netzscan laeuft weiter."""
    d = tmp_path / "kc"
    d.mkdir()
    kc = _write_kubeconfig(d, k8s_server, {"certificate-authority": str(d / "gibt-es-nicht.pem")})
    assert k8s.k8s_stage(make_settings(k8s_kubeconfig=kc)) == ([], {}, [])  # vorher: FileNotFoundError propagate


def test_ungueltiges_base64_in_ca_data(tmp_path: Any, k8s_server: int) -> None:  # noqa: F811
    """Punkt 2: ungueltiges Base64 in certificate-authority-data."""
    d = tmp_path / "kc"
    d.mkdir()
    kc = _write_kubeconfig(d, k8s_server, {"certificate-authority-data": "!!!keinbase64!!!"})
    assert k8s.k8s_stage(make_settings(k8s_kubeconfig=kc)) == ([], {}, [])  # vorher: binascii.Error propagate


def test_ca_data_ohne_pem(tmp_path: Any, k8s_server: int) -> None:  # noqa: F811
    """Punkt 2: certificate-authority-data ist Base64, aber kein PEM."""
    d = tmp_path / "kc"
    d.mkdir()
    kc = _write_kubeconfig(d, k8s_server, {"certificate-authority-data": base64.b64encode(b"kein PEM").decode()})
    assert k8s.k8s_stage(make_settings(k8s_kubeconfig=kc)) == ([], {}, [])  # vorher: ssl.SSLError propagate


def test_kubeconfig_ohne_utf8(tmp_path: Any) -> None:
    """Punkt 2: kubeconfig-Datei ist kein UTF-8."""
    d = tmp_path / "kc"
    d.mkdir()
    p = d / "config"
    p.write_bytes(b"\xff\xfe\x00kaputt")
    assert k8s.k8s_stage(make_settings(k8s_kubeconfig=str(p))) == ([], {}, [])  # vorher: UnicodeDecodeError propagate


def test_parse_pods_ueberspringt_beendete_pods() -> None:
    """Punkt 4: Pods in Phase Succeeded/Failed werden nicht als Geraete uebernommen."""
    pods = [
        {
            "metadata": {"name": name, "namespace": "shop"},
            "spec": {"nodeName": "node1", "containers": []},
            "status": {"phase": phase, "podIP": f"10.244.0.1{i}"},
        }
        for i, (name, phase) in enumerate([("running", "Running"), ("done", "Succeeded"), ("broken", "Failed")])
    ]
    parsed = k8s.parse_pods(pods)
    assert [p["name"] for p in parsed] == ["running"]  # vorher: alle drei


def test_kein_dns_aaaa_fuer_pod_namen(patched_scan: Any, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """Punkt 5: _assign_ip6 fragt fuer k8s:-Geraete keinen AAAA-Record des Pod-Namens ab (Privacy)."""
    settings, conn = patched_scan
    pod = {
        "ip": "10.244.0.10",
        "mac": "k8s:shop/web-abc",
        "hostname": "web-abc.shop",
        "ports": [],
        "is_container": True,
        "source": "kubernetes",
        "k8s": {
            "cluster": "https://k8s:6443",
            "namespace": "shop",
            "pod": "web-abc",
            "node": "node1",
            "phase": "Running",
        },
    }
    monkeypatch.setattr(pipeline.k8s, "k8s_stage", lambda s, scan_devices=None: ([dict(pod)], {}, []))
    asked: list[str] = []
    monkeypatch.setattr(pipeline.names, "resolve_aaaa", lambda h: asked.append(h) or "")
    pipeline.collect_devices(settings, conn)
    assert "web-abc.shop" not in asked  # vorher: AAAA-Abfrage fuer den Pod-Namen ging an den DNS-Server
    assert "pc-1" in asked  # Kontrollserie: normale Geraete werden weiterhin abgefragt
