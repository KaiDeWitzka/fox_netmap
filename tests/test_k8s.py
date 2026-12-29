"""Tests fuer die Kubernetes-Cluster-Erkennung ueber die API (Backlog #112 #15, W40).

Fixture: lokaler HTTP-Server (127.0.0.1, ephemerer Port), der die read-only Endpunkte
/api/v1/nodes, /api/v1/pods, /api/v1/services answered, plus eine kubeconfig im tmp_path.
Kein Cluster noetig.
"""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
import yaml

from app.config import Settings
from app.scanner import categorize, k8s, pipeline
from app.settings_schema import FIELDS
from tests.test_pipeline import patched_scan  # noqa: F401 - Fixture wird per Name genutzt

NODES = {
    "items": [{"metadata": {"name": "node1"}, "status": {"addresses": [{"type": "InternalIP", "address": "10.0.0.5"}]}}]
}

PODS = {
    "items": [
        {
            "metadata": {"name": "web-abc", "namespace": "shop"},
            "spec": {
                "nodeName": "node1",
                "containers": [{"name": "web", "ports": [{"containerPort": 80}, {"containerPort": 443}]}],
            },
            "status": {"phase": "Running", "podIP": "10.244.0.11"},
        },
        {
            "metadata": {"name": "hostnet-agent", "namespace": "kube-system"},
            "spec": {"nodeName": "node1", "hostNetwork": True, "containers": []},
            "status": {"phase": "Running", "podIP": "10.0.0.5"},  # Node-IP -> uebersprungen
        },
        {
            "metadata": {"name": "pending-pod", "namespace": "default"},
            "spec": {"nodeName": "node1", "containers": []},
            "status": {"phase": "Pending"},  # keine podIP -> uebersprungen
        },
    ]
}

SERVICES = {
    "items": [
        {
            "metadata": {"name": "web", "namespace": "shop"},
            "spec": {"type": "NodePort", "ports": [{"nodePort": 30080, "port": 80}]},
        },
        {
            "metadata": {"name": "internal", "namespace": "default"},
            "spec": {"type": "ClusterIP", "ports": [{"port": 5432}]},
        },
    ]
}


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        payload = {"/api/v1/nodes": NODES, "/api/v1/pods": PODS, "/api/v1/services": SERVICES}.get(self.path)
        body = json.dumps(payload or {"items": []}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: Any) -> None:
        pass


@pytest.fixture()
def k8s_server() -> int:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()


@pytest.fixture()
def kubeconfig_file(tmp_path: Any, k8s_server: int) -> str:
    cfg = {
        "apiVersion": "v1",
        "kind": "Config",
        "current-context": "test",
        "clusters": [{"name": "test", "cluster": {"server": f"http://127.0.0.1:{k8s_server}"}}],
        "contexts": [{"name": "test", "context": {"cluster": "test", "user": "test"}}],
        "users": [{"name": "test", "user": {"token": "secret-token"}}],
    }
    p = tmp_path / "kubeconfig"
    p.write_text(yaml.safe_dump(cfg))
    return str(p)


def make_settings(**kw: Any) -> Settings:
    base = dict(auth_enabled=False, k8s_enabled=True, k8s_insecure_tls=True)
    base.update(kw)
    return Settings(**base)


def test_fields_im_schema() -> None:
    for f in ("k8s_enabled", "k8s_kubeconfig", "k8s_context", "k8s_insecure_tls"):
        assert f in FIELDS, f


def test_parse_pods_skips_hostnetwork_and_pending() -> None:
    parsed = k8s.parse_pods(PODS["items"])
    assert [p["name"] for p in parsed] == ["web-abc"]
    assert parsed[0]["ports"] == [80, 443]
    assert parsed[0]["namespace"] == "shop"


def test_parse_services_nodeport_only() -> None:
    assert k8s.parse_services(SERVICES["items"]) == {"shop/web": [30080]}


def test_to_device_shape() -> None:
    dev = k8s.to_device(k8s.parse_pods(PODS["items"])[0], "https://k8s:6443")
    assert dev["ip"] == "10.244.0.11"
    assert dev["mac"] == "k8s:shop/web-abc"
    assert dev["hostname"] == "web-abc.shop"
    assert dev["is_container"] is True
    assert dev["source"] == "kubernetes"
    assert dev["ports"] == [{"port": 80}, {"port": 443}]
    assert dev["k8s"]["node"] == "node1"
    cat, reason = categorize.classify(dev["hostname"], mac=dev["mac"], is_container=True)
    assert cat == categorize.CONTAINER and reason == "k8s:pod"


