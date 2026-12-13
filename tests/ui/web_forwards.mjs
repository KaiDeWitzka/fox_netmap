// Experimentell (Kai 2026-12-10): Portfreigaben aus der FRITZ!Box-Oberflaeche - Einstellung (Default aus),
// Router-Tabelle (IPv4 + IPv6 zusammengefasst, Bereich extern -> intern), Geraetedetail "Freigaben im Router",
// Warnung bei Exposed Host / offenem IPv6-Praefix. Werte: TEST-NET/Platzhalter.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const fw = (device, mac, ip, app, proto, ext, int, family, extra = {}) => ({
  device, mac, ip, app, proto, ext, int, family, enabled: true, source: "web", ...extra,
});
const ROUTER_DETAIL = {
  device: { ModelName: "FRITZ!Box Test" },
  port_forwards: [],
  web_forwards: [
    fw("server", "aa:00:00:00:00:06", "10.0.0.16", "Proxmox", "TCP", "8006", "8006", "ipv4"),
    fw("server", "aa:00:00:00:00:06", "10.0.0.16", "Proxmox", "TCP", "8006", "8006", "ipv6"),
    fw("konsole-1", "aa:00:00:00:00:02", "10.0.0.12", "PSRP3", "UDP", "19296-19297", "9296-9297", "ipv4"),
    fw("konsole-1", "aa:00:00:00:00:02", "10.0.0.12", "alt", "TCP", "2222", "22", "ipv4", { enabled: false }),
  ],
  web_devices: [
    { device: "kamera", mac: "aa:00:00:00:00:21", ip: "10.0.0.21", exposed_ipv4: true, exposed_ipv6: false, fw_open_for_prefix: false },
  ],
};
const dev = (mac, ip, hostname, category = "Client") => ({
  mac, ip, ip6: "", hostname, vendor: "", category, status: "online", subnet: "10.0.0.0/24", site: "",
  source: "ping+arp", room: "", ports_str: "", connected_to: "", note: "", last_seen: "2026-01-01T10:00:00+00:00",
  port_count: 0, x: null, y: null, connection: "", ports: [],
});

