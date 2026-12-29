// W42 (Review-Runde 21, Punkt 3, Vorgabe Kai): Pods (k8s:) nur lesend - keine Eingabefelder,
// keine Auswahl-Checkbox, kein Loeschen/ Zuordnen im Detail, Karte nicht verschiebbar,
// Klick auf die Zeile zeigt eine lesende Detailansicht ohne Fehlermeldung.
import { makeHarness, sleep, standalone } from "./harness.mjs";

const dev = (mac, ip, extra = {}) => ({
  mac, ip, ip6: "", hostname: ip, vendor: "", category: "Client", status: "online",
  subnet: "10.0.0.0/24", site: "", source: "ping+arp", room: "", ports_str: "", connected_to: "",
  note: "", last_seen: "2026-01-01T10:00:00+00:00", port_count: 0, x: null, y: null, connection: "",
  ...extra,
});

const POD = "k8s:shop/web-abc";
const NORMAL = "aa:bb:cc:dd:ee:ff";

export async function run() {
  const h = makeHarness({
    devices: [
      dev(NORMAL, "10.0.0.5"),
      dev(POD, "10.244.0.10", { category: "Container", source: "kubernetes", hostname: "web-abc.shop", connected_to: NORMAL }),
    ],
    editMode: true,
  });
  await sleep(150);
  h.doc.querySelector('button[data-view="table"]').click();
  await h.w.eval("loadDevices()");
  await sleep(50);

  const podRow = h.doc.querySelector(`#device-table tbody tr[data-mac="${POD}"]`);
  const normRow = h.doc.querySelector(`#device-table tbody tr[data-mac="${NORMAL}"]`);
  h.check("pod_readonly: Pod-Zeile vorhanden", !!podRow);
  h.check("pod_readonly: Pod-Zeile ohne Eingabefelder und Selects", !!podRow && !podRow.querySelector("input:not([type=checkbox]), select"));
  h.check("pod_readonly: Pod-Zeile ohne Auswahl-Checkbox", !!podRow && !podRow.querySelector('input[type="checkbox"]'));
  h.check(
    "pod_readonly: Kontrollserie: normale Zeile hat Notiz-Eingabe und Checkbox",
    !!normRow && !!normRow.querySelector('input[data-key="note"]') && !!normRow.querySelector('input[type="checkbox"]')
  );

  // Alles auswaehlen: Pods bleiben ausserhalb der Auswahl (Bulk-Zuordnung darf sie nicht treffen)
  const all = h.doc.getElementById("sel-all");
  all.checked = true;
  all.dispatchEvent(new h.w.Event("change", { bubbles: true }));
  await sleep(50);
  h.check("pod_readonly: Alles-auswaehlen zaehlt nur das normale Geraet", h.doc.getElementById("bulk-count").textContent.trim().startsWith("1"));

  // Klick auf die Pod-Zeile: lesende Detailansicht, keine Fehlermeldung, keine Bearbeiten-Controls
  podRow.dispatchEvent(new h.w.MouseEvent("click", { bubbles: true }));
  await sleep(80);
  const alert = h.doc.getElementById("app-alert");
  h.check("pod_readonly: Klick auf Pod zeigt keine Fehlermeldung", !alert || alert.hidden || !alert.textContent);
  const detail = h.doc.getElementById("detail-content");
  h.check("pod_readonly: Detailansicht zum Pod sichtbar", !!detail && detail.textContent.includes("web-abc.shop"));
  h.check("pod_readonly: Detail ohne Loesch-Button", !h.doc.getElementById("ed-delete"));
  h.check("pod_readonly: Detail ohne Eltern-Zuordnung", !h.doc.getElementById("ed-parent"));
  h.check("pod_readonly: Detail ohne Bearbeiten-Controls", !h.doc.getElementById("ed-save") && !h.doc.getElementById("ed-note"));
  h.check("pod_readonly: GET mit der Pod-Kennung wurde aufgerufen", h.calls.some((c) => c.url.includes("/api/device/") && c.url.includes("k8s")));

  // Kontrollserie: normale Geraete behalten ihre Bearbeiten-Controls
  await h.w.eval(`showDetail('${NORMAL}')`);
  await sleep(80);
  h.check(
    "pod_readonly: Kontrollserie: normales Detail hat Bearbeiten, Zuordnung und Loeschen",
    !!h.doc.getElementById("ed-save") && !!h.doc.getElementById("ed-parent") && !!h.doc.getElementById("ed-delete")
  );

  // Karte: Pod-Knoten nicht greifbar, normaler Knoten schon; dragfree persistiert nie fuer Pods
  const els = h.cy()._els || [];
  const podNode = els.find((e) => e.data && e.data.id === POD);
  const normNode = els.find((e) => e.data && e.data.id === NORMAL);
  h.check("pod_readonly: Pod-Knoten in der Karte vorhanden", !!podNode);
  h.check("pod_readonly: Pod-Knoten nicht verschiebbar (grabbable=false)", !!podNode && podNode.grabbable === false);
  h.check("pod_readonly: Kontrollserie: normaler Knoten verschiebbar", !!normNode && normNode.grabbable !== false);
  const dragfree = h.cy()._handlers["dragfree:node"];
  h.check("pod_readonly: dragfree-Handler vorhanden", typeof dragfree === "function");
  if (typeof dragfree === "function") {
    const fakeTarget = (id) => ({ data: (k) => (k === "id" ? id : undefined), position: () => ({ x: 1, y: 2 }) });
    dragfree({ target: fakeTarget(POD) });
    await sleep(30);
    h.check("pod_readonly: dragfree auf Pod loest keinen PATCH aus", !h.calls.some((c) => c.method === "PATCH" && c.url.includes("k8s")));
    dragfree({ target: fakeTarget(NORMAL) });
    await sleep(30);
    h.check("pod_readonly: Kontrollserie: dragfree auf normalem Knoten persistiert Position", h.calls.some((c) => c.method === "PATCH" && c.url.includes(NORMAL)));
  }
  return h.failures;
}

standalone(run);
