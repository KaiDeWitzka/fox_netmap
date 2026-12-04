"""W2 S-4 (parallele Logins zaehlen mit) und S-5 (richtiges Passwort hebt Sperre auf)."""

import threading

from app.security import LoginThrottle


def test_parallel_wrong_logins_capped_at_limit():
    # S-4: Fehlversuche + laufende Versuche duerfen das Limit nicht ueberschreiten
    t = LoginThrottle(max_per_user=5, max_per_ip=20, window=900, lockout=900)
    ok = [t.try_acquire("10.0.0.1", "admin") for _ in range(10)]
    assert sum(ok) == 5  # fuenf Reservierungen, danach dicht (pending zaehlt mit)
    assert t.retry_after("10.0.0.1", "admin") > 0


def test_correct_password_passes_during_ip_lock(client, app):
    # S-5: nach 20 Fehlversuchen (IP-Lock) kommt das richtige Passwort trotzdem durch
    for _ in range(20):
        r = client.post("/api/login", json={"username": "admin", "password": "falsch"})
        assert r.status_code in (401, 429)
    r = client.post("/api/login", json={"username": "admin", "password": "secret"})
    assert r.status_code == 200


def test_login_throttle_parallel_threads():
    t = LoginThrottle(max_per_user=5, max_per_ip=100, window=900, lockout=900)
    results = []

    def worker():
        results.append(t.try_acquire("10.9.9.9", "admin"))

    threads = [threading.Thread(target=worker) for _ in range(15)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert sum(results) == 5  # genau das Limit, nie mehr


def test_neue_anmeldung_beendet_alte_session_derselben_kennung(client, app):
    """E-11 (Port fox_orgtool D-71/W27, PR #89): eine Kennung = eine aktive Sitzung; der neuere Login gewinnt."""
    t1 = client.post("/api/login", json={"username": "admin", "password": "secret"}).cookies.get("fox_session")
    t2 = client.post("/api/login", json={"username": "admin", "password": "secret"}).cookies.get("fox_session")
    assert t1 and t2 and t1 != t2
    assert client.get("/api/meta", cookies={"fox_session": t1}).status_code == 401  # alte Session beendet
    assert client.get("/api/meta", cookies={"fox_session": t2}).status_code == 200


def test_andere_kennung_bleibt_von_neuer_anmeldung_unberuehrt(client, app):
    """E-11: Sessions anderer Kennungen werden durch einen neuen Login nicht beendet."""
    from app import auth as _auth
    from app import db as _db

    conn = _db.connect(app.state.db_path)
    _db.ensure_user(conn, "gast", _auth.hash_password("gast-pass"), _db.utcnow())
    conn.commit()
    conn.close()
    t_admin1 = client.post("/api/login", json={"username": "admin", "password": "secret"}).cookies.get("fox_session")
    t_gast = client.post("/api/login", json={"username": "gast", "password": "gast-pass"}).cookies.get("fox_session")
    t_admin2 = client.post("/api/login", json={"username": "admin", "password": "secret"}).cookies.get("fox_session")
    assert client.get("/api/meta", cookies={"fox_session": t_admin1}).status_code == 401
    assert client.get("/api/meta", cookies={"fox_session": t_gast}).status_code == 200
    assert client.get("/api/meta", cookies={"fox_session": t_admin2}).status_code == 200
