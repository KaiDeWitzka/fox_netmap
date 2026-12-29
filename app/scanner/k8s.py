"""Kubernetes API (read-only) fuer die Cluster-Erkennung (Backlog #112 #15, W40).

Nur lesende Endpunkte gegen den API-Server aus der kubeconfig:
  GET /api/v1/nodes, /api/v1/pods, /api/v1/services
Authentifizierung ueber das Bearer-Token des kubeconfig-Users - die Rechte des
Tokens bestimmen, was sichtbar ist (read-only-User sieht nur, was er lesen darf).
Die kubeconfig liegt als Datei vor (NETZ_K8S_KUBECONFIG); ihr Inhalt wird nie geloggt.
"""

import base64
import json
import logging
import os
import ssl
import urllib.error
import urllib.request
from typing import Any

import yaml

from .. import netutil
from ..logsetup import warn_once
from ..types import Device

log = logging.getLogger("fox_netmap")

DEFAULT_TIMEOUT = 10.0


class K8sError(Exception):
    """API nicht erreichbar oder Antwort nicht als JSON lesbar."""


def _pem_or_der(raw: bytes) -> str | bytes:
    """CA-Daten fuer ssl cadata: PEM als ASCII-Text, sonst DER als Bytes."""
    try:
        return raw.decode("ascii")
    except UnicodeDecodeError:
        return raw


def load_kubeconfig(path: str, context: str = "") -> dict[str, Any]:
    """kubeconfig laden -> {server, token, cadata|None, insecure_ok}. Wirft K8sError bei Problemen."""
    if os.path.isdir(path):
        # Volume als Verzeichnis gemountet: Standard-Dateinamen probieren, sonst erste YAML-Datei
        candidates = [os.path.join(path, "config"), os.path.join(path, "kubeconfig")]
        candidates += sorted(os.path.join(path, f) for f in os.listdir(path) if f.endswith((".yaml", ".yml")))
        for cand in candidates:
            if os.path.isfile(cand):
                log.info("kubeconfig: Verzeichnis %s -> Datei %s verwendet", path, cand)
                path = cand
                break
        else:
            raise K8sError(f"kubeconfig {path}: ist ein Verzeichnis ohne kubeconfig-Datei (config/kubeconfig/*.yaml)")
    try:
        with open(path, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh)
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise K8sError(f"kubeconfig {path}: {type(exc).__name__}") from exc
    if not isinstance(cfg, dict):
        raise K8sError(f"kubeconfig {path}: kein YAML-Objekt")
    ctx_name = context or cfg.get("current-context") or ""
    contexts = {c.get("name"): c.get("context", {}) for c in cfg.get("contexts") or []}
    if ctx_name not in contexts:
        raise K8sError(f"kubeconfig {path}: Context '{ctx_name}' nicht gefunden")
    ctx = contexts[ctx_name]
    clusters = {c.get("name"): c.get("cluster", {}) for c in cfg.get("clusters") or []}
    users = {u.get("name"): u.get("user", {}) for u in cfg.get("users") or []}
    cluster = clusters.get(ctx.get("cluster", ""), {})
    user = users.get(ctx.get("user", ""), {})
    server = cluster.get("server") or ""
    if not server:
        raise K8sError(f"kubeconfig {path}: Context '{ctx_name}' hat keine server-URL")
    token = user.get("token") or ""
    # W44 (Review-Runde 21, Punkte 1+2): CA als cadata statt Temp-Datei - die Datei des
    # Betreibers wird nie angefasst/geloescht, relative Pfade gegen das kubeconfig-Verzeichnis.
    cadata: str | bytes | None = None
    raw_data = cluster.get("certificate-authority-data")
    if raw_data:
        try:
            cadata = _pem_or_der(base64.b64decode(raw_data))
        except (ValueError, TypeError) as exc:
            raise K8sError(f"kubeconfig {path}: certificate-authority-data ist kein gueltiges Base64") from exc
    elif cluster.get("certificate-authority"):
        ca_path = str(cluster["certificate-authority"])
        if not os.path.isabs(ca_path):
            ca_path = os.path.join(os.path.dirname(os.path.abspath(path)), ca_path)
        try:
            with open(ca_path, "rb") as fh:
                cadata = _pem_or_der(fh.read())
        except OSError as exc:
            raise K8sError(f"kubeconfig {path}: CA-Datei {ca_path} nicht lesbar ({type(exc).__name__})") from exc
    return {
        "server": server.rstrip("/"),
        "token": token,
        "cadata": cadata,
        "insecure_skip": bool(cluster.get("insecure-skip-tls-verify")),
    }


