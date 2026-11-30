"""Regressionstests TR-064-Einstellungen (Kai, 2026-11-30).

1. `init_db` darf das TR-064-Hauptgeraet (`fritz_url`) nicht nach `fritz_urls` verschieben -
   sonst steht es nach jedem Neustart doppelt in "Weitere Endpunkte".
2. Speichern ohne Aenderung an den TR-064-Feldern darf das gespeicherte Passwort nicht loeschen
   (die UI schickt fritz_url/fritz_urls/fritz_user bei jedem Speichern mit).
3. Dieselbe FRITZ!Box darf pro Scan nur einmal abgefragt werden.
4. TR-064 konfiguriert, aber Benutzer/Passwort fehlen -> WARN statt stillem Ueberspringen.
"""

import logging
import sqlite3
from typing import Any

import pytest

from app import db
from app.config import Settings
from app.scanner import pipeline

MAIN = "https://192.0.2.1:49443"
REPEATER = "http://192.0.2.2:49000"


def _settings(**kw: Any) -> Settings:
    base: dict[str, Any] = {"auth_enabled": False}
    base.update(kw)
    return Settings(**base)


# --- 1. Neustart laesst das Hauptgeraet stehen ---


def test_init_db_keeps_fritz_url_and_fritz_urls(tmp_path):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    db.set_setting(conn, "fritz_url", MAIN)
    db.set_setting(conn, "fritz_urls", REPEATER)
    conn.commit()
    db.init_db(conn)  # Neustart
    db.init_db(conn)  # noch ein Neustart
    assert db.get_setting(conn, "fritz_url") == MAIN
    assert db.get_setting(conn, "fritz_urls") == REPEATER
    conn.close()


# --- 2. Speichern ohne TR-064-Aenderung behaelt das Passwort ---


def _stored(app, key):
    conn = db.connect(app.state.db_path)
    try:
        return db.get_setting(conn, key)
    finally:
        conn.close()


def test_save_other_field_keeps_fritz_pass(auth_client, app):
    r = auth_client.patch(
        "/api/settings",
        json={"fritz_url": MAIN, "fritz_urls": "", "fritz_user": "fox", "fritz_pass": "geheim123"},
    )
    assert r.status_code == 200, r.text
    # wie die UI: alle TR-064-Felder unveraendert mitschicken, Passwortfeld leer -> nicht im Body
    r = auth_client.patch(
        "/api/settings",
        json={"fritz_url": MAIN, "fritz_urls": "", "fritz_user": "fox", "scan_interval": 1800},
    )
    assert r.status_code == 200, r.text
    assert _stored(app, "fritz_pass") == "geheim123"
    assert app.state.settings.fritz_pass == "geheim123"


def test_save_with_whitespace_only_difference_keeps_fritz_pass(auth_client, app):
    auth_client.patch(
        "/api/settings",
        json={"fritz_url": MAIN, "fritz_urls": REPEATER, "fritz_user": "fox", "fritz_pass": "geheim123"},
    )
    r = auth_client.patch(
        "/api/settings",
        json={"fritz_url": f" {MAIN} ", "fritz_urls": f"{REPEATER}, ", "fritz_user": "fox"},
    )
    assert r.status_code == 200, r.text
    assert _stored(app, "fritz_pass") == "geheim123"


def test_endpoint_change_still_clears_fritz_pass(auth_client, app):
    # S-7 bleibt: echter Wechsel des Endpunkts ohne neues Passwort verwirft das gespeicherte
    auth_client.patch("/api/settings", json={"fritz_url": MAIN, "fritz_user": "fox", "fritz_pass": "geheim123"})
    r = auth_client.patch("/api/settings", json={"fritz_url": "https://192.0.2.9:49443", "fritz_user": "fox"})
    assert r.status_code == 200, r.text
    assert _stored(app, "fritz_pass") in (None, "")


