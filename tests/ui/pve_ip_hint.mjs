// W39 (Kai 2026-12-26): laufender Proxmox-Gast ohne IP - das Geraetedetail nennt den Grund statt eines leeren
// Felds; mit IP erscheint kein Hinweis. Nur Dokumentationsadressen.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const dev = (mac, ip, extra = {}) => ({
  mac, ip, ip6: "", ip6_addrs: "[]", ip6_temp: 0, hostname: "gast", vendor: "", category: "Server/NAS", status: "online",
  subnet: "", site: "", source: "pve", room: "", ports_str: "", connected_to: "", note: "",
  last_seen: "2026-01-01T10:00:00+00:00", port_count: 0, x: null, y: null, connection: "", ports: [], ip_hint: "", ...extra,
});

export async function run() {
  const codes = ["agent_disabled", "agent_off", "agent_forbidden", "no_ip"];
  const devices = codes.map((c, i) => dev(`aa:00:00:00:00:1${i}`, "", { ip_hint: c }));
  devices.push(dev("aa:00:00:00:00:20", "198.51.100.10", { ip_hint: "agent_off" }));
  const h = makeHarness({ devices });
  await sleep(200);
  const ipCell = async (mac) => {
    await h.w.eval(`showDetail('${mac}')`);
    await sleep(60);
    return [...h.doc.querySelectorAll("#detail-content th[scope=row]")].find((th) => th.textContent === "IP").nextElementSibling.textContent;
  };
  const texts = [];
  for (const d of devices.slice(0, 4)) texts.push(await ipCell(d.mac));
  h.check("pve_ip_hint: jeder Grund hat einen eigenen Text", texts.every((x) => x.startsWith("Keine IP: ")) && new Set(texts).size === 4);
  h.check("pve_ip_hint: mit IP kein Hinweis", (await ipCell("aa:00:00:00:00:20")) === "198.51.100.10");
  return h.failures;
}

standalone(run);