def api_get(server: str, path: str, token: str, cadata: str | bytes | None, verify: bool, timeout: float) -> Any:
    """GET <server><path> als JSON. Read-only: der Aufrufer fragt nur lesende Pfade ab."""
    req = urllib.request.Request(server + path, headers={"Accept": "application/json"})  # noqa: S310 - server kommt aus der kubeconfig des Betreibers
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        # W44 (Punkt 2): Kontextbau in den try - ssl.SSLError/FileNotFoundError werden zu K8sError
        ctx = ssl.create_default_context(cadata=cadata)
        if not verify:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:  # noqa: S310 - siehe Request oben
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        hint = {401: "Token ungueltig/abgelaufen", 403: "Token hat keine Rechte (ClusterRole/Binding fehlt)"}.get(
            exc.code, ""
        )
        raise K8sError(f"{server}{path}: HTTP {exc.code}" + (f" ({hint})" if hint else "")) from exc
    except ssl.SSLError as exc:
        raise K8sError(f"{server}{path}: TLS/CA-Fehler ({exc})") from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise K8sError(f"{server}{path}: {type(exc).__name__} (Verbindung/TLS - ggf. NETZ_K8S_INSECURE_TLS=1)") from exc


def pod_ports(pod: dict[str, Any]) -> list[int]:
    """Container-Ports aus der Pod-Spec (containerPort), dedupliziert und sortiert."""
    ports: set[int] = set()
    for c in (pod.get("spec") or {}).get("containers") or []:
        for p in c.get("ports") or []:
            cp = p.get("containerPort")
            if isinstance(cp, int):
                ports.add(cp)
    return sorted(ports)


