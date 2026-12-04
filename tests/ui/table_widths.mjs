// Kai 2026-12-04 (nach Redesign Etappe 4): sinnvolle Startbreiten je Spalte statt gleich breiter Spalten, die
// Inhalte stark kuerzen. Gespeicherte Breiten (fox_table_widths) haben Vorrang; Startwerte werden nicht gespeichert.
import { makeHarness, sleep, standalone } from "./harness.mjs";

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };
  {
    const h = makeHarness();
    await sleep(200);
    h.doc.querySelector("button[data-view=table]").click();
    await sleep(40);
    const cols = [...h.doc.querySelectorAll("#device-table colgroup col[data-key]")];
    const px = (c) => parseInt(c.style.width, 10) || 0;
    const byKey = Object.fromEntries(cols.map((c) => [c.dataset.key, px(c)]));
    check("table_widths: jede Spalte hat eine Startbreite", cols.length > 10 && cols.every((c) => px(c) >= 60));
    check("table_widths: breite Inhalte breiter als kurze (Hostname > Status, IPv6 > IP)", byKey.hostname > byKey.status && byKey.ip6 > byKey.ip);
    check("table_widths: Startwerte werden nicht gespeichert", h.w.localStorage.getItem("fox_table_widths") === null);
    check("table_widths: Tabelle darf breiter als das Fenster werden (Scrollen statt Abschneiden)", h.w.getComputedStyle(h.doc.getElementById("view-table")).overflowX === "auto" || h.w.getComputedStyle(h.doc.getElementById("view-table")).overflow === "auto");
  }
  {
    const h = makeHarness({ storage: { fox_table_widths: JSON.stringify({ hostname: 333 }) } });
    await sleep(200);
    h.doc.querySelector("button[data-view=table]").click();
    await sleep(40);
    const c = h.doc.querySelector('#device-table colgroup col[data-key="hostname"]');
    check("table_widths: gespeicherte Breite hat Vorrang", c && c.style.width === "333px");
  }
  return failures;
}

standalone(run);
