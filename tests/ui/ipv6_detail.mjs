// W29 (Kai 2026-12-12): IPv6 im Geraetedetail - stabile Adressen mit Art (global/ULA), temporaere nur
// gezaehlt, offene Ports auf der globalen IPv6-Adresse mit Abgleich zu den IPv6-Freigaben des Routers,
// Warnung bei offener IPv6-Firewall, Einstellung "Ports auch per IPv6 pruefen". Nur Dokumentationsadressen.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const G = "2001:db8:1:2:a800:ff:fe00:6";
const U = "fd00:db8::6";
const fw = (mac, ip, app, ext, int, family, extra = {}) => ({
  device: "server", mac, ip, app, proto: "TCP", ext, int, family, enabled: true, source: "web", ...extra,
});
const ROUTER_DETAIL = {
  device: { ModelName: "FRITZ!Box Test" },
  port_forwards: [],
  web_forwards: [
    fw("aa:00:00:00:00:06", "10.0.0.16", "Proxmox", "8006", "8006", "ipv6"),
    fw("aa:00:00:00:00:06", "10.0.0.16", "Web", "9000-9010", "9000-9010", "ipv6"),
    fw("aa:00:00:00:00:06", "10.0.0.16", "Nur v4", "2222", "22", "ipv4"),
  ],
  web_devices: [{ device: "kamera", mac: "aa:00:00:00:00:21", ip: "10.0.0.21", exposed_ipv4: false, exposed_ipv6: true, fw_open_for_prefix: false }],
};
const dev = (mac, ip, hostname, extra = {}) => ({
  mac, ip, ip6: "", ip6_addrs: "[]", ip6_temp: 0, hostname, vendor: "", category: "Client", status: "online",
  subnet: "10.0.0.0/24", site: "", source: "ping+arp", room: "", ports_str: "", connected_to: "", note: "",
  last_seen: "2026-01-01T10:00:00+00:00", port_count: 0, x: null, y: null, connection: "", ports: [], ...extra,
});

