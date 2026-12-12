// W26 Onlinehilfe: Hilfe-Button oeffnet Overlay, laedt das Handbuch der UI-Sprache als Markdown
import { makeHarness, sleep } from "./harness.mjs";
import fs from "node:fs";
import path from "node:path";

const repo = path.resolve(new URL("../..", import.meta.url).pathname);

export async function run() {
  let failures = 0;
  const de = fs.readFileSync(path.join(repo, "app/static/help/02-benutzerhandbuch.md"), "utf8");
  const en = fs.readFileSync(path.join(repo, "app/static/help/02-benutzerhandbuch.en.md"), "utf8");
  const requested = [];
  const fetchImpl = async (u) => {
    requested.push(String(u));
    if (String(u).includes("02-benutzerhandbuch.en.md")) return { ok: true, status: 200, text: async () => en };
    if (String(u).includes("02-benutzerhandbuch.md")) return { ok: true, status: 200, text: async () => de };
    return { ok: false, status: 404, text: async () => "" };
  };
  const h = makeHarness({ fetchImpl, url: "http://localhost/?lang=de" });
  // marked ist im UI-Test nicht geladen - einfacher Stub
  h.w.marked = { parse: (md) => `<article>${md.split("\n")[0]}</article>` };
  await sleep(200);

  h.check("help: Hilfe-Button vorhanden", !!h.doc.getElementById("btn-help"));
  h.check("help: Overlay zu Beginn versteckt", h.doc.getElementById("help-overlay").hidden);
  h.doc.getElementById("btn-help").click();
  await sleep(120);
  h.check("help: Overlay nach Klick sichtbar", !h.doc.getElementById("help-overlay").hidden);
  h.check("help: deutsches Handbuch geladen (lang=de -> Basis-Datei)", requested.some((u) => u.includes("/static/help/02-benutzerhandbuch.md")) && !requested.some((u) => u.includes(".en.md")));
  h.check("help: Inhalt gerendert (Ueberschrift aus Markdown)", h.doc.getElementById("help-content").textContent.includes("Benutzerhandbuch"));
  h.check("help: Overlay ist Dialog mit aria-modal", h.doc.querySelector(".help-panel").getAttribute("role") === "dialog" && h.doc.querySelector(".help-panel").getAttribute("aria-modal") === "true");

  h.doc.getElementById("btn-help-close").click();
  await sleep(30);
  h.check("help: Schliessen-Button versteckt Overlay", h.doc.getElementById("help-overlay").hidden);
  failures += h.failures;

  // Sprachwechsel: en laedt die .en.md-Datei
  const h2 = makeHarness({ fetchImpl, url: "http://localhost/?lang=en" });
  h2.w.marked = { parse: (md) => `<article>${md.split("\n")[0]}</article>` };
  await sleep(200);
  h2.doc.getElementById("btn-help").click();
  await sleep(120);
  h2.check("help: lang=en laedt 02-benutzerhandbuch.en.md", requested.some((u) => u.includes("02-benutzerhandbuch.en.md")));
  failures += h2.failures;
  return failures;
}
