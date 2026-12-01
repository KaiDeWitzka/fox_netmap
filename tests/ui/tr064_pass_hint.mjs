// Kai 2026-12-01: Korrektur eines weiteren TR-064-Endpunkts scheiterte mit technischer 422-Meldung
// ("fritz_pass im selben PATCH"). Die UI erkennt den Fall jetzt vorher: Endpunkt/Benutzer geaendert,
// Passwort gespeichert, Passwortfeld leer -> kein PATCH, verstaendlicher Hinweis, Passwortfeld markiert.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const URLS = "https://192.0.2.14:49443,https://192.0.2.15:49443";

function harness(passConfigured) {
  return makeHarness({
    fetchImpl: async (u, opts, fb) => {
      const r = await fb(u, opts);
      if (String(u).includes("/api/settings") && (opts.method || "GET") === "GET") {
        const d = await r.json();
        return { ...r, json: async () => ({ ...d, fritz_url: "https://192.0.2.1:49443", fritz_urls: URLS, fritz_user: "kai", fritz_pass: { configured: passConfigured } }) };
      }
      return r;
    },
  });
}

const patches = (h) => h.calls.filter((c) => c.url.includes("/api/settings") && c.method === "PATCH");
const submit = async (h) => {
  h.doc.getElementById("settings-form").dispatchEvent(new h.w.Event("submit", { cancelable: true }));
  await sleep(80);
};

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };

  {
    const h = harness(true);
    await sleep(200);
    h.doc.getElementById("btn-settings").click();
    await sleep(100);
    const pass = h.doc.getElementById("st-fritzpass");
    const msg = h.doc.getElementById("settings-msg");

    // Endpunkt korrigieren, Passwort leer -> kein PATCH, Hinweis, Feld markiert + fokussiert
    h.doc.getElementById("st-fritzurls").value = "https://192.0.2.14:49443,https://192.0.2.16:49443";
    await submit(h);
    check("tr064_pass_hint: kein PATCH ohne Passwort bei Endpunkt-Aenderung", patches(h).length === 0);
    check("tr064_pass_hint: verstaendlicher Hinweis (i18n, ohne fritz_pass/PATCH)",
      msg.textContent === h.w.eval('t("err.tr064PassNeeded")') && !/fritz_pass|PATCH/.test(msg.textContent) && msg.textContent.length > 0);
    check("tr064_pass_hint: Passwortfeld aria-invalid", pass.getAttribute("aria-invalid") === "true");
    check("tr064_pass_hint: Passwortfeld fokussiert", h.doc.activeElement === pass);

    // mit Passwort -> PATCH mit fritz_pass, Markierung weg
    pass.value = "geheim";
    await submit(h);
    const p = patches(h);
    check("tr064_pass_hint: mit Passwort wird gespeichert (fritz_pass im PATCH)", p.length === 1 && JSON.parse(p[0].body).fritz_pass === "geheim");
    check("tr064_pass_hint: Markierung nach erfolgreichem Absenden entfernt", !pass.hasAttribute("aria-invalid"));
  }

  {
    // Ohne Endpunkt-Aenderung (nur Leerzeichen anders) darf leeres Passwort nicht blockieren (#159-Regression)
    const h = harness(true);
    await sleep(200);
    h.doc.getElementById("btn-settings").click();
    await sleep(100);
    h.doc.getElementById("st-fritzurls").value = " https://192.0.2.14:49443 , https://192.0.2.15:49443 ";
    await submit(h);
    check("tr064_pass_hint: unveraenderte Endpunkte (Leerzeichen) -> PATCH ohne Passwort erlaubt", patches(h).length === 1);
  }

  {
    // Kein Passwort gespeichert -> Endpunkt aendern ohne Passwort ist erlaubt
    const h = harness(false);
    await sleep(200);
    h.doc.getElementById("btn-settings").click();
    await sleep(100);
    h.doc.getElementById("st-fritzuser").value = "anders";
    await submit(h);
    check("tr064_pass_hint: ohne gespeichertes Passwort kein Block", patches(h).length === 1);
  }
  return failures;
}

standalone(run);