export async function run() {
  let failures = 0;
  const devices = [
    dev("aa:00:00:00:00:01", "10.0.0.1", "router", { category: "Router" }),
    // Detail-API liefert ip6_addrs als Liste, die Geraeteliste als JSON-Text - beides muss gehen
    dev("aa:00:00:00:00:06", "10.0.0.16", "server", {
      ip6: G, ip6_addrs: [G, U], ip6_temp: 2, ports6_ts: "2026-01-01T10:00:00+00:00",
      ports6: [{ port: 22, service: "ssh" }, { port: 8006, service: "" }, { port: 8443, service: "" }],
    }),
    dev("aa:00:00:00:00:21", "10.0.0.21", "kamera", { ip6: "2001:db8::21", ip6_addrs: JSON.stringify(["2001:db8::21"]), ports6: [{ port: 80, service: "http" }] }),
    dev("aa:00:00:00:00:30", "10.0.0.30", "laptop", { ip6_temp: 3 }),
    dev("aa:00:00:00:00:31", "10.0.0.31", "drucker", { ip6: U, ip6_addrs: [U] }),
  ];
  const h = makeHarness({ devices, meta: { gateway: "10.0.0.1", router_detail: ROUTER_DETAIL } });
  await sleep(200);

  await h.w.eval("showDetail('aa:00:00:00:00:06')");
  await sleep(60);
  let box = h.doc.getElementById("detail-content");
  const ipv6Row = [...box.querySelectorAll("th[scope=row]")].find((th) => th.textContent === "IPv6").nextElementSibling;
  h.check("ipv6: beide stabilen Adressen mit Art", ipv6Row.textContent.includes(G + " (global)") && ipv6Row.textContent.includes(U + " (lokal (ULA))"));
  h.check("ipv6: temporaere nur als Anzahl", ipv6Row.textContent.includes("+2 temporäre Adresse(n), nicht gespeichert"));
  h.check("ipv6: Adressen in Monospace", ipv6Row.querySelectorAll(".mono").length === 2);
  const heads = [...box.querySelectorAll("h3")].map((x) => x.textContent);
  h.check("ipv6: eigener Abschnitt fuer IPv6-Ports nach den lokalen Ports", heads.indexOf("Offene Ports (IPv6 global) (3)") === heads.indexOf("Offene Ports (lokal) (0)") + 1);
  const chips = [...box.querySelectorAll(".chips span")].map((s) => [s.textContent, s.className]);
  h.check("ipv6: freigegebener Port markiert (Text, nicht nur Farbe)", chips.some(([txt, cls]) => txt === "8006 · im Router freigegeben" && cls === "chip-fwd"));
  h.check("ipv6: Port ohne Freigabe unmarkiert", chips.some(([txt, cls]) => txt === "22 ssh" && cls === ""));
  h.check("ipv6: Freigabe-Bereich 9000-9010 trifft 8443 nicht", chips.some(([txt]) => txt === "8443"));
  h.check("ipv6: IPv4-Freigabe markiert keinen IPv6-Port", !chips.some(([txt]) => txt.startsWith("22 ") && txt.includes("freigegeben")));
  const rows = [...box.querySelectorAll("table.pf-table tbody tr")].map((r) => r.textContent);
  h.check("ipv6: IPv6-Freigabe mit offenem Port -> antwortet per IPv6", rows.some((r) => r.includes("Proxmox") && r.includes("antwortet per IPv6")));
  h.check("ipv6: IPv6-Freigabe ohne offenen Port -> keine Antwort per IPv6", rows.some((r) => r.includes("9000-9010") && r.includes("keine Antwort per IPv6")));
  h.check("ipv6: IPv4-Freigabe ohne IPv6-Vermerk", rows.some((r) => r.includes("Nur v4") && !r.includes("IPv6")));
  h.check("ipv6: keine Firewall-Warnung ohne Exposed Host", !box.querySelector(".fw-warn"));
  h.check("ipv6: Zeitpunkt der letzten IPv6-Portpruefung", box.textContent.includes("zuletzt geprüft: "));

  await h.w.eval("showDetail('aa:00:00:00:00:21')");
  await sleep(60);
  box = h.doc.getElementById("detail-content");
  h.check("ipv6: Exposed Host IPv6 -> Warnung im IPv6-Port-Abschnitt", box.textContent.includes("Alle hier gezeigten IPv6-Ports sind aus dem Internet erreichbar") && !!box.querySelector(".fw-warn[role=note]"));
  h.check("ipv6: ohne Zeitpunkt -> noch nicht geprueft", box.textContent.includes("noch nicht geprüft"));
  h.check("ipv6: Liste als JSON-Text (Geraeteliste) wird gelesen", box.textContent.includes("2001:db8::21 (global)") && box.textContent.includes("Offene Ports (IPv6 global) (1)"));

  await h.w.eval("showDetail('aa:00:00:00:00:30')");
  await sleep(60);
  box = h.doc.getElementById("detail-content");
  h.check("ipv6: nur temporaere -> nur Anzahl, kein IPv6-Port-Abschnitt", box.textContent.includes("+3 temporäre Adresse(n)") && !box.textContent.includes("Offene Ports (IPv6 global)"));

  await h.w.eval("showDetail('aa:00:00:00:00:31')");
  await sleep(60);
  box = h.doc.getElementById("detail-content");
  h.check("ipv6: nur ULA -> kein IPv6-Port-Abschnitt (nicht aus dem Internet erreichbar)", box.textContent.includes(U + " (lokal (ULA))") && !box.textContent.includes("Offene Ports (IPv6 global)"));

  // Einstellung: vorhanden im Abschnitt Scan, Default an, wird gespeichert
  h.doc.getElementById("btn-settings").click();
  await sleep(100);
  const cb = h.doc.getElementById("st-ipv6ports");
  h.check("ipv6: Schalter im Abschnitt Scan", !!cb && cb.closest("fieldset").querySelector("legend").textContent.trim() === "Scan");
  h.check("ipv6: Schalter standardmaessig an", cb && cb.checked === true);
  h.check("ipv6: Hinweis per aria-describedby", cb.getAttribute("aria-describedby") === "st-ipv6ports-hint" && h.doc.getElementById("st-ipv6ports-hint").textContent.includes("Temporäre Adressen werden nie geprüft"));
  const hours = h.doc.getElementById("st-ipv6ports-hours");
  h.check("ipv6: Abstand-Feld mit Standard 6 Stunden", !!hours && hours.value === "6" && hours.closest("fieldset").querySelector("legend").textContent.trim() === "Scan");
  const patches = () => h.calls.filter((c) => c.url.includes("/api/settings") && c.method === "PATCH").length;
  const before = patches();
  hours.value = "200";
  h.doc.getElementById("settings-form").dispatchEvent(new h.w.Event("submit", { cancelable: true }));
  await sleep(100);
  h.check("ipv6: Abstand > 168 h -> kein PATCH (clientseitige Pruefung)", patches() === before);
  hours.value = "24";
  cb.checked = false;
  h.doc.getElementById("settings-form").dispatchEvent(new h.w.Event("submit", { cancelable: true }));
  await sleep(100);
  const patch = [...h.calls].reverse().find((c) => c.url.includes("/api/settings") && c.method === "PATCH");
  h.check("ipv6: Speichern sendet ipv6_portscan=false und ipv6_portscan_hours=24", !!patch && JSON.parse(patch.body).ipv6_portscan === false && JSON.parse(patch.body).ipv6_portscan_hours === 24);

  failures += h.failures;
  return failures;
}

standalone(run);
