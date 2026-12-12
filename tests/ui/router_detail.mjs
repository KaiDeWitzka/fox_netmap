import fs from "node:fs";
import path from "node:path";
import { makeHarness, sleep } from "./harness.mjs";

const repo = path.resolve(new URL("../..", import.meta.url).pathname);

// W23 (Review Runde 14, Punkt 5): Fixture nur TEST-NET (192.0.2.0/24), kein echtes Heimnetz
// W22: box_services + port_forwards; W23: Router-Geraet rendert Internet-Ports als table.pf-table
const ROUTER_DETAIL = {
  device: { ModelName: "FRITZ!Box 7590", SerialNumber: "ABC123", SoftwareVersion: "7.57", ManufacturerName: "AVM" },
  link: { access_type: "DSL", down_max: 109999000, up_max: 42000000 },
  wan: { wan_ip: "203.0.113.10", status: "Connected" },
  port_forwards: [{ enabled: true, desc: "Web", ext_port: "443", proto: "TCP", int_port: "443", int_client: "192.0.2.30" }],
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
  // W27: Intern-Zelle enthaelt <wbr> nach dem Doppelpunkt -> textContent statt innerHTML-Substring
  h.check("router_detail: Port-Forward gerendert", h.doc.getElementById("detail-content").textContent.includes("192.0.2.30:443"));
  // W27: Internet-Knoten nutzt dieselbe pf-table wie das Router-Geraet
  h.check("router_detail: Internet-Knoten rendert Port-Forwards als table.pf-table", h.doc.querySelector("#detail-content table.pf-table") !== null && h.doc.querySelector("#detail-content table.pf-table th[scope=col]") !== null);
  // W20: Port-Forwards heissen "Offene Ports (Internet)", FRITZ!Box-Dienste inkl. MyFRITZ!-Port
  h.check("router_detail: Ueberschrift Offene Ports (Internet)", html.includes("Offene Ports (Internet)"));
  // Kai (2026-12-12): MyFRITZ!-Name nicht mehr anzeigen - auch wenn er in alten Daten noch steht
  h.check("router_detail: MyFRITZ!-Port 41453 gerendert, Name nicht", html.includes("41453") && !h.doc.getElementById("detail-content").textContent.includes("demo123abc456"));
  h.check("router_detail: FRITZ!Box-Dienste ohne Host-Spalte", [...h.doc.querySelectorAll("#detail-content table:not(.pf-table) thead th")].length === 3);
  h.check("router_detail: FRITZ!Box-Dienste gerendert", html.includes("FRITZ!Box-Dienste"));

  // W22/W23: Router-Geraet im Detail-Panel zeigt Scan-Ports als lokal und Forwards als Tabelle (nicht Chips)
  const routerDev = {
    mac: "aa:bb:cc:dd:ee:00", ip: "192.0.2.1", hostname: "fritz.box", category: "Router", status: "online",
    subnet: "192.0.2.0/24", ports: [{ port: 49000, service: "" }, { port: 443, service: "https" }],
  };
  const h2 = makeHarness({ devices: [routerDev], meta: { gateway: "192.0.2.1", router_detail: ROUTER_DETAIL } });
  await sleep(200);
  await h2.w.eval("showDetail('aa:bb:cc:dd:ee:00')");
  await sleep(60);
  const dhtml = h2.doc.getElementById("detail-content").innerHTML;
  h2.check("router_detail: Geraet zeigt Offene Ports (lokal)", dhtml.includes("Offene Ports (lokal) (2)"));
  // W23 Punkt 5: Struktur statt Teilstrings - eigene Tabelle mit 4 Spalten, genau 1 Zeile, keine Chips
  const tbl = h2.doc.querySelector("#detail-content table.pf-table");
  h2.check("router_detail: Internet-Ports als table.pf-table (Chips nur fuer lokale Ports)", !!tbl && h2.doc.querySelectorAll("#detail-content table.pf-table").length === 1);
  h2.check("router_detail: Tabelle hat 4 Spalten (ohne Aktiv)", tbl && tbl.querySelectorAll("th[scope=col]").length === 4);
  h2.check("router_detail: Tabelle hat genau 1 Zeile mit Ziel 192.0.2.30:443", tbl && tbl.querySelectorAll("tbody tr").length === 1 && tbl.textContent.includes("192.0.2.30:443") && tbl.textContent.includes("Web"));
  // W25 (Review Runde 15, Punkt 2): CSS-Regeln der pf-table per Regex pruefen - sonst bleibt das
  // Entfernen der Regeln in styles.css unentdeckt (wie craft_icons.mjs)
  const css = fs.readFileSync(path.join(repo, "app/static/styles.css"), "utf8");
  const pfRules = [...css.matchAll(/#detail-content table\.pf-table[^{]*\{[^}]*\}/g)].map((m) => m[0]).join("\n");
  h2.check("router_detail: pf-table word-break normal (kein Umbruch mitten im Wert)", /word-break:\s*normal/.test(pfRules));
  h2.check("router_detail: nowrap nur via td.nw (Port/Protokoll), nicht fuer alle mono-Zellen", /td\.nw\s*\{[^}]*white-space:\s*nowrap/.test(pfRules) && !/td\.mono\s*\{[^}]*nowrap/.test(pfRules));
  h2.check("router_detail: Intern-Zelle mit <wbr> nach dem Doppelpunkt", tbl && tbl.querySelector("tbody td.mono wbr") !== null);
  return h.failures + h2.failures;
}
