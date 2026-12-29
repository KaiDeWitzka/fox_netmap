"""W42 (Review-Runde 21, Punkt 3): Pods (k8s:) sind nur lesend sichtbar.

Vorgabe Kai 2026-12-29: netmap kartografiert das LAN und steuert nichts. Pods bekommen in der UI
keine Eingabefelder, kein Loeschen und keine manuelle Zuordnung; Schreibzugriffe lehnt der Server
explizit ab, lesen (Detailansicht) bleibt erlaubt - die Kennung k8s:<ns>/<pod> enthaelt einen
Schraegstrich und braucht dafuer die Route {mac:path}.
"""

from app import db

POD = "k8s:shop/web-abc"
MAC = "aa:bb:cc:dd:ee:ff"
SW = "02:00:00:8e:ee:06"


def _setup(app):
    conn = db.connect(app.state.db_path)
    now = db.utcnow()
    for mac, ip, cat, host in [
        (POD, "10.244.0.10", "Container", "web-abc.shop"),
        (MAC, "192.0.2.21", "Client", "client"),
        (SW, "192.0.2.10", "Switch", "sw"),
    ]:
        db.upsert_device(conn, {"mac": mac, "ip": ip, "status": "online", "category": cat, "hostname": host}, now)
    conn.commit()
    conn.close()


def _layout(app, mac):
    conn = db.connect(app.state.db_path)
    try:
        row = conn.execute("SELECT connected_to FROM device_layout WHERE mac = ?", (mac,)).fetchone()
        return row["connected_to"] if row else None
    finally:
        conn.close()


def test_get_pod_detail_mit_schraegstrich(auth_client, app):
    _setup(app)
    r = auth_client.get(f"/api/device/{POD}")
    assert r.status_code == 200 and r.json()["mac"] == POD


def test_get_pod_detail_prozentkodiert(auth_client, app):
    _setup(app)
    r = auth_client.get("/api/device/k8s%3Ashop%2Fweb-abc")
    assert r.status_code == 200 and r.json()["mac"] == POD


def test_patch_pod_abgelehnt(auth_client, app):
    _setup(app)
    for body in ({"note": "x"}, {"category": "Client"}, {"room": "Buero"}, {"connected_to": SW}, {"x": 1.0, "y": 2.0}):
        r = auth_client.patch(f"/api/device/{POD}", json=body)
        assert r.status_code == 403, body


def test_delete_pod_abgelehnt(auth_client, app):
    _setup(app)
    r = auth_client.delete(f"/api/device/{POD}")
    assert r.status_code == 403
    conn = db.connect(app.state.db_path)
    try:
        assert db.device_exists(conn, POD)
    finally:
        conn.close()


def test_bulk_connect_pod_abgelehnt(auth_client, app):
    _setup(app)
    r = auth_client.post("/api/devices/connect", json={"macs": [POD], "connected_to": SW})
    assert r.status_code == 403
    # gemischte Liste: alles oder nichts - das normale Geraet bleibt unveraendert
    r = auth_client.post("/api/devices/connect", json={"macs": [MAC, POD], "connected_to": SW})
    assert r.status_code == 403
    assert _layout(app, MAC) is None


def test_normale_geraete_weiter_schreibbar(auth_client, app):
    _setup(app)
    assert auth_client.patch(f"/api/device/{MAC}", json={"note": "ok"}).status_code == 200
    assert auth_client.post("/api/devices/connect", json={"macs": [MAC], "connected_to": SW}).status_code == 200
    assert _layout(app, MAC) == SW
    assert auth_client.delete(f"/api/device/{MAC}").status_code == 200
