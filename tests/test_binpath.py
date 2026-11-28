"""Fix: Systemprogramme (ip/ping/snmpwalk) auch finden, wenn das PATH des App-Benutzers
kein sbin enthaelt (z. B. unter Runtipi/Compose) - sonst 'ip route nicht ausfuehrbar' (FileNotFoundError)."""

import pathlib
import stat
from typing import Any

import pytest

from app import netutil
from app.scanner import discover, topology


def test_find_bin_prefers_path(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    fake = tmp_path / "ip"
    fake.write_text("#!/bin/sh\n")
    monkeypatch.setattr(netutil.shutil, "which", lambda name: str(fake) if name == "ip" else None)
    assert netutil.find_bin("ip") == str(fake)
    assert netutil.resolve_bin("ip") == str(fake)


def test_find_bin_sbin_fallback(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    sbin = tmp_path / "sbin"
    sbin.mkdir()
    ip = sbin / "ip"
    ip.write_text("#!/bin/sh\n")
    ip.chmod(ip.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setattr(netutil.shutil, "which", lambda name: None)  # PATH ohne sbin
    monkeypatch.setattr(netutil, "_BIN_DIRS", (str(sbin),))
    assert netutil.find_bin("ip") == str(ip)
    assert netutil.resolve_bin("ip") == str(ip)
    # nicht vorhanden -> None bzw. reiner Name als Fallback
    assert netutil.find_bin("gibt-es-nicht") is None
    assert netutil.resolve_bin("gibt-es-nicht") == "gibt-es-nicht"


def test_binaries_available_uses_find_bin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(netutil, "find_bin", lambda name: f"/usr/sbin/{name}" if name in ("ping", "ip") else None)
    assert discover.binaries_available() is True
    monkeypatch.setattr(netutil, "find_bin", lambda name: None)
    assert discover.binaries_available() is False


def test_gateway_ip_uses_resolved_binary(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    class FakeResult:
        stdout = "default via 192.0.2.1 dev eth0 proto dhcp metric 100\n"
        returncode = 0

    def fake_run(args: list[str], **kw: Any) -> FakeResult:
        seen.append(list(args))
        return FakeResult()

    monkeypatch.setattr(netutil, "resolve_bin", lambda name: f"/usr/sbin/{name}")
    monkeypatch.setattr(topology.subprocess, "run", fake_run)
    assert topology.gateway_ip() == "192.0.2.1"
    assert seen == [["/usr/sbin/ip", "route", "show", "default"]]
    assert topology.gateway_ip6() == "192.0.2.1"
    assert seen[-1] == ["/usr/sbin/ip", "-6", "route", "show", "default"]


def test_local_subnets_uses_resolved_ip(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    class FakeResult:
        stdout = "2: eth0    inet 192.0.2.10/24 scope global eth0\n"
        returncode = 0

    def fake_run(args: list[str], **kw: Any) -> FakeResult:
        seen.append(list(args))
        return FakeResult()

    monkeypatch.setattr(netutil, "resolve_bin", lambda name: f"/usr/sbin/{name}")
    monkeypatch.setattr(discover.subprocess, "run", fake_run)
    out = discover.local_subnets()
    assert out == ["192.0.2.0/24"]
    assert all(a[0] == "/usr/sbin/ip" for a in seen)


def test_entrypoint_exports_full_path() -> None:
    text = (pathlib.Path(__file__).resolve().parents[1] / "docker/entrypoint.sh").read_text(encoding="utf-8")
    assert 'export PATH="$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"' in text


def test_ping_host_uses_resolved_binary(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    class FakeResult:
        returncode = 0

    def fake_run(args: list[str], **kw: Any) -> FakeResult:
        seen.append(list(args))
        return FakeResult()

    monkeypatch.setattr(netutil, "resolve_bin", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(discover.subprocess, "run", fake_run)
    assert discover.ping_host("192.0.2.5", 1.0) is True
    assert seen[0][0] == "/usr/bin/ping"
