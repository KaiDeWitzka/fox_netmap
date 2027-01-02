import { makeHarness, sleep } from "./harness.mjs";
import { DEVS } from "./devs_fixture.mjs";

export async function run() {
  const mesh = {
    link: {
      conn: "wlan",
      cur_rx_kbps: 866000,
      cur_tx_kbps: 733000,
      uplinks: [{ state: "CONNECTED", conn: "wlan", cur_rx_kbps: 866000, cur_tx_kbps: 733000 }],
    },
  };
  const dev = {
    ...DEVS.find((d) => d.mac === "aa:bb:cc:00:11:22"),
    status: "offline",
    mesh: JSON.stringify(mesh),
    mesh_updated_at: "2027-01-01T10:00:00+00:00",
    last_seen: "2026-12-31T09:00:00+00:00",
  };
  const h = makeHarness({ devices: [dev] });
  await sleep(200);
  await h.w.eval("showDetail('aa:bb:cc:00:11:22')");
  await sleep(60);
  const html = h.doc.getElementById("detail-content").innerHTML;
  h.check("mesh_stale: Offline-Raten als zuletzt bekannt beschriftet", html.includes("Mesh-Rate zuletzt bekannt") && !html.includes("Mesh-Rate aktuell"));
  const stampRow = [...h.doc.querySelectorAll("#detail-content tr")].find((row) => row.textContent.includes("Mesh-Datenstand"));
  const stampText = stampRow ? stampRow.textContent : "";
  h.check("mesh_stale: Abrufzeitpunkt statt last_seen angezeigt", stampText.includes("2027") && !stampText.includes("2026"));
  return h.failures;
}
