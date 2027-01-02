"use strict";

const EMBED = location.pathname.startsWith("/embed");
const TOKEN = new URLSearchParams(location.search).get("token") || "";

// Kartenstil (seit v1.6.1): neutrale Knoten, Kategorie über Symbol und Text, nicht über Farbe (WCAG 1.4.1).
// Kontrast gegen den Hintergrund: Text >= 4,5:1, Ränder/Symbole >= 3:1 (WCAG 1.4.3, 1.4.11). Geprüft in tests/ui_dom_check.mjs.
const MAP_PALETTES = {
  dark: {
    bg: "#0b1120", body: "#111a2e", border: "#64748b", root: "#f97316", repeater: "#cbd5e1", icon: "#e2e8f0",
    text: "#e2e8f0", textOff: "#cbd5e1", edge: "#64748b", hl: "#facc15", sel: "#38bdf8", frame: "#38bdf8", frameText: "#94a3b8",
    vpn: "#f59e0b",
  },
  light: {
    bg: "#f7f8fa", body: "#ffffff", border: "#64748b", root: "#c2410c", repeater: "#334155", icon: "#334155",
    text: "#0f172a", textOff: "#334155", edge: "#64748b", hl: "#b45309", sel: "#0369a1", frame: "#0284c7", frameText: "#475569",
    vpn: "#b45309",
  },
};

function mapPalette(theme) {
  const th = theme || document.documentElement.dataset.theme || "dark";
  return MAP_PALETTES[th] || MAP_PALETTES.dark;
}

// Netzknoten werden größer gezeichnet, damit die Hierarchie in der Übersicht erkennbar ist.
const HUB_SIZE = 40;
const NODE_SIZE = 34;
const NAME_MAX = 20;

function shortName(v) {
  const s = String(v || "");
  return s.length > NAME_MAX ? s.slice(0, NAME_MAX - 1) + "…" : s;
}

let META = { gateway: "", wan_ip: "", wan_status: "", wan_endpoint: "", router_detail: {} };
let SITES = [];
let SITE_MAP = {};

const QP = new URLSearchParams(location.search);
// F-12: gleiches Fallback wie login.js (Query, localStorage, Browser-Sprache)
let LANG = QP.get("lang") || localStorage.getItem("fox_lang") || (navigator.language || "de").slice(0, 2);
if (!LANGS.some(([c]) => c === LANG)) LANG = "de";

// Sicherheit: Alle Werte, die per innerHTML eingesetzt werden, MUESSEN durch esc() laufen.
// Hostnamen, Hersteller, Notizen, Dienst- und Event-Texte stammen aus dem Netz (mDNS, DNS,
// TR-064, OUI-Online-Lookup) bzw. aus Benutzereingaben und sind nicht vertrauenswuerdig.
const ESC_MAP = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;", "`": "&#96;" };
function esc(v) {
  return String(v ?? "").replace(/[&<>"'`]/g, (c) => ESC_MAP[c]);
}

function safeUrl(u) {
  return /^https?:\/\//i.test(String(u || "")) ? String(u) : "#";
}

function t(key, vars) {
  let s = (I18N[LANG] && I18N[LANG][key]) || I18N.de[key] || key;
  if (vars) for (const k of Object.keys(vars)) s = s.split("{" + k + "}").join(String(vars[k]));
  return s;
}

function applyI18n() {
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => { el.title = t(el.dataset.i18nTitle); });
  document.querySelectorAll("[data-i18n-aria]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.i18nAria)); });
  document.documentElement.lang = LANG;
  document.title = t("app.title");
}

let collapsed = new Set(JSON.parse(localStorage.getItem("fox_collapsed") || "[]"));
let groupMode = localStorage.getItem("fox_groups") || "none";
let editMode = localStorage.getItem("fox_editmode") === "1";
// Geräte ohne IP (z. B. TR-064-Host nur mit MAC/Name) erst auf der Karte zeigen, wenn angehakt (Default: ausblenden)
let hideNoIp = localStorage.getItem("fox_noip") ?? "1";

function childCount(mac) {
  return devices.filter((d) => parentId(d) === mac).length;
}

function toggleCollapse(mac) {
  if (collapsed.has(mac)) collapsed.delete(mac);
  else collapsed.add(mac);
  localStorage.setItem("fox_collapsed", JSON.stringify([...collapsed]));
}

function isHiddenByCollapse(mac) {
  let p = parentId(devices.find((d) => d.mac === mac) || {});
  let hops = 0;
  while (p && hops++ < 10) {
    if (collapsed.has(p)) return true;
    const pd = devices.find((x) => x.mac === p) || devices.find((x) => x.ip === p);
    if (!pd) return false;
    p = parentId(pd);
  }
  return false;
}

let devices = [];
let categories = [];
let cy = null;
let sortKey = "hostname";
let sortDir = 1;

// Standard-Reihenfolge wie im Designvorschlag (Kai 2026-12-06); eine gespeicherte Reihenfolge hat Vorrang
const TABLE_COLS = [
  ["hostname", "cols.hostname"], ["ip", "cols.ip"], ["ip6", "cols.ip6"], ["mac", "cols.mac"], ["vendor", "cols.vendor"],
  ["category", "cols.category"], ["status", "cols.status"], ["connected_to", "cols.connected"], ["source", "cols.source"],
  ["subnet", "cols.subnet"], ["site", "cols.site"], ["room", "cols.room"], ["ports_str", "cols.ports"], ["note", "cols.note"],
  ["last_seen", "cols.lastSeen"],
];

function loadColOrder() {
  try {
    const saved = JSON.parse(localStorage.getItem("fox_table_cols") || "null");
    if (Array.isArray(saved) && saved.length === TABLE_COLS.length && saved.every((k) => TABLE_COLS.some(([key]) => key === k)))
      return saved;
  } catch {
    // ungueltiger Stand -> Default
  }
  return TABLE_COLS.map(([k]) => k);
}

let colOrder = loadColOrder();

// Kai 2026-12-06 (Designvorschlag Tabelle): standardmaessig 8 Spalten; der Rest ueber das Menue "Spalten".
// "Geraet" (hostname) bleibt immer sichtbar. Gespeichert als Liste der ausgeblendeten Spalten.
const DEFAULT_HIDDEN_COLS = ["ip6", "vendor", "subnet", "site", "room", "ports_str", "note"];
function loadHiddenCols() {
  try {
    const s = JSON.parse(localStorage.getItem("fox_table_hidden") || "null");
    if (Array.isArray(s)) return new Set(s.filter((k) => k !== "hostname" && TABLE_COLS.some(([key]) => key === k)));
  } catch {
    // ungueltiger Stand -> Default
  }
  return new Set(DEFAULT_HIDDEN_COLS);
}
let hiddenCols = loadHiddenCols();
function saveHiddenCols() {
  localStorage.setItem("fox_table_hidden", JSON.stringify([...hiddenCols]));
}
// Bearbeiten blendet Notiz und Raum ein, damit sie direkt in der Tabelle geaendert werden koennen
function visibleCols() {
  const editing = editMode && !EMBED;
  return colOrder.filter((k) => k === "hostname" || !hiddenCols.has(k) || (editing && (k === "note" || k === "room")));
}
// Index fuer "Verbunden mit" (MAC -> Geraet), je renderTable neu
let devByMac = new Map();

function renderColsMenu() {
  const panel = document.getElementById("menu-cols-panel");
  if (!panel) return;
  panel.innerHTML = "";
  for (const k of colOrder) {
    if (k === "hostname") continue;
    const pair = TABLE_COLS.find(([key]) => key === k);
    const lab = document.createElement("label");
    lab.className = "menu-check";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.dataset.col = k;
    cb.checked = !hiddenCols.has(k);
    lab.appendChild(cb);
    lab.appendChild(document.createTextNode(" " + t(pair[1])));
    panel.appendChild(lab);
  }
  const reset = document.createElement("button");
  reset.type = "button";
  reset.id = "cols-reset";
  reset.textContent = t("cols.reset");
  panel.appendChild(reset);
}

function setupColsMenu() {
  const panel = document.getElementById("menu-cols-panel");
  const btn = document.getElementById("btn-cols");
  if (!panel || !btn) return;
  if (EMBED) { document.getElementById("menu-cols").hidden = true; return; }
  renderColsMenu();
  // beim Oeffnen neu aufbauen (Sprache, Reihenfolge); Haken lassen das Menue offen
  btn.addEventListener("click", () => { if (btn.getAttribute("aria-expanded") === "true") { renderColsMenu(); panel.querySelector("input")?.focus(); } });
  panel.addEventListener("change", (e) => {
    const k = e.target.dataset && e.target.dataset.col;
    if (!k) return;
    if (e.target.checked) hiddenCols.delete(k); else hiddenCols.add(k);
    saveHiddenCols();
    renderTable();
  });
  panel.addEventListener("click", (e) => {
    if (e.target.id !== "cols-reset") return;
    hiddenCols = new Set(DEFAULT_HIDDEN_COLS);
    saveHiddenCols();
    renderTable();
    renderColsMenu();
    btn.focus();
  });
}

function loadColWidths() {
  try {
    const s = JSON.parse(localStorage.getItem("fox_table_widths") || "{}");
    return s && typeof s === "object" ? s : {};
  } catch {
    return {};
  }
}

let colWidths = loadColWidths();
// Startbreiten (px) je Spalte, solange keine eigene Breite gezogen wurde (Kai 2026-12-04). Summe ist breiter als
// ein schmales Fenster: dann scrollt #view-table waagerecht, statt Inhalte stark zu kuerzen. Nicht gespeichert.
const DEFAULT_COL_WIDTHS = {
  hostname: 200, ip: 120, ip6: 190, mac: 150, vendor: 140, source: 110, category: 160, status: 100,
  subnet: 130, site: 110, room: 120, ports_str: 120, connected_to: 160, note: 180, last_seen: 150,
};
const colWidthOf = (k) => Number(colWidths[k]) || DEFAULT_COL_WIDTHS[k] || 0;
let suppressSortClick = false;
// Mehrfach-Zuordnung: ausgewählte Geräte (MAC) in der Tabelle
const selectedMacs = new Set();

const LAYOUTS = { force: "cose", tree: "breadthfirst", circle: "circle", concentric: "concentric", grid: "grid" };

function currentLayout() {
  return localStorage.getItem("fox_layout") || "auto";
}
// Kai 2026-12-06: In den hierarchischen Layouts (Eltern oben, Kinder unten) laufen Kanten gestuft mit runden Ecken
// statt als lange Diagonalen quer ueber die Karte (Stil edge[?flow] = round-taxi). Organische Layouts bleiben gerade.
function isFlowLayout(choice) {
  return choice === "auto" || choice === "tree";
}

let lastLayoutChoice = "";
let mapFitted = false;

function applyLayout(forceFit = false) {
  if (!cy || !devices.length) return;
  const choice = currentLayout();
  const hasPos = devices.every((d) => typeof d.x === "number" && typeof d.y === "number");
  let opts;
  if (choice === "auto" && hasPos) {
    opts = { name: "preset", animate: false };
  } else if (choice === "auto" || choice === "tree") {
    // Baum nach Topologie: Internet -> Router -> Switch -> Endgeraete (Anforderung "Layout", 01-anforderungen.md)
    // F-5: gespeicherte x/y je Knoten behalten, nur unpositionierte Knoten per Baum platzieren
    const pos = computeTreePositions(lastElements);
    const byMac = Object.fromEntries(devices.map((d) => [d.mac, d]));
    opts = {
      name: "preset",
      animate: false,
      positions: (node) => {
        const d = byMac[node.id()];
        if (d && typeof d.x === "number" && typeof d.y === "number") return { x: d.x, y: d.y };
        return pos[node.id()] || node.position();
      },
    };
  } else if (choice === "force") {
    const big = devices.length > 60;
    opts = {
      name: "cose", animate: false, padding: 30,
      idealEdgeLength: big ? 90 : 110,
      nodeRepulsion: big ? 22000 : 15000,
      nodeOverlap: big ? 30 : 20,
      spacingFactor: big ? 1.25 : 1.1,
    };
  } else {
    opts = { name: LAYOUTS[choice], animate: false };
  }
  const flow = isFlowLayout(choice);
  if (typeof cy.edges().data === "function") cy.edges().data("flow", flow);
  cy.layout(opts).run();
  // F-6: Zoom/Ausschnitt nur beim ersten Rendern oder bei Layoutwechsel zuruecksetzen, nicht bei jedem Refresh
  if (forceFit || !mapFitted || choice !== lastLayoutChoice) {
    cy.fit(undefined, 40);
    mapFitted = true;
    lastLayoutChoice = choice;
  }
}

let lastElements = [];

const TREE = { col: 170, level: 140, row: 92 };

// Ordnet die Knoten als Baum an. Endgeraete (Knoten ohne Kinder) eines Knotens werden kompakt in einem
// Raster darunter gesetzt, damit 40 Geraete an der FRITZ!Box keine endlose Zeile ergeben. Knoten ohne
// Verbindung landen in einem Raster unter dem Baum. Reine Funktion, damit sie testbar ist.
function computeTreePositions(els) {
  const nodes = els.filter((e) => e.data && !e.data.source && !e.data.subnet).map((e) => e.data);
  const T = TREE;
  const ids = new Set(nodes.map((n) => n.id));
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const kids = {};
  const indeg = {};
  for (const e of els) {
    if (!e.data || !e.data.source) continue;
    const { source: s, target: t2 } = e.data;
    if (!ids.has(s) || !ids.has(t2) || s === t2) continue;
    (kids[s] = kids[s] || []).push(t2);
    indeg[t2] = (indeg[t2] || 0) + 1;
  }
  const label = (id) => String((byId[id] && (byId[id].name || byId[id].label)) || id).toLowerCase();
  const sortKey = (id) => [byId[id] && byId[id].hub ? 0 : 1, (byId[id] && byId[id].subnetKey) || "", label(id)];
  const cmp = (a, b) => {
    const ka = sortKey(a);
    const kb = sortKey(b);
    for (let i = 0; i < ka.length; i++) if (ka[i] !== kb[i]) return ka[i] < kb[i] ? -1 : 1;
    return 0;
  };
  // Baum aus dem Graphen: jeder Knoten genau einmal (Schutz gegen Zyklen und Mehrfach-Eltern)
  const seen = new Set();
  const tree = {};
  const build = (id) => {
    seen.add(id);
    tree[id] = [];
    for (const c of (kids[id] || []).slice().sort(cmp)) {
      if (seen.has(c)) continue;
      seen.add(c);
      tree[id].push(c);
    }
    for (const c of tree[id]) build(c);
  };
  const rootRank = (id) => (id === "internet" ? 0 : byId[id] && byId[id].hub ? 1 : 2);
  const roots = nodes
    .map((n) => n.id)
    .filter((id) => !indeg[id] && (kids[id] || []).length)
    .sort((a, b) => rootRank(a) - rootRank(b) || cmp(a, b));
  for (const r of roots) if (!seen.has(r)) build(r);
  // Zyklen ohne Wurzel: ersten Knoten als Wurzel nehmen
  for (const n of nodes) if (!seen.has(n.id) && (kids[n.id] || []).length) { roots.push(n.id); build(n.id); }

  const leafCols = (n) => (n <= 2 ? Math.max(1, n) : Math.min(8, Math.ceil(Math.sqrt(n * 1.5))));
  // Kai 2026-12-06: mehrreihige Endgeraete versetzt (jede 2. Reihe um eine halbe Spalte), damit die Kante zur
  // unteren Reihe durch die Luecke laeuft statt durch ein Geraet darueber -> Raster eine halbe Spalte breiter
  const leafGridW = (n) => (n ? leafCols(n) * T.col + (n > leafCols(n) ? T.col / 2 : 0) : 0);
  const split = (id) => {
    const ch = tree[id] || [];
    return { branches: ch.filter((c) => tree[c].length), leaves: ch.filter((c) => !tree[c].length) };
  };
  const wMemo = {};
  const width = (id) => {
    if (wMemo[id] !== undefined) return wMemo[id];
    const { branches, leaves } = split(id);
    const leafW = leafGridW(leaves.length);
    const sum = branches.reduce((a, b) => a + width(b), 0) + leafW;
    return (wMemo[id] = Math.max(T.col, sum));
  };
  const pos = {};
  let maxY = 0;
  const place = (id, left, depth) => {
    const w = width(id);
    const y = depth * T.level;
    pos[id] = { x: left + w / 2, y };
    maxY = Math.max(maxY, y);
    const { branches, leaves } = split(id);
    const leafW = leafGridW(leaves.length);
    let cur = left + (w - (branches.reduce((a, b) => a + width(b), 0) + leafW)) / 2;
    const half = Math.ceil(branches.length / 2);
    // Verzweigungen links und rechts, Endgeraete-Raster in der Mitte direkt unter dem Knoten
    for (const b of branches.slice(0, half)) { place(b, cur, depth + 1); cur += width(b); }
    const cols = leafCols(leaves.length);
    leaves.forEach((l, i) => {
      const rowIdx = Math.floor(i / cols);
      const ly = (depth + 1) * T.level + rowIdx * T.row;
      pos[l] = { x: cur + (i % cols) * T.col + T.col / 2 + (rowIdx % 2 ? T.col / 2 : 0), y: ly };
      maxY = Math.max(maxY, ly);
    });
    cur += leafW;
    for (const b of branches.slice(half)) { place(b, cur, depth + 1); cur += width(b); }
  };
  let left = 0;
  for (const r of roots) {
    if (pos[r]) continue;
    place(r, left, 0);
    left += width(r) + T.col;
  }
  // Nicht zugeordnete Knoten als Raster unter dem Baum
  const orphans = nodes.map((n) => n.id).filter((id) => !pos[id]).sort(cmp);
  if (orphans.length) {
    const cols = Math.max(4, Math.floor(Math.max(left, T.col * 4) / T.col));
    const top = (roots.length ? maxY + T.level : 0);
    orphans.forEach((id, i) => {
      pos[id] = { x: (i % cols) * T.col + T.col / 2, y: top + Math.floor(i / cols) * T.row };
    });
  }
  return pos;
}

