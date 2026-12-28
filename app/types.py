"""Gemeinsame Typen (W7, Q-3/TL-5): `Device` ist ein Geraet in der Scanner-Pipeline,
`DeviceRow` eine Zeile aus `devices` inkl. Joins und API-Ergaenzung. Beide sind
`total=False`, weil der Code ueberall mit .get() arbeitet und Stufen Felder schrittweise setzen."""

from typing import Any, TypedDict


class Device(TypedDict, total=False):
    """Ein Geraet waehrend der Scanner-Pipeline (app/scanner/pipeline.py)."""

    mac: str
    ip: str
    ip6: str
    ip6_addrs: list[str]  # W29: stabile IPv6-Adressen (global/ULA)
    ip6_temp: int  # W29: Zahl temporaerer Adressen (nicht gespeichert)
    ports6: list[dict[str, Any]]  # W29: offene Ports auf der stabilen globalen IPv6-Adresse
    hostname: str
    vendor: str
    category: str
    category_reason: str
    status: str
    subnet: str
    source: str
    connection: str
    link_port: str
    note: str
    vpn: bool
    tr064_type: str
    tr064_active: bool
    tr064_endpoint: str
    ports: list[dict[str, Any]]
    layout: dict[str, Any]
    # Docker-Container (E-8): is_container setzt die Kategorie, docker_host(_mac) die Anbindung
    is_container: bool
    docker_host: str
    docker_host_mac: str
    docker: dict[str, Any]
    # Proxmox VE (E-9): VM/CT als Geraet; pve_host(_mac) ist die Anbindung an den PVE-Host
    pve_host: str
    pve_host_mac: str
    # Kubernetes (Backlog #112 #15, W40): Pod als Geraet; k8s-Dict mit Cluster/Namespace/Node/Phase
    k8s: dict[str, Any]
    pve: dict[str, Any]
    # Warum ein laufender PVE-Gast keine IP hat: agent_disabled, agent_off, agent_forbidden, no_ip ('' = IP bekannt)
    ip_hint: str


class PortRow(TypedDict, total=False):
    port: int
    proto: str
    service: str
    scan_ts: str


class LayoutRow(TypedDict, total=False):
    x: float | None
    y: float | None
    connected_to: str | None
    connected_manual: int


class HistoryRow(TypedDict, total=False):
    ts: str
    status: str


class EventRow(TypedDict, total=False):
    ts: str
    type: str
    detail: str


class DeviceRow(TypedDict, total=False):
    """devices-Tabelle (18 Spalten nach Migration) + Joins (port_count, ports_str, x, y,
    connected_to) + site (wird in der API gesetzt)."""

    mac: str
    ip: str
    hostname: str
    vendor: str
    category: str
    category_override: str | None
    status: str
    subnet: str
    source: str
    note: str
    first_seen: str
    last_seen: str
    connection: str
    ip6: str
    link_port: str
    category_reason: str
    vpn: int
    room: str
    wlan: str  # JSON mit WLAN-Details vom TR-064 (W13), leer = keine
    port_count: int
    ports_str: str | None  # GROUP_CONCAT liefert NULL, wenn ein Geraet keine Ports hat
    ip6_addrs: Any  # W29: JSON-Text in der Liste, im Detail die aufgeloeste Liste
    ip6_temp: int
    ports6_str: str | None
    ip_hint: str  # Grund fuer fehlende IP eines PVE-Gasts (Codes siehe Device)
    ports6_ts: str  # W29: letzte IPv6-Portpruefung ('' = noch nie); Ziel/Signatur bleiben intern
    x: float | None
    y: float | None
    connected_to: str | None
    site: str


class DeviceDetail(DeviceRow, total=False):
    """GET /api/device/{mac}: Zeile + verschachtelte Tabellen. wlan ist hier das geparste JSON-Objekt
    (in device_detail aus der Spalte aufgeloest; Any, weil DeviceRow.wlan str ist)."""

    wlan: Any
    ports: list[PortRow]
    ports6: list[PortRow]
    layout: LayoutRow
    history: list[HistoryRow]
    events: list[EventRow]
