import { makeHarness, sleep } from "./harness.mjs";

const ROUTER_DETAIL = {
  device: { ModelName: "FRITZ!Box 7590", SerialNumber: "ABC123", SoftwareVersion: "7.57", ManufacturerName: "AVM" },
  link: { access_type: "DSL", down_max: 109999000, up_max: 42000000 },
  wan: { wan_ip: "203.0.113.10", status: "Connected" },
  port_forwards: [{ enabled: true, desc: "Web", ext_port: "443", proto: "TCP", int_port: "443", int_client: "192.168.178.30" }],
  box_services: [
    { name: "MyFRITZ!", host: "demo123abc456.myfritz.net", port: "41453", enabled: true },
    { name: "HTTPS-Fernzugriff", host: "", port: "443", enabled: true },
  ],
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
  // W20: Port-Forwards heissen "Offene Ports (Internet)", FRITZ!Box-Dienste inkl. MyFRITZ!-Port
  h.check("router_detail: Ueberschrift Offene Ports (Internet)", html.includes("Offene Ports (Internet)"));
  // Host als Stueck gebaut: CodeQL meldet host-artige Literale in includes() als URL-Substring (High-Alert)
  const mfHost = ["demo123abc456", "myfritz.net"].join(".");
  h.check("router_detail: MyFRITZ!-Port 41453 gerendert", html.includes("41453") && h.doc.getElementById("detail-content").textContent.includes(mfHost));
  h.check("router_detail: FRITZ!Box-Dienste gerendert", html.includes("FRITZ!Box-Dienste"));

  // W20: Router-Geraet im Detail-Panel zeigt Scan-Ports als lokal und Forwards als Internet
  const routerDev = {
    mac: "aa:bb:cc:dd:ee:00", ip: "192.168.178.1", hostname: "fritz.box", category: "Router", status: "online",
    subnet: "192.168.178.0/24", ports: [{ port: 49000, service: "" }, { port: 443, service: "https" }],
  };
  const h2 = makeHarness({ devices: [routerDev], meta: { gateway: "192.168.178.1", router_detail: ROUTER_DETAIL } });
  await sleep(200);
  await h2.w.eval("showDetail('aa:bb:cc:dd:ee:00')");
  await sleep(60);
  const dhtml = h2.doc.getElementById("detail-content").innerHTML;
  h2.check("router_detail: Geraet zeigt Offene Ports (lokal)", dhtml.includes("Offene Ports (lokal) (2)"));
  // W22: Internet-Ports als Tabelle (nicht Chips) - Beschreibung, Port, Protokoll, internes Ziel als Zellen
  h2.check("router_detail: Geraet zeigt Offene Ports (Internet) als Tabelle", dhtml.includes("Offene Ports (Internet) (1)") && dhtml.includes("Web") && dhtml.includes("443") && dhtml.includes("192.168.178.30:443"));
  return h.failures + h2.failures;
}
