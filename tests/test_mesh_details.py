import json

from app import db
from app.config import Settings
from app.scanner import pipeline, tr064
from tests.test_mesh import BOX, PHONE, REP, _iface, _link, mesh_json


def _node(data, uid):
    return next(n for n in data["nodes"] if n.get("uid") == uid)


def _interface(data, uid):
    return next(i for n in data["nodes"] for i in n.get("node_interfaces", []) if i.get("uid") == uid)


def _mesh_link(data, uid):
    return next(
        link
        for n in data["nodes"]
        for i in n.get("node_interfaces", [])
        for link in i.get("node_links", [])
        if link.get("uid") == uid
    )


def test_mesh_link_metrics_and_node_metadata():
    data = mesh_json()
    _node(data, "n-box").update(
        device_model="FRITZ!Box 7590 AX",
        device_manufacturer="AVM",
        device_firmware_version="8.01",
    )
    _node(data, "n-rep").update(
        device_model="FRITZ!Repeater 6000",
        device_manufacturer="AVM",
        device_firmware_version="8.00",
    )
    _mesh_link(data, "nl-1").update(
        cur_data_rate_rx=866000,
        cur_data_rate_tx=733000,
        max_data_rate_rx=1200000,
        max_data_rate_tx=1200000,
        rx_rcpi=-52,
        tx_rcpi=-61,
    )
    _mesh_link(data, "nl-2").update(
        cur_data_rate_rx=100000,
        cur_data_rate_tx=90000,
        max_data_rate_rx=300000,
        max_data_rate_tx=200000,
    )

    result = tr064.parse_mesh(data)

    assert result["nodes"][BOX]["model"] == "FRITZ!Box 7590 AX"
    assert result["nodes"][BOX]["manufacturer"] == "AVM"
    assert result["nodes"][BOX]["firmware"] == "8.01"
    assert result["nodes"][REP]["model"] == "FRITZ!Repeater 6000"
    link = result["links"][REP]
    assert link["uid"] == "nl-1"
    assert link["cur_rx_kbps"] == 733000
    assert link["cur_tx_kbps"] == 866000
    assert link["max_rx_kbps"] == 1200000
    assert link["max_tx_kbps"] == 1200000
    assert link["rx_dbm"] == -61
    assert link["tx_dbm"] == -52
    assert link["port"] == "UPLINK:5G:0"
    assert link["peer_port"] == "AP:5G:0"
    assert [uplink["uid"] for uplink in link["uplinks"]] == ["nl-1", "nl-2"]
    assert link["uplinks"][0]["cur_rx_kbps"] == 733000
    assert link["uplinks"][0]["rx_dbm"] == -61


def test_mesh_uplinks_rank_active_lan_then_speed():
    data = mesh_json()
    lan = _link("nl-lan", "LAN", "n-box", "ni-box-rep-lan", "n-rep", "ni-rep-lan", state="DISCONNECTED")
    lan.update(max_data_rate_rx=1000, max_data_rate_tx=1000)
    _node(data, "n-box")["node_interfaces"].append(_iface("ni-box-rep-lan", "n-box", "LAN:3", "LAN", links=[lan]))
    _node(data, "n-rep")["node_interfaces"].append(_iface("ni-rep-lan", "n-rep", "LAN:1", "LAN", links=[lan]))
    _mesh_link(data, "nl-1").update(state="DISCONNECTED", max_data_rate_rx=900000, max_data_rate_tx=900000)
    _mesh_link(data, "nl-2").update(state="CONNECTED", max_data_rate_rx=300000, max_data_rate_tx=300000)

    result = tr064.parse_mesh(data)
    assert [uplink["uid"] for uplink in result["links"][REP]["uplinks"]] == ["nl-2", "nl-lan", "nl-1"]

    lan["state"] = "CONNECTED"
    result = tr064.parse_mesh(data)
    assert result["links"][REP]["uplinks"][0]["uid"] == "nl-lan"


