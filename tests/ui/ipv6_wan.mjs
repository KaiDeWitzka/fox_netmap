// W30 (Kai 2026-12-12): IPv6 am Anschluss im Internet-Panel (WAN-Adresse + Status aus TR-064, LAN-Praefix
// vom Server) und Einstellung "IPv6-Praefix des Servers automatisch mitscannen". Nur Dokumentationsadressen.
import { makeHarness, sleep, standalone } from "./harness.mjs";

export async function run() {
  let failures = 0;
  const meta = {
    gateway: "192.0.2.1",
    wan_ip: "198.51.100.7",
    wan_status: "Connected",
    lan_prefix6: "2001:db8:1:2::/64,fd00:db8:0:1::/64",
    router_detail: {
      device: { ModelName: "FRITZ!Box Test" },
      wan: { wan_ip: "198.51.100.7", status: "Connected", wan_ip6: "2001:db8:157b:27a::1", ip6_status: "Connected" },
      port_forwards: [],
    },
  };
  const h = makeHarness({ meta });
  await sleep(200);
  await h.w.eval("showRouterDetail()");
  await sleep(60);
  const rows = Object.fromEntries(
    [...h.doc.querySelectorAll("#detail-content th[scope=row]")].map((th) => [th.textContent, th.nextElementSibling.textContent])
  );
  h.check("ipv6_wan: IPv6 (WAN) mit Adresse und Status", rows["IPv6 (WAN)"] === "2001:db8:157b:27a::1 · Connected");
  h.check("ipv6_wan: LAN-Praefix(e) vom Server", rows["IPv6-Präfix (LAN)"] === "2001:db8:1:2::/64, fd00:db8:0:1::/64");
  h.check("ipv6_wan: IPv4-WAN-Zeile unveraendert", rows["WAN-Status"] === "198.51.100.7 · Connected");

  const h2 = makeHarness({ meta: { gateway: "192.0.2.1", router_detail: { device: { ModelName: "Alt" }, wan: { wan_ip: "198.51.100.7", status: "Connected" } } } });
  await sleep(200);
  await h2.w.eval("showRouterDetail()");
  await sleep(60);
  const labels = [...h2.doc.querySelectorAll("#detail-content th[scope=row]")].map((th) => th.textContent);
  h2.check("ipv6_wan: ohne IPv6-Daten keine leeren IPv6-Zeilen", !labels.includes("IPv6 (WAN)") && !labels.includes("IPv6-Präfix (LAN)"));

  h.doc.getElementById("btn-settings").click();
  await sleep(100);
  const cb = h.doc.getElementById("st-ipv6prefix");
  h.check("ipv6_wan: Schalter im Abschnitt Scan, Standard an", !!cb && cb.checked === true && cb.closest("fieldset").querySelector("legend").textContent.trim() === "Scan");
  h.check("ipv6_wan: Hinweis per aria-describedby", cb.getAttribute("aria-describedby") === "st-ipv6prefix-hint" && h.doc.getElementById("st-ipv6prefix-hint").textContent.includes("Container-Netze"));
  cb.checked = false;
  h.doc.getElementById("settings-form").dispatchEvent(new h.w.Event("submit", { cancelable: true }));
  await sleep(100);
  const patch = [...h.calls].reverse().find((c) => c.url.includes("/api/settings") && c.method === "PATCH");
  h.check("ipv6_wan: Speichern sendet ipv6_auto_prefix=false", !!patch && JSON.parse(patch.body).ipv6_auto_prefix === false);

  failures += h.failures + h2.failures;
  return failures;
}

standalone(run);
