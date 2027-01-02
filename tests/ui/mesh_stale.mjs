import { makeHarness, sleep } from "./harness.mjs";
import { DEVS } from "./devs_fixture.mjs";

async function render(status) {
  const mesh = {
    link: {
      conn: "wlan",
      cur_rx_kbps: 866000,
      cur_tx_kbps: 733000,
      max_rx_kbps: 1200000,
      max_tx_kbps: 1200000,
      uplinks: [{ state: "CONNECTED", conn: "wlan", cur_rx_kbps: 866000, cur_tx_kbps: 733000, max_rx_kbps: 1200000, max_tx_kbps: 1200000 }],
    },
  };
  const dev = {
    ...DEVS.find((d) => d.mac === "aa:bb:cc:00:11:22"),
    status,
    mesh: JSON.stringify(mesh),
    mesh_updated_at: "2027-01-01T10:00:00+00:00",
    last_seen: "2026-12-31T09:00:00+00:00",
  };
  const h = makeHarness({ devices: [dev] });
  await sleep(200);
  await h.w.eval("showDetail('aa:bb:cc:00:11:22')");
  await sleep(60);
  return { h, html: h.doc.getElementById("detail-content").innerHTML, doc: h.doc };
}

export async function run() {
  const online = await render("online");
  const offline = await render("offline");
  const counts = {};
  for (const [status, view] of [["online", online], ["offline", offline]]) {
    const count = (view.html.match(/Letzte Mesh-Rate/g) || []).length;
    counts[status] = count;
    view.h.check(`mesh_stale: ${status} mit letzter Mesh-Rate auch in der Uplink-Liste`, count >= 2 && view.html.includes("Mesh-Rate maximal") && !view.html.includes("Mesh-Rate aktuell") && !view.html.includes("Mesh-Rate zuletzt bekannt"));
    const stampRow = [...view.doc.querySelectorAll("#detail-content tr")].find((row) => row.textContent.includes("Mesh-Datenstand"));
    const stampText = stampRow ? stampRow.textContent : "";
    view.h.check(`mesh_stale: ${status} behält Mesh-Datenstand`, stampText.includes("2027") && !stampText.includes("2026"));
  }
  online.h.check("mesh_stale: online und offline verwenden dieselbe Beschriftung", counts.online === counts.offline);
  return online.h.failures + offline.h.failures;
}