def test_mesh_frequency_and_phymodes_derive_band_and_standard():
    data = mesh_json()
    ap = _interface(data, "ni-box-5g")
    ap["name"] = "AP:2G:0"
    ap["current_channel_info"] = {"primary_freq": 5_180_000}
    ap["phymodes"] = ["ac", "ax", "x" * 100]
    client = _interface(data, "ni-phone")
    client["current_channel_info"] = {"primary_freq": 5_180_000}
    client["phymodes"] = ["n", "ac", "ax", "x" * 100]
    _mesh_link(data, "nl-6").update(rx_rcpi=255, tx_rcpi=-47)

    result = tr064.parse_mesh(data)
    link = result["links"][PHONE]

    assert link["band"] == "5 GHz"
    assert link["wifi_standard"] == "Wi-Fi 6"
    assert link["phymodes"] == ["ac", "ax"]
    assert link["rx_dbm"] == -47
    assert "tx_dbm" not in link
    assert result["parents"][PHONE]["band"] == "5 GHz"


def test_mesh_root_fallback_ignores_disconnected_links():
    data = mesh_json()
    data["nodes"][0]["mesh_role"] = "unknown"
    source = _mesh_link(data, "nl-7")
    for index in range(10):
        duplicate = dict(source, uid=f"disconnected-{index}", state="DISCONNECTED")
        _interface(data, "ni-rep-ap2")["node_links"].append(duplicate)
        _interface(data, "ni-tv")["node_links"].append(duplicate)

    assert tr064.parse_mesh(data)["master"] == BOX


def test_mesh_uplinks_are_capped():
    data = mesh_json()
    source = _mesh_link(data, "nl-1")
    for index in range(40):
        duplicate = dict(source, uid=f"extra-{index}", state="DISCONNECTED")
        _interface(data, "ni-box-5g")["node_links"].append(duplicate)
        _interface(data, "ni-rep-up5")["node_links"].append(duplicate)

    assert len(tr064.parse_mesh(data)["links"][REP]["uplinks"]) == 32


def _mirror_mesh_links(data):
    seen = set()
    for node in data["nodes"]:
        for iface in node.get("node_interfaces", []):
            for link in iface.get("node_links", []):
                uid = link.get("uid")
                if uid in seen:
                    continue
                seen.add(uid)
                for left, right in (
                    ("node_1_uid", "node_2_uid"),
                    ("node_interface_1_uid", "node_interface_2_uid"),
                    ("cur_data_rate_rx", "cur_data_rate_tx"),
                    ("max_data_rate_rx", "max_data_rate_tx"),
                    ("rx_rcpi", "tx_rcpi"),
                ):
                    if left in link or right in link:
                        link[left], link[right] = link.get(right), link.get(left)


def test_mesh_direction_is_independent_of_node_order():
    original = tr064.parse_mesh(mesh_json())
    mirrored_data = mesh_json()
    _mirror_mesh_links(mirrored_data)
    mirrored = tr064.parse_mesh(mirrored_data)

    assert original == mirrored
    link = original["links"][REP]
    assert (link["cur_rx_kbps"], link["cur_tx_kbps"]) == (733000, 866000)
    assert (link["rx_dbm"], link["tx_dbm"]) == (-61, -52)
    assert (link["port"], link["peer_port"]) == ("UPLINK:5G:0", "AP:5G:0")