def test_stage_disabled_by_default() -> None:
    s = Settings(auth_enabled=False)  # k8s_enabled default False
    assert k8s.k8s_stage(s) == ([], {}, [])


def test_stage_missing_kubeconfig_warns_and_skips() -> None:
    s = make_settings(k8s_kubeconfig="/nonexistent/kubeconfig")
    assert k8s.k8s_stage(s) == ([], {}, [])


def test_load_kubeconfig_directory_gives_clear_error(tmp_path: Any) -> None:
    # W40 Live-Test: Pfad zeigte auf ein Verzeichnis (Volume falsch gemountet) -> klare Meldung
    with pytest.raises(k8s.K8sError, match="ist ein Verzeichnis"):
        k8s.load_kubeconfig(str(tmp_path))


def test_load_kubeconfig_directory_autoresolves_config(tmp_path: Any) -> None:
    # W40 Live-Test 2: Verzeichnis gemountet, Datei heißt "config" -> wird automatisch gefunden
    d = tmp_path / "kcdir"
    d.mkdir()
    (d / "config").write_text(
        yaml.safe_dump(
            {
                "current-context": "t",
                "clusters": [{"name": "t", "cluster": {"server": "https://10.0.0.1:6443"}}],
                "contexts": [{"name": "t", "context": {"cluster": "t", "user": "t"}}],
                "users": [{"name": "t", "user": {"token": "x"}}],
            }
        )
    )
    kc = k8s.load_kubeconfig(str(d))
    assert kc["server"] == "https://10.0.0.1:6443"


def test_stage_reads_cluster(kubeconfig_file: str, k8s_server: int) -> None:
    s = make_settings(k8s_kubeconfig=kubeconfig_file)
    devs, parent, nodeports = k8s.k8s_stage(s)
    assert [d["hostname"] for d in devs] == ["web-abc.shop"]
    assert nodeports == ["shop/web:30080"]
    assert parent == {}  # Node-IP 10.0.0.5 nicht im Geraetestand


def test_stage_maps_pods_to_node_in_scan(kubeconfig_file: str) -> None:
    s = make_settings(k8s_kubeconfig=kubeconfig_file)
    scan = [{"ip": "10.0.0.5", "mac": "aa:bb:cc:dd:ee:ff", "ports": []}]
    devs, parent, _ = k8s.k8s_stage(s, scan)
    assert parent == {"k8s:shop/web-abc": "aa:bb:cc:dd:ee:ff"}
    assert devs[0]["k8s"]["node"] == "node1"


def test_node_internal_ips() -> None:
    assert k8s.node_internal_ips(NODES["items"]) == {"node1": ["10.0.0.5"]}


def test_api_get_http_error_shows_status() -> None:
    import urllib.error

    class _Resp:
        code = 403

        def read(self):
            return b"{}"

    def fake_urlopen(*a: Any, **kw: Any) -> Any:
        raise urllib.error.HTTPError("https://x/api/v1/nodes", 403, "Forbidden", {}, None)  # type: ignore[arg-type]

    orig = urllib.request.urlopen
    urllib.request.urlopen = fake_urlopen  # type: ignore[assignment]
    try:
        with pytest.raises(k8s.K8sError, match="HTTP 403"):
            k8s.api_get("https://x", "/api/v1/nodes", "t", None, True, 5.0)
    finally:
        urllib.request.urlopen = orig  # type: ignore[assignment]


def test_node_internal_ips_keeps_all_dual_stack_addresses() -> None:
    # W41: vorher blieb nur die LETZTE InternalIP uebrig - bei Dual-Stack ging die IPv4 verloren
    nodes = [
        {
            "metadata": {"name": "node1"},
            "status": {
                "addresses": [
                    {"type": "InternalIP", "address": "10.0.0.5"},
                    {"type": "InternalIP", "address": "2001:db8::5"},
                    {"type": "Hostname", "address": "node1"},
                ]
            },
        }
    ]
    assert k8s.node_internal_ips(nodes) == {"node1": ["10.0.0.5", "2001:db8::5"]}


def test_stage_maps_pods_to_dual_stack_node(monkeypatch: pytest.MonkeyPatch, kubeconfig_file: str) -> None:
    # W41: Node meldet IPv4 und IPv6, im Scan ist nur die IPv4 - Zuordnung muss trotzdem greifen
    dual = {
        "items": [
            {
                "metadata": {"name": "node1"},
                "status": {
                    "addresses": [
                        {"type": "InternalIP", "address": "10.0.0.5"},
                        {"type": "InternalIP", "address": "2001:db8::5"},
                    ]
                },
            }
        ]
    }
    monkeypatch.setattr(sys.modules[__name__], "NODES", dual)
    s = make_settings(k8s_kubeconfig=kubeconfig_file)
    scan = [{"ip": "10.0.0.5", "mac": "aa:bb:cc:dd:ee:ff", "ports": []}]
    _devs, parent, _ = k8s.k8s_stage(s, scan)
    assert parent == {"k8s:shop/web-abc": "aa:bb:cc:dd:ee:ff"}


