// W13/Backlog #112 #2: WLAN-Details (TR-064) im Geraete-Detail-Panel
import { makeHarness, sleep } from "./harness.mjs";
import { DEVS } from "./devs_fixture.mjs";

export async function run() {
  const h = makeHarness({ devices: DEVS });
  await sleep(200);
  await h.w.eval("showDetail('aa:bb:cc:00:11:22')");
  await sleep(60);
  const html = h.doc.getElementById("detail-content").innerHTML;
  h.check("wlan_detail: Panel offen", !h.doc.getElementById("detail").hidden);
  h.check("wlan_detail: Standard/Band gerendert", html.includes("802.11ax") && html.includes("5 GHz"));
  h.check("wlan_detail: Signal gerendert", html.includes("-55 dBm"));
  h.check("wlan_detail: Rate formatiert (866.0 Mbit/s)", html.includes("866.0 Mbit/s"));
  return h.failures;
}