// F-3/F-4: zentrale Fehleranzeige (role="alert") und Offline-Banner; api()/apiJson() liegen in api.js
function showAlert(text) {
  const el = document.getElementById("app-alert");
  if (!el) return;
  el.textContent = text;
  el.hidden = false;
}

function hideAlert() {
  const el = document.getElementById("app-alert");
  if (el) {
    el.textContent = "";
    el.hidden = true;
  }
}

function setOffline(on) {
  const el = document.getElementById("offline-banner");
  if (el) el.hidden = !on;
}

// F-14: Zeitstempel sprachabhaengig formatieren statt rohes ISO
function fmtTs(s) {
  if (!s) return "–";
  const d = new Date(s);
  if (isNaN(d.getTime())) return String(s);
  return new Intl.DateTimeFormat(LANG, { dateStyle: "medium", timeStyle: "short" }).format(d);
}

// Redesign Etappe 2: Aufklappmenues in der Kopfzeile (Export, Konto). Disclosure-Muster: Knopf mit aria-expanded
// und aria-controls; Esc schliesst und gibt den Fokus an den Knopf zurueck, Klick ausserhalb schliesst, ein
// geoeffnetes Menue schliesst die anderen. Auswahllisten im Menue (Sprache, PDF-Ausrichtung) schliessen es nicht.
function setMenu(btn, open) {
  const panel = document.getElementById(btn.getAttribute("aria-controls"));
  if (!panel) return;
  btn.setAttribute("aria-expanded", String(open));
  panel.hidden = !open;
}
function closeMenus(except) {
  for (const b of document.querySelectorAll(".menu-btn[aria-expanded='true']")) if (b !== except) setMenu(b, false);
}
function setupMenus() {
  for (const btn of document.querySelectorAll(".menu-btn")) {
    const menu = btn.closest(".menu");
    btn.addEventListener("click", () => {
      const open = btn.getAttribute("aria-expanded") !== "true";
      closeMenus(btn);
      setMenu(btn, open);
      if (open) {
        const first = document.getElementById(btn.getAttribute("aria-controls")).querySelector("a, button, select");
        if (first) first.focus();
      }
    });
    menu.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") {
        e.stopPropagation();
        setMenu(btn, false);
        btn.focus();
      }
    });
    // Aktion im Menue ausgeloest (Link oder Knopf, nicht der Menueknopf selbst): Menue schliessen
    menu.addEventListener("click", (e) => {
      const hit = e.target.closest("a, button");
      if (hit && hit !== btn && menu.contains(hit)) setMenu(btn, false);
    });
  }
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".menu")) closeMenus(null);
  });
}

function applyTheme(theme) {
  let t = theme || QP.get("theme") || localStorage.getItem("fox_theme") || document.documentElement.dataset.theme || "dark";
  if (t !== "light" && t !== "dark") t = "dark";
  document.documentElement.dataset.theme = t;
  localStorage.setItem("fox_theme", t);
  // Karte, Legende und Tabellensymbole folgen dem Theme
  if (typeof cy !== "undefined" && cy) cy.style(mapStyle());
  if (typeof renderLegend === "function") renderLegend();
  if (typeof devices !== "undefined" && devices.length && typeof renderTable === "function") renderTable();
}

function currentFilters() {
  const p = new URLSearchParams();
  const q = document.getElementById("search").value.trim();
  const c = document.getElementById("filter-category").value;
  const s = document.getElementById("filter-status").value;
  const site = document.getElementById("filter-site").value;
  if (q) p.set("q", q);
  if (c) p.set("category", c);
  if (s) p.set("status", s);
  if (site) p.set("site", site);
  return p.toString();
}

let sidebarOpener = null;
let settingsLoaded = false;

// W27: eine gemeinsame Port-Tabelle fuer Router-Geraet und Internet-Knoten (gleiche Darstellung).
// rows: { desc, ext, proto, int, enabled } - 4 Spalten, Port/Protokoll nowrap (nw), Intern bricht
// per <wbr> nach dem Doppelpunkt um; abgeschaltete Zeilen (enabled=false) werden gedimmt.
function pfTable(rows) {
  const intCell = (v) => {
    const s = String(v);
    const i = s.lastIndexOf(":");
    return i > 0 ? esc(s.slice(0, i)) + ":<wbr>" + esc(s.slice(i + 1)) : esc(s);
  };
  return (
    `<table class="pf-table"><thead><tr><th scope="col">${esc(t("router.pf.desc"))}</th>` +
    `<th scope="col">${esc(t("router.pf.ext"))}</th><th scope="col">${esc(t("router.pf.proto"))}</th>` +
    `<th scope="col">${esc(t("router.pf.int"))}</th></tr></thead><tbody>` +
    rows
      .map(
        (r) =>
          `<tr${r.enabled === false ? ' class="off"' : ""}><td>${esc(r.desc)}${r.enabled === false ? `<span class="visually-hidden"> (${esc(t("fw.off"))})</span>` : ""}</td>` +
          `<td class="mono nw">${esc(r.ext)}</td><td class="mono nw">${esc(r.proto)}</td>` +
          `<td class="mono">${intCell(r.int)}</td></tr>`
      )
      .join("") +
    `</tbody></table>`
  );
}