def test_unchanged_fields_with_env_pass_not_rejected(auth_client, app, monkeypatch):
    # mit Umgebungs-Passwort darf Speichern ohne TR-064-Aenderung nicht mit 422 scheitern
    from app.config import get_settings

    monkeypatch.setenv("NETZ_FRITZ_PASS", "env-pass")
    monkeypatch.setenv("NETZ_FRITZ_URL", MAIN)
    get_settings.cache_clear()
    try:
        app.state.settings = get_settings()
        r = auth_client.patch("/api/settings", json={"fritz_url": MAIN, "fritz_urls": "", "scan_interval": 1800})
        assert r.status_code == 200, r.text
        r = auth_client.patch("/api/settings", json={"fritz_url": "https://192.0.2.9:49443"})
        assert r.status_code == 422  # S-7 bei echter Aenderung bleibt
    finally:
        monkeypatch.delenv("NETZ_FRITZ_PASS")
        monkeypatch.delenv("NETZ_FRITZ_URL")
        get_settings.cache_clear()


# --- 3. keine Doppelabfrage ---


def test_endpoints_for_dedupes_same_host():
    s = _settings(fritz_url=MAIN, fritz_urls=f"{MAIN},{MAIN},{REPEATER},192.0.2.2:49000")
    assert pipeline.endpoints_for(s, "192.0.2.1") == [MAIN, REPEATER]


def test_endpoints_for_gateway_fallback_not_duplicated():
    s = _settings(fritz_urls="https://192.0.2.1:49443")
    # Gateway-Fallback http://<gw>:49000 und ein Extra-Endpunkt auf derselben Box -> einmal
    assert pipeline.endpoints_for(s, "192.0.2.1") == ["http://192.0.2.1:49000"]


# --- 4. fehlende Zugangsdaten werden gemeldet ---


@pytest.mark.parametrize(
    "kw",
    [{"fritz_url": MAIN, "fritz_user": "fox"}, {"fritz_url": MAIN, "fritz_pass": "geheim-xyz"}],
)
def test_tr064_stage_warns_when_credentials_missing(kw, caplog: pytest.LogCaptureFixture):
    conn = sqlite3.connect(":memory:")
    s = _settings(**kw)
    with caplog.at_level(logging.WARNING):
        hosts, _wan, _wlan = pipeline.fetch_tr064_stage(s, pipeline.endpoints_for(s, ""), conn)
    assert hosts == []
    assert "TR-064 übersprungen" in caplog.text
    assert "geheim-xyz" not in caplog.text


def test_tr064_stage_silent_without_any_tr064_config(caplog: pytest.LogCaptureFixture):
    # nur Gateway-Fallback, nichts konfiguriert -> kein WARN-Rauschen bei jedem Scan
    conn = sqlite3.connect(":memory:")
    s = _settings()
    with caplog.at_level(logging.WARNING):
        pipeline.fetch_tr064_stage(s, pipeline.endpoints_for(s, "192.0.2.1"), conn)
    assert "TR-064" not in caplog.text


@pytest.mark.parametrize(
    ("main", "urls", "expected"),
    [
        (None, f"{MAIN},{MAIN}", MAIN),  # Kais Stand nach zwei Neustarts mit alter Migration
        (MAIN, f"{MAIN},{REPEATER}, {MAIN}", REPEATER),  # Hauptgeraet steht zusaetzlich in der Liste
        (MAIN, REPEATER, REPEATER),  # sauber -> unveraendert
    ],
)
def test_init_db_dedupes_fritz_urls(tmp_path, main, urls, expected):
    conn = db.connect(str(tmp_path / "t.db"))
    db.init_db(conn)
    if main:
        db.set_setting(conn, "fritz_url", main)
    db.set_setting(conn, "fritz_urls", urls)
    conn.commit()
    db.init_db(conn)
    assert db.get_setting(conn, "fritz_urls") == expected
    assert db.get_setting(conn, "fritz_url") == main
    conn.close()
