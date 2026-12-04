// Redesign Etappe 3 (Kai, 2026-12-04): Detailbereich mit Kopf (Name, Status-Badge, Kategorie, Herkunft)
// und drei Gruppen Netz / Geraet / Zeit; Adressen in Monospace. Alle bisherigen Angaben bleiben erhalten.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const dev = (mac, ip, extra = {}) => ({
  mac, ip, ip6: "2001:db8::5", hostname: "nas", vendor: "Synology", category: "Server/NAS", status: "online",
  subnet: "10.0.0.0/24", site: "Zuhause", source: "ping+arp", room: "Keller", ports_str: "", connected_to: "",
  note: "Backup", last_seen: "2026-01-01T10:00:00+00:00", port_count: 0, x: null, y: null, connection: "lan",
  ...extra,
});

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };
  for (const [status, cls] of [["online", "badge-on"], ["offline", "badge-off"]]) {
    const sw = dev("aa:bb:cc:dd:ee:02", "10.0.0.2", { hostname: "switch-keller", category: "Switch", ip6: "" });
    const h = makeHarness({
      devices: [dev("aa:bb:cc:dd:ee:01", "10.0.0.11", { status, connected_to: "aa:bb:cc:dd:ee:02" }), sw],
      fetchImpl: async (u, opts, fb) => {
        const r = await fb(u, opts);
        if (!String(u).includes("/api/device/aa%3Abb") && !String(u).includes("/api/device/aa:bb:cc:dd:ee:01")) return r;
        const d = await r.json();
        return { ...r, json: async () => ({ ...d, layout: { connected_to: "aa:bb:cc:dd:ee:02", connected_manual: 1 } }) };
      },
    });
    await sleep(200);
    await h.w.eval("showDetail('aa:bb:cc:dd:ee:01')");
    await sleep(60);
    const el = h.doc.getElementById("detail-content");
    const secs = [...el.querySelectorAll("h3.det-sec")].map((x) => x.textContent);
    check(`detail_sections(${status}): Kopf mit h2 und Status-Badge`, el.querySelector(".det-head h2")?.textContent === "nas" && !!el.querySelector(`.det-head .badge.${cls}`) && el.querySelector(".det-head .badge").textContent.includes(status));
    check(`detail_sections(${status}): drei Gruppen Netz/Geraet/Zeit`, secs.length === 3 && secs[0] === "Netz" && secs[1] === "Gerät" && secs[2] === "Zeit");
    check(`detail_sections(${status}): IP, IPv6, MAC, Subnetz in Monospace`, ["10.0.0.11", "2001:db8::5", "aa:bb:cc:dd:ee:01", "10.0.0.0/24"].every((v) => [...el.querySelectorAll(".det-table .mono")].some((m) => m.textContent === v)));
    check(`detail_sections(${status}): Angaben vollstaendig (Hersteller, Raum, Notiz, Quelle)`, ["Synology", "Keller", "Backup", "ping+arp"].every((v) => el.textContent.includes(v)));
    check(`detail_sections(${status}): "Verbunden mit" nennt den Namen des Elterngeraets`, [...el.querySelectorAll(".det-table tr")].some((tr) => tr.textContent.includes("switch-keller (aa:bb:cc:dd:ee:02)")));
    check(`detail_sections(${status}): Zeilenkoepfe mit scope=row`, [...el.querySelectorAll(".det-table th")].every((th) => th.getAttribute("scope") === "row"));
  }
  return failures;
}

standalone(run);