def parse_pods(pods: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """/api/v1/pods-Eintraege -> normalisierte Pod-Dicts.

    hostNetwork-Pods teilen die IP des Nodes und werden uebersprungen (sonst Duplikat
    des Node-Geraets); Pods ohne Pod-IP (Pending) sowie beendete Pods (Succeeded/Failed,
    W44 Review-Runde 21 Punkt 4) ebenfalls.
    """
    out: list[dict[str, Any]] = []
    for pod in pods:
        meta = pod.get("metadata") or {}
        spec = pod.get("spec") or {}
        status = pod.get("status") or {}
        name = meta.get("name") or ""
        ns = meta.get("namespace") or "default"
        ip = status.get("podIP") or ""
        phase = status.get("phase") or ""
        if spec.get("hostNetwork") or not ip or not name:
            continue
        if phase in ("Succeeded", "Failed"):
            continue
        out.append(
            {
                "name": name,
                "namespace": ns,
                "ip": ip,
                "node": spec.get("nodeName") or "",
                "phase": phase,
                "ports": pod_ports(pod),
            }
        )
    return out


def parse_services(services: list[dict[str, Any]]) -> dict[str, list[int]]:
    """NodePort-Services: {namespace/name: [nodePort, ...]} - die Ports, die auf jedem Node offen sind."""
    out: dict[str, list[int]] = {}
    for svc in services:
        meta = svc.get("metadata") or {}
        spec = svc.get("spec") or {}
        if spec.get("type") != "NodePort":
            continue
        key = f"{meta.get('namespace') or 'default'}/{meta.get('name') or ''}"
        ports = sorted({int(p.get("nodePort")) for p in spec.get("ports") or [] if isinstance(p.get("nodePort"), int)})
        if key and ports:
            out[key] = ports
    return out


def to_device(pod: dict[str, Any], cluster_server: str) -> Device:
    """Pod -> Geraete-Dict (synthetische MAC wie beim Docker-Container, Kategorie setzt classify)."""
    return {
        "ip": pod["ip"],
        "mac": f"k8s:{pod['namespace']}/{pod['name']}",
        "hostname": f"{pod['name']}.{pod['namespace']}",
        "ports": [{"port": p} for p in pod["ports"]],
        "is_container": True,
        "subnet": "",
        "source": "kubernetes",
        "k8s": {
            "cluster": cluster_server,
            "namespace": pod["namespace"],
            "pod": pod["name"],
            "node": pod["node"],
            "phase": pod["phase"],
        },
    }


def node_internal_ips(nodes: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Node-Name -> alle InternalIPs (IPv4 und IPv6, fuer die Anbindung der Pods an den Node im Scan)."""
    out: dict[str, list[str]] = {}
    for n in nodes:
        name = (n.get("metadata") or {}).get("name") or ""
        for a in (n.get("status") or {}).get("addresses") or []:
            if a.get("type") == "InternalIP" and a.get("address") and name:
                ips = out.setdefault(name, [])
                addr = str(a["address"])
                if addr not in ips:
                    ips.append(addr)
    return out


def pod_parent_map(
    pods: list[dict[str, Any]], nodes: list[dict[str, Any]], scan_devices: list[dict[str, Any]] | None
) -> dict[str, str]:
    """{Pod-MAC: Node-MAC}: jeden Pod seinem eigenen Node (spec.nodeName) zuordnen, sobald eine
    Node-Adresse (IPv4/IPv6) im Geraetestand vorkommt; sonst bleibt der Pod flach."""
    parent: dict[str, str] = {}
    if not scan_devices:
        return parent
    ip_to_mac: dict[str, str] = {}
    for d in scan_devices:
        mac = str(d.get("mac") or "")
        if not mac:
            continue
        addrs = [d.get("ip"), d.get("ip6")]
        extra = d.get("ip6_addrs")
        if isinstance(extra, list):
            addrs.extend(extra)
        for addr in addrs:
            if addr:
                ip_to_mac.setdefault(str(addr), mac)
    node_ips = node_internal_ips(nodes)
    for p in pods:
        mac = ""
        for ip in node_ips.get(p["node"], []):
            if ip in ip_to_mac:
                mac = ip_to_mac[ip]
                break
        if mac:
            parent[f"k8s:{p['namespace']}/{p['name']}"] = netutil.normalize_mac_key(mac)
    return parent


def k8s_stage(
    settings: Any, scan_devices: list[dict[str, Any]] | None = None
) -> tuple[list[Device], dict[str, str], list[str]]:
    """K8s-Cluster aus kubeconfig read-only abfragen, Pods als Geraete liefern.

    Rueckgabe: (Pod-Devices, {Pod-MAC: Node-MAC} fuer die Anzeige unter dem Node,
    NodePort-Liste zur Protokollierung). scan_devices ist der aktuelle Geraetestand
    des Scans - inklusive Geraete, die erst nach dem Live-Snapshot dazukamen
    (z. B. Proxmox-Gaeste mit IP aus der PVE-API).
    """
    if not getattr(settings, "k8s_enabled", False):
        return [], {}, []
    kubeconfig = getattr(settings, "k8s_kubeconfig", "") or ""
    if not kubeconfig:
        warn_once("k8s:incomplete", "Kubernetes aktiv, aber NETZ_K8S_KUBECONFIG fehlt - Stage uebersprungen")
        return [], {}, []
    verify = not getattr(settings, "k8s_insecure_tls", False)
    try:
        kc = load_kubeconfig(kubeconfig, getattr(settings, "k8s_context", "") or "")
    except K8sError as exc:
        warn_once("k8s:kubeconfig", "kubeconfig nicht lesbar (%s)", exc)
        return [], {}, []
    if kc["insecure_skip"]:
        verify = False
    if not verify:
        log.warning(
            "Kubernetes: TLS-Zertifikatspruefung deaktiviert (NETZ_K8S_INSECURE_TLS=1 oder insecure-skip-tls-verify in kubeconfig); nur im eigenen LAN verwenden (MITM-Risiko)"
        )
    server, token, cadata = kc["server"], kc["token"], kc["cadata"]
    if not token:
        # W45 (Review-Runde 21, Nit): Standard-kubeconfigs (z. B. k3s) nutzen oft Client-Zertifikate
        # statt Token - ohne Token geht die Anfrage unauthentifiziert raus und wird mit 401/403
        # abgelehnt; die Meldung "Token ungueltig" waere dann irrefuehrend.
        warn_once(
            "k8s:notoken",
            "Kubernetes: kein Token in der kubeconfig gefunden (Client-Zertifikate werden nicht unterstuetzt) - "
            "API-Zugriffe werden voraussichtlich mit HTTP 401/403 abgelehnt",
        )
    try:
        nodes = api_get(server, "/api/v1/nodes", token, cadata, verify, DEFAULT_TIMEOUT).get("items") or []
        pods = api_get(server, "/api/v1/pods", token, cadata, verify, DEFAULT_TIMEOUT).get("items") or []
        services = api_get(server, "/api/v1/services", token, cadata, verify, DEFAULT_TIMEOUT).get("items") or []
    except K8sError as exc:
        warn_once(f"k8s:{server}", "K8s-API nicht erreichbar (%s)", exc)
        return [], {}, []
    parsed = parse_pods(pods)
    node_ports = parse_services(services)
    devices = [to_device(p, server) for p in parsed]
    parent = pod_parent_map(parsed, nodes, scan_devices)
    if parent:
        log.info("Kubernetes: %s von %s Pods einem Node im Geraetestand zugeordnet", len(parent), len(devices))
    log.info(
        "Kubernetes: %s erreichbar, %s Nodes, %s Pods als Geraete uebernommen, %s NodePort-Services",
        server,
        len(nodes),
        len(devices),
        len(node_ports),
    )
    return devices, parent, [f"{k}:{','.join(map(str, v))}" for k, v in sorted(node_ports.items())]