def test_stage_normalizes_parent_mac(kubeconfig_file: str) -> None:
    # W41: Parent-MAC wie die Geraete-MACs normalisieren (UI/DB vergleichen normalisiert)
    s = make_settings(k8s_kubeconfig=kubeconfig_file)
    scan = [{"ip": "10.0.0.5", "mac": "AA:BB:CC:DD:EE:FF", "ports": []}]
    _devs, parent, _ = k8s.k8s_stage(s, scan)
    assert parent == {"k8s:shop/web-abc": "aa:bb:cc:dd:ee:ff"}


def test_stage_maps_each_pod_to_its_own_node(monkeypatch: pytest.MonkeyPatch, kubeconfig_file: str) -> None:
    # W41: vorher wurden ALLE Pods dem zuletzt gefundenen Node zugeordnet (spec.nodeName ignoriert)
    monkeypatch.setattr(
        sys.modules[__name__],
        "NODES",
        {
            "items": [
                {
                    "metadata": {"name": "node1"},
                    "status": {"addresses": [{"type": "InternalIP", "address": "10.0.0.5"}]},
                },
                {
                    "metadata": {"name": "node2"},
                    "status": {"addresses": [{"type": "InternalIP", "address": "10.0.0.6"}]},
                },
            ]
        },
    )
    monkeypatch.setattr(
        sys.modules[__name__],
        "PODS",
        {
            "items": [
                {
                    "metadata": {"name": "web-abc", "namespace": "shop"},
                    "spec": {"nodeName": "node1", "containers": []},
                    "status": {"phase": "Running", "podIP": "10.244.0.11"},
                },
                {
                    "metadata": {"name": "api-def", "namespace": "shop"},
                    "spec": {"nodeName": "node2", "containers": []},
                    "status": {"phase": "Running", "podIP": "10.244.0.12"},
                },
            ]
        },
    )
    s = make_settings(k8s_kubeconfig=kubeconfig_file)
    scan = [
        {"ip": "10.0.0.5", "mac": "aa:bb:cc:dd:ee:01", "ports": []},
        {"ip": "10.0.0.6", "mac": "aa:bb:cc:dd:ee:02", "ports": []},
    ]
    _devs, parent, _ = k8s.k8s_stage(s, scan)
    assert parent == {"k8s:shop/web-abc": "aa:bb:cc:dd:ee:01", "k8s:shop/api-def": "aa:bb:cc:dd:ee:02"}


def test_collect_devices_looks_up_nodes_in_current_device_list(
    patched_scan: Any,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # W41: Node-IP erst NACH dem Live-Snapshot bekannt (PVE-Gast) - Zuordnung muss trotzdem greifen.
    # Vorher lief der Abgleich gegen die veraltete live-Liste, der Gast fehlte darin.
    settings, conn = patched_scan
    guest_mac = "aa:aa:aa:00:00:09"
    guest = {
        "mac": guest_mac,
        "ip": "198.51.100.9",
        "hostname": "k3s01",
        "source": "pve",
        "pve": {"type": "qemu", "vmid": "100", "node": "pve1", "status": "running"},
        "ip_hint": "",
    }
    monkeypatch.setattr(pipeline, "pve_stage", lambda *a: ([dict(guest)], {}, []))

    def fake_k8s_stage(s: Any, scan_devices: list[dict[str, Any]] | None = None) -> Any:
        known_ips = {str(d.get("ip")) for d in (scan_devices or []) if d.get("ip")}
        parent = {"k8s:shop/web-abc": guest_mac} if "198.51.100.9" in known_ips else {}
        pod = {
            "ip": "10.42.0.10",
            "mac": "k8s:shop/web-abc",
            "hostname": "web-abc.shop",
            "ports": [],
            "is_container": True,
            "source": "kubernetes",
            "k8s": {
                "cluster": "https://k8s:6443",
                "namespace": "shop",
                "pod": "web-abc",
                "node": "k3s01",
                "phase": "Running",
            },
        }
        return [pod], parent, []

    monkeypatch.setattr(pipeline.k8s, "k8s_stage", fake_k8s_stage)
    out = pipeline.collect_devices(settings, conn)
    pod = next(d for d in out if d["mac"] == "k8s:shop/web-abc")
    assert pod["layout"]["connected_to"] == guest_mac
