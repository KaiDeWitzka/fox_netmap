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
  // W33 (Review Runde 18, Punkt 2): ESC schliesst und Fokus geht zurueck auf den Hilfe-Button
  h.check("help: Fokus nach Schliessen wieder auf btn-help", h.doc.activeElement === h.doc.getElementById("btn-help"));
  h.doc.getElementById("btn-help").click();
  await sleep(120);
  h.check("help: nach erneutem Oeffnen Fokus im Dialog (btn-help-close)", h.doc.activeElement === h.doc.getElementById("btn-help-close"));
  // W36 (Review Runde 20, Punkt 1): Fokusfalle beweisen - Tab vom letzten Element (help-content) springt auf btn-help-close
  h.doc.getElementById("help-content").focus();
  h.doc.getElementById("help-overlay").dispatchEvent(new h.w.KeyboardEvent("keydown", { key: "Tab", bubbles: true, cancelable: true }));
  await sleep(30);
  h.check("help: Tab von help-content springt auf btn-help-close (Fokusfalle)", h.doc.activeElement === h.doc.getElementById("btn-help-close"));
  h.doc.getElementById("help-overlay").dispatchEvent(new h.w.KeyboardEvent("keydown", { key: "Tab", shiftKey: true, bubbles: true, cancelable: true }));
  await sleep(30);
  h.check("help: Shift+Tab von btn-help-close springt auf help-content (Fokusfalle)", h.doc.activeElement === h.doc.getElementById("help-content"));
  h.doc.getElementById("help-overlay").dispatchEvent(new h.w.KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
  await sleep(30);
  h.check("help: ESC versteckt Overlay", h.doc.getElementById("help-overlay").hidden);
  h.check("help: Fokus nach ESC wieder auf btn-help", h.doc.activeElement === h.doc.getElementById("btn-help"));
  // W36 (Review Runde 20, Punkt 2): ESC schliesst auch bei Fokus auf body (Listener am document)
  h.doc.getElementById("btn-help").click();
  await sleep(120);
  h.doc.activeElement.blur();
  h.doc.dispatchEvent(new h.w.KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
  await sleep(30);
  h.check("help: ESC mit Fokus auf body versteckt Overlay", h.doc.getElementById("help-overlay").hidden);
  failures += h.failures;

  // Sprachwechsel: en laedt die .en.md-Datei
  const h2 = makeHarness({ fetchImpl, url: "http://localhost/?lang=en" });
  h2.w.marked = { parse: (md) => `<article>${md.split("\n")[0]}</article>` };
  await sleep(200);
  h2.doc.getElementById("btn-help").click();
  await sleep(120);
  h2.check("help: lang=en laedt 02-benutzerhandbuch.en.md", requested.some((u) => u.includes("02-benutzerhandbuch.en.md")));
  failures += h2.failures;

  // Handbuch-Welle: Bilder, Anker und relative Links im Overlay (echter marked-Parser)
  const md = [
    "# Handbuch",
    "> [English](02-benutzerhandbuch.en.md) · [Technik](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.md)",
    "",
    "1. [Die Karte lesen](#3-die-karte-lesen)",
    "",
    "## 3. Die Karte lesen",
    "",
    "![Karte](img/karte.webp)",
    "![abs](/static/favicon.svg)",
  ].join("\n");
  const fetch3 = async (u) => (String(u).includes("02-benutzerhandbuch") ? { ok: true, status: 200, text: async () => md } : { ok: false, status: 404, text: async () => "" });
  const h3 = makeHarness({ fetchImpl: fetch3, url: "http://localhost/?lang=de" });
  h3.w.eval(fs.readFileSync(path.join(repo, "app/static/vendor/marked.umd.js"), "utf8"));
  await sleep(200);
  h3.doc.getElementById("btn-help").click();
  await sleep(150);
  const hc = h3.doc.getElementById("help-content");
  const imgs = [...hc.querySelectorAll("img")].map((i) => i.getAttribute("src"));
  h3.check("help: relatives Bild zeigt auf /static/help/img/", imgs[0] === "/static/help/img/karte.webp", imgs.join(","));
  h3.check("help: absolutes Bild bleibt unveraendert", imgs[1] === "/static/favicon.svg", imgs.join(","));
  const heading = hc.querySelector("h2");
  h3.check("help: Ueberschrift bekommt GitHub-Anker", heading && heading.id === "help-3-die-karte-lesen", heading && heading.id);
  const links = [...hc.querySelectorAll("a")];
  const lang = links.find((a) => a.textContent === "English");
  h3.check("help: relativer .md-Link zeigt ins Repo statt auf die App", lang.getAttribute("href") === "https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/02-benutzerhandbuch.en.md", lang.getAttribute("href"));
  h3.check("help: externe Links oeffnen in neuem Tab", lang.getAttribute("target") === "_blank" && /noopener/.test(lang.getAttribute("rel") || ""));
  let scrolled = null;
  heading.scrollIntoView = () => { scrolled = heading.id; };
  const toc = links.find((a) => a.getAttribute("href") === "#3-die-karte-lesen");
  const ev = new h3.w.MouseEvent("click", { bubbles: true, cancelable: true });
  toc.dispatchEvent(ev);
  h3.check("help: Inhaltsverzeichnis-Link scrollt im Overlay", scrolled === "help-3-die-karte-lesen" && ev.defaultPrevented);
  failures += h3.failures;
  return failures;
}