def test_mesh_values_refresh_only_after_successful_fetch(tmp_path):
    conn = db.connect(str(tmp_path / "mesh.db"))
    db.init_db(conn)
    info = tr064.parse_mesh(mesh_json())
    initial = {"mac": PHONE}
    pipeline._attach_mesh(
        initial,
        {"mesh_info": info, "mesh_fetched_at": "2027-01-01T10:00:00+00:00"},
        pipeline.mesh_node_map(info),
    )
    db.upsert_device(conn, initial, db.utcnow())
    initial_mesh = initial["mesh"]
    initial_timestamp = initial["mesh_updated_at"]
    assert initial_timestamp == "2027-01-01T10:00:00+00:00"
    assert json.loads(initial_mesh)["link"]["state"] == "CONNECTED"

    failed = {"mac": PHONE, "connection": "lan"}
    pipeline._attach_mesh(failed, {"mesh_info": None, "mesh_fetched_at": "2027-01-01T11:00:00+00:00"}, {})
    assert "mesh" not in failed
    assert "mesh_updated_at" not in failed
    db.upsert_device(conn, failed, db.utcnow())
    assert db.get_device(conn, PHONE)["mesh"] == initial_mesh
    assert db.get_device(conn, PHONE)["mesh_updated_at"] == initial_timestamp

    disconnected_data = mesh_json()
    _mesh_link(disconnected_data, "nl-6")["state"] = "DISCONNECTED"
    disconnected_info = tr064.parse_mesh(disconnected_data)
    disconnected = {"mac": PHONE, "connection": "lan"}
    pipeline._attach_mesh(
        disconnected,
        {"mesh_info": disconnected_info, "mesh_fetched_at": "2027-01-01T12:00:00+00:00"},
        pipeline.mesh_node_map(disconnected_info),
    )
    assert disconnected["mesh"] == "{}"
    assert disconnected["mesh_updated_at"] == "2027-01-01T12:00:00+00:00"
    db.upsert_device(conn, disconnected, db.utcnow())
    assert db.get_device(conn, PHONE)["mesh"] == "{}"
    assert db.get_device(conn, PHONE)["mesh_updated_at"] == "2027-01-01T12:00:00+00:00"
    conn.close()


def test_mesh_parser_ignores_invalid_counterparty_uid():
    data = mesh_json()
    _mesh_link(data, "nl-6")["node_interface_2_uid"] = ["x"]

    result = tr064.parse_mesh(data)

    assert PHONE not in result["parents"]
    assert PHONE not in result["links"]


def test_mesh_parser_ignores_invalid_interface_uid():
    data = mesh_json()
    data["nodes"][0]["node_interfaces"][0]["uid"] = ["x"]

    assert tr064.parse_mesh(data)["master"] == BOX


def test_fetch_mesh_info_contains_parser_errors(monkeypatch):
    settings = Settings(fritz_mesh=True, fritz_user="u", fritz_pass="p")
    monkeypatch.setattr(tr064, "fetch_mesh_with_fallback", lambda *args, **kwargs: {})
    real_parse = tr064.parse_mesh
    attempts = 0

    def flaky_parser(data):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise TypeError("ungueltige UID")
        return real_parse(mesh_json())

    monkeypatch.setattr(tr064, "parse_mesh", flaky_parser)

    info = pipeline.fetch_mesh_info(settings, ["http://192.0.2.1:49000", "http://192.0.2.2:49000"])

    assert info is not None
    assert info["master"] == BOX
    assert attempts == 2


def test_mesh_detail_api_roundtrip_and_list_stays_compact(auth_client, app):
    mac = "aa:00:00:00:00:42"
    mesh = {
        "node": {"model": "FRITZ!Repeater 6000", "manufacturer": "AVM", "firmware": "8.00"},
        "link": {"uid": "nl-1", "cur_rx_kbps": 866000, "uplinks": [{"uid": "nl-1"}, {"uid": "nl-2"}]},
    }
    conn = db.connect(app.state.db_path)
    db.upsert_device(
        conn,
        {"mac": mac, "ip": "192.0.2.42", "mesh": json.dumps(mesh), "mesh_updated_at": "2027-01-01T10:00:00+00:00"},
        db.utcnow(),
    )
    conn.commit()
    conn.close()

    detail = auth_client.get(f"/api/device/{mac}")
    assert detail.status_code == 200
    assert detail.json()["mesh"] == mesh
    assert detail.json()["mesh_updated_at"] == "2027-01-01T10:00:00+00:00"
    listed = auth_client.get("/api/devices").json()[0]
    assert "mesh" not in listed
    assert "mesh_updated_at" not in listed
