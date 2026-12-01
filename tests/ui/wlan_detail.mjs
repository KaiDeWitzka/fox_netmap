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

  // Review Runde 4: neues AVM-Format - speed in Mbit/s, Signal als Qualitaet 0..100 (Kais Repeater:
  // X_AVM-DE_SignalStrength 91 bei -45 dBm in der FRITZ!Box-Oberflaeche) -> "%"
  const dev2 = { ...DEVS.find((d) => d.mac === "aa:bb:cc:00:11:22"), wlan: JSON.stringify({ band: "2,4 GHz", standard: "802.11n", channel: "6", signal: 25, speed: 65 }) };
  const h2 = makeHarness({ devices: [dev2] });
  await sleep(200);
  await h2.w.eval("showDetail('aa:bb:cc:00:11:22')");
  await sleep(60);
  const html2 = h2.doc.getElementById("detail-content").innerHTML;
  h2.check("wlan_detail_avm: Standard/Band gerendert", html2.includes("802.11n") && html2.includes("2,4 GHz"));
  h2.check("wlan_detail_avm: Geschwindigkeit in Mbit/s", html2.includes("65 Mbit/s"));
  h2.check("wlan_detail_avm: positives Signal als Prozent, nicht dBm", html2.includes("25 %") && !html2.includes("25 dBm"));
  return h.failures + h2.failures;
}
