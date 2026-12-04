// Redesign Etappe 4 (Kai, 2026-12-04): Tabelle - Adressen in Monospace, Status als Badge (Punkt + Text,
// offline gestrichelt), Sammelaktionsleiste hervorgehoben bei Auswahl, Geraetezaehler in der Filterleiste
// mit Pluralformen (Intl.PluralRules) in der eingestellten Sprache.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const dev = (mac, ip, extra = {}) => ({
  mac, ip, ip6: "", hostname: "h-" + ip, vendor: "", category: "Client", status: "online",
  subnet: "10.0.0.0/24", site: "", source: "ping+arp", room: "", ports_str: "22;80", connected_to: "",
  note: "", last_seen: "2026-01-01T10:00:00+00:00", port_count: 2, x: null, y: null, connection: "",
  ...extra,
});

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };
  const devs = [dev("aa:00:00:00:00:01", "10.0.0.1"), dev("aa:00:00:00:00:02", "10.0.0.2"), dev("aa:00:00:00:00:03", "10.0.0.3", { status: "offline" })];
  {
    const h = makeHarness({ devices: devs });
    await sleep(200);
    const $ = (s) => h.doc.querySelector(s);
    h.doc.querySelector("button[data-view=table]").click();
    await sleep(40);
    const rows = [...h.doc.querySelectorAll("#device-table tbody tr")];
    const cellOf = (tr, key) => {
      const idx = [...h.doc.querySelectorAll("#device-table thead th[data-key]")].findIndex((th) => th.dataset.key === key);
      return tr.querySelectorAll("td:not(.sel-col)")[idx];
    };
    check("table_design: IP/MAC/Subnetz/Ports in Monospace", rows.length === 3 && rows.every((tr) => ["ip", "mac", "subnet", "ports_str"].every((k) => cellOf(tr, k)?.classList.contains("mono"))));
    const st = rows.map((tr) => cellOf(tr, "status"));
    check("table_design: Status als Badge mit Text", st.every((td) => !!td.querySelector(".badge")) && st.some((td) => td.querySelector(".badge-on")?.textContent === "online") && st.some((td) => td.querySelector(".badge-off")?.textContent === "offline"));
    check("table_design: Zaehler in der Filterleiste (de, Plural)", $("header .filter-bar #dev-count")?.textContent === "3 Geräte · 2 online · 1 offline");
    rows[0].querySelector("td.sel-col input").click();
    await sleep(20);
    check("table_design: Sammelleiste hervorgehoben bei Auswahl", $("#bulk-bar").classList.contains("has-sel"));
    $("#bulk-clear").click();
    await sleep(20);
    check("table_design: Hervorhebung weg ohne Auswahl", !$("#bulk-bar").classList.contains("has-sel"));
    await h.w.eval("setLang('en')");
    await sleep(40);
    check("table_design: Zaehler auf Englisch", $("#dev-count").textContent === "3 devices · 2 online · 1 offline");
  }
  {
    const h = makeHarness({ devices: [devs[0]] });
    await sleep(200);
    check("table_design: Singular bei einem Geraet", h.doc.getElementById("dev-count")?.textContent === "1 Gerät · 1 online · 0 offline");
  }
  return failures;
}

standalone(run);