// W26 Onlinehilfe: Benutzerhandbuch (docs/02-benutzerhandbuch.*.md, gespiegelt nach
// app/static/help/ wegen Docker-Paketierung) in der UI-Sprache als Markdown rendern.
// marked sanitized nicht - Inhalt ist erstergbene, repo-eigene Doku (kein User-Input).
async function openHelp() {
  const overlay = document.getElementById("help-overlay");
  const content = document.getElementById("help-content");
  overlay.hidden = false;
  content.innerHTML = "";
  const file = LANG === "de" ? "02-benutzerhandbuch.md" : `02-benutzerhandbuch.${LANG}.md`;
  try {
    const res = await fetch(`/static/help/${file}`);
    if (!res.ok) throw new Error(String(res.status));
    content.innerHTML = window.marked.parse(await res.text());
    fixHelpLinks(content);
    content.scrollTop = 0;
  } catch {
    content.textContent = t("help.error");
  }
  document.getElementById("btn-help-close").focus();
}
// Handbuch-Wellen (2026-12-12): Das Handbuch ist fuer GitHub geschrieben (Pfade relativ zu docs/).
// Im Overlay: Bilder relativ zu /static/help/ laden, Ueberschriften bekommen GitHub-Anker (marked setzt
// keine IDs), "#anker"-Links scrollen im Overlay, relative .md-Links zeigen auf die Doku im Repo und
// externe Links oeffnen in einem neuen Tab statt die App zu verlassen.
const HELP_REPO_DOCS = "https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/";
function helpSlug(text) {
  return text.trim().toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, "").replace(/\s/g, "-");
}
function fixHelpLinks(content) {
  const relative = (u) => u && !/^([a-z][a-z0-9+.-]*:|\/|#)/i.test(u);
  content.querySelectorAll("img").forEach((img) => {
    const src = img.getAttribute("src");
    if (relative(src)) img.setAttribute("src", "/static/help/" + src.replace(/^\.\//, ""));
    img.setAttribute("loading", "lazy");
  });
  content.querySelectorAll("h1, h2, h3, h4").forEach((hd) => {
    if (!hd.id) hd.id = "help-" + helpSlug(hd.textContent);
  });
  content.querySelectorAll("a[href]").forEach((a) => {
    const href = a.getAttribute("href");
    if (href.startsWith("#")) {
      a.addEventListener("click", (e) => {
        const target = document.getElementById("help-" + decodeURIComponent(href.slice(1)));
        if (!target) return;
        e.preventDefault();
        target.scrollIntoView({ block: "start" });
      });
      return;
    }
    if (relative(href)) a.setAttribute("href", HELP_REPO_DOCS + href.replace(/^\.\//, ""));
    if (/^https?:/i.test(a.getAttribute("href"))) {
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener noreferrer");
    }
  });
}
function closeHelp() {
  const overlay = document.getElementById("help-overlay");
  if (overlay.hidden) return;
  overlay.hidden = true;
  document.getElementById("btn-help").focus();
}

function showSidebar(tab) {
  const aside = document.getElementById("detail");
  if (aside.hidden) sidebarOpener = document.activeElement; // F-9: Fokus beim Schliessen zurueckgeben
  aside.hidden = false;
  activateTab(tab);
  if (tab === "settings" && !settingsLoaded) {
    settingsLoaded = true; // F-15: Einstellungen nur einmal je Oeffnen laden (Tabwechsel leert nichts)
    loadSettings();
  }
  const panel = tab === "detail" ? document.getElementById("detail-content") : document.getElementById("settings-content");
  const focusable = panel.querySelector("button, [href], input, select, textarea, [tabindex]:not([tabindex='-1'])");
  if (focusable) focusable.focus(); // F-9: Fokus ins Panel setzen
}

function hideSidebar() {
  document.getElementById("detail").hidden = true;
  settingsLoaded = false;
  if (sidebarOpener && sidebarOpener.focus) sidebarOpener.focus();
  sidebarOpener = null;
}

// Redesign-Rest (Kai, 2026-12-04): Seitennavigation der Einstellungen. Eintraege aus den Gruppenueberschriften
// (legend bzw. h2 des Token-Bereichs) mit deren data-i18n-Schluessel, damit applyI18n sie mit uebersetzt.
// Klick springt zur Gruppe und setzt den Fokus auf ihr erstes Eingabefeld; aria-current markiert die Gruppe.
function setupSettingsNav() {
  const nav = document.querySelector("#settings-content nav.st-nav");
  if (!nav) return;
  const heads = [
    ...document.querySelectorAll("#settings-form fieldset.st-group > legend"),
    ...document.querySelectorAll("#settings-content .st-body > .panel:not(:first-child) > h2"),
  ];
  nav.innerHTML = "";
  heads.forEach((hd, i) => {
    const sec = hd.closest("fieldset") || hd.closest(".panel");
    if (!sec.id) sec.id = "st-sec-" + i;
    const btn = document.createElement("button");
    btn.type = "button";
    if (hd.dataset.i18n) btn.dataset.i18n = hd.dataset.i18n;
    btn.textContent = hd.textContent.trim();
    btn.setAttribute("aria-controls", sec.id);
    btn.addEventListener("click", () => {
      nav.querySelectorAll("button").forEach((b) => b.removeAttribute("aria-current"));
      btn.setAttribute("aria-current", "true");
      if (typeof sec.scrollIntoView === "function") sec.scrollIntoView({ block: "start" });
      const first = sec.querySelector("input, select, textarea, button");
      if (first) first.focus({ preventScroll: true });
    });
    nav.appendChild(btn);
  });
}

function activateTab(tab) {
  const isDetail = tab === "detail";
  document.getElementById("detail").classList.toggle("wide", !isDetail); // Einstellungen breit, Details schmal
  const tabDetail = document.getElementById("tab-detail");
  const tabSettings = document.getElementById("tab-settings");
  tabDetail.classList.toggle("active", isDetail);
  tabDetail.setAttribute("aria-selected", String(isDetail));
  tabSettings.classList.toggle("active", !isDetail);
  tabSettings.setAttribute("aria-selected", String(!isDetail));
  document.getElementById("detail-content").hidden = !isDetail;
  document.getElementById("settings-content").hidden = isDetail;
  if (!isDetail) document.getElementById("settings-msg").textContent = ""; // F-15: alte Meldung weg beim Tabwechsel
}

function fillCategoryOptions() {
  const sel = document.getElementById("filter-category");
  const cur = sel.value;
  sel.innerHTML = `<option value="">${esc(t("filter.allCategories"))}</option>`;
  for (const c of categories) {
    const o = document.createElement("option");
    o.value = c;
    o.textContent = t("cat." + c);
    sel.appendChild(o);
  }
  sel.value = cur;
}

async function loadCategories() {
  try {
    categories = await apiJson("/api/categories");
  } catch {
    categories = Object.keys(CATEGORY_ICON_KEYS).filter((c) => !["Internet", "Gateway", "WLAN"].includes(c));
  }
  fillCategoryOptions();
  renderLegend();
}

function shouldAutoGroup(n) {
  return !localStorage.getItem("fox_groups") && n > 25;
}

function maybeAutoGroup() {
  if (shouldAutoGroup(devices.length)) {
    groupMode = "subnet";
    localStorage.setItem("fox_groups", "subnet");
    const chk = document.getElementById("chk-groups");
    if (chk) chk.checked = true;
  }
}

let loadSeq = 0;
let currentDetailMac = null;

function closeStaleDetail() {
  // F-6: ist das gezeigte Geraet nicht mehr in der Liste, Detailfenster schliessen (keine Geisterdaten)
  const aside = document.getElementById("detail");
  if (!aside || aside.hidden || !currentDetailMac) return;
  if (!devices.some((d) => d.mac === currentDetailMac)) hideSidebar();
}

async function loadDevices() {
  const seq = ++loadSeq;
  try {
    const data = await apiJson("/api/devices?" + currentFilters());
    if (seq !== loadSeq) return; // F-1: veraltete Antwort verwerfen (zuletzt gestellte gewinnt)
    devices = data;
    maybeAutoGroup();
    renderMap();
    renderTable();
    closeStaleDetail();
  } catch (e) {
    if (seq === loadSeq && e instanceof ApiError) showAlert(t("msg.rejected") + e.detail);
  }
}

async function loadMeta() {
  try {
    META = await apiJson("/api/meta");
  } catch {
    // F-4: Netzwerkfehler -> Offline-Banner (api()), META bleibt Default
  }
  document.getElementById("hdr-version").textContent = META.version ? "v" + META.version : "";
}

async function loadSites() {
  let data;
  try {
    data = await apiJson("/api/sites");
  } catch {
    return;
  }
  SITES = data.names || [];
  SITE_MAP = data.map || {};
  const sel = document.getElementById("filter-site");
  for (const name of SITES) {
    const o = document.createElement("option");
    o.value = name;
    o.textContent = name;
    sel.appendChild(o);
  }
}


function isIpLike(s) {
  return /^\d+\.\d+\.\d+\.\d+$/.test(s) || (s.includes(":") && !/^([0-9a-f]{2}:){5}[0-9a-f]{2}$/i.test(s) && !s.startsWith("ip:"));
}

// Vorgaenger eines Geraets als Knoten-ID. Reihenfolge: WLAN-Knoten, MAC, IP, Hostname eines bekannten
// Geraets; erst wenn kein Geraet passt, bleibt eine IP als virtueller Gateway-Knoten stehen (v1.5.4: vorher
// wurde eine IP sofort zurueckgegeben, die FRITZ!Box erschien dann doppelt als "Gateway").
// Netzknoten, an denen andere Geraete haengen koennen (Baum-Layout, Kinder-Liste, Zuordnung)
function isNetCategory(c) {
  return c === "Router" || c === "Switch" || c === "Repeater/AP";
}

// Begruendung der automatischen Einordnung (v1.6.0), z. B. "host:iphone" -> "Hostname „iphone“"
function reasonText(d) {
  if (d.category_override) return t("why.manual");
  const r = String(d.category_reason || "");
  if (!r) return "–";
  const i = r.indexOf(":");
  const kind = i < 0 ? r : r.slice(0, i);
  const val = i < 0 ? "" : r.slice(i + 1);
  if (kind === "mesh") return t(val === "master" ? "why.meshMaster" : "why.meshSlave");
  if (kind === "pve") return val === "vm" ? t("why.pveVm") : t("why.pveCt");
  const key = { gateway: "why.gateway", host: "why.host", vendor: "why.vendor", port: "why.port", svc: "why.svc", mdns: "why.model", mac: "why.randomMac" }[kind];
  return key ? t(key, { v: val }) : r;
}

// Anschluss laut FRITZ!Box-Mesh lesbar machen: "LAN:1" -> "LAN 1", "AP:5G:0" -> "5 GHz"
function portLabel(p) {
  const s = String(p || "").toUpperCase();
  const lan = s.match(/^LAN:(\d+)$/);
  if (lan) return "LAN " + lan[1];
  const band = s.match(/:(2|5|6)G(:|$)/);
  if (band) return (band[1] === "2" ? (LANG === "en" ? "2.4" : "2,4") : band[1]) + " GHz";
  return "";
}

function connectionText(d) {
  if (!d.connection) return "–";
  const port = portLabel(d.link_port);
  return d.connection.toUpperCase() + (port ? " · " + port : "");
}

function parentId(d) {
  const ct = d.connected_to || "";
  if (!ct) return null;
  if (ct.startsWith("wlan:")) return ct;
  if (devices.some((x) => x.mac === ct)) return ct;
  const byIp = devices.find((x) => x.ip && x.ip === ct);
  if (byIp) return byIp.mac;
  const lc = ct.toLowerCase();
  const byHost = devices.find((x) => x.hostname && x.hostname.toLowerCase() === lc);
  if (byHost) return byHost.mac;
  return isIpLike(ct) ? ct : null;
}

// W42 (Review-Runde 21, Punkt 3, Vorgabe Kai): Pods (k8s:) nur anzeigen - keine Eingabefelder,
// kein Loeschen, keine manuelle Zuordnung, in der Karte nicht verschiebbar.
function isPod(d) {
  return typeof (d && d.mac) === "string" && d.mac.startsWith("k8s:");
}

// Ziel der Internet-Kante: zuerst das Geraet mit der Gateway-IP, sonst den TR-064-Endpunkt
// (z. B. "fritz.box", kann auch mehrere kommasepariert sein) per IP / Hostname auf ein Geraet
// abbilden, sonst virtueller Gateway-Knoten ueber die Gateway-IP (bzw. Endpunkt-IP).
function routerTargetId() {
  // VPN-Knoten (vpn=1) duerfen nie das Ziel der Internet-Kante sein: Ein VPN-Client
  // kann zufaellig denselben Hostnamen wie der TR-064-Endpunkt tragen (z. B. fritz.box
  // auf einer VPN-Adresse wie .201+). Der echte Router haengt am Gateway bzw. an der
  // Endpunkt-IP; ohne Geraetetreffer landet die Kante am virtuellen Gateway-Knoten.
  const notVpn = (x) => !x.vpn;
  if (META.gateway) {
    const g = devices.find((x) => notVpn(x) && x.ip === META.gateway);
    if (g) return g.mac;
  }
  for (const epRaw of (META.wan_endpoint || "").split(",")) {
    const ep = epRaw.split(":")[0].trim().toLowerCase();
    if (!ep) continue;
    const byIp = devices.find((x) => notVpn(x) && x.ip && x.ip.toLowerCase() === ep);
    if (byIp) return byIp.mac;
    const byHost = devices.find((x) => notVpn(x) && (x.hostname || "").toLowerCase() === ep);
    if (byHost) return byHost.mac;
  }
  if (META.gateway) return META.gateway;
  const epIp = (META.wan_endpoint || "").split(",").map((s) => s.split(":")[0].trim()).find((s) => s && isIpLike(s));
  return epIp || null;
}

function buildElements() {
  // Ohne IP nur in der Tabelle, nicht auf der Karte (bis "Ohne IP ausblenden" deaktiviert wird)
  const list = hideNoIp === "1" ? devices.filter((d) => d.ip) : devices;
  const n = Math.max(1, list.length);
  const R = Math.max(220, 32 * Math.sqrt(n));
  const grouping = groupMode === "subnet";
  const groupKeyOf = (d) => d.subnet || "";
  const groupIdOf = (k) => "subnet:" + k;
  const nodes = [];
  const edges = [];
  const nodeIds = new Set();
  const addNode = (nd) => {
    nodes.push(nd);
    nodeIds.add(nd.data.id);
  };

  // Subnetz-Gruppen zu Beginn auf einem Raster positionieren, damit sie nicht übereinander liegen
  const groupPos = {};
  if (grouping) {
    const keys = [...new Set(list.map(groupKeyOf).filter(Boolean))];
    const cols = Math.max(1, Math.ceil(Math.sqrt(keys.length)));
    const G = 460;
    const labelOf = (k) => k + (SITE_MAP[k] ? " · " + SITE_MAP[k] : "");
    keys.forEach((k, gi) => {
      const gx = (gi % cols) * G;
      const gy = Math.floor(gi / cols) * G;
      const gid = groupIdOf(k);
      groupPos[gid] = { x: gx, y: gy };
      addNode({
        data: {
          id: gid,
          label: labelOf(k) + "  (" + list.filter((d) => groupKeyOf(d) === k).length + ")",
          subnet: true, // Markierung "Gruppenrahmen" (Raum-Gruppen eingeschlossen)
          virtual: true,
          status: "online",
        },
        position: { x: gx, y: gy },
      });
    });
  }

  const groupIdx = {};
  // F-7: Kinderzahlen einmal je Render berechnen statt devices.some() pro Knoten (kubisch bei 1000 Geraeten)
  const kidCounts = {};
  for (const d of devices) {
    const p = parentId(d);
    if (p) kidCounts[p] = (kidCounts[p] || 0) + 1;
  }
  list.forEach((d, i) => {
    if (isHiddenByCollapse(d.mac)) return;
    let x = d.x;
    let y = d.y;
    if (typeof x !== "number" || typeof y !== "number") {
      const gk = grouping ? groupKeyOf(d) : null;
      const gp = gk !== null ? groupPos[groupIdOf(gk)] : null;
      if (gp) {
        // Kinder ohne gespeicherte Position ringförmig um das Gruppenzentrum (überlappt nicht mit anderen Gruppen)
        const cnt = list.filter((x) => groupKeyOf(x) === gk).length;
        const k = (groupIdx[gk] = (groupIdx[gk] || 0) + 1);
        const rr = 80 + 13 * Math.sqrt(Math.max(1, cnt));
        const a2 = (k / Math.max(1, cnt)) * Math.PI * 2;
        x = gp.x + Math.cos(a2) * rr;
        y = gp.y + Math.sin(a2) * rr;
      } else {
        const a = (i / n) * Math.PI * 2;
        x = Math.cos(a) * R;
        y = Math.sin(a) * R;
      }
    }
    const kids = kidCounts[d.mac] || 0;
    const fullName = d.hostname || d.ip || d.mac;
    // Zwei Zeilen wie im Soll-Entwurf: Name, darunter "IP · Kategorie" (+N eingeklappt, offline als Text)
    const second = [d.ip && d.ip !== fullName ? d.ip : "", t("cat." + d.category)].filter(Boolean).join(" · ") +
      (collapsed.has(d.mac) && kids ? ` (+${kids})` : "") + (d.status === "offline" ? " · " + t("map.offline") : "") + (d.vpn ? " · " + t("vpn.badge") : "");
    const hub = isNetCategory(d.category);
    const nd = {
      data: {
        id: d.mac,
        label: shortName(fullName) + "\n" + second,
        fullName,
        category: d.category,
        status: d.status,
        icon: iconKeyFor(d.category, d.category_reason, d.hostname),
        size: hub ? HUB_SIZE : NODE_SIZE,
        root: !!META.gateway && d.ip === META.gateway,
        ports: d.port_count || 0,
        hub,
        name: (d.hostname || d.ip || d.mac).toLowerCase(),
        subnetKey: d.subnet || "",
        vpn: d.vpn ? 1 : 0,
      },
      position: { x, y },
    };
    if (isPod(d)) nd.grabbable = false; // W42: Pods in der Karte nicht verschiebbar
    if (grouping) {
      const gid = groupIdOf(groupKeyOf(d));
      if (groupPos[gid]) nd.data.parent = gid;
    }
    addNode(nd);
  });

  if (META.gateway || META.wan_ip || META.wan_endpoint) {
    addNode({
      data: {
        id: "internet",
        label: t("internet.node") + (META.wan_ip ? "\nWAN " + META.wan_ip : ""),
        fullName: t("internet.node"),
        category: "Internet",
        status: META.wan_status && META.wan_status.toLowerCase() !== "connected" ? "offline" : "online",
        icon: "globe",
        size: NODE_SIZE,
        virtual: true,
        hub: true,
      },
      position: { x: -R * 1.6, y: 0 },
    });
  }

  for (const d of list) {
    if (!nodeIds.has(d.mac)) continue;
    const p = parentId(d);
    if (!p || p === d.mac) continue;
    // Kanten zeigen vom Vorgaenger zum Geraet (Eltern -> Kind), damit das Baum-Layout oben beginnt.
    // Auch bei Subnetz-Gruppierung bleiben die Kanten zwischen Geraeten erhalten; der Rahmen ist nur Hintergrund.
    const pd = devices.find((x) => x.mac === p);
    const siteA = pd && pd.subnet ? SITE_MAP[pd.subnet] || pd.subnet : "";
    const siteB = d.subnet ? SITE_MAP[d.subnet] || d.subnet : "";
    // Kanten zwischen Standorten (z. B. VPN) schwächer zeichnen
    const cross = !!(siteA && siteB && siteA !== siteB);
    edges.push({ data: { id: "e:" + p + ">" + d.mac, source: p, target: d.mac, conn: d.connection || "", cross } });
  }

  const wlanIds = [...new Set(list.filter((d) => (d.connected_to || "").startsWith("wlan:")).map((d) => d.connected_to))];
  for (const w of wlanIds) {
    addNode({ data: { id: w, label: t("wlan.node"), fullName: t("wlan.node"), category: "WLAN", status: "online", icon: "wifi", size: NODE_SIZE, virtual: true, hub: true } });
    const gw = list.find((x) => x.ip === w.slice(5));
    edges.push({ data: { id: "e:" + w, source: gw ? gw.mac : w.slice(5), target: w, conn: "wlan" } });
  }
  const rt = routerTargetId();
  if (rt) {
    edges.push({ data: { id: "e:internet", source: "internet", target: rt, wan: true } });
  }
  for (const e of edges) {
    for (const end of [e.data.source, e.data.target]) {
      if (nodeIds.has(end)) continue;
      if (!isIpLike(end)) continue;
      addNode({
        data: {
          id: end,
          label: t("gw.node", { ip: end }),
          fullName: t("gw.node", { ip: end }),
          category: "Gateway",
          status: "online",
          icon: "router",
          size: HUB_SIZE,
          root: end === META.gateway,
          virtual: true,
          hub: true,
        },
      });
    }
  }
  // Kanten zu Knoten, die nicht angezeigt werden (z. B. offline ausgeblendet oder eingeklappt), entfallen.
  return [...nodes, ...edges.filter((e) => nodeIds.has(e.data.source) && nodeIds.has(e.data.target))];
}

let spotlightNode = null;

function applySpotlight(node) {
  const nhood = node.closedNeighborhood();
  cy.elements().removeClass("spot dim");
  nhood.addClass("spot");
  cy.elements().not(nhood).addClass("dim");
  cy.fit(nhood, 60);
}

function clearSpotlight() {
  spotlightNode = null;
  if (!cy) return;
  cy.elements().removeClass("spot dim");
  cy.fit(undefined, 40);
}

function updateZoomLabels() {
  if (!cy) return;
  const showAll = cy.zoom() >= 0.85;
  const label = showAll ? "data(label)" : (ele) => (ele.data("hub") ? ele.data("label") : "");
  cy.style().selector("node").style("label", label).update();
}

// Bewegung nur, wenn erwünscht (prefers-reduced-motion), und nur für Zustandswechsel, nicht beim Aufbau.
function motionMs() {
  const reduce = typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  return reduce ? "0ms" : "150ms";
}

function mapStyle(theme) {
  const P = mapPalette(theme);
  const tr = { "transition-property": "border-width, border-color, opacity, line-color, width", "transition-duration": motionMs(), "transition-timing-function": "ease-out" };
  return [
    {
      selector: "node",
      style: {
        label: "data(label)", "font-size": 11, "line-height": 1.35, "text-wrap": "wrap", "text-max-width": "160px",
        "text-valign": "bottom", "text-halign": "center", "text-margin-y": 5, color: P.text,
        "text-outline-color": P.bg, "text-outline-width": 2, "min-zoomed-font-size": 6,
        // Redesign Etappe 3: Kacheln (abgerundete Rechtecke) statt Kreise, Beschriftung in Inter (selbst gehostet)
        "font-family": "Inter, system-ui, sans-serif", "font-weight": 500,
        width: "data(size)", height: "data(size)", shape: "round-rectangle", "corner-radius": 10,
        "background-color": P.body, "border-width": 1.5, "border-color": P.border,
        "background-image": (ele) => iconUri(ele.data("icon") || "unknown", P.icon),
        "background-width": "55%", "background-height": "55%", "background-clip": "none", "background-image-containment": "inside",
        ...tr,
      },
    },
    {
      selector: "node[subnet]",
      style: {
        "background-color": P.frame, "background-opacity": 0.06, "background-image": "none", "border-width": 1.5, "border-style": "dashed",
        "border-color": P.frame, "border-opacity": 0.55, shape: "round-rectangle", label: "data(label)", "text-valign": "top",
        "text-margin-y": -8, "font-size": 12, "font-weight": 600, color: P.frameText, "text-outline-width": 0, padding: 22,
      },
    },
    // Gateway: Ring in Fuchs-Orange (wie --primary), gestrichelter Aussenring bleibt als zweites, farbunabhaengiges Merkmal
    { selector: "node[?root]", style: { "border-width": 3, "border-color": P.root, "outline-width": 1.5, "outline-style": "dashed", "outline-color": P.root, "outline-opacity": 0.8, "outline-offset": 4 } },
    { selector: "node[category='Repeater/AP']", style: { "border-color": P.repeater } },
    // Offline: nur der Körper wird abgeblendet und gestrichelt, die Beschriftung bleibt lesbar (>= 4,5:1) und nennt "offline"
    { selector: "node[status='offline']", style: { "background-opacity": 0.45, "background-image-opacity": 0.6, "border-style": "dashed", color: P.textOff } },
    // VPN-Client (z. B. FRITZ!Box IPSec/WireGuard): auffaelliger gestrichelter Rand
    { selector: "node[vpn = 1]", style: { "border-style": "dashed", "border-width": 2.5, "border-color": P.vpn } }, // F-11: >= 3:1 in beiden Themes
    // Auswahl: Akzentrand plus weiche Unterlage, damit das gewaehlte Geraet auch ohne Farbsehen am breiteren Rand erkennbar ist
    { selector: "node:selected", style: { "border-width": 3, "border-color": P.sel, "underlay-color": P.sel, "underlay-opacity": 0.22, "underlay-padding": 6, "underlay-shape": "round-rectangle" } },
    { selector: "node.hl", style: { "border-width": 4, "border-color": P.hl } },
    { selector: "node.spot", style: { "border-width": 5, "border-color": P.hl } },
    { selector: "edge", style: { "line-color": P.edge, width: 1.5, opacity: 0.8, "curve-style": "straight", ...tr } },
    // Gestufte Fuehrung (hierarchische Layouts): senkrecht aus dem Elterngeraet, 60 px darunter (unter der Beschriftung)
    // gebuendelt waagerecht, dann mit runder Ecke senkrecht ins Kind
    { selector: "edge[?flow]", style: { "curve-style": "round-taxi", "taxi-direction": "vertical", "taxi-turn": 60, "taxi-turn-min-distance": 8, "taxi-radius": 14 } },
    { selector: "edge[conn='wlan']", style: { "line-style": "dashed", "line-dash-pattern": [5, 4] } },
    { selector: "edge[conn='plc']", style: { "line-style": "dotted" } },
    { selector: "edge[?cross]", style: { opacity: 0.35 } },
    { selector: "edge[?wan]", style: { width: 2, opacity: 0.8 } },
    { selector: "edge.hl", style: { "line-color": P.hl, width: 3, opacity: 1 } },
    { selector: "edge.spot", style: { "line-color": P.hl, width: 3.5, opacity: 1 } },
    { selector: ".dim", style: { opacity: 0.12 } },
  ];
}

// Legende (unten links, einklappbar): Symbole mit Kategorienamen und Linienarten als Textalternative zur Karte
function renderLegend() {
  const box = document.getElementById("legend-list");
  if (!box) return;
  const P = mapPalette();
  const cats = [...new Set([...(categories && categories.length ? categories : Object.keys(CATEGORY_ICON_KEYS)), "Internet"])]
    .filter((c) => CATEGORY_ICON_KEYS[c]);
  const line = (dash) => `<svg width="28" height="10" aria-hidden="true" focusable="false"><line x1="1" y1="5" x2="27" y2="5" stroke="${P.edge}" stroke-width="2"${dash ? ` stroke-dasharray="${dash}"` : ""} stroke-linecap="round"/></svg>`;
  const ring = `<svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" focusable="false"><circle cx="14" cy="14" r="8" fill="${P.body}" stroke="${P.root}" stroke-width="3"/><circle cx="14" cy="14" r="12" fill="none" stroke="${P.root}" stroke-width="1.5" stroke-dasharray="3 2"/></svg>`;
  const off = `<svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" focusable="false"><circle cx="14" cy="14" r="10" fill="${P.body}" fill-opacity="0.45" stroke="${P.border}" stroke-width="1.5" stroke-dasharray="3 2"/></svg>`;
  box.innerHTML =
    cats.map((c) => `<li><img src="${iconUri(CATEGORY_ICON_KEYS[c], P.icon)}" alt="" width="18" height="18"><span>${esc(c === "Internet" ? t("internet.node") : t("cat." + c))}</span></li>`).join("") +
    `<li>${ring}<span>${esc(t("legend.gateway"))}</span></li>` +
    `<li>${off}<span>${esc(t("legend.offline"))}</span></li>` +
    `<li>${line("")}<span>LAN</span></li>` +
    `<li>${line("5 4")}<span>WLAN</span></li>` +
    `<li>${line("1 4")}<span>${esc(t("legend.plc"))}</span></li>` +
    `<li>${line("").replace('stroke-width="2"', 'stroke-width="2" stroke-opacity="0.35"')}<span>${esc(t("legend.cross"))}</span></li>`;
}

function bindLegend() {
  const det = document.getElementById("map-legend");
  if (!det) return;
  det.open = localStorage.getItem("fox_legend") === "1";
  det.addEventListener("toggle", () => localStorage.setItem("fox_legend", det.open ? "1" : "0"));
}

function renderMap() {
  const container = document.getElementById("map");
  spotlightNode = null;
  if (!cy) {
    cy = cytoscape({
      container,
      style: mapStyle(),
      wheelSensitivity: 0.2,
    });
    cy.on("tap", "node", (e) => {
      if (e.target.data("virtual")) {
        if (e.target.data("id") === "internet") showRouterDetail(); // W12: Router-Detail (TR-064)
        return;
      }
      const id = e.target.data("id");
      if (spotlightNode === id) clearSpotlight();
      else {
        spotlightNode = id;
        applySpotlight(e.target);
      }
      showDetail(id);
    });
    cy.on("tap", (e) => { if (e.target === cy) clearSpotlight(); });
    cy.on("dragfree", "node", (e) => {
      if (EMBED || e.target.data("virtual") || String(e.target.data("id")).startsWith("k8s:")) return;
      const p = e.target.position();
      apiJson("/api/device/" + e.target.data("id"), { method: "PATCH", body: JSON.stringify({ x: p.x, y: p.y }) }).catch((err) =>
        showAlert(t("msg.rejected") + (err.detail || err.message))
      );
    });
    cy.on("zoom", updateZoomLabels);
    // Redesign Etappe 3: Canvas-Text nutzt Inter erst, wenn die Schrift geladen ist -> einmal neu zeichnen
    if (document.fonts && typeof document.fonts.load === "function") {
      document.fonts.load('500 11px "Inter"').then(() => { if (cy) cy.style().update(); }).catch(() => {});
    }
    // Voller Name als Tooltip (Beschriftung wird ab 20 Zeichen gekürzt)
    cy.on("mouseover", "node", (e) => { container.title = e.target.data("fullName") || ""; });
    cy.on("mouseout", "node", () => { container.title = ""; });
    updateZoomLabels();
  }
  cy.elements().remove();
  lastElements = buildElements();
  const flow = isFlowLayout(currentLayout());
  for (const el of lastElements) if (el.data && el.data.source) el.data.flow = flow;
  cy.add(lastElements);
  applyLayout(); // F-6: fit nur beim ersten Rendern/bei Layoutwechsel (innen in applyLayout)
}

let detailSeq = 0;

async function showDetail(mac) {
  const seq = ++detailSeq;
  let d;
  try {
    d = await apiJson("/api/device/" + mac);
  } catch (e) {
    if (seq === detailSeq) showAlert(t("msg.rejected") + (e.detail || e.message));
    return;
  }
  if (seq !== detailSeq) return; // F-1: veraltete Detail-Antwort verwerfen
  currentDetailMac = mac;
  cy.nodes().removeClass("hl");
  cy.edges().removeClass("hl");
  const isNet = isNetCategory(d.category);
  const children = isNet ? devices.filter((x) => parentId(x) === mac) : [];
  for (const c of children) {
    cy.getElementById(c.mac).addClass("hl");
    cy.edges().filter((e) => e.data("target") === c.mac).addClass("hl");
  }
  const el = document.getElementById("detail-content");
  const hostLinks = webLinks(d).map((l) => `<a href="${esc(safeUrl(l.url))}" target="_blank" rel="noopener noreferrer" class="ext-link">${esc(l.label)}</a>`).join(", ");
  // Redesign Etappe 3 (Kai, 2026-12-04): Kopf mit Name, Status-Badge, Kategorie und Herkunft; Angaben in drei
  // Gruppen (Netz, Geraet, Zeit). Adressen in Monospace. Alles weiter per esc() - kein HTML aus Netzdaten.
  const mono = (v) => `<span class="mono">${esc(v)}</span>`;
  const wlanRows = (() => {
    const w = typeof d.wlan === "string" ? (() => { try { return JSON.parse(d.wlan || "{}"); } catch { return {}; } })() : d.wlan || {};
    const extra = [];
    if (w.standard || w.band) extra.push([t("d.wlanStd"), esc([w.standard, w.band].filter(Boolean).join(" · "))]);
    // Review Runde 4: AVM X_AVM-DE_SignalStrength ist eine Qualitaet 0..100 (Kais Repeater: 91 bei -45 dBm
    // in der FRITZ!Box-Oberflaeche) -> "%"; nur negative Werte (altes Format) sind dBm. X_AVM-DE_Speed in Mbit/s
    if (w.signal) extra.push([t("d.wlanSignal"), esc(Number(w.signal) < 0 ? String(w.signal) + " dBm" : String(w.signal) + " %")]);
    if (w.rate_down || w.rate_up) extra.push([t("d.wlanRate"), esc(fmtRate(w.rate_down) + " ↓ / " + fmtRate(w.rate_up) + " ↑")]);
    else if (w.speed) extra.push([t("d.wlanRate"), esc(String(w.speed) + " Mbit/s")]);
    return extra;
  })();
  const mesh = typeof d.mesh === "string" ? (() => { try { return JSON.parse(d.mesh || "{}"); } catch { return {}; } })() : d.mesh || {};
  const meshNode = mesh.node || {};
  const meshLink = mesh.link || {};
  const hasMeshData = Object.keys(meshNode).length > 0 || Object.keys(meshLink).length > 0;
  const meshCurrentLabel = d.status === "online" ? t("d.meshRateCurrent") : t("d.meshRateLastKnown");
  const meshRatePair = (rx, tx) => Number(rx) || Number(tx) ? fmtRate((Number(rx) || 0) * 1000) + " ↓ / " + fmtRate((Number(tx) || 0) * 1000) + " ↑" : "";
  const meshRows = [];
  if (meshLink.port || meshLink.peer_port || meshLink.conn) {
    meshRows.push([t("d.meshLink"), esc([String(meshLink.conn || "").toUpperCase(), meshLink.port, meshLink.peer_port].filter(Boolean).join(" · "))]);
  }
  const meshCurrent = meshRatePair(meshLink.cur_rx_kbps, meshLink.cur_tx_kbps);
  const meshMaximum = meshRatePair(meshLink.max_rx_kbps, meshLink.max_tx_kbps);
  if (meshCurrent) meshRows.push([meshCurrentLabel, esc(meshCurrent)]);
  if (meshMaximum) meshRows.push([t("d.meshRateMax"), esc(meshMaximum)]);
  const meshSignals = [["RX", meshLink.rx_dbm], ["TX", meshLink.tx_dbm]].filter(([, v]) => v !== undefined && v !== null && v !== "").map(([k, v]) => k + " " + v + " dBm");
  if (meshSignals.length) meshRows.push([t("d.meshSignal"), esc(meshSignals.join(" · "))]);
  if (meshLink.wifi_standard || meshLink.band) meshRows.push([t("d.meshWifi"), esc([meshLink.wifi_standard, meshLink.band].filter(Boolean).join(" · "))]);
  const meshUplinks = Array.isArray(meshLink.uplinks) ? meshLink.uplinks : [];
  if (meshUplinks.length) {
    const items = meshUplinks.map((u) => {
      const state = String(u.state || "").toUpperCase();
      const stateText = state === "CONNECTED" ? t("d.meshConnected") : state === "DISCONNECTED" ? t("d.meshDisconnected") : t("d.meshStateUnknown");
      const rates = [
        [meshCurrentLabel, meshRatePair(u.cur_rx_kbps, u.cur_tx_kbps)],
        [t("d.meshRateMax"), meshRatePair(u.max_rx_kbps, u.max_tx_kbps)],
      ].filter(([, value]) => value).map(([label, value]) => `${label}: ${value}`).join(" | ");
      return [stateText, String(u.conn || "").toUpperCase(), u.port, u.band, rates].filter(Boolean).join(" · ");
    });
    meshRows.push([t("d.meshUplinks"), `<div>${items.map((item) => `<div>${esc(item)}</div>`).join("")}</div>`]);
  }
  if (hasMeshData && d.mesh_updated_at) meshRows.push([t("d.meshDataTimestamp"), esc(fmtTs(d.mesh_updated_at))]);
  const meshNodeRows = [["model", "router.model"], ["manufacturer", "router.manufacturer"], ["firmware", "router.sw"]]
    .filter(([key]) => meshNode[key]).map(([key, label]) => [t(label), esc(meshNode[key])]);
  const sections = [
    [t("d.sec.net"), [
      ["IP", !d.ip && d.ip_hint ? `<span class="muted">${esc(t("ipHint." + d.ip_hint))}</span>` : mono(d.ip)], ["IPv6", ip6Cell(d)],
      [t("d.mac"), (d.mac || "").startsWith("ip:") ? esc(t("d.macUnknown")) : mono(d.mac)], [t("d.subnet"), mono(d.subnet)],
      [t("d.connection"), esc(connectionText(d))], [t("d.connected"), (() => {
        const to = d.layout.connected_to;
        if (!to) return esc(t("d.auto"));
        const par = devices.find((x) => x.mac === to);
        return par && (par.hostname || par.ip) ? `${esc(par.hostname || par.ip)} (${mono(to)})` : mono(to);
      })()],
      ...wlanRows, ...meshRows, [t("d.vpn"), d.vpn ? t("d.yes") : "–"],
    ]],
    [t("d.sec.device"), [
      [t("d.hostname"), esc(d.hostname || d.ip || "") + (hostLinks ? ` (${hostLinks})` : "")], [t("d.vendor"), esc(d.vendor)],
      ...meshNodeRows,
      [t("d.site"), esc(d.site || "–")], [t("d.room"), esc(d.room || "–")], [t("d.source"), esc(d.source)], [t("d.note"), esc(d.note)],
    ]],
    [t("d.sec.time"), [[t("d.firstSeen"), esc(fmtTs(d.first_seen))], [t("d.lastSeen"), esc(fmtTs(d.last_seen))]]],
  ];
  const online = d.status === "online";
  let html = `<div class="det-head"><h2>${esc(d.hostname || d.ip)}</h2><p class="det-sub">` +
    `<span class="badge ${online ? "badge-on" : "badge-off"}">${esc(t("d.status"))}: ${esc(d.status)}</span> ` +
    `<span>${esc(t("cat." + d.category))}</span><span class="muted"> · ${esc(t("d.reason"))}: ${esc(reasonText(d))}</span></p></div>`;
  for (const [title, rows] of sections) {
    html += `<h3 class="det-sec">${esc(title)}</h3><table class="det-table">` +
      rows.map(([k, v]) => `<tr><th scope="row">${esc(k)}</th><td>${v ?? ""}</td></tr>`).join("") + "</table>";
  }
  // W20: Scan-Ports heissen "Offene Ports (lokal)"; beim Router-Geraet kommen die TR-064-Port-Forwards
  // als "Offene Ports (Internet)" dazu (aus router_detail, nur mit Sitzung verfuegbar)
  html += `<h3>${t("d.ports", { n: d.ports.length })}</h3><div class="chips">` + (d.ports.map((p) => `<span>${esc(p.port)}${p.service ? " " + esc(p.service) : ""}</span>`).join("") || "–") + "</div>";
  // Experimentell: Freigaben, die im Router auf dieses Geraet zeigen (Zuordnung ueber MAC, sonst IPv4)
  const own = (f) => (f.mac && d.mac ? f.mac === String(d.mac).toLowerCase() : !!f.ip && f.ip === d.ip);
  const myFlags = webDeviceFlags().filter(own);
  // W29: Ports auf der stabilen globalen IPv6-Adresse, abgeglichen mit den IPv6-Freigaben des Routers
  const g6 = ip6List(d).find((a) => ip6Kind(a) === "global");
  const p6 = Array.isArray(d.ports6) ? d.ports6 : [];
  const open6 = g6 ? new Set(p6.map((p) => Number(p.port))) : null;
  if (g6) {
    const fwd6 = webForwards().filter((f) => own(f) && f.family === "ipv6" && f.enabled !== false).map((f) => portRange(f.int || f.ext));
    const isFwd = (port) => fwd6.some((r) => r && port >= r[0] && port <= r[1]);
    const allOpen = myFlags.some((f) => f.exposed_ipv6 || f.fw_open_for_prefix);
    // W29: eigener Abstand (Standard 6 h) - Zeitpunkt der letzten Pruefung zeigen, damit klar ist, wie aktuell es ist
    const checked = d.ports6_ts ? t("ip6.checked", { ts: fmtTs(d.ports6_ts) }) : t("ip6.notChecked");
    html += `<h3>${t("d.ports6", { n: p6.length })}</h3><p class="muted">${esc(checked)}</p>` +
      (allOpen ? `<p class="fw-warn" role="note">${esc(t("ip6.allOpen"))}</p>` : "") +
      `<div class="chips">` + (p6.map((p) => {
        const f = isFwd(Number(p.port));
        return `<span${f ? ' class="chip-fwd"' : ""}>${esc(p.port)}${p.service ? " " + esc(p.service) : ""}${f ? " · " + esc(t("ip6.fwd")) : ""}</span>`;
      }).join("") || "–") + "</div>";
  }
  const pf = META.router_detail && Array.isArray(META.router_detail.port_forwards) ? META.router_detail.port_forwards.filter((p) => p.enabled) : [];
  const webOn = groupForwards(webForwards().filter((f) => f.enabled));
  if (d.ip && d.ip === META.gateway && (pf.length || webOn.length)) {
    // W22 (Kai): Tabelle statt Chips - konsistent zum Port-Forward-Panel am Internet-Knoten.
    // W23 (Review Runde 14): eigene Klasse pf-table (kein word-break mitten im Wert), Familie in die
    // Beschreibung (nicht in die Port-Zelle), Intern immer "Client:Port" ohne Pfeil, Spalte "Aktiv"
    // weg (Ueberschrift zaehlt nur aktive Eintraege).
    const rows = pf.map((p) => ({
      desc: p.desc || "",
      ext: String(p.ext_port || ""),
      proto: String(p.proto || ""),
      int: [p.int_client, p.int_port].filter(Boolean).join(":"),
      enabled: p.enabled,
    }));
    for (const g of webOn) {
      rows.push({
        desc: [g.app || "", g.source === "upnp" ? "UPnP" : "", g.fam || ""].filter(Boolean).join(" · "),
        ext: String(g.ext || ""),
        proto: String(g.proto || ""),
        int: (g.device || g.ip || "") + (g.int ? ":" + g.int : ""),
        enabled: g.enabled,
      });
    }
    html += `<h3>${t("d.portsInternet", { n: rows.length })}</h3>` + pfTable(rows);
  }
  const mine = groupForwards(webForwards().filter(own));
  if (mine.length || myFlags.length) {
    html += `<h3>${t("d.routerForwards", { n: mine.filter((g) => g.enabled).length })}</h3>` + fwdFlagNotes(myFlags) +
      (mine.length ? pfTable(webRows(mine, open6)) : `<p class="muted">–</p>`);
  }
  if (children.length) {
    html += `<h3>${t("d.children", { n: children.length })}</h3><ul>` + children.map((c) => `<li><button type="button" class="dev-link" data-mac="${esc(c.mac)}">${esc(c.hostname || c.ip)}</button> (${esc(t("cat." + c.category))})</li>`).join("") + "</ul>";
  }
  if (!EMBED && !isPod(d)) {
    html += `<h3>${t("d.edit")}</h3><div class="edit-row"><select id="ed-cat" aria-label="${esc(t("d.category"))}">` + categories.map((c) => `<option value="${esc(c)}"${c === d.category ? " selected" : ""}>${esc(t("cat." + c))}</option>`).join("") + `</select><input id="ed-note" type="text" placeholder="${esc(t("cols.note"))}" value="${esc(d.note)}" aria-label="${esc(t("cols.note"))}"><input id="ed-room" type="text" maxlength="64" placeholder="${esc(t("det.roomPh"))}" value="${esc(d.room || "")}" aria-label="${esc(t("d.room"))}"><button id="ed-save">${t("btn.save")}</button></div>`;
    const parents = devices.filter((x) => isNetCategory(x.category));
    const cur = d.layout.connected_to || "";
    html += `<h3>${t("d.connected")}</h3><div class="edit-row"><select id="ed-parent" aria-label="${esc(t("d.connected"))}"><option value="">${t("d.auto")}</option>` + parents.map((x) => `<option value="${esc(x.mac)}"${cur === x.mac ? " selected" : ""}>${esc(x.hostname || x.ip)} (${esc(x.ip)})</option>`).join("") + `</select><button id="ed-parent-save">${t("btn.set")}</button></div>`;
    if (isNet) {
      const kids = childCount(mac);
      html += `<div class="edit-row"><button id="ed-collapse">${collapsed.has(mac) ? t("collapse.show", { n: kids }) : t("collapse.hide", { n: kids })}</button></div>`;
    }
  }
  html += `<h3>${t("d.history")}</h3><ul>` + d.history.slice(0, 20).map((h) => `<li>${esc(fmtTs(h.ts))} – ${esc(h.status)}</li>`).join("") + "</ul>";
  html += `<h3>${t("d.events")}</h3><ul>` + d.events.map((e) => `<li>${esc(fmtTs(e.ts))} – ${esc(e.type)}${e.detail ? " " + esc(e.detail) : ""}</li>`).join("") + "</ul>";
  // Endgültige Aktion bewusst am Ende des Panels, getrennt von den Bearbeiten-Funktionen
  if (!EMBED && !isPod(d)) {
    html += `<h3>${t("d.deleteTitle")}</h3><p class="muted" id="ed-delete-hint">${t("d.deleteHint")}</p><div class="edit-row"><button id="ed-delete" class="danger" aria-describedby="ed-delete-hint">${t("btn.deleteDevice")}</button></div>`;
  }
  el.innerHTML = html;
  el.querySelectorAll(".dev-link").forEach((n) => n.addEventListener("click", () => showDetail(n.dataset.mac)));
  const save = document.getElementById("ed-save");
  if (save) {
    save.addEventListener("click", async () => {
      try {
        await apiJson("/api/device/" + mac, { method: "PATCH", body: JSON.stringify({ category: document.getElementById("ed-cat").value, note: document.getElementById("ed-note").value, room: document.getElementById("ed-room").value }) });
        hideAlert();
        await loadDevices();
        showDetail(mac);
      } catch (e) {
        // F-3/SF-6: Fehler sichtbar melden, Eingabe bleibt stehen, kein Reload
        showAlert(t("msg.rejected") + (e.detail || e.message));
      }
    });
  }
  const psave = document.getElementById("ed-parent-save");
  if (psave) {
    psave.addEventListener("click", async () => {
      try {
        await apiJson("/api/device/" + mac, { method: "PATCH", body: JSON.stringify({ connected_to: document.getElementById("ed-parent").value }) });
        hideAlert();
        await loadDevices();
        showDetail(mac);
      } catch (e) {
        showAlert(t("msg.rejected") + (e.detail || e.message));
      }
    });
  }
  const delBtn = document.getElementById("ed-delete");
  if (delBtn) {
    delBtn.addEventListener("click", async () => {
      if (!confirm(t("d.deleteConfirm", { name: d.hostname || d.ip || mac }))) return;
      try {
        await apiJson("/api/device/" + mac, { method: "DELETE" });
        hideSidebar();
        await loadDevices();
        document.getElementById("main")?.focus();
      } catch (e) {
        showAlert(t("msg.rejected") + (e.detail || e.message));
      }
    });
  }
  const collapseBtn = document.getElementById("ed-collapse");
  if (collapseBtn) {
    collapseBtn.addEventListener("click", async () => {
      toggleCollapse(mac);
      await loadDevices();
      showDetail(mac);
    });
  }
  showSidebar("detail");
}

function fmtRate(bps) {
  const v = Number(bps) || 0;
  if (v >= 1e6) return (v / 1e6).toFixed(1) + " Mbit/s";
  if (v >= 1e3) return Math.round(v / 1e3) + " kbit/s";
  return v + " bit/s";
}

// Experimentell (Kai 2026-12-10): Portfreigaben aus der FRITZ!Box-Oberflaeche (router_detail.web_forwards,
// nur mit Sitzung). Gleiche Freigabe fuer IPv4 und IPv6 wird zu einem Eintrag "IPv4 + IPv6" zusammengefasst.
function webForwards() {
  const rd = META.router_detail || {};
  return Array.isArray(rd.web_forwards) ? rd.web_forwards : [];
}
function webDeviceFlags() {
  const rd = META.router_detail || {};
  return Array.isArray(rd.web_devices) ? rd.web_devices : [];
}
function groupForwards(list) {
  const groups = new Map();
  for (const f of list) {
    const key = [f.mac || f.device, f.app, f.proto, f.ext, f.int, f.enabled, f.source].join("|");
    if (!groups.has(key)) groups.set(key, { ...f, families: new Set() });
    if (f.family) groups.get(key).families.add(f.family);
  }
  return [...groups.values()].map((g) => ({ ...g, fam: ["ipv4", "ipv6"].filter((x) => g.families.has(x)).map((x) => (x === "ipv4" ? "IPv4" : "IPv6")).join(" + ") }));
}
// W28: Web-Freigaben als pf-table-Zeilen (einheitlich mit TR-064-Forwards) statt Chips
// W29: open6 = Set der per IPv6 offenen Ports des Geraets (null = nicht geprueft); IPv6-Freigaben bekommen
// dann den Vermerk "antwortet per IPv6" bzw. "keine Antwort per IPv6".
function webRows(groups, open6 = null) {
  const v6Note = (g) => {
    if (!open6 || !g.families || !g.families.has("ipv6")) return "";
    const r = portRange(g.int || g.ext);
    const hit = r && [...open6].some((p) => p >= r[0] && p <= r[1]);
    return t(hit ? "ip6.answers" : "ip6.noAnswer");
  };
  return groups.map((g) => ({
    desc: [g.app || "", g.source === "upnp" ? "UPnP" : "", g.fam || "", v6Note(g)].filter(Boolean).join(" · "),
    ext: String(g.ext || ""),
    proto: String(g.proto || ""),
    int: (g.device || g.ip || "") + (g.int ? ":" + g.int : ""),
    enabled: g.enabled,
  }));
}
// W29: Portangabe der Freigaben ("443", "8000-8010", "8000 - 8010") als [von, bis]; ungueltig -> null
function portRange(v) {
  const m = String(v ?? "").match(/^\s*(\d+)\s*(?:-\s*(\d+))?\s*$/);
  if (!m) return null;
  const lo = Number(m[1]);
  return [lo, m[2] ? Number(m[2]) : lo];
}
// W29: stabile IPv6-Adressen (Liste in der Detail-API, JSON-Text in der Geraeteliste)
// (Rueckfall auf ip6, wenn die Liste fehlt - Daten aus der Zeit vor W29 bzw. Altpfad ohne Liste)
function ip6List(d) {
  const v = d && d.ip6_addrs;
  let list = [];
  if (Array.isArray(v)) list = v.map(String);
  else {
    try {
      const a = JSON.parse(v || "[]");
      list = Array.isArray(a) ? a.map(String) : [];
    } catch {
      list = [];
    }
  }
  return list.length || !d || !d.ip6 ? list : [String(d.ip6)];
}
function ip6Kind(a) {
  const s = String(a).toLowerCase();
  if (/^f[cd][0-9a-f]{0,2}:/.test(s)) return "ula";
  if (/^[23][0-9a-f]{0,3}:/.test(s)) return "global";
  return "";
}
function ip6Cell(d) {
  // Umbruch nur nach Doppelpunkten (<wbr>), nicht mitten in einer Zeichengruppe; Text bricht an Wortgrenzen
  const addr = (a) => String(a).split(":").map(esc).join(":<wbr>");
  const parts = ip6List(d).map((a) => `<span class="mono">${addr(a)}</span> <span class="muted">(${esc(t("ip6." + (ip6Kind(a) || "global")))})</span>`);
  const temp = Number(d.ip6_temp) || 0;
  if (temp) parts.push(`<span class="muted">${esc(t("ip6.temp", { n: temp }))}</span>`);
  return parts.length ? `<div class="ip6-list">${parts.map((x) => `<div>${x}</div>`).join("")}</div>` : "\u2013";
}
function fwdFlagNotes(flags) {
  return flags
    .map((f) => {
      const notes = [f.exposed_ipv4 ? t("fw.exposed4") : "", f.exposed_ipv6 ? t("fw.exposed6") : "", f.fw_open_for_prefix ? t("fw.prefix") : ""].filter(Boolean);
      return notes.length ? `<p class="fw-warn" role="note"><strong>${esc(f.device || f.ip)}:</strong> ${esc(notes.join(" · "))}</p>` : "";
    })
    .join("");
}

function showRouterDetail() {
  // W12/Backlog #112 #1: Router-Detail Pack 1 (TR-064) im Detail-Panel des Internet-Knotens
  const el = document.getElementById("detail-content");
  const rd = META.router_detail || {};
  const dev = rd.device || {};
  const link = rd.link || {};
  const wan = rd.wan || {};
  const pf = Array.isArray(rd.port_forwards) ? rd.port_forwards : [];
  const rows = [];
  const kv = (k, v) => {
    if (v !== undefined && v !== null && v !== "") rows.push(`<tr><th scope="row">${esc(t(k))}</th><td>${esc(String(v))}</td></tr>`);
  };
  kv("router.manufacturer", dev.ManufacturerName);
  kv("router.model", dev.ModelName);
  kv("router.serial", dev.SerialNumber);
  kv("router.sw", dev.SoftwareVersion);
  kv("router.hw", dev.HardwareVersion);
  kv("router.wan", [wan.wan_ip, wan.status].filter(Boolean).join(" · "));
  // W30: IPv6 am Anschluss - eigene WAN-Adresse, Verbindungsstatus (TR-064) und LAN-Praefix vom Scanner-Host
  kv("router.wan6", [wan.wan_ip6, wan.ip6_status].filter(Boolean).join(" · "));
  kv("router.lanPrefix6", String(META.lan_prefix6 || "").split(",").filter(Boolean).join(", "));
  kv("router.access", link.access_type);
  kv("router.syncDown", link.down_max ? fmtRate(link.down_max) : "");
  kv("router.syncUp", link.up_max ? fmtRate(link.up_max) : "");
  let html = `<h2>${esc(t("router.title"))}</h2>`;
  html += rows.length ? `<table>` + rows.join("") + `</table>` : `<p class="muted">${esc(t("router.none"))}</p>`;
  if (pf.length) {
    // W27: gleiche pf-table wie am Router-Geraet (4 Spalten, nw/<wbr>); abgeschaltete dimmed
    html += `<h3>${esc(t("router.portforwards"))}</h3>` +
      pfTable(pf.map((p) => ({
        desc: p.desc || "",
        ext: String(p.ext_port || ""),
        proto: String(p.proto || ""),
        int: [p.int_client, p.int_port].filter(Boolean).join(":"),
        enabled: p.enabled,
      })));
  }
  const web = webForwards();
  if (web.length || webDeviceFlags().length) {
    // Pro Geraet eine Zeile mit Chips (schmales Panel: eine 7-Spalten-Tabelle bricht Ports buchstabenweise um)
    const byDev = new Map();
    for (const g of groupForwards(web)) {
      const k = g.mac || g.device || g.ip;
      if (!byDev.has(k)) byDev.set(k, { name: g.device || g.ip, ip: g.ip, items: [] });
      byDev.get(k).items.push(g);
    }
    html +=
      `<h3>${esc(t("router.webforwards"))}</h3>` + fwdFlagNotes(webDeviceFlags()) +
      [...byDev.values()]
        .map((v) => `<h4 class="fw-dev">${esc(v.name)}${v.ip && v.ip !== v.name ? ` <span class="muted">${esc(v.ip)}</span>` : ""}</h4>` + pfTable(webRows(v.items)))
        .join("");
  }
  // W20: FRITZ!Box-Dienste mit externem Port (MyFRITZ!, HTTPS-Fernzugriff) - in der FRITZ!Box-UI unter
  // "FRITZ!Box-Dienste", nicht in der Portfreigaben-Tabelle
  const bs = Array.isArray(rd.box_services) ? rd.box_services : [];
  if (bs.length) {
    html +=
      `<h3>${esc(t("router.boxservices"))}</h3><table><thead><tr><th scope="col">${esc(t("router.bs.name"))}</th>` +
      `<th scope="col">${esc(t("router.pf.ext"))}</th>` +
      `<th scope="col">${esc(t("router.pf.on"))}</th></tr></thead><tbody>` +
      bs
        .map(
          (s) =>
            `<tr><td>${esc(s.name)}</td><td>${esc(s.port)}</td>` +
            `<td>${s.enabled ? "✓" : "—"}</td></tr>`
        )
        .join("") +
      `</tbody></table>`;
  }
  el.innerHTML = html;
  showSidebar("detail");
}

// Redesign Etappe 4: Geraetezaehler in der Filterleiste ("15 Geraete · 14 online · 1 offline") fuer die geladene
// (gefilterte) Liste. Pluralform per Intl.PluralRules der eingestellten Sprache (z. B. fr: 0 und 1 = "one").
function updateDeviceCount() {
  const el = document.getElementById("dev-count");
  if (!el) return;
  const n = devices.length;
  const on = devices.filter((d) => d.status === "online").length;
  let form = "other";
  try { form = new Intl.PluralRules(LANG).select(n) === "one" ? "one" : "other"; } catch { /* unbekannte Sprache */ }
  el.textContent = t("count.dev." + form, { n }) + " · " + t("count.on", { n: on }) + " · " + t("count.off", { n: n - on });
}

function renderTable() {
  updateDeviceCount();
  const thead = document.querySelector("#device-table thead");
  const tbody = document.querySelector("#device-table tbody");
  const vis = visibleCols();
  devByMac = new Map(devices.map((x) => [x.mac, x]));
  const cols = vis.map((k) => { const pair = TABLE_COLS.find(([key]) => key === k); return [k, t(pair[1])]; });
  const colgroup = document.querySelector("#device-table colgroup");
  if (colgroup) {
    colgroup.innerHTML = (EMBED ? "" : '<col class="sel-col">') + vis.map((k) => `<col data-key="${esc(k)}"${colWidthOf(k) ? ` style="width:${colWidthOf(k)}px"` : ""}>`).join("");
  }
  for (const m of [...selectedMacs]) if (!devices.some((d) => d.mac === m)) selectedMacs.delete(m);
  const selHead = EMBED ? "" : `<th scope="col" class="sel-col"><input type="checkbox" id="sel-all" aria-label="${esc(t("bulk.all"))}"></th>`;
  thead.innerHTML = "<tr>" + selHead + cols.map(([k, label]) => `<th data-key="${esc(k)}" scope="col" draggable="true" tabindex="0" aria-sort="${sortKey === k ? (sortDir > 0 ? "ascending" : "descending") : "none"}">${esc(label)}${sortKey === k ? (sortDir > 0 ? " ▲" : " ▼") : ""}<span class="resizer"></span></th>`).join("") + "</tr>";
  thead.querySelectorAll("th[data-key]").forEach((th) => {
    th.addEventListener("click", () => {
      if (suppressSortClick) { suppressSortClick = false; return; }
      const k = th.dataset.key;
      if (sortKey === k) sortDir *= -1; else { sortKey = k; sortDir = 1; }
      renderTable();
    });
    th.addEventListener("keydown", (e) => {
      // F-8: Kopfzellen per Tastatur sortieren (Enter/Leerzeichen); Alt+Pfeil verschiebt die Spalte
      if ((e.key === "Enter" || e.key === " ") && !e.target.closest(".resizer")) {
        e.preventDefault();
        if (suppressSortClick) { suppressSortClick = false; return; }
        const k = th.dataset.key;
        if (sortKey === k) sortDir *= -1; else { sortKey = k; sortDir = 1; }
        renderTable();
        return;
      }
      if (!e.altKey) return;
      const dir = e.key === "ArrowLeft" ? -1 : e.key === "ArrowRight" ? 1 : 0;
      if (!dir) return;
      e.preventDefault();
      const k = th.dataset.key;
      // nur zwischen sichtbaren Spalten verschieben (ausgeblendete behalten ihren Platz)
      const nb = vis[vis.indexOf(k) + dir];
      if (!nb) return;
      colOrder.splice(colOrder.indexOf(k), 1);
      colOrder.splice(colOrder.indexOf(nb) + (dir > 0 ? 1 : 0), 0, k);
      localStorage.setItem("fox_table_cols", JSON.stringify(colOrder));
      renderTable();
    });
  });
  const cmpRows = (a, b) => {
    const va = String(a[sortKey] ?? "").toLowerCase();
    const vb = String(b[sortKey] ?? "").toLowerCase();
    return (va < vb ? -1 : va > vb ? 1 : 0) * sortDir;
  };
  const rows = [...devices].sort(cmpRows);
  // Backlog #112 #16: Container (Kategorie "Container" mit connected_to) als Unterzeilen direkt unter
  // ihrem Host einsortieren; fehlt der Host im aktuellen (gefilterten) Ergebnis, bleibt die Zeile flach
  const byMac = new Map(rows.map((d) => [d.mac, d]));
  const childrenOf = new Map();
  const childMacs = new Set();
  for (const d of rows) {
    if (d.category === "Container" && d.connected_to && d.connected_to !== d.mac && byMac.has(d.connected_to)) {
      const kids = childrenOf.get(d.connected_to) || [];
      kids.push(d);
      childrenOf.set(d.connected_to, kids);
      childMacs.add(d.mac);
    }
  }
  // Review Runde 8: rekursiv einreihen (Docker im LXC-CT am PVE-Host = zwei Ebenen); depthOf fuer die
  // Einrueckung. Was danach noch fehlt (z. B. gegenseitig verweisende Container), kommt flach ans Ende -
  // keine Zeile darf verschwinden.
  const ordered = [];
  const placed = new Set();
  const depthOf = new Map();
  const place = (d, depth) => {
    if (placed.has(d.mac)) return;
    ordered.push(d);
    placed.add(d.mac);
    depthOf.set(d.mac, depth);
    for (const k of (childrenOf.get(d.mac) || []).sort(cmpRows)) place(k, depth + 1);
  };
  for (const d of rows) {
    if (!childMacs.has(d.mac)) place(d, 0);
  }
  for (const d of rows) {
    if (!placed.has(d.mac)) place(d, 0);
  }
  // F-2: laufende Eingabe (Fokus + Wert + Cursor) merken, nach dem Neuaufbau wiederherstellen
  const active = document.activeElement;
  const inTbody = active && active.closest && active.closest("#device-table tbody");
  const editState =
    inTbody && (active.tagName === "INPUT" || active.tagName === "SELECT") && active.dataset.key
      ? { mac: active.closest("tr")?.dataset.mac || "", key: active.dataset.key, value: active.value, sel: active.selectionStart }
      : null;
  tbody.innerHTML = "";
  const frag = document.createDocumentFragment(); // ab ~200 Zeilen spuerbar schneller
  for (const d of ordered) {
    const tr = document.createElement("tr");
    if (!EMBED) {
      const td = document.createElement("td");
      td.className = "sel-col";
      if (!isPod(d)) {
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.checked = selectedMacs.has(d.mac);
        cb.setAttribute("aria-label", t("bulk.row", { v: d.hostname || d.ip || d.mac }));
        cb.addEventListener("change", () => {
          if (cb.checked) selectedMacs.add(d.mac); else selectedMacs.delete(d.mac);
          tr.classList.toggle("selected", cb.checked);
          updateBulkBar();
        });
        tr.classList.toggle("selected", cb.checked);
        td.appendChild(cb);
      }
      tr.appendChild(td);
    }
    for (const key of vis) {
      tr.appendChild(buildCell(d, key));
    }
    tr.tabIndex = 0;
    tr.dataset.mac = d.mac;
    tr.setAttribute("aria-label", t("row.aria", { v: d.hostname || d.ip || d.mac }));
    if ((depthOf.get(d.mac) || 0) > 0) {
      const p = byMac.get(d.connected_to);
      tr.classList.add("sub-row");
      tr.dataset.depth = String(depthOf.get(d.mac));
      tr.setAttribute("aria-label", t("row.subOf", { v: p.hostname || p.ip || p.mac }));
    }
    tr.addEventListener("click", (e) => { if (e.target.tagName !== "SELECT" && e.target.tagName !== "INPUT") showDetail(d.mac); });
    tr.addEventListener("keydown", (e) => {
      // F-8: Enter auf Link/Button/Select/Input in der Zeile nicht verschlucken
      if ((e.key === "Enter" || e.key === " ") && !e.target.closest("a,button,select,input")) {
        e.preventDefault();
        showDetail(d.mac);
      }
    });
    frag.appendChild(tr);
  }
  tbody.appendChild(frag);
  if (editState && editState.mac && editState.key) {
    const el = tbody.querySelector(`tr[data-mac="${editState.mac}"] [data-key="${editState.key}"]`);
    if (el) {
      el.value = editState.value;
      el.focus();
      if (typeof editState.sel === "number" && el.setSelectionRange) el.setSelectionRange(editState.sel, editState.sel);
    }
  }
  const all = document.getElementById("sel-all");
  if (all) {
    all.addEventListener("change", () => {
      if (all.checked) devices.forEach((d) => { if (!isPod(d)) selectedMacs.add(d.mac); }); else selectedMacs.clear();
      renderTable();
      document.getElementById("sel-all")?.focus();
    });
  }
  updateBulkBar();
}

function updateBulkBar() {
  const bar = document.getElementById("bulk-bar");
  if (!bar) return;
  if (EMBED) { bar.hidden = true; return; }
  const n = selectedMacs.size;
  bar.classList.toggle("has-sel", n > 0); // Redesign Etappe 4: Leiste hervorheben, sobald etwas ausgewaehlt ist
  document.getElementById("bulk-count").textContent = t("bulk.count", { n });
  document.getElementById("bulk-apply").disabled = n === 0;
  document.getElementById("bulk-clear").disabled = n === 0;
  const all = document.getElementById("sel-all");
  if (all) {
    const selectable = devices.filter((d) => !isPod(d)).length;
    all.checked = n > 0 && n === selectable;
    all.indeterminate = n > 0 && n < selectable;
  }
  const sel = document.getElementById("bulk-parent");
  const prev = sel.value;
  const parents = devices.filter((x) => isNetCategory(x.category) && !selectedMacs.has(x.mac));
  sel.innerHTML = `<option value="">${esc(t("d.auto"))}</option>` + parents.map((x) => `<option value="${esc(x.mac)}">${esc(x.hostname || x.ip)} (${esc(x.ip)})</option>`).join("");
  if (parents.some((x) => x.mac === prev)) sel.value = prev;
}

function bindBulk() {
  const bar = document.getElementById("bulk-bar");
  if (!bar) return;
  if (EMBED) { bar.hidden = true; return; }
  const result = document.getElementById("bulk-result");
  document.getElementById("bulk-clear").addEventListener("click", () => {
    selectedMacs.clear();
    result.textContent = "";
    renderTable();
  });
  document.getElementById("bulk-apply").addEventListener("click", async () => {
    const macs = [...selectedMacs].filter((m) => !m.startsWith("k8s:"));
    if (!macs.length) return;
    const target = document.getElementById("bulk-parent").value;
    try {
      const body = await apiJson("/api/devices/connect", { method: "POST", body: JSON.stringify({ macs, connected_to: target }) });
      result.textContent = t("bulk.done", { n: body.count });
      selectedMacs.clear();
      await loadDevices();
    } catch (e) {
      // F-3: 422 (z. B. Zyklus) sichtbar mit Detail, Auswahl bleibt erhalten
      const detail = e.detail || "";
      result.textContent = String(detail).includes("cycle") || String(detail).includes("Kreis") || String(detail).includes("Zyklus")
        ? t("bulk.errCycle")
        : t("bulk.err") + " " + detail;
      showAlert(result.textContent);
    }
  });
}

const WEB_PORTS = { 80: "http", 8080: "http", 443: "https", 8443: "https" };

function webLinks(d) {
  let ports;
  if (Array.isArray(d.ports) && d.ports.length) {
    ports = d.ports.map((p) => (typeof p === "object" ? p.port : p));
  } else {
    ports = String(d.ports_str || "").split(";").map((s) => parseInt(s, 10));
  }
  const links = [];
  if (d.ip) {
    const host = d.ip.includes(":") ? `[${d.ip}]` : d.ip;
    for (const p of ports) {
      const scheme = WEB_PORTS[p];
      if (scheme) {
        links.push({
          url: `${scheme}://${host}${p === 80 || p === 443 ? "" : ":" + p}`,
          port: p,
          scheme,
          label: scheme + (p === 80 || p === 443 ? "" : ":" + p),
        });
      }
    }
  }
  return links;
}

function buildCell(d, key) {
  const td = document.createElement("td");
  // Redesign Etappe 4: Adressen und Ports in Monospace (gleich breite Ziffern, untereinander lesbar)
  if (key === "ip" || key === "ip6" || key === "mac" || key === "subnet" || key === "ports_str") td.classList.add("mono");
  if (key === "mac" || key === "source") td.classList.add("quiet");
  if (key === "status") {
    // Badge mit Punkt + Text; offline zusaetzlich gestrichelt (nicht nur Farbe, WCAG 1.4.1)
    const b = document.createElement("span");
    b.className = "badge " + (d.status === "online" ? "badge-on" : "badge-off");
    b.textContent = d.status ?? "";
    td.appendChild(b);
  } else if (key === "hostname") {
    td.classList.add("cell-hostname");
    const label = d.hostname || d.ip || "";
    td.title = label;
    // Designvorschlag: Symbol-Kachel, Name fett, Hersteller als zweite Zeile (solange die Spalte ausgeblendet ist)
    const wrap = document.createElement("span");
    wrap.className = "dev-cell";
    const tile = document.createElement("span");
    tile.className = "dev-tile";
    const img = document.createElement("img");
    img.alt = "";
    img.width = 16;
    img.height = 16;
    img.src = iconUri(iconKeyFor(d.category, d.category_reason, d.hostname), mapPalette().icon);
    tile.appendChild(img);
    const txt = document.createElement("span");
    txt.className = "dev-text";
    const name = document.createElement("span");
    name.className = "dev-name";
    const strong = document.createElement("b");
    strong.textContent = label;
    name.appendChild(strong);
    txt.appendChild(name);
    if (d.vendor && !visibleCols().includes("vendor")) {
      const v = document.createElement("span");
      v.className = "dev-vendor";
      v.textContent = d.vendor;
      txt.appendChild(v);
      td.title = label + " · " + d.vendor;
    }
    wrap.appendChild(tile);
    wrap.appendChild(txt);
    td.appendChild(wrap);
    const host = name; // Links und VPN-Kennzeichen hinter den Namen
    const links = webLinks(d);
    if (links.length) {
      host.appendChild(document.createTextNode(" ("));
      links.forEach((l, i) => {
        if (i > 0) host.appendChild(document.createTextNode(", "));
        const a = document.createElement("a");
        a.href = l.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = l.label;
        a.title = l.url;
        a.className = "ext-link";
        host.appendChild(a);
      });
      host.appendChild(document.createTextNode(")"));
    }
    if (d.vpn) {
      host.appendChild(document.createTextNode(" "));
      const b = document.createElement("span");
      b.className = "badge-vpn";
      b.textContent = t("vpn.badge");
      b.title = t("vpn.badgeTitle");
      host.appendChild(b);
    }
  } else if (key === "ip6") {
    // W29: Spalte zeigt die Hauptadresse; Tooltip alle stabilen Adressen und die Zahl temporaerer
    const v6 = d.ip6 || "";
    td.textContent = v6 || "–";
    const temp = Number(d.ip6_temp) || 0;
    td.title = [...ip6List(d), temp ? t("ip6.temp", { n: temp }) : ""].filter(Boolean).join("\n");
  } else if (key === "mac") {
    const m = d.mac || "";
    td.textContent = m.startsWith("ip:") ? "–" : m;
    td.title = m.startsWith("ip:") ? t("d.native_ip_only", { ip: m.slice(3) }) : m; // F-13: kein fester deutscher Text
  } else if (key === "category") {
    // Designvorschlag: Kategorie als Pille; das Symbol steht jetzt in der Geraetezelle
    if (EMBED || !editMode || isPod(d)) {
      const pill = document.createElement("span");
      pill.className = "cat-pill";
      pill.textContent = t("cat." + d.category);
      td.appendChild(pill);
      td.title = t("cat." + d.category);
      return td;
    }
    const sel = document.createElement("select");
    sel.dataset.mac = d.mac;
    sel.dataset.key = key;
    sel.setAttribute("aria-label", t("d.category") + " " + (d.hostname || d.ip || d.mac));
    for (const c of categories) { const o = document.createElement("option"); o.value = c; o.textContent = t("cat." + c); if (c === d.category) o.selected = true; sel.appendChild(o); }
    sel.addEventListener("change", async () => {
      try {
        await apiJson("/api/device/" + d.mac, { method: "PATCH", body: JSON.stringify({ category: sel.value }) });
        await loadDevices();
      } catch (e) {
        showAlert(t("msg.rejected") + (e.detail || e.message));
      }
    });
    td.appendChild(sel);
  } else if (key === "note" && editMode && !EMBED && !isPod(d)) {
    const inp = document.createElement("input");
    inp.value = d.note || "";
    inp.placeholder = t("cols.note");
    inp.setAttribute("aria-label", t("cols.note") + " " + (d.hostname || d.ip || d.mac));
    inp.dataset.mac = d.mac;
    inp.dataset.key = key;
    inp.addEventListener("change", async () => {
      try {
        await apiJson("/api/device/" + d.mac, { method: "PATCH", body: JSON.stringify({ note: inp.value }) });
        await loadDevices();
      } catch (e) {
        showAlert(t("msg.rejected") + (e.detail || e.message));
      }
    });
    td.appendChild(inp);
  } else if (key === "room" && editMode && !EMBED && !isPod(d)) {
    const inp = document.createElement("input");
    inp.value = d.room || "";
    inp.maxLength = 64;
    inp.placeholder = t("det.roomPh");
    inp.setAttribute("aria-label", t("d.room"));
    inp.dataset.mac = d.mac;
    inp.dataset.key = key;
    inp.addEventListener("change", async () => {
      try {
        await apiJson("/api/device/" + d.mac, { method: "PATCH", body: JSON.stringify({ room: inp.value }) });
        await loadDevices();
      } catch (e) {
        showAlert(t("msg.rejected") + (e.detail || e.message));
      }
    });
    td.appendChild(inp);
  } else if (key === "connected_to") {
    // Name des Elterngeraets statt MAC (MAC im Tooltip); unbekannte MAC bleibt sichtbar
    const m = d.connected_to || "";
    const p = m ? devByMac.get(m) : null;
    td.textContent = p ? p.hostname || p.ip || m : m;
    td.title = m;
  } else if (key === "last_seen") {
    td.classList.add("num");
    td.textContent = fmtTs(d.last_seen);
    td.title = String(d.last_seen ?? "");
  } else {
    td.textContent = d[key] ?? "";
    td.title = String(d[key] ?? "");
  }
  return td;
}

function bindTableDrag() {
  const thead = document.querySelector("#device-table thead");
  let dragKey = null;
  thead.addEventListener("dragstart", (e) => {
    const th = e.target.closest("th[data-key]");
    if (!th) return;
    dragKey = th.dataset.key;
    e.dataTransfer.setData("text/plain", dragKey);
    e.dataTransfer.effectAllowed = "move";
  });
  thead.addEventListener("dragover", (e) => {
    const th = e.target.closest("th[data-key]");
    if (th && dragKey) {
      e.preventDefault();
      th.classList.add("drag-over");
    }
  });
  thead.addEventListener("dragleave", (e) => {
    const th = e.target.closest("th[data-key]");
    if (th) th.classList.remove("drag-over");
  });
  thead.addEventListener("drop", (e) => {
    const th = e.target.closest("th[data-key]");
    if (!th || !dragKey) return;
    e.preventDefault();
    const target = th.dataset.key;
    th.classList.remove("drag-over");
    if (target !== dragKey) {
      colOrder = colOrder.filter((k) => k !== dragKey);
      colOrder.splice(colOrder.indexOf(target), 0, dragKey);
      localStorage.setItem("fox_table_cols", JSON.stringify(colOrder));
      renderTable();
    }
    dragKey = null;
  });
  thead.addEventListener("dragend", () => {
    dragKey = null;
    thead.querySelectorAll("th.drag-over").forEach((t) => t.classList.remove("drag-over"));
  });
  thead.addEventListener("mousedown", (e) => {
    const handle = e.target.closest(".resizer");
    if (!handle) return;
    e.preventDefault();
    e.stopPropagation();
    const th = handle.closest("th");
    const key = th.dataset.key;
    th.draggable = false;
    const startX = e.clientX;
    const startW = colWidthOf(key) || th.getBoundingClientRect().width || 120;
    let moved = false;
    const onMove = (ev) => {
      const w = Math.max(60, Math.round(startW + (ev.clientX - startX)));
      if (Math.abs(ev.clientX - startX) > 3) moved = true;
      colWidths[key] = w;
      const col = document.querySelector(`#device-table colgroup col[data-key="${key}"]`);
      if (col) col.style.width = w + "px";
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
      th.draggable = true;
      if (moved) suppressSortClick = true;
      localStorage.setItem("fox_table_widths", JSON.stringify(colWidths));
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  });
}

function bindNav() {
  document.querySelectorAll("#nav button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("#nav button").forEach((x) => { x.classList.remove("active"); x.setAttribute("aria-pressed", "false"); });
    b.classList.add("active");
    b.setAttribute("aria-pressed", "true");
    document.querySelectorAll(".view").forEach((v) => (v.hidden = v.id !== "view-" + b.dataset.view));
    if (b.dataset.view === "map" && cy) setTimeout(() => { cy.resize(); }, 50); // F-6: kein fit beim Ansichtswechsel
    if (b.dataset.view === "log") loadLogs();
  }));
}

let logTimer = null;

function startLogTimer() {
  if (logTimer) clearInterval(logTimer);
  logTimer = null;
  if (document.getElementById("log-auto").checked) {
    logTimer = setInterval(() => {
      if (!document.getElementById("view-log").hidden) loadLogs();
    }, 5000);
  }
}

const LOG_LV_RE = /^(\S+ \S+)\s+(DEBUG|INFO|WARNING|WARN|ERROR|CRITICAL)\b(.*)$/;

function renderLogLines(lines) {
  const el = document.getElementById("log-view");
  if (!lines.length) {
    el.textContent = t("log.empty");
    return;
  }
  el.innerHTML = lines
    .map((l) => {
      const m = LOG_LV_RE.exec(l);
      if (!m) return `<div class="log-line">${esc(l)}</div>`;
      const lv = m[2] === "WARNING" ? "WARN" : m[2];
      return `<div class="log-line"><span class="log-ts">${esc(m[1])}</span> <span class="lv lv-${lv}">${lv}</span> <span class="log-msg">${esc(m[3])}</span></div>`;
    })
    .join("");
}

async function loadLogs() {
  const lines = document.getElementById("log-lines").value;
  const level = document.getElementById("log-level").value;
  let data;
  try {
    data = await apiJson(`/api/logs?lines=${lines}&level=${level}`);
  } catch {
    return; // Offline-Banner uebernimmt api()
  }
  renderLogLines(data.lines);
  const ls = document.getElementById("log-status");
  if (ls) ls.textContent = t("log.meta", { ret: data.returned, total: data.total, file: data.file }); // F-16: Schreibschutz
}

function bindLog() {
  document.getElementById("btn-log-refresh").addEventListener("click", loadLogs);
  document.getElementById("log-level").addEventListener("change", loadLogs);
  document.getElementById("log-lines").addEventListener("change", loadLogs);
  document.getElementById("log-auto").addEventListener("change", startLogTimer);
}

function bindFilters() {
  let debounceTimer = null; // nicht "t" - das waere die Uebersetzungsfunktion t()
  document.getElementById("search").addEventListener("input", () => { clearTimeout(debounceTimer); debounceTimer = setTimeout(loadDevices, 300); });
  document.getElementById("filter-category").addEventListener("change", loadDevices);
  document.getElementById("filter-site").addEventListener("change", loadDevices);
  const editBtn = document.getElementById("btn-edit-mode");
  const syncEdit = () => {
    editBtn.setAttribute("aria-pressed", String(editMode));
    editBtn.classList.toggle("toggled", editMode);
    document.getElementById("view-table").classList.toggle("edit-mode", editMode);
    localStorage.setItem("fox_editmode", editMode ? "1" : "0");
  };
  syncEdit();
  editBtn.addEventListener("click", () => { editMode = !editMode; syncEdit(); renderTable(); });
  const statusSel = document.getElementById("filter-status");
  const btnOnline = document.getElementById("btn-online");
  const syncOnline = () => {
    const on = statusSel.value === "online";
    btnOnline.classList.toggle("toggled", on);
    btnOnline.setAttribute("aria-pressed", String(on));
    localStorage.setItem("fox_online", on ? "1" : "0");
  };
  statusSel.value = localStorage.getItem("fox_online") === "0" ? "" : "online";
  btnOnline.addEventListener("click", () => {
    statusSel.value = statusSel.value === "online" ? "" : "online";
    syncOnline();
    loadDevices();
  });
  statusSel.addEventListener("change", () => { syncOnline(); loadDevices(); });
  syncOnline();
  setupMenus();
  setupColsMenu();
  document.getElementById("btn-theme").addEventListener("click", () => {
    const cur = document.documentElement.dataset.theme;
    const next = cur === "dark" ? "light" : "dark";
    applyTheme(next);
    // W37: Theme-Wechsel im Konto-Menue serverseitig speichern, sonst nach Neuladen verloren
    if (!EMBED) apiJson("/api/settings", { method: "PATCH", body: JSON.stringify({ theme: next }) }).catch(() => {});
  });
  document.getElementById("btn-print").addEventListener("click", () => {
    document.querySelector('[data-view="table"]').click();
    setTimeout(() => window.print(), 100);
  });
  const pdfOri = document.getElementById("pdf-orientation");
  pdfOri.value = localStorage.getItem("fox_pdf_orientation") || "portrait";
  pdfOri.addEventListener("change", () => localStorage.setItem("fox_pdf_orientation", pdfOri.value));
  document.getElementById("btn-pdf").addEventListener("click", async () => {
    const btn = document.getElementById("btn-pdf");
    btn.disabled = true;
    try {
      let image = null;
      if (cy && typeof cy.png === "function") {
        const bg = mapPalette().bg; // gleicher Hintergrund wie Karte und Token --bg
        image = cy.png({ output: "datauri", full: true, scale: 2, bg });
      }
      const r = await api("/api/export/pdf", { method: "POST", body: JSON.stringify({ image, title: t("d.nic"), orientation: document.getElementById("pdf-orientation").value }) });
      if (!r.ok) {
        let detail = "HTTP " + r.status;
        try { detail = (await r.json()).detail || detail; } catch { /* kein JSON-Body */ }
        throw new ApiError(r.status, detail);
      }
      const blob = await r.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "fox_netmap-" + new Date().toISOString().replace(/[:.]/g, "-") + ".pdf";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      console.error("PDF-Export fehlgeschlagen", e);
      showAlert(t("err.pdf") + " " + (e.detail || e.message)); // F-3: Fehler sichtbar
      btn.textContent = t("err.pdf");
      setTimeout(() => { btn.textContent = t("btn.pdf"); }, 2500);
    } finally {
      btn.disabled = false;
    }
  });
}

function bindSidebar() {
  document.getElementById("tab-detail").addEventListener("click", () => activateTab("detail"));
  document.getElementById("tab-settings").addEventListener("click", () => activateTab("settings"));
  document.getElementById("btn-close-detail").addEventListener("click", hideSidebar);
  document.getElementById("btn-settings").addEventListener("click", () => showSidebar("settings"));
  document.getElementById("btn-help").addEventListener("click", openHelp);
  document.getElementById("btn-help-close").addEventListener("click", closeHelp);
  document.getElementById("help-overlay").addEventListener("click", (e) => { if (e.target.id === "help-overlay") closeHelp(); });
  document.getElementById("help-overlay").addEventListener("keydown", (e) => {
    // W33 (Review Runde 18, Punkt 1): Fokusfalle - Tab/Shift+Tab bleibt im Hilfe-Dialog
    if (e.key !== "Tab") return;
    const f = [...document.getElementById("help-overlay").querySelectorAll("button, [href], [tabindex]:not([tabindex='-1'])")];
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  // W36 (Review Runde 20, Punkt 2): ESC am document, schliesst auch bei Fokus auf body
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !document.getElementById("help-overlay").hidden) closeHelp();
  });
  document.getElementById("settings-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = document.getElementById("settings-msg");
    const body = {
      theme: document.getElementById("st-theme").value,
      lang: document.getElementById("st-lang").value,
      log_level: document.getElementById("st-loglevel").value,
      scan_interval: parseInt(document.getElementById("st-interval").value, 10),
      subnets: document.getElementById("st-subnets").value,
      scan_timeout: parseFloat(document.getElementById("st-scantimeout").value),
      port_top: parseInt(document.getElementById("st-porttop").value, 10),
      ports: document.getElementById("st-ports").value,
      ipv6_portscan: document.getElementById("st-ipv6ports").checked,
      ipv6_auto_prefix: document.getElementById("st-ipv6prefix").checked,
      ipv6_portscan_hours: parseInt(document.getElementById("st-ipv6ports-hours").value, 10),
      history_hours: parseInt(document.getElementById("st-history").value, 10),
      device_retention_days: parseInt(document.getElementById("st-retention").value, 10),
      event_retention_days: parseInt(document.getElementById("st-eventretention").value, 10),
      snmp_enabled: document.getElementById("st-snmp").checked,
      snmp_switches: document.getElementById("st-switches").value,
      snmp_community: document.getElementById("st-snmpcommunity").value,
      fritz_url: document.getElementById("st-fritzurl").value,
      fritz_urls: document.getElementById("st-fritzurls").value,
      fritz_user: document.getElementById("st-fritzuser").value,
      tr064_insecure_tls: document.getElementById("st-tr064insecuretls").checked,
      fritz_web_portforwards: document.getElementById("st-fritzwebpf").checked,
      notify_webhook: document.getElementById("st-notifywebhook").value,
      notify_gotify: document.getElementById("st-notifygotify").value,
      notify_ntfy: document.getElementById("st-notifyntfy").value,
      auto_export: document.getElementById("st-autoexport").checked,
      auto_export_interval_hours: parseInt(document.getElementById("st-autoexport-interval").value, 10),
      auto_export_dir: document.getElementById("st-autoexportdir").value,
      mdns_enabled: document.getElementById("st-mdns").checked,
      oui_online_enabled: document.getElementById("st-ouionline").checked,
      oui_online_max: parseInt(document.getElementById("st-ouimax").value, 10),
      oui_online_url: document.getElementById("st-ouiurl").value,
      alarm_whitelist: document.getElementById("st-whitelist").value,
      sites: document.getElementById("st-sites").value,
      vpn_pool: document.getElementById("st-vpnpool").value,
      pve_enabled: document.getElementById("st-pve").checked,
      pve_urls: document.getElementById("st-pveurls").value,
      pve_user: document.getElementById("st-pveuser").value,
      pve_token_id: document.getElementById("st-pvetokenid").value,
      pve_insecure_tls: document.getElementById("st-pveinsecuretls").checked,
      k8s_enabled: document.getElementById("st-k8s").checked,
      k8s_kubeconfig: document.getElementById("st-k8skubeconfig").value,
      k8s_context: document.getElementById("st-k8scontext").value,
      k8s_insecure_tls: document.getElementById("st-k8sinsecuretls").checked,
    };
    const fritzPassVal = document.getElementById("st-fritzpass").value;
    if (fritzPassVal) body.fritz_pass = fritzPassVal;
    const pveTokenVal = document.getElementById("st-pvetokensecret").value;
    if (pveTokenVal) body.pve_token_secret = pveTokenVal;
    const errs = validateSettings(body);
    if (errs.length) {
      msg.textContent = t("msg.check") + errs.join("; ");
      return;
    }
    const passInput = document.getElementById("st-fritzpass");
    if (tr064NeedsPass(body)) {
      msg.textContent = t("err.tr064PassNeeded");
      passInput.setAttribute("aria-invalid", "true");
      passInput.focus();
      return;
    }
    passInput.removeAttribute("aria-invalid");
    try {
      await apiJson("/api/settings", { method: "PATCH", body: JSON.stringify(body) });
      hideAlert();
      msg.textContent = t("msg.saved");
      // neuer Stand gilt als geladen (Passwort ist jetzt hinterlegt, falls mitgeschickt)
      tr064Loaded = {
        fritz_url: body.fritz_url, fritz_urls: body.fritz_urls, fritz_user: body.fritz_user,
        passConfigured: !!(tr064Loaded && tr064Loaded.passConfigured) || !!body.fritz_pass,
      };
      applyTheme(body.theme); // F-15: gespeichertes Theme sofort anwenden
    } catch (e) {
      msg.textContent = t("msg.rejected") + (e.detail || e.message); // F-3: Detail statt stiller Erfolg
    }
  });
  // S-8 (Frontend): gespeicherte Secrets als "configured" anzeigen, Loeschen-Button nur wenn gesetzt
  for (const [inputId, field] of [["st-fritzpass", "fritz_pass"], ["st-snmpcommunity", "snmp_community"], ["st-pvetokensecret", "pve_token_secret"]]) {
    const clearBtn = document.getElementById(inputId + "-clear");
    if (!clearBtn) continue;
    clearBtn.addEventListener("click", async () => {
      const msg = document.getElementById("settings-msg");
      try {
        await apiJson("/api/settings", { method: "PATCH", body: JSON.stringify({ [field]: null }) });
        msg.textContent = t("msg.saved");
        await loadSettings();
      } catch (e) {
        msg.textContent = t("msg.rejected") + (e.detail || e.message);
      }
    });
  }
  document.getElementById("token-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const hours = document.getElementById("tk-hours").value;
    try {
      const tk = await apiJson("/api/tokens", {
        method: "POST",
        body: JSON.stringify({
          expires_hours: hours ? parseInt(hours, 10) : null, // C-10: leer/0 -> null (nie ablaufen)
          subnets: document.getElementById("tk-subnets").value,
          categories: document.getElementById("tk-categories").value,
        }),
      });
      document.getElementById("token-result").textContent = t("tk.resultPrefix") + location.origin + tk.embed_url + " " + t("tk.once");
      loadTokens();
    } catch (err) {
      document.getElementById("token-result").textContent = t("msg.rejected") + (err.detail || err.message);
    }
  });
}

function validIp(s) {
  const m = s.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  return !!m && m.slice(1).map(Number).every((o) => o <= 255);
}

function validIpAny(s) {
  if (validIp(s)) return true;
  return s.includes(":") && /^[0-9a-fA-F:]+$/.test(s) && s.replace(/:/g, "").length <= 32;
}

function validMac(s) {
  return /^([0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}$/.test(s);
}

function validCidr(s) {
  const m = s.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\/(\d{1,2})$/);
  return !!m && m.slice(1, 5).map(Number).every((o) => o <= 255) && Number(m[5]) <= 32;
}

function validCidrAny(s) {
  if (validCidr(s)) return true;
  const m = s.match(/^([0-9a-fA-F:]+)\/(\d{1,3})$/);
  return !!m && m[1].includes(":") && m[1].replace(/:/g, "").length <= 32 && Number(m[2]) <= 128;
}

function validSites(str) {
  for (const part of String(str || "").split(";").map((p) => p.trim()).filter(Boolean)) {
    if (!part.includes(":")) return false;
    const name = part.split(":")[0].trim();
    const subs = part.slice(part.indexOf(":") + 1);
    if (!name) return false;
    for (const sn of subs.split(",").map((x) => x.trim()).filter(Boolean))
      if (!validCidrAny(sn)) return false;
  }
  return true;
}

function validateSettings(v) {
  const errs = [];
  if (!Number.isInteger(v.scan_interval) || v.scan_interval < 30 || v.scan_interval > 86400)
    errs.push(t("err.interval"));
  if (!isFinite(v.scan_timeout) || v.scan_timeout < 0.2 || v.scan_timeout > 10)
    errs.push(t("err.scanTimeout"));
  for (const p of String(v.ports || "").split(",").map((x) => x.trim()).filter(Boolean))
    if (!/^\d+$/.test(p) || Number(p) < 1 || Number(p) > 65535) errs.push(t("err.ports", { v: p }));
  for (const key of ["fritz_url", "fritz_urls"]) {
    for (const e of String(v[key] || "").split(",").map((x) => x.trim()).filter(Boolean))
      if (!/^(https?:\/\/|\/?[a-zA-Z0-9.\-]+(:\d+)?$)/.test(e)) errs.push(t("err.endpoint", { v: e }));
  }
  for (const key of ["notify_webhook", "notify_gotify", "notify_ntfy"]) {
    const u = String(v[key] || "").trim();
    if (u && !/^https?:\/\/.+/.test(u)) errs.push(t("err.url", { v: u }));
  }
  if (String(v.snmp_community || "").trim() && /\s/.test(String(v.snmp_community).trim())) errs.push(t("err.community"));
  if (String(v.fritz_pass || "").length > 256) errs.push(t("err.fritzPass"));
  if (!Number.isInteger(v.oui_online_max) || v.oui_online_max < 0 || v.oui_online_max > 200)
    errs.push(t("err.ouiMax"));
  const ouiUrl = String(v.oui_online_url || "").trim();
  if (ouiUrl && !/^https?:\/\/.+/.test(ouiUrl)) errs.push(t("err.url", { v: ouiUrl }));
  const aed = String(v.auto_export_dir || "").trim();
  if (aed && (aed.startsWith("/") || aed.split("/").includes(".."))) errs.push(t("err.exportdir"));
  if (!Number.isInteger(v.port_top) || v.port_top < 0 || v.port_top > 65535)
    errs.push(t("err.porttop"));
  if (!Number.isInteger(v.history_hours) || v.history_hours < 1 || v.history_hours > 87600)
    errs.push(t("err.history"));
  if (!Number.isInteger(v.device_retention_days) || v.device_retention_days < 0 || v.device_retention_days > 3650)
    errs.push(t("err.retention"));
  if (!Number.isInteger(v.event_retention_days) || v.event_retention_days < 0 || v.event_retention_days > 3650)
    errs.push(t("err.eventRetention"));
  if (!Number.isInteger(v.auto_export_interval_hours) || v.auto_export_interval_hours < 0 || v.auto_export_interval_hours > 720)
    errs.push(t("err.intervalExport"));
  if (!Number.isInteger(v.ipv6_portscan_hours) || v.ipv6_portscan_hours < 0 || v.ipv6_portscan_hours > 168)
    errs.push(t("err.ipv6Hours"));
  for (const e of String(v.alarm_whitelist || "").split(",").map((s) => s.trim()).filter(Boolean))
    if (!validIpAny(e) && !validMac(e)) errs.push(t("err.whitelist", { v: e }));
  if (!validSites(v.sites || "")) errs.push(t("err.sites"));
  for (const tok of String(v.vpn_pool ?? "off").split(",").map((s) => s.trim()).filter(Boolean)) {
    const low = tok.toLowerCase();
    if (low === "auto" || low === "off" || low === "0") continue;
    if (tok.includes("-")) {
      const parts = tok.split("-");
      if (parts.length !== 2 || !validIpAny(parts[0].trim()) || !validIpAny(parts[1].trim())) errs.push(t("err.vpnPool", { v: tok }));
    } else if (!validCidrAny(tok)) errs.push(t("err.vpnPool", { v: tok }));
  }
  if (v.theme !== "dark" && v.theme !== "light") errs.push(t("err.theme"));
  if (v.lang && !LANGS.some(([c]) => c === v.lang)) errs.push(t("err.lang"));
  for (const sn of v.subnets.split(",").map((s) => s.trim()).filter(Boolean))
    if (!validCidrAny(sn)) errs.push(t("err.subnet", { v: sn }));
  for (const ip of v.snmp_switches.split(",").map((s) => s.trim()).filter(Boolean))
    if (!validIp(ip)) errs.push(t("err.snmp", { v: ip }));
  // E-9: Proxmox VE (Token-Secret-Completeness prueft das Backend gegen den Ist-Zustand)
  for (const u of String(v.pve_urls || "").split(",").map((x) => x.trim()).filter(Boolean))
    if (!/^https?:\/\/[^\s@/]+(:\d+)?(\/api2\/json)?\/?$/.test(u)) errs.push(t("err.pveUrl", { v: u }));
  const pveUser = String(v.pve_user || "").trim();
  if (pveUser && !/^[^\s@]+@[^\s@]+$/.test(pveUser)) errs.push(t("err.pveUser", { v: pveUser }));
  const pveTok = String(v.pve_token_id || "").trim();
  if (pveTok && !/^[^\s@]+@[^\s@]+![^\s]+$/.test(pveTok)) errs.push(t("err.pveTokenId", { v: pveTok }));
  if (v.pve_enabled)
    for (const k of ["pve_urls", "pve_user", "pve_token_id"])
      if (!String(v[k] || "").trim()) errs.push(t("err.pveMissing", { v: k }));
  return errs;
}

function bindLayout() {
  const sel = document.getElementById("layout-select");
  sel.value = currentLayout();
  sel.addEventListener("change", () => {
    localStorage.setItem("fox_layout", sel.value);
    applyLayout(true); // expliziter Layoutwechsel -> Ansicht neu einpassen (F-6)
  });
  document.getElementById("btn-layout-reset").addEventListener("click", async () => {
    try {
      await apiJson("/api/layout/reset", { method: "POST" });
    } catch (e) {
      showAlert(t("msg.rejected") + (e.detail || e.message));
      return;
    }
    await loadDevices();
  });
}

function bindGroups() {
  const chk = document.getElementById("chk-groups");
  if (chk) {
    chk.checked = groupMode === "subnet";
    chk.addEventListener("change", () => {
      groupMode = chk.checked ? "subnet" : "none";
      localStorage.setItem("fox_groups", groupMode);
      renderMap();
    });
  }
  const noip = document.getElementById("chk-noip");
  if (noip) {
    noip.checked = hideNoIp === "1";
    noip.addEventListener("change", () => {
      hideNoIp = noip.checked ? "1" : "0";
      localStorage.setItem("fox_noip", hideNoIp);
      renderMap();
    });
  }
}

function bindScan() {
  const btn = document.getElementById("btn-scan");
  if (EMBED) return;
  btn.addEventListener("click", async () => {
    try {
      await apiJson("/api/scan", { method: "POST" });
    } catch (e) {
      showAlert(t("msg.rejected") + (e.detail || e.message));
    }
    pollScanStatus();
  });
  // W15: laufenden Scan abbrechen
  document.getElementById("btn-scan-cancel").addEventListener("click", async () => {
    try {
      await apiJson("/api/scan/cancel", { method: "POST" });
    } catch (e) {
      showAlert(t("msg.rejected") + (e.detail || e.message));
    }
    pollScanStatus();
  });
}

let lastScanSeen = null;
let wasScanning = false;
let pollRunning = false;

async function pollScanStatus() {
  if (pollRunning) return; // F-16: keine ueberlappenden Abfragen
  pollRunning = true;
  try {
    const s = await apiJson("/api/scan/status");
    const el = document.getElementById("scan-status");
    el.classList.toggle("running", !!s.scanning);
    document.getElementById("btn-scan-cancel").hidden = !s.scanning; // W15
    const text =
      (s.scanning ? t("scan.running") : "") +
      (s.last_scan ? t("scan.last") + fmtTs(s.last_scan) : t("scan.none")) +
      (s.next_scan ? t("scan.next") + fmtTs(s.next_scan) : "");
    // Live-Region nur bei echter Änderung neu schreiben, sonst lesen Screenreader alle 5 s dasselbe vor.
    if (el.textContent !== text) el.textContent = text;
    if (!s.scanning && (wasScanning || (s.last_scan && s.last_scan !== lastScanSeen))) loadDevices();
    wasScanning = !!s.scanning;
    if (s.last_scan) lastScanSeen = s.last_scan;
    // SF-5 (Anzeige): Zustellstatus der Benachrichtigungen in den Einstellungen zeigen
    const ns = document.getElementById("st-notify-status");
    if (ns) ns.textContent = s.last_notify_status ? t("settings.notifyStatus", { s: s.last_notify_status, at: fmtTs(s.last_notify_at) }) : "";
  } catch {
    // Netzwerkfehler: Offline-Banner uebernimmt api(); hier nur den Lauf beenden
  } finally {
    pollRunning = false;
  }
}

// Kai 2026-12-01 (S-7 in der UI): zuletzt geladener TR-064-Stand. Wer Endpunkte oder Benutzer aendert,
// muss das Passwort erneut eingeben - das Backend sendet ein hinterlegtes Passwort nie an geaenderte Ziele
// (Umgebungs-Passwort: 422, gespeichertes Passwort: wird verworfen). Normalisierung wie _norm_endpoints.
let tr064Loaded = null;
function normEndpoints(v) {
  return String(v || "").split(",").map((p) => p.trim()).filter(Boolean).join(",");
}
function tr064NeedsPass(body) {
  if (!tr064Loaded || !tr064Loaded.passConfigured || body.fritz_pass) return false;
  return ["fritz_url", "fritz_urls", "fritz_user"].some((k) => normEndpoints(body[k]) !== normEndpoints(tr064Loaded[k]));
}

async function loadSettings() {
  let s;
  try {
    s = await apiJson("/api/settings");
  } catch {
    showAlert(t("msg.network"));
    return;
  }
  document.getElementById("st-theme").value = s.theme;
  document.getElementById("st-lang").value = s.lang || "de";
  document.getElementById("st-loglevel").value = s.log_level === "debug" ? "debug" : "info";
  document.getElementById("st-interval").value = s.scan_interval;
  document.getElementById("st-subnets").value = s.subnets;
  document.getElementById("st-scantimeout").value = s.scan_timeout;
  document.getElementById("st-porttop").value = s.port_top;
  document.getElementById("st-ports").value = s.ports || "";
  document.getElementById("st-ipv6ports").checked = s.ipv6_portscan === undefined || String(s.ipv6_portscan) === "true" || s.ipv6_portscan === true;
  document.getElementById("st-ipv6ports-hours").value = s.ipv6_portscan_hours ?? 6;
  document.getElementById("st-ipv6prefix").checked = s.ipv6_auto_prefix === undefined || String(s.ipv6_auto_prefix) === "true" || s.ipv6_auto_prefix === true;
  // S-8 (Frontend): Secrets kommen als {"configured": bool} - Feld leer lassen, Loeschen-Button nur wenn gesetzt
  for (const [id, val] of [["st-snmpcommunity", s.snmp_community], ["st-fritzpass", s.fritz_pass], ["st-pvetokensecret", s.pve_token_secret]]) {
    const input = document.getElementById(id);
    const clearBtn = document.getElementById(id + "-clear");
    input.value = "";
    const configured = !!(val && typeof val === "object" && val.configured);
    if (!input.dataset.phDefault) input.dataset.phDefault = input.placeholder;
    input.placeholder = configured ? t("settings.secret_configured") : input.dataset.phDefault;
    if (clearBtn) clearBtn.hidden = !configured;
  }
  document.getElementById("st-fritzurl").value = s.fritz_url || "";
  document.getElementById("st-fritzurls").value = s.fritz_urls || "";
  document.getElementById("st-fritzuser").value = s.fritz_user || "";
  tr064Loaded = {
    fritz_url: s.fritz_url || "", fritz_urls: s.fritz_urls || "", fritz_user: s.fritz_user || "",
    passConfigured: !!(s.fritz_pass && typeof s.fritz_pass === "object" && s.fritz_pass.configured),
  };
  document.getElementById("st-tr064insecuretls").checked = String(s.tr064_insecure_tls) === "true" || s.tr064_insecure_tls === true;
  document.getElementById("st-fritzwebpf").checked = String(s.fritz_web_portforwards) === "true" || s.fritz_web_portforwards === true;
  document.getElementById("st-notifywebhook").value = s.notify_webhook || "";
  document.getElementById("st-notifygotify").value = s.notify_gotify || "";
  document.getElementById("st-notifyntfy").value = s.notify_ntfy || "";
  document.getElementById("st-autoexportdir").value = s.auto_export_dir || "";
  document.getElementById("st-ouionline").checked = s.oui_online_enabled === true || s.oui_online_enabled === "true"; // C-3: getypter bool, "false" ist nicht wahr
  document.getElementById("st-ouimax").value = s.oui_online_max ?? 10;
  document.getElementById("st-ouiurl").value = s.oui_online_url || "";
  document.getElementById("st-history").value = s.history_hours;
  document.getElementById("st-retention").value = s.device_retention_days;
  document.getElementById("st-eventretention").value = s.event_retention_days ?? 90;
  document.getElementById("st-snmp").checked = s.snmp_enabled === true || s.snmp_enabled === "true";
  document.getElementById("st-switches").value = s.snmp_switches;
  document.getElementById("st-autoexport").checked = s.auto_export === true || s.auto_export === "true";
  document.getElementById("st-autoexport-interval").value = s.auto_export_interval_hours;
  document.getElementById("st-mdns").checked = String(s.mdns_enabled) === "true" || s.mdns_enabled === true;
  document.getElementById("st-whitelist").value = s.alarm_whitelist || "";
  document.getElementById("st-sites").value = s.sites || "";
  document.getElementById("st-vpnpool").value = s.vpn_pool || "off";
  document.getElementById("st-pve").checked = s.pve_enabled === true || s.pve_enabled === "true";
  document.getElementById("st-pveurls").value = s.pve_urls || "";
  document.getElementById("st-pveuser").value = s.pve_user || "";
  document.getElementById("st-pvetokenid").value = s.pve_token_id || "";
  document.getElementById("st-pveinsecuretls").checked = String(s.pve_insecure_tls) === "true" || s.pve_insecure_tls === true;
  document.getElementById("st-k8s").checked = s.k8s_enabled === true || s.k8s_enabled === "true";
  document.getElementById("st-k8skubeconfig").value = s.k8s_kubeconfig || "";
  document.getElementById("st-k8scontext").value = s.k8s_context || "";
  document.getElementById("st-k8sinsecuretls").checked = String(s.k8s_insecure_tls) === "true" || s.k8s_insecure_tls === true;
  loadTokens();
}

async function loadTokens() {
  let list;
  try {
    list = await apiJson("/api/tokens");
  } catch {
    return;
  }
  const ul = document.getElementById("token-list");
  ul.innerHTML = "";
  for (const tk of list) {
    const li = document.createElement("li");
    li.textContent = `${location.origin}/embed?token=${tk.hint}… (${t("tok.expires")}${tk.expires || t("tok.never")}, ${t("tok.subnets")}${tk.subnets || t("tok.all")}, ${t("tok.cats")}${tk.categories || t("tok.all")}) `;
    const del = document.createElement("button");
    del.textContent = t("tok.delete");
    del.setAttribute("aria-label", t("tok.delete") + " " + tk.hint + "…");
    del.addEventListener("click", async () => {
      try {
        await apiJson("/api/tokens/" + encodeURIComponent(tk.id), { method: "DELETE" });
      } catch (e) {
        showAlert(t("msg.rejected") + (e.detail || e.message));
      }
      loadTokens();
    });
    li.appendChild(del);
    ul.appendChild(li);
  }
}

function fillLangSelects() {
  for (const sel of [document.getElementById("lang-select"), document.getElementById("st-lang")]) {
    if (!sel) continue;
    sel.innerHTML = "";
    for (const [code, name] of LANGS) {
      const o = document.createElement("option");
      o.value = code;
      o.textContent = name;
      sel.appendChild(o);
    }
    sel.value = LANG;
  }
}

async function setLang(l, persist = true) {
  if (!LANGS.some(([c]) => c === l)) l = "de";
  LANG = l;
  localStorage.setItem("fox_lang", l);
  fillLangSelects();
  applyI18n();
  renderTable();
  fillCategoryOptions();
  renderLegend();
  if (cy) renderMap();
  // W37: persist=false fuer die Sprachwahl im Konto-Menue (lokal, aendert nicht die globale Einstellung)
  if (!EMBED && persist) {
    try {
      await apiJson("/api/settings", { method: "PATCH", body: JSON.stringify({ lang: l }) });
    } catch (e) {
      showAlert(t("msg.rejected") + (e.detail || e.message));
    }
  }
}

async function init() {
  applyTheme();
  fillLangSelects();
  setupSettingsNav();
  applyI18n();
  document.getElementById("lang-select").addEventListener("change", (e) => setLang(e.target.value, false));
  if (!EMBED) {
    const me = await api("/api/me").catch(() => null); // F-4: Netzwerkfehler nicht als unbehandelte Ablehnung
    if (me && me.status === 401) return;
    document.getElementById("btn-logout").addEventListener("click", async () => {
      await api("/api/logout", { method: "POST" }).catch(() => {});
      location.href = "/login";
    });
  } else {
    document.body.classList.add("embed");
    // F-12: Exportlinks im Embed tragen den Token (sonst 401 fuer anonyme Betrachter)
    for (const id of ["exp-json", "exp-csv"]) {
      const a = document.getElementById(id);
      if (a && TOKEN) a.href += (a.href.includes("?") ? "&" : "?") + "token=" + encodeURIComponent(TOKEN);
    }
  }
  if (!EMBED) {
    try {
      const sv = await apiJson("/api/settings");
      if (sv.theme && sv.theme !== document.documentElement.dataset.theme) applyTheme(sv.theme); // F-15: gespeichertes Theme anwenden
      if (sv.lang && LANGS.some(([c]) => c === sv.lang) && sv.lang !== LANG) {
        LANG = sv.lang;
        localStorage.setItem("fox_lang", LANG);
        fillLangSelects();
        applyI18n();
      }
    } catch {
      // F-4: Server nicht erreichbar -> Offline-Banner (api()), Seite bleibt bedienbar
    }
  }
  // F-4: Handler binden, BEVOR die awaits laufen - sonst hat der Scan-Knopf bei fehlendem /api/meta keinen Handler
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const aside = document.getElementById("detail");
    if (!aside.hidden) {
      hideSidebar(); // F-9: Escape schliesst die Seitenleiste
      return;
    }
    clearSpotlight();
  });
  bindNav();
  bindFilters();
  bindSidebar();
  bindScan();
  bindTableDrag();
  bindBulk();
  bindLegend();
  bindLog();
  bindLayout();
  bindGroups();
  startLogTimer();
  await loadCategories();
  await loadMeta();
  await loadSites();
  await loadDevices();
  pollScanStatus();
  setInterval(pollScanStatus, 5000);
}

init().catch((e) => {
  // F-4: letzter Fangnetz - Seite bleibt mit Offline-Banner bedienbar
  console.error("init fehlgeschlagen", e);
  setOffline(true);
});
