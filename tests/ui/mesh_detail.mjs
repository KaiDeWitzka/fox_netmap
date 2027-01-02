import { makeHarness, sleep } from "./harness.mjs";
import { DEVS } from "./devs_fixture.mjs";

export async function run() {
  const mesh = {
    node: { model: "FRITZ!Repeater 6000", manufacturer: "AVM", firmware: "8.00" },
    link: {
      uid: "nl-1",
      conn: "wlan",
      port: "AP:5G:0",
      peer_port: "UPLINK:5G:0",
      band: "5 GHz",
      cur_rx_kbps: 866000,
      cur_tx_kbps: 733000,
      max_rx_kbps: 1200000,
      max_tx_kbps: 1200000,
      rx_dbm: -52,
      tx_dbm: -61,
      wifi_standard: "Wi-Fi 6",
      uplinks: [
        { uid: "nl-1", state: "CONNECTED", conn: "wlan", port: "UPLINK:5G:0", band: "5 GHz", cur_rx_kbps: 733000, cur_tx_kbps: 866000, max_rx_kbps: 1200000, max_tx_kbps: 1200000 },
        { uid: "nl-2", state: "DISCONNECTED", conn: "wlan", port: "UPLINK:2G:0", band: "2,4 GHz", cur_rx_kbps: 90000, cur_tx_kbps: 100000, max_rx_kbps: 300000, max_tx_kbps: 200000 },
      ],
    },
  };
  const dev = { ...DEVS.find((d) => d.mac === "aa:bb:cc:00:11:22"), mesh: JSON.stringify(mesh), mesh_updated_at: "2027-01-01T10:00:00+00:00" };
  const h = makeHarness({ devices: [dev] });
  await sleep(200);
  await h.w.eval("showDetail('aa:bb:cc:00:11:22')");
  await sleep(60);
  const html = h.doc.getElementById("detail-content").innerHTML;
  h.check("mesh_detail: Modell, Hersteller und Firmware", ["FRITZ!Repeater 6000", "AVM", "8.00"].every((v) => html.includes(v)));
  h.check("mesh_detail: letzte und maximale Raten", html.includes("866.0 Mbit/s") && html.includes("733.0 Mbit/s") && html.includes("1200.0 Mbit/s"));
  h.check("mesh_detail: dBm-Werte", html.includes("-52 dBm") && html.includes("-61 dBm"));
  h.check("mesh_detail: Band und unterstützter Standard", html.includes("5 GHz") && html.includes("Wi-Fi 6"));
  h.check("mesh_detail: mehrere Uplinks mit lokalisiertem Zustand", html.includes("UPLINK:5G:0") && html.includes("UPLINK:2G:0") && html.includes("Getrennt") && !html.includes("DISCONNECTED"));
  h.check("mesh_detail: Uplink-Raten mit einheitlicher Beschriftung", (html.match(/Letzte Mesh-Rate/g) || []).length >= 2 && (html.match(/Mesh-Rate maximal/g) || []).length >= 2 && !html.includes("Mesh-Rate aktuell") && !html.includes("Mesh-Rate zuletzt bekannt"));
  h.check("mesh_detail: Mesh-Datenstand bleibt sichtbar", html.includes("Mesh-Datenstand") && html.includes("2027"));
  return h.failures;
}
