// Redesign Etappe 2 (Kai, 2026-12-04): Export- und Kontomenue in der Kopfzeile.
// Disclosure-Muster: aria-expanded am Knopf, Esc schliesst mit Fokus zurueck, Klick ausserhalb schliesst,
// nur ein Menue offen, Aktion im Menue schliesst es, Auswahlliste im Menue nicht. Embed blendet Export aus.
import { makeHarness, sleep, standalone } from "./harness.mjs";
import fs from "node:fs";
import path from "node:path";

const repo = path.resolve(new URL("../..", import.meta.url).pathname);

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };

  {
    const h = makeHarness();
    await sleep(200);
    const $ = (sel) => h.doc.querySelector(sel);
    const exp = $("#btn-export"), acc = $("#btn-account");
    const expPanel = $("#menu-export-panel"), accPanel = $("#menu-account-panel");
    check("menus: zu beim Start", exp.getAttribute("aria-expanded") === "false" && expPanel.hidden && accPanel.hidden);
    check("menus: aria-controls zeigt auf das Panel", exp.getAttribute("aria-controls") === "menu-export-panel" && acc.getAttribute("aria-controls") === "menu-account-panel");

    exp.click();
    check("menus: Klick oeffnet Export", exp.getAttribute("aria-expanded") === "true" && !expPanel.hidden);
    check("menus: Fokus auf erstem Eintrag", h.doc.activeElement === $("#exp-json"));

    acc.click();
    check("menus: nur ein Menue offen", expPanel.hidden && exp.getAttribute("aria-expanded") === "false" && !accPanel.hidden);

    $("#lang-select").dispatchEvent(new h.w.Event("click", { bubbles: true }));
    check("menus: Auswahlliste im Menue schliesst es nicht", !accPanel.hidden);

    $("#lang-select").dispatchEvent(new h.w.KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    check("menus: Esc schliesst", accPanel.hidden && acc.getAttribute("aria-expanded") === "false");
    check("menus: Esc gibt Fokus an den Knopf", h.doc.activeElement === acc);

    exp.click();
    h.doc.getElementById("map").dispatchEvent(new h.w.Event("click", { bubbles: true }));
    check("menus: Klick ausserhalb schliesst", expPanel.hidden);

    exp.click();
    $("#btn-pdf").dispatchEvent(new h.w.Event("click", { bubbles: true }));
    check("menus: Aktion im Menue schliesst es", expPanel.hidden);
  }

  {
    const h = makeHarness({ url: "http://localhost/embed?token=x" });
    await sleep(200);
    const menu = h.doc.getElementById("menu-export");
    check("menus: Embed blendet das Export-Menue aus", h.w.getComputedStyle(menu).display === "none");
  }

  {
    // W37: Theme-Wechsel im Konto-Menue persistiert serverseitig, Sprachwahl im Konto-Menue bleibt lokal
    const h = makeHarness();
    await sleep(200);
    h.calls.length = 0;
    h.doc.getElementById("btn-theme").click();
    await sleep(30);
    check(
      "menus: Theme-Wechsel PATCHt /api/settings (ueberlebt Neuladen)",
      h.calls.some((c) => c.url.includes("/api/settings") && c.method === "PATCH" && JSON.parse(c.body).theme === "light")
    );
    h.calls.length = 0;
    const sel = h.doc.getElementById("lang-select");
    sel.value = "en";
    sel.dispatchEvent(new h.w.Event("change", { bubbles: true }));
    await sleep(30);
    check(
      "menus: Sprachwahl im Konto-Menue aendert nicht die globale Einstellung",
      !h.calls.some((c) => c.url.includes("/api/settings") && c.method === "PATCH")
    );
    check("menus: Sprachwahl landet lokal in localStorage", h.w.localStorage.getItem("fox_lang") === "en");
    const css = fs.readFileSync(path.join(repo, "app/static/styles.css"), "utf8");
    check(
      "menus: Kopfzeile einzeilig bis 1440 px (Knoepfe nowrap, Suche min-width 120px)",
      /header button[^{]*\{[^}]*white-space:\s*nowrap/.test(css) && /header input\[type="search"\]\s*\{[^}]*min-width:\s*120px/.test(css)
    );
  }
  return failures;
}

standalone(run);
