// Backlog #112 #16: Container (Kategorie "Container" mit connected_to) erscheinen als Unterzeilen
// (class "sub-row", aria-label row.subOf) direkt unter ihrem Host; fehlt der Host im gefilterten
// Ergebnis, bleibt die Zeile flach.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const dev = (mac, ip, extra = {}) => ({
  mac, ip, ip6: "", hostname: ip, vendor: "", category: "Client", status: "online",
  subnet: "10.0.0.0/24", site: "", source: "ping+arp", room: "", ports_str: "", connected_to: "",
  note: "", last_seen: "2026-01-01T10:00:00+00:00", port_count: 0, x: null, y: null, connection: "",
  ...extra,
});

export async function run() {
  const hostMac = "aa:bb:cc:dd:ee:01";
  const h = makeHarness({
    devices: [
      dev(hostMac, "10.0.0.1", { hostname: "docker-host", category: "Server/NAS" }),
      dev("ip:172.17.0.2", "172.17.0.2", { hostname: "web", category: "Container", connected_to: hostMac, subnet: "172.17.0.0/24", source: "docker" }),
      dev("ip:172.17.0.3", "172.17.0.3", { hostname: "db", category: "Container", connected_to: hostMac, subnet: "172.17.0.0/24", source: "docker" }),
      dev("ip:172.17.0.9", "172.17.0.9", { hostname: "orphan", category: "Container", connected_to: "ff:ff:ff:ff:ff:ff", subnet: "172.17.0.0/24", source: "docker" }),
      dev("bb:bb:bb:bb:bb:02", "10.0.0.7", { hostname: "laptop" }),
    ],
  });
  await sleep(150);
  h.doc.querySelector('button[data-view="table"]').click();
  await h.w.eval("loadDevices()");
  await sleep(50);

  const macs = [...h.doc.querySelectorAll("#device-table tbody tr")].map((tr) => tr.dataset.mac);
  h.check(
    "subrows_order: Host, dann seine Container (db, web), dann die uebrigen Zeilen",
    JSON.stringify(macs) === JSON.stringify([hostMac, "ip:172.17.0.3", "ip:172.17.0.2", "bb:bb:bb:bb:bb:02", "ip:172.17.0.9"])
  );
  const subRows = [...h.doc.querySelectorAll("#device-table tbody tr.sub-row")].map((tr) => tr.dataset.mac);
  h.check(
    "subrows_class: genau die beiden Container des vorhandenen Hosts tragen sub-row",
    JSON.stringify(subRows) === JSON.stringify(["ip:172.17.0.3", "ip:172.17.0.2"])
  );
  const orphanTr = h.doc.querySelector('#device-table tbody tr[data-mac="ip:172.17.0.9"]');
  h.check("subrows_orphan_flach: Container ohne Host im Ergebnis bleibt ohne sub-row", !!orphanTr && !orphanTr.classList.contains("sub-row"));
  const webTr = h.doc.querySelector('#device-table tbody tr[data-mac="ip:172.17.0.2"]');
  h.check(
    "subrows_aria: aria-label nennt den Host (row.subOf)",
    !!webTr && (webTr.getAttribute("aria-label") || "").includes("docker-host")
  );

  // Review Runde 8: zwei Ebenen (PVE-Host > LXC-CT > Docker im CT) - nichts darf verschwinden
  const pve = "aa:bb:cc:dd:ee:10";
  const ct = "bc:24:11:00:00:20";
  const h2 = makeHarness({
    devices: [
      dev(pve, "10.0.0.10", { hostname: "pve", category: "Server/NAS" }),
      dev(ct, "10.0.0.20", { hostname: "ct-docker", category: "Container", connected_to: pve, source: "pve" }),
      dev("ip:172.18.0.2", "172.18.0.2", { hostname: "nginx", category: "Container", connected_to: ct, subnet: "172.18.0.0/24", source: "docker" }),
      // gegenseitiger Verweis (fehlerhafte Daten) - beide muessen trotzdem in der Tabelle stehen
      dev("cc:00:00:00:00:01", "10.0.0.31", { hostname: "loop-a", category: "Container", connected_to: "cc:00:00:00:00:02" }),
      dev("cc:00:00:00:00:02", "10.0.0.32", { hostname: "loop-b", category: "Container", connected_to: "cc:00:00:00:00:01" }),
    ],
  });
  await sleep(150);
  h2.doc.querySelector('button[data-view="table"]').click();
  await h2.w.eval("loadDevices()");
  await sleep(50);
  const macs2 = [...h2.doc.querySelectorAll("#device-table tbody tr")].map((tr) => tr.dataset.mac);
  h2.check("subrows_alle_zeilen: 5 Geraete -> 5 Zeilen (keine verschwindet)", macs2.length === 5);
  h2.check(
    "subrows_zwei_ebenen: pve, darunter ct-docker, darunter nginx",
    JSON.stringify(macs2.slice(0, 3)) === JSON.stringify([pve, ct, "ip:172.18.0.2"])
  );
  const nginxTr = h2.doc.querySelector('#device-table tbody tr[data-mac="ip:172.18.0.2"]');
  h2.check("subrows_tiefe: nginx ist Unterzeile der zweiten Ebene (data-depth=2)", !!nginxTr && nginxTr.dataset.depth === "2");
  h2.check(
    "subrows_zyklus: gegenseitig verweisende Container stehen beide in der Tabelle",
    macs2.includes("cc:00:00:00:00:01") && macs2.includes("cc:00:00:00:00:02")
  );
  return h.failures + h2.failures;
}

standalone(run);
