// Tabelle wie im Designvorschlag (Kai 2026-12-06): 8 Standardspalten, Rest ueber das Menue "Spalten",
// Geraetezelle mit Symbol und Hersteller-Zeile, Kategorie als Pille, "Verbunden mit" als Name, "Zuletzt"
// formatiert und rechtsbuendig, Kopf klebt ohne Luecke oben (kein padding-top im Scrollbereich).
import { makeHarness, sleep, standalone } from "./harness.mjs";

const dev = (mac, ip, extra = {}) => ({
  mac, ip, ip6: "", hostname: "h-" + ip, vendor: "", category: "Client", status: "online",
  subnet: "10.0.0.0/24", site: "", source: "ping+arp", room: "", ports_str: "22", connected_to: "",
  note: "", last_seen: "2026-01-01T10:00:00+00:00", port_count: 1, x: null, y: null, connection: "",
  ...extra,
});

const DEFAULT_VISIBLE = ["hostname", "ip", "mac", "category", "status", "connected_to", "source", "last_seen"];

export async function run() {
  let failures = 0;
  const check = (name, ok) => { if (!ok) { failures++; console.error("FAIL:", name); } };
  const devs = [
    dev("aa:00:00:00:00:01", "10.0.0.1", { hostname: "router", vendor: "AVM", category: "Router" }),
    dev("aa:00:00:00:00:02", "10.0.0.2", { hostname: "laptop", vendor: "Lenovo", connected_to: "aa:00:00:00:00:01" }),
  ];
  {
    // storage {} -> der Harness-Standard (alle Spalten) wird hier bewusst nicht gesetzt
    const h = makeHarness({ devices: devs, storage: { fox_table_hidden: "" } });
    await sleep(200);
    const $ = (s) => h.doc.querySelector(s);
    $("button[data-view=table]").click();
    await sleep(40);
    const keys = () => [...h.doc.querySelectorAll("#device-table thead th[data-key]")].map((th) => th.dataset.key);
    check("table_columns: Standard = 8 Spalten wie im Vorschlag", JSON.stringify(keys()) === JSON.stringify(DEFAULT_VISIBLE));
    const cellOf = (tr, key) => tr.querySelectorAll("td:not(.sel-col)")[keys().indexOf(key)];
    const rows = [...h.doc.querySelectorAll("#device-table tbody tr")];
    const lap = rows.find((r) => r.textContent.includes("laptop"));
    const hn = cellOf(lap, "hostname");
    check("table_columns: Geraetezelle mit Symbol-Kachel", !!hn.querySelector(".dev-tile img"));
    check("table_columns: Geraetezelle mit Name fett und Hersteller darunter", hn.querySelector(".dev-name")?.textContent.startsWith("laptop") && hn.querySelector(".dev-vendor")?.textContent === "Lenovo");
    check("table_columns: Kategorie als Pille", cellOf(lap, "category").querySelector(".cat-pill")?.textContent === "Client");
    const ct = cellOf(lap, "connected_to");
    check("table_columns: Verbunden mit zeigt den Namen, MAC im title", ct.textContent === "router" && ct.title.includes("aa:00:00:00:00:01"));
    const ls = cellOf(lap, "last_seen");
    check("table_columns: Zuletzt formatiert und rechtsbuendig", ls.classList.contains("num") && !ls.textContent.includes("T10:00") && ls.textContent.length > 0);
    check("table_columns: Kopf klebt ohne Luecke (kein padding-top im Scrollbereich)", h.w.getComputedStyle($("#view-table")).paddingTop === "0px");

    // Menue "Spalten"
    const btn = $("#btn-cols");
    check("table_columns: Menueknopf Spalten vorhanden", !!btn && btn.getAttribute("aria-controls") === "menu-cols-panel");
    btn.click();
    await sleep(20);
    const boxes = [...h.doc.querySelectorAll("#menu-cols-panel input[type=checkbox][data-col]")];
    check("table_columns: je Spalte ein Kontrollkaestchen (ausser Geraet)", boxes.length === 14 && !boxes.some((b) => b.dataset.col === "hostname"));
    const ip6 = boxes.find((b) => b.dataset.col === "ip6");
    check("table_columns: IPv6 standardmaessig aus", !!ip6 && !ip6.checked);
    ip6.checked = true;
    ip6.dispatchEvent(new h.w.Event("change", { bubbles: true }));
    await sleep(20);
    check("table_columns: IPv6 eingeblendet", keys().includes("ip6"));
    check("table_columns: Auswahl gespeichert", !JSON.parse(h.w.localStorage.getItem("fox_table_hidden")).includes("ip6"));
    check("table_columns: Menue bleibt nach dem Haken offen", btn.getAttribute("aria-expanded") === "true");
    $("#cols-reset").click();
    await sleep(20);
    check("table_columns: Standard wiederherstellen", JSON.stringify(keys()) === JSON.stringify(DEFAULT_VISIBLE));

    // Bearbeiten blendet Notiz und Raum ein, damit sie direkt geaendert werden koennen
    $("#btn-edit-mode").click();
    await sleep(40);
    check("table_columns: Bearbeiten zeigt Notiz und Raum", keys().includes("note") && keys().includes("room"));
    $("#btn-edit-mode").click();
    await sleep(40);
    check("table_columns: nach Bearbeiten wieder Standard", JSON.stringify(keys()) === JSON.stringify(DEFAULT_VISIBLE));
  }
  return failures;
}

standalone(run);
