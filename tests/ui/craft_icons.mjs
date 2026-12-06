// impeccable-Befunde (Kai 2026-12-06): keine Schriftzeichen/Emoji als Symbole (Einstellungen, Theme,
// Layout zuruecksetzen) - stattdessen SVG-Symbole im Stil der Lucide-Geraetesymbole; die gewaehlte Gruppe der
// Einstellungs-Navigation wird nicht mehr mit einem farbigen Balken an der abgerundeten Box markiert.
import fs from "node:fs";
import path from "node:path";
import { makeHarness, sleep, standalone } from "./harness.mjs";

const repo = path.resolve(new URL("../..", import.meta.url).pathname);
const GLYPHS = /[⚙↺↻]|\u{1F317}/u; // ⚙ ↺ ↻ 🌗

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };
  const h = makeHarness({ devices: [] });
  await sleep(200);
  const $ = (s) => h.doc.querySelector(s);
  for (const id of ["btn-settings", "btn-theme", "btn-layout-reset"]) {
    const el = $("#" + id);
    check(`craft_icons: #${id} mit SVG-Symbol (aria-hidden)`, !!el && !!el.querySelector('svg[aria-hidden="true"]'));
    check(`craft_icons: #${id} ohne Schriftzeichen-Symbol`, !!el && !GLYPHS.test(el.textContent));
  }
  check("craft_icons: Layout-Knopf behaelt seinen Text", $("#btn-layout-reset").textContent.trim() === "Layout");
  for (const lang of ["en", "fr", "es", "it", "pt", "de"]) {
    await h.w.eval(`setLang('${lang}')`);
    await sleep(20);
    const el = $("#btn-layout-reset");
    check(`craft_icons: Layout-Knopf (${lang}) Symbol bleibt nach Sprachwechsel`, !!el.querySelector("svg") && !GLYPHS.test(el.textContent) && el.textContent.trim().length > 0);
  }
  const html = fs.readFileSync(path.join(repo, "app/static/index.html"), "utf8");
  const i18n = fs.readFileSync(path.join(repo, "app/static/i18n.js"), "utf8");
  check("craft_icons: index.html ohne Schriftzeichen-Symbole", !GLYPHS.test(html));
  check("craft_icons: i18n.js ohne Schriftzeichen-Symbole", !GLYPHS.test(i18n));
  const css = fs.readFileSync(path.join(repo, "app/static/styles.css"), "utf8");
  const nav = [...css.matchAll(/\.st-nav button(?:\[aria-current="true"\])?\s*\{([^}]*)\}/g)].map((m) => m[1]).join(";");
  check("craft_icons: Einstellungs-Navigation ohne Seitenbalken (border-left)", nav.length > 0 && !/border-left/.test(nav));
  return failures;
}

standalone(run);