export async function run() {
  let failures = 0;
  const devices = [
    dev("aa:00:00:00:00:01", "10.0.0.1", "router", "Router"),
    dev("aa:00:00:00:00:06", "10.0.0.16", "server", "Server/NAS"),
    dev("aa:00:00:00:00:21", "10.0.0.21", "kamera"),
    dev("aa:00:00:00:00:30", "10.0.0.30", "laptop"),
  ];
  {
    const h = makeHarness({ devices, meta: { gateway: "10.0.0.1", router_detail: ROUTER_DETAIL } });
    await sleep(200);
    // Einstellung: vorhanden, Default aus, wird gespeichert
    h.doc.getElementById("btn-settings").click();
    await sleep(100);
    const cb = h.doc.getElementById("st-fritzwebpf");
    h.check("web_forwards: Schalter im Abschnitt Experimentell", !!cb && cb.closest("fieldset").querySelector("legend").textContent.trim() === "Experimentell");
    h.check("web_forwards: Schalter standardmaessig aus", cb && cb.checked === false);
    h.check("web_forwards: Hinweis per aria-describedby verknuepft", cb.getAttribute("aria-describedby") === "st-fritzwebpf-hint" && h.doc.getElementById("st-fritzwebpf-hint").textContent.includes("FRITZ!Box Einstellungen"));
    cb.checked = true;
    h.doc.getElementById("settings-form").dispatchEvent(new h.w.Event("submit", { cancelable: true }));
    await sleep(100);
    const patch = [...h.calls].reverse().find((c) => c.url.includes("/api/settings") && c.method === "PATCH");
    h.check("web_forwards: Speichern sendet fritz_web_portforwards=true", !!patch && JSON.parse(patch.body).fritz_web_portforwards === true);

    // Router-Tabelle im Internet-Knoten
    await h.w.eval("showRouterDetail()");
    await sleep(60);
    const box = h.doc.getElementById("detail-content");
    // W28: Web-Freigaben als pf-table (einheitlich mit TR-064), nicht als Chips
    const pfRows = [...box.querySelectorAll("table.pf-table tbody tr")].map((r) => r.textContent);
    h.check("web_forwards: Ueberschrift experimentell", box.textContent.includes("Portfreigaben (FRITZ!Box-Oberfläche, experimentell)"));
    h.check("web_forwards: keine Chips mehr in der Web-Sektion", box.querySelectorAll(".chips").length === 0);
    h.check("web_forwards: IPv4 + IPv6 zu einem Eintrag zusammengefasst", pfRows.filter((r) => r.includes("Proxmox")).length === 1 && pfRows.some((r) => r.includes("Proxmox") && r.includes("IPv4 + IPv6") && r.includes("8006")));
    h.check("web_forwards: Bereich extern + intern in der Zeile", pfRows.some((r) => r.includes("19296-19297") && r.includes("9296-9297") && r.includes("PSRP3") && r.includes("konsole-1:9296-9297")));
    h.check("web_forwards: abgeschaltete Freigabe als tr.off markiert", box.querySelectorAll("table.pf-table tr.off").length === 1 && box.querySelector("table.pf-table tr.off").textContent.includes("2222"));
    // W31 (Review Runde 18, Punkt 4): Screenreader-Text (visually-hidden) in der tr.off-Zeile
    h.check("web_forwards: tr.off hat visually-hidden Status fuer Screenreader", box.querySelector("table.pf-table tr.off .visually-hidden") !== null && box.querySelector("table.pf-table tr.off .visually-hidden").textContent.trim().length > 0);
    h.check("web_forwards: je Geraet eine Ueberschrift mit IP", [...box.querySelectorAll("h4.fw-dev")].map((x) => x.textContent).join("|") === "server 10.0.0.16|konsole-1 10.0.0.12");
    h.check("web_forwards: Warnung Exposed Host im Router-Panel", !!box.querySelector(".fw-warn[role=note]") && box.textContent.includes("Exposed Host (IPv4)"));

    // Geraetedetail: server zeigt seine Freigabe, laptop keine
    await h.w.eval("showDetail('aa:00:00:00:00:06')");
    await sleep(60);
    const dtext = h.doc.getElementById("detail-content").textContent;
    h.check("web_forwards: Geraet zeigt Freigaben im Router (1)", dtext.includes("Freigaben im Router (1)"));
    h.check("web_forwards: Geraet rendert Freigabe als pf-table-Zeile", dtext.includes("Proxmox") && dtext.includes("IPv4 + IPv6") && dtext.includes("8006") && h.doc.querySelector("#detail-content table.pf-table") !== null);
    await h.w.eval("showDetail('aa:00:00:00:00:30')");
    await sleep(60);
    h.check("web_forwards: Geraet ohne Freigabe zeigt keinen Abschnitt", !h.doc.getElementById("detail-content").textContent.includes("Freigaben im Router"));
    await h.w.eval("showDetail('aa:00:00:00:00:21')");
    await sleep(60);
    h.check("web_forwards: Exposed-Host-Warnung am Geraet", h.doc.getElementById("detail-content").textContent.includes("Exposed Host (IPv4)"));

    // Router-Geraet: Offene Ports (Internet) zaehlt aktive Web-Freigaben (ohne die abgeschaltete)
    await h.w.eval("showDetail('aa:00:00:00:00:01')");
    await sleep(60);
    const rtext = h.doc.getElementById("detail-content").textContent;
    h.check("web_forwards: Router-Geraet Offene Ports (Internet) (2)", rtext.includes("Offene Ports (Internet) (2)") && rtext.includes("server:8006") && rtext.includes("IPv4 + IPv6") && !rtext.includes("2222"));
    failures += h.failures;
  }
  {
    // ohne Web-Daten (Schalter aus): nichts Neues sichtbar
    const h = makeHarness({ devices, meta: { gateway: "10.0.0.1", router_detail: { device: { ModelName: "x" }, port_forwards: [] } } });
    await sleep(200);
    await h.w.eval("showRouterDetail()");
    await sleep(60);
    h.check("web_forwards: ohne Daten keine experimentelle Tabelle", !h.doc.getElementById("detail-content").textContent.includes("experimentell"));
    failures += h.failures;
  }
  return failures;
}

standalone(run);
