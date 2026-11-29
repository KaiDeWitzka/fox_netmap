// W12/Backlog #112 #1: Router-Detail (TR-064) im Detail-Panel des Internet-Knotens
import { makeHarness, sleep } from "./harness.mjs";

const ROUTER_DETAIL = {
  device: { ModelName: "FRITZ!Box 7590", SerialNumber: "ABC123", SoftwareVersion: "7.57", ManufacturerName: "AVM" },
  link: { access_type: "DSL", down_max: 109999000, up_max: 42000000 },
  wan: { wan_ip: "203.0.113.10", status: "Connected" },
  port_forwards: [{ enabled: true, desc: "Web", ext_port: "443", proto: "TCP", int_port: "443", int_client: "192.168.178.30" }],
};

export async function run() {
  const h = makeHarness({ devices: [], meta: { router_detail: ROUTER_DETAIL } });
  await sleep(200);
  await h.w.eval("showRouterDetail()");
  await sleep(60);
  const html = h.doc.getElementById("detail-content").innerHTML;
  h.check("router_detail: Panel offen", !h.doc.getElementById("detail").hidden);
  h.check("router_detail: Modell gerendert", html.includes("FRITZ!Box 7590"));
  h.check("router_detail: Sync-Rate formatiert (110.0 Mbit/s)", html.includes("110.0 Mbit/s"));
  h.check("router_detail: WAN-IP gerendert", html.includes("203.0.113.10"));
  h.check("router_detail: Port-Forward gerendert", html.includes("192.168.178.30:443"));
  return h.failures;
}
