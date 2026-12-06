// Kai 2026-12-06 (Screenshot): Kanten liefen als lange gerade Diagonalen quer ueber die Karte. In den
// hierarchischen Layouts (auto, Hierarchisch) jetzt gestufte Fuehrung mit runden Ecken (round-taxi,
// senkrecht aus dem Elterngeraet, gebuendelt waagerecht, rund ins Kind) wie im Designvorschlag.
// Organische Layouts (Force, Kreis, Raster ...) behalten gerade Kanten.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const dev = (mac, ip, extra = {}) => ({
  mac, ip, ip6: "", hostname: "h-" + ip, vendor: "", category: "Client", status: "online",
  subnet: "10.0.0.0/24", site: "", source: "ping+arp", room: "", ports_str: "", connected_to: "",
  note: "", last_seen: "2026-01-01T10:00:00+00:00", port_count: 0, x: null, y: null, connection: "",
  ...extra,
});

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };
  const devs = [
    dev("aa:00:00:00:00:01", "10.0.0.1", { category: "Router" }),
    dev("aa:00:00:00:00:02", "10.0.0.2", { category: "Switch", connected_to: "aa:00:00:00:00:01" }),
    dev("aa:00:00:00:00:03", "10.0.0.3", { connected_to: "aa:00:00:00:00:02" }),
  ];
  for (const [layout, flow] of [["auto", true], ["tree", true], ["force", false], ["grid", false]]) {
    const h = makeHarness({ devices: devs, storage: { fox_layout: layout } });
    await sleep(250);
    const cy = h.cy();
    const rule = cy._style.find((r) => r.selector === "edge[?flow]");
    check(`edge_routing(${layout}): Kanten tragen flow=${flow}`, !!cy._edgeData && cy._edgeData.flow === flow && cy._els.filter((e) => e.data && e.data.source).every((e) => e.data.flow === flow));
    check(`edge_routing(${layout}): Stil edge[?flow] = round-taxi, senkrecht, mit Radius`, !!rule && rule.style["curve-style"] === "round-taxi" && rule.style["taxi-direction"] === "vertical" && rule.style["taxi-radius"] > 0 && rule.style["taxi-turn"] === 60);
  }
  {
    // Layoutwechsel zur Laufzeit schaltet die Fuehrung um
    const h = makeHarness({ devices: devs, storage: { fox_layout: "tree" } });
    await sleep(250);
    const sel = h.doc.getElementById("layout-select");
    sel.value = "force";
    sel.dispatchEvent(new h.w.Event("change", { bubbles: true }));
    await sleep(80);
    check("edge_routing: Wechsel auf Force macht Kanten gerade", h.cy()._edgeData.flow === false);
  }
  {
    // Endgeraete in mehreren Reihen: jede zweite Reihe um eine halbe Spalte versetzt, damit die senkrechte Kante
    // zur unteren Reihe durch die Luecke laeuft und nicht durch ein Geraet darueber (sah aus wie "haengt daran").
    const h = makeHarness({ devices: devs });
    await sleep(200);
    const els = [{ data: { id: "r" } }];
    for (let i = 0; i < 12; i++) { els.push({ data: { id: "c" + i, name: "c" + i } }); els.push({ data: { id: "e" + i, source: "r", target: "c" + i } }); }
    h.w.__els = els;
    const pos = h.w.eval("computeTreePositions(window.__els)");
    const ys = [...new Set(Object.entries(pos).filter(([k]) => k !== "r").map(([, p]) => p.y))].sort((a, b) => a - b);
    const xsAt = (y) => Object.entries(pos).filter(([k, p]) => k !== "r" && p.y === y).map(([, p]) => p.x);
    check("edge_routing: 12 Endgeraete in mehr als einer Reihe", ys.length >= 2);
    const r0 = xsAt(ys[0]).sort((a, b) => a - b), r1 = xsAt(ys[1]);
    const T = { col: r0[1] - r0[0] };
    check("edge_routing: zweite Reihe versetzt (keine Spalte genau unter einem Geraet der ersten Reihe)", r1.every((x) => r0.every((x0) => Math.abs(x - x0) >= T.col / 2 - 1)));
  }
  return failures;
}

standalone(run);
