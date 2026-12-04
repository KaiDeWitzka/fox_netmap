// Kai 2026-12-04 (Redesign-Rest): Einstellungen als breite Ansicht mit Seitennavigation zu den Gruppen.
// Navigation aus den Gruppenueberschriften (folgt der Sprache), Klick springt zur Gruppe und setzt den Fokus
// auf ihr erstes Eingabefeld, aria-current markiert die gewaehlte Gruppe. Details-Tab bleibt schmal.
import { makeHarness, sleep, standalone } from "./harness.mjs";

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };
  const h = makeHarness();
  await sleep(200);
  const $ = (s) => h.doc.querySelector(s);
  $("#btn-settings").click();
  await sleep(80);
  const nav = $("#settings-content nav.st-nav");
  const items = nav ? [...nav.querySelectorAll("button")] : [];
  const legends = [...h.doc.querySelectorAll("#settings-form fieldset.st-group > legend")].map((l) => l.textContent.trim());
  check("settings_nav: Seitenleiste breit im Einstellungen-Tab", $("#detail").classList.contains("wide"));
  check("settings_nav: Navigation mit Namen", !!nav && !!nav.getAttribute("aria-label"));
  check("settings_nav: ein Eintrag je Gruppe plus Embed-Token", items.length === legends.length + 1 && legends.every((l, i) => items[i].textContent.trim() === l) && items.at(-1).textContent.trim() === "Embed-Token");
  const tr = items.find((b) => b.textContent.includes("TR-064"));
  tr.click();
  await sleep(20);
  check("settings_nav: Klick setzt Fokus auf erstes Feld der Gruppe", h.doc.activeElement === $("#st-fritzurl"));
  check("settings_nav: aria-current auf gewaehlter Gruppe", tr.getAttribute("aria-current") === "true" && items.filter((b) => b.getAttribute("aria-current") === "true").length === 1);
  await h.w.eval("setLang('en')");
  await sleep(40);
  check("settings_nav: folgt der Sprache", [...$("#settings-content nav.st-nav").querySelectorAll("button")][0].textContent.trim() === "General");
  $("#tab-detail").click();
  await sleep(20);
  check("settings_nav: Details-Tab wieder schmal", !$("#detail").classList.contains("wide"));
  $("#tab-settings").click();
  await sleep(20);
  check("settings_nav: Einstellungen-Tab wieder breit", $("#detail").classList.contains("wide"));
  // Bestehender Fehler (Screenshot 2026-12-04): Passwortfelder ohne Formular-Stil -> im dunklen Theme weiss und schmal
  const fs = await import("node:fs");
  const css = fs.readFileSync(new URL("../../app/static/styles.css", import.meta.url), "utf8");
  const rule = css.match(/\.panel input\[type="text"\][^{]*\{[^}]*\}/);
  check("settings_nav: Passwortfelder wie Textfelder gestaltet", !!rule && rule[0].includes('.panel input[type="password"]') && rule[0].includes("var(--bg)") && rule[0].includes("width: 100%"));
  return failures;
}

standalone(run);
