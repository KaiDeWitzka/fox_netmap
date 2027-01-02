# Changelog

## [Unreleased]

## [2.11.0] – 2027-01-02

### Fixed

- **Mesh-Datenstand (W47):** Neue Spalte `devices.mesh_updated_at` speichert den Zeitpunkt des letzten erfolgreichen Mesh-Abrufes. Fehlgeschlagene oder deaktivierte Abrufe erhalten Wert und Zeitstempel; Bestandswerte werden beim Upgrade aus `last_seen` (Fallback `first_seen`) datiert. Die RX/TX-Rate heißt unabhängig vom Gerätestatus „Letzte Mesh-Rate“ (auch in der Uplink-Liste); „Mesh-Rate maximal“ und „Mesh-Datenstand“ bleiben.
- **JSON-Download (W47):** Der manuelle JSON-Export heißt jetzt `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC) statt `json.json`; das Payload bleibt unverändert.

## [2.10.0] – 2027-01-01

### Added

- **Mesh-Linkdetails (W46):** Das FRITZ!Box-Mesh-JSON liefert jetzt aktuelle und maximale RX/TX-Raten, RX/TX-Signalwerte in dBm, WLAN-Band und unterstützten Standard sowie Modell, Hersteller und Firmware der Mesh-Knoten. Repeater-Details listen Verbindungen zum aktuellen Elternknoten nach aktiv, LAN und maximaler Rate. Die Werte werden als `mesh`-JSON in SQLite gespeichert und nur in der Gerätedetail-API und im Detail-Panel angezeigt; `phymodes` werden als unterstützte Fähigkeit gekennzeichnet.
- **Review-Runde 26 (W46):** RX/TX-Raten und RCPI-Werte werden aus Sicht des Kindgeräts normalisiert, unabhängig von der Knotenreihenfolge im Mesh-JSON. Nach einem erfolgreichen Mesh-Abruf ersetzen auch leere Ergebnisse veraltete Werte; bei fehlgeschlagenem oder deaktiviertem Abruf bleibt der letzte Stand erhalten. Fehlerhafte Mesh-Einträge brechen den Scan nicht ab, Uplink-Zustände sind lokalisiert und aktuelle/maximale Raten beschriftet.

## [2.9.0] – 2026-12-29

### Added

- **Kubernetes-Cluster erkennen (W40, Backlog #112 #15):** Neuer read-only Scan gegen die
  Kubernetes-API aus einer kubeconfig (`NETZ_K8S_ENABLED`, `NETZ_K8S_KUBECONFIG`, optional
  `NETZ_K8S_CONTEXT`, `NETZ_K8S_INSECURE_TLS`). Endpunkte: `/api/v1/nodes`, `/api/v1/pods`,
  `/api/v1/services`. Pods erscheinen als Geräte (synthetische MAC `k8s:<ns>/<pod>`, Kategorie
  `Container`, Ports aus der Pod-Spec); hostNetwork-Pods und Pods ohne IP werden übersprungen.
  NodePort-Services werden protokolliert. Rechte des kubeconfig-Tokens bestimmen die Sichtbarkeit.

### Changed

- **Übergabedokument verschlankt (W38):** Befundkatalog (Abschnitt 7) und Wellenplan (Abschnitt 8) aus `docs/produktionsreife/UEBERGABE.md` nach `docs/produktionsreife/befunde-und-wellen.md` verschoben, Nummern unverändert. `UEBERGABE.md` schrumpft von 2358 auf rund 1030 Zeilen; `scripts/checkliste_punkte.py` liest den Katalog von dort und bricht ab, wenn es keine Befunde findet. Guard `test_uebergabe_bleibt_schlank`.
- **Kubernetes-Doku ergänzt (W45, Review-Runde 21 Punkt 6):** Neuer Abschnitt 18 im Technikerhandbuch
  (de + en: kubeconfig mounten, read-only ServiceAccount, TLS, Fehlermeldungen), Kubernetes-Hinweis in
  allen 6 Benutzerhandbüchern samt Onlinehilfe-Spiegel, neuer Abschnitt 2.22 im Sicherheitskonzept und
  Ergänzungen im Datenschutzdokument (erhobene Daten, Datenflüsse).

### Fixed

- **Pods nur lesend anzeigen (W42, Review-Runde 21 Punkt 3, Vorgabe Kai 2026-12-29):** Pods
  (`k8s:<ns>/<pod>`) haben in der Oberfläche keine Eingabefelder mehr (Kategorie, Notiz, Raum), kein
  Löschen und keine manuelle Zuordnung (auch nicht über die Mehrfachauswahl); in der Karte lassen sie
  sich nicht verschieben. Ein Klick auf einen Pod zeigt eine rein lesende Detailansicht statt einer
  Fehlermeldung – die Device-Routen nehmen die Kennung mit Schrägstrich jetzt über `{mac:path}` an.
  Schreibzugriffe auf Pods lehnt der Server weiterhin ab, jetzt explizit mit HTTP 403 (PATCH, DELETE,
  `/api/devices/connect`).
- **K8s-Pods unter ihrem Node einsortieren (W41, Follow-up zu W40/#271, Kai 2026-12-29):** Die Node-Zuordnung aus #271 griff in der Praxis nicht – Pods blieben flache Zeilen am Gateway statt Unterzeilen unter dem Kubernetes-Host. Drei Ursachen behoben: Bei Dual-Stack-Nodes ging die IPv4-Adresse verloren (nur die letzte `InternalIP` wurde behalten, jetzt alle Adressen je Node); alle Pods wurden dem zuletzt gefundenen Node zugeordnet statt ihrem eigenen (`spec.nodeName`); und der Adressabgleich lief gegen eine veraltete Geräteliste (Snapshot vor dem Proxmox-Merge) und nur gegen das primäre `ip`-Feld – jetzt gegen den aktuellen Gerätestand inklusive `ip6`/`ip6_addrs`. Die Parent-MAC wird normalisiert, damit UI und Datenbank sie auflösen. Ohne Adress-Treffer im Scan bleibt der Pod wie bisher flach.
- **Keine Neugerät-Alarme für Pods (W43, Review-Runde 21 Punkt 4, Vorgabe Kai 2026-12-29):** Neue Pods
  (`k8s:<ns>/<pod>`) lösen keinen Neugerät-Alarm mehr aus – wie bei VPN-Geräten werden sie beim Bilden
  der Alarm-Liste ausgenommen, da jeder Rollout neue Pod-Namen erzeugt. Pods erscheinen weiterhin als
  Geräte in Tabelle und Karte; der Scan protokolliert „neuer Pod (kein Alarm)“.
- **Kubernetes-Erkennung robuster (W44, Review-Runde 21 Punkte 1+2+4+5):** Der Scan löscht nie mehr
  die CA-Datei des Betreibers – CA-Daten gehen als `cadata` direkt an den TLS-Kontext statt über eine
  Temp-Datei, relative `certificate-authority`-Pfade werden gegen das kubeconfig-Verzeichnis aufgelöst.
  Eine fehlerhafte kubeconfig (fehlende CA-Datei, ungültiges Base64, CA-Daten ohne PEM, Datei ohne
  UTF-8) bricht den Netzscan nicht mehr ab – die Kubernetes-Stufe meldet das Problem und liefert leer.
  Beendete Pods (Phase `Succeeded`/`Failed`) werden nicht mehr als Geräte übernommen, und für Pods
  wird kein DNS-AAAA-Record des Pod-Namens mehr abgefragt (Privacy).
- **K8s-Details (W45, Review-Runde 21, Nits):** Fehlt das Token in der kubeconfig, warnt der Scan jetzt
  einmal klar („kein Token gefunden, Client-Zertifikate werden nicht unterstützt“), statt später
  irreführend „Token ungültig“ zu melden. Der Hinweistext zu Kubernetes in den Einstellungen ist an die
  Sprachdateien angeglichen, und PyYAML ist als direkte Abhängigkeit deklariert (vorher nur transitiv).

## [2.8.4] – 2026-12-26

### Fixed

- **Proxmox-Gäste ohne IP (W39, Kai 2026-12-26):**
  - Die Antwort des QEMU Guest Agent wurde falsch gelesen (echtes PVE liefert `data.result`). Agent-IPs kamen deshalb
    nie an, auch bei laufendem Agent. Die Karte aus der VM-Konfiguration hat jetzt Vorrang vor einer Docker-Bridge.
  - Der Rückfall auf die ARP-Tabelle suchte in der falschen Richtung und fand nie etwas.
  - Neue Quellen: Laufzeit-IP von Containern (DHCP), feste IP aus Cloud-Init, PVE-IPAM bei SDN mit DHCP.
- **Proxmox-Name statt FRITZ!Box-Platzhalter (W39):** Ein Gast, den die FRITZ!Box nur als `PC-<IP>` kennt, bekommt
  seinen Namen aus Proxmox. Ein echter DNS-Name hat weiterhin Vorrang.
- **Kategorie der Proxmox-Gäste (W39):** VMs erscheinen jetzt als `Server/NAS`, Container als `Container`, wie im
  Handbuch beschrieben. Bisher blieb die Erkennung wirkungslos. Von Hand gesetzte Kategorien bleiben erhalten.
- **Geister-Geräte `ip:<IPv6>` (W39):** Verlor die Nachbartabelle während des Scans eine MAC, entstand je IPv6-Präfix
  ein namenloses Doppel eines bekannten Geräts. Die MAC bleibt jetzt erhalten bzw. wird aus der EUI-64-Adresse
  gelesen; vorhandene Doppel entfernt der nächste Start (Notiz und Raum gehen auf das echte Gerät über).

### Changed

- **Tests ohne echtes Netz (W39):** Die Testsuite kann nur noch localhost erreichen. Bisher gingen in sieben Tests
  TR-064-Abfragen an `192.168.178.1`.

### Added

- **Grund für fehlende IP (W39):** Läuft ein Proxmox-Gast ohne bekannte IP, nennt das Gerätedetail den Grund (Agent
  ausgeschaltet, antwortet nicht, Recht fehlt, keine IPv4-Adresse), in allen 6 Sprachen. Neues API-Feld `ip_hint`.

### Doku: Barrierefreiheit (D-4)

- **Fix (CI):** pip-audit meldete CVE-2026-137940 (pillow <13.1.0, ImageMath-Integer-Overflow → SIGFPE, CVSS 5.7 medium, lokaler DoS, kein bekannter Exploit). Fix (pillow 13.1.0) noch nicht auf PyPI – daher dokumentierte Ausnahme in `[tool.pip-audit]`; nach Release von 13.1.0 entfernen und Lock heben

- Neu: `docs/08-barrierefreiheit.md` + `.en.md` – rechtlicher Rahmen (BITV 2.0 → EN 301 549 V3.2.1 → WCAG 2.1 AA; Ausblick V4.1.1/WCAG 2.2, online geprüft 2026-12-24), Umsetzungsstand (Anforderung 15, test_a11y_css.py, ARIA/Skip-Link/Tastatur) und offene Punkte (Screenreader-Test, BITV-Erklärung/Feedback)

## [2.8.3] – 2026-12-17

### Fixed

- W35 (#249): `tests/ui_dom_check.mjs` meldet jetzt Module in `tests/ui/` ohne `run()`-Export als Fehler („MODUL(E) OHNE run()-EXPORT"), statt sie stillschweigend zu überspringen — ein falsch geschriebenes Check-Modul fällt damit aus dem Gate auf, statt unbemerkt durchzurutschen. `harness.mjs` und `devs_fixture.mjs` bleiben als Nicht-Check-Module ausgeschlossen.

## [2.8.2] – 2026-12-13

### Fixed

- W33 (Review Runde 18, Folge-Fix W26/W27): (1) Hilfe-Dialog mit Fokusfalle — Tab/Shift+Tab bleibt im Overlay, ESC schließt, Fokus geht zurück auf den Hilfe-Button; (2) UI-Tests prüfen ESC, Fokus-Rückkehr und Fokusfalle; (3) `marked` in `THIRD_PARTY.md` + `package.json` (Dependabot npm) + `scripts/update_vendor.mjs` gepflegt; (4) abgeschaltete Portfreigaben (`tr.off`) tragen zusätzlich einen `visually-hidden`-Status für Screenreader.

### Changed

- **Handbücher: eine Anmeldung je Kennung (W32, Review-Runde 10b zu E-11):** Benutzerhandbuch (6 Sprachen, auch
  Onlinehilfe) und Technikerhandbuch (de/en) erklären jetzt, dass eine neue Anmeldung mit derselben Kennung die
  ältere Sitzung beendet und dass eine Sitzung nach 12 Stunden abläuft. Bisher stand das nur in
  `03-sicherheit.md`.
- **W19 vollständig abgesichert (W32, Review-Runde 11b):** Zwei Regressionstests über die ganze Scan-Pipeline: Ein Gerät,
  das auf Ping antwortet, obwohl die FRITZ!Box es als inaktiv meldet, wird portgescannt; ein inaktives Gerät mit
  FRITZ!Box-Platzhalternamen (`PC-<IP>`) bekommt seinen DNS-/mDNS-Namen. Bisher hätte ein Rückbau beider
  Teilfixe keinen Test rot gemacht.
- **Kampagnen-Doku aufgeräumt (W34):** Konfliktreste aus dem Merge von #242 in `CHANGELOG.md` und
  `docs/produktionsreife/STAND.md` entfernt; ein neuer Test (`tests/test_docs.py::test_keine_konfliktmarker_im_repo`)
  findet solche Reste künftig im Gate, auch in der von prettier umgeformten Gestalt. `STAND.md` auf eine
  Bildschirmseite gekürzt (Verlauf nach `ARCHIV.md`), Checkliste und Status der Review-Runden nachgezogen.

## [2.8.1] – 2026-12-12

### Fixed

- **„database is locked“ beim Start und beim Speichern (W31, Kai 2026-12-12):** Seit 2.8.0 hielt der Scanner die
  SQLite-Schreibsperre über Netzwerkzugriffe hinweg – ab dem Merken des IPv6-Präfixes bis nach der Netzsuche (W30)
  und von der IPv6-Einordnung bis zum Ende des IPv6-Portscans (W29). Die Weboberfläche brach dadurch nach einem
  Update beim Start ab (Docker startete sie neu), und Speichern während eines Scans konnte nach 30 s scheitern. Der
  Scanner schließt jetzt jeden Schreibvorgang sofort ab und zwischen den Pipeline-Stufen nie eine Transaktion offen.
  Regressionstest: Während Netzsuche, TR-064 und Portscans kann eine zweite Verbindung schreiben.
- **Start trotz gesperrter Datenbank (W31):** Ist die Datenbank beim Start der Weboberfläche nur gesperrt, wartet
  die Schreibprobe bis zu 30 s und startet dann mit einer WARN-Zeile weiter, statt abzubrechen. Eine Sperre löste
  bisher außerdem fälschlich den Rückfall auf `journal_mode=DELETE` und die Meldung „nicht beschreibbar“ aus.

### Changed

- `docker-compose.yml`: Der Scanner startet erst, wenn die Weboberfläche healthy ist (`depends_on`, W31).

## [2.8.0] – 2026-12-12

### Added

- **IPv6 am Anschluss (W30, Kai 2026-12-12, Backlog #112 #14):** Das Internet-Panel zeigt die eigene
  IPv6-WAN-Adresse (TR-064 `X_AVM-DE_AppSetup` `GetAppRemoteInfo`) und den IPv6-Status des Anschlusses (`GetInfo`
  des WAN-Dienstes, neue AVM-Felder `X_AVM-DE_IPv6ConnectionStatus`/`X_AVM-DE_IPv6Uptime`; ältere FRITZ!OS ohne
  diese Felder lassen die Zeile leer). PPPoE-Benutzername, DNS-Server, DynDNS- und MyFRITZ-Namen aus denselben
  Antworten werden verworfen. Kein UPnP-IGD (unverschlüsselt, ohne Anmeldung).
- **IPv6-Präfix automatisch (W30):** `NETZ_IPV6_AUTO_PREFIX` (Einstellungen → Scan, Standard an) scannt die
  IPv6-Präfixe des Servers zusätzlich zu den Subnetzen – ein wechselnder Provider-Präfix muss nicht gepflegt werden.
  Container-Netze werden übergangen. Das Präfix steht im Internet-Panel (nur mit Sitzung).
- **Geräte nur mit IPv6 (W30):** bekommen als IP ihre stabile Hauptadresse statt der erstbesten (oft temporären)
  Adresse; bestehende Einträge mit möglicherweise temporärer IPv6 als IP werden einmalig geleert.

- **IPv6 je Gerät (W29, Kai 2026-12-12, Backlog #112 #14):** Ein Gerät kann jetzt mehrere IPv6-Adressen haben.
  Gespeichert werden nur stabile Adressen – global (2000::/3) und lokal (ULA, fc00::/7) –, temporäre Adressen
  (Privacy Extensions) nur gezählt. Stabil heißt: aus der MAC abgeleitet (EUI-64), kleine Interface-ID (manuell
  oder DHCPv6), per DNS-AAAA bestätigt oder länger als 7 Tage vorhanden und per ping6 erreichbar. Für die
  Altersprüfung speichert fox_netmap nur einen HMAC aus MAC und Adresse (Tabelle `ip6_seen`, 9 Tage). Gerätedetail
  mit allen stabilen Adressen und ihrer Art, Tabellen-Tooltip, Suche nach IPv6 und Export (`ip6_addrs`, `ip6_temp`).
- **IPv6-Portscan (W29):** Ports werden zusätzlich auf der stabilen globalen IPv6-Adresse online-Geräte geprüft
  (`NETZ_IPV6_PORTSCAN`, Einstellungen → Scan, Standard an; nur aus dem LAN, nie temporäre Adressen). Neuer
  Abschnitt „Offene Ports (IPv6 global)“ im Gerätedetail; mit den experimentellen Portfreigaben werden im Router
  freigegebene Ports markiert, IPv6-Freigaben zeigen „antwortet per IPv6“ bzw. „keine Antwort per IPv6“, und bei
  Exposed Host oder offener Präfix-Firewall warnt das Detail, dass alle IPv6-Ports erreichbar sind. JSON- und
  CSV-Export um `ports6` ergänzt (CSV-Spalten hinten angehängt).
- **Eigener Abstand für den IPv6-Portscan (W29, Kai):** `NETZ_IPV6_PORTSCAN_HOURS`, Standard alle 6 Stunden
  (0 = bei jedem Scan). Neue stabile Adresse oder geänderte IPv6-Freigabe eines Geräts lösen die Prüfung sofort
  aus; das Detail zeigt „zuletzt geprüft“.

### Changed

- **MyFRITZ!-Name nicht mehr angezeigt (W30, Kai 2026-12-12):** Unter „FRITZ!Box-Dienste“ zeigte das
  Internet-Panel seit W20 die MyFRITZ!-Adresse der Box. fox_netmap liest sie nicht mehr, und `/api/meta` entfernt
  sie auch aus vor dem Update gespeicherten Router-Details. Dienst, externer Port und an/aus bleiben.
- Portscan: bis zu 4 Geräte werden parallel geprüft statt nacheinander (IPv4 und IPv6, W29).
- Die bisherige einzelne IPv6-Adresse eines Geräts wird beim Update geleert, weil sie eine temporäre Adresse
  sein konnte, und vom nächsten Scan neu gesetzt (W29).

## [2.7.0] – 2026-12-12

### Added

- **Handbücher neu (W28, Kai 2026-12-12):** Das Benutzerhandbuch ist grundlegend überarbeitet und aufgeteilt.
  `docs/02-benutzerhandbuch.*` (6 Sprachen, auch Onlinehilfe) erklärt nur noch die Bedienung: Karte lesen und
  bedienen, Gerätedetails, Tabelle, Filter, Internet-Anschluss und Portfreigaben, Exporte, Log, Einstellungen im
  Überblick, häufige Fragen, Tastatur und Barrierefreiheit – ohne Umgebungsvariablen und API. Neue Screenshots
  (WebP, erfundenes Beispielnetz mit TEST-NET-Adressen) ersetzen die alten SVG-Skizzen. Neues Technikerhandbuch
  `docs/07-technikerhandbuch.md` (de) und `.en.md` (en): Aufbau, Installation (Compose, GHCR, Runtipi), erste
  Anmeldung, Konfiguration (Oberfläche vs. Umgebung), Netzbereiche/Standorte/VPN, Anbindung von FRITZ!Box (inkl.
  experimenteller Portfreigaben), Proxmox VE, Docker und SNMP, Namen und Kategorien, Topologie, Alarme, Embed,
  Betrieb, Fehlersuche nach Logzeilen, REST-API und Sicherheit im Betrieb; für Details verweist es auf 03/04/05.
  Tests: Technikerhandbuch de/en gleiche Struktur, Benutzerhandbuch ohne `NETZ_*`/`/api/`, Bilder der
  Onlinehilfe gespiegelt.

- **Onlinehilfe (W26, Kai):** Benutzerhandbuch (`docs/02-benutzerhandbuch.*`, 6 Sprachen) direkt in der App — neuer Hilfe-Button im Header öffnet ein Overlay mit dem Handbuch in der UI-Sprache (Markdown via vendored `marked`). Auslieferung über `app/static/help/` (Spiegel von `docs/`, per Test synchron gehalten, da das Docker-Image nur `app/` kopiert).

### Changed

- **Einheitliche Port-Tabelle ueberall (W28, Kai):** Auch die experimentellen FRITZ!Box-Oberflaechen-Freigaben rendern jetzt als `pf-table` (Internet-Knoten pro Geraet und Geraetedetail „Freigaben im Router“) — nicht mehr als Chips. Abgeschaltete Freigaben sind als gedimmte Zeile (`tr.off`) markiert. Damit sind TR-064-Forwards und Web-Freigaben an allen Stellen identisch dargestellt.

- **Einheitliche Port-Tabelle (W27, Kai):** Internet-Knoten und Router-Gerät nutzen jetzt denselben `pf-table`-Renderer — 4 Spalten (Beschreibung / Externer Port / Protokoll / Intern), Port/Protokoll `nowrap`, „Intern“ bricht per `<wbr>` nach dem Doppelpunkt um; abgeschaltete Forwards am Internet-Knoten gedimmt statt eigener Aktiv-Spalte.

### Security

- Datenschutz (Kai 2026-12-12): Testdaten enthielten Werte aus Kais Heimnetz (echte MACs, Gerätenamen, aus
  Seriennummer/MAC abgeleitete Namen). In Tests, Fixtures (`snmpwalk_lldp.txt`, `api_devices_sample.json`), UI-Tests
  und der Hostname-Doku durch Platzhalter ersetzt (`aa:00:00:00:xx:xx`, `HeimNAS`, `geraet-33`, `TL-SG108E-SW1` …).
  Das FRITZ!Box-Standardnetz `192.168.178.0/24` bleibt als generischer Wert. Die Git-Historie ist unverändert.

### Fixed

- Onlinehilfe (W28): Bilder mit relativem Pfad luden nicht (sie zeigten auf `/img/…` statt `/static/help/img/…`),
  Links im Inhaltsverzeichnis sprangen nicht (marked setzt keine Überschriften-IDs), und relative Links wie die
  Sprachleiste führten aus der App auf eine 404-Seite. `fixHelpLinks()` korrigiert Bildpfade, setzt GitHub-Anker,
  scrollt bei `#…`-Links im Overlay und öffnet Doku-Links im Repository in einem neuen Tab. Test in
  `tests/ui/help.mjs` mit echtem `marked`.
- W26 (Kai 2026-12-12): FRITZ!Box-Platzhalternamen aus der MAC (`PC-AA-00-00-00-00-47`, vergeben wenn ein Gerät per
  DHCP keinen Namen schickt, häufig bei privater WLAN-MAC) verlieren jetzt wie `PC-<IP>` (W19) gegen einen echten
  Namen aus DNS/mDNS. Liefert der DNS der Box selbst nur einen Platzhalter (`pc-….fritz.box`), fragt netmap
  zusätzlich per mDNS nach; ein Platzhalter ersetzt nie einen anderen. Test `tests/test_w26_pc_mac_names.py`

## [2.6.0] – 2026-12-11

### Fixed

- W25 (Review Runde 15, Folge-Fix zu #222): Port-Tabelle läuft nicht mehr seitlich aus dem Detail-Panel — `nowrap` nur noch für Port/Protokoll (Klasse `td.nw`), „Intern“ bricht per `<wbr>` nach dem Doppelpunkt sauber um; CSS-Regeln per Regex im UI-Test abgesichert.

- W23 (Review Runde 14, Folge-Fix zu #220): Port-Tabelle im Router-Detail mit eigener Klasse `pf-table` — Werte brechen nicht mehr mitten im Wort um (`word-break: normal`, Port/Protokoll/Ziel `nowrap`); IP-Familie steht in der Beschreibung statt in der Port-Zelle; „Intern“ immer `Client:Port` ohne Pfeil; Spalte „Aktiv“ entfällt (Überschrift zählt aktive Einträge). UI-Tests strukturell (Tabelle + Spalten + Zeilen statt Teilstrings), Fixture auf TEST-NET umgestellt.

### Changed

- UI (W22, Kai): „Offene Ports (Internet)“ am Router-Gerät als Tabelle statt Chips — Spalten Beschreibung / Externer Port / Protokoll / Intern (Client:Port) / Aktiv, konsistent zum Port-Forward-Panel am Internet-Knoten. Gilt für TR-064-Forwards und die experimentellen FRITZ!Box-Oberflächen-Freigaben.

## [2.5.0] – 2026-12-10

### Fixed

- Release-Workflow idempotent (W21): Existiert das GitHub-Release zum Tag bereits (im UI erstellt), wird es jetzt per `gh release edit` aktualisiert und die Assets (SBOM CycloneDX/SPDX, Trivy-Bericht) per `gh release upload --clobber` angehängt, statt mit „a release with the same tag name already exists" zu failen (beobachtet bei v2.4.0).

### Added

- **Experimentell (W21, Kai 2026-12-10): Portfreigaben aus der FRITZ!Box-Oberfläche.** TR-064 liefert nur selbstständige
  (UPnP-)Portfreigaben, in der Oberfläche angelegte und alle IPv6-Freigaben fehlten deshalb. Neuer Schalter
  **Einstellungen → Experimentell** (`NETZ_FRITZ_WEB_PORTFORWARDS`, Default aus): netmap meldet sich mit dem
  TR-064-Benutzer an der Oberfläche des Internet-Routers an (`login_sid.lua`, PBKDF2; kein MD5), liest
  _Internet → Freigaben → Portfreigaben_ (`data.lua`, `page=portoverview`, getestet mit FRITZ!OS 8.51) und meldet sich
  sofort wieder ab. Anzeige: Liste je Gerät am Internet-Knoten (IPv4 + IPv6 zusammengefasst, extern → intern bei
  abweichenden Ports und Bereichen), **Offene Ports (Internet)** am Router-Gerät und **Freigaben im Router** an jedem
  betroffenen Gerät; Warnung bei Exposed Host und offenem IPv6-Präfix. Nur lesend, SID nie im Log, externe Adressen
  werden nicht gespeichert, Fehler sind eine WARN je Scan. Texte in 6 Sprachen, 6 Handbücher, `docs/03-sicherheit.md`
  2.20. Tests `tests/test_fritz_web.py` (anonymisierte Antwort als Fixture) und `tests/ui/web_forwards.mjs`

## [2.4.0] – 2026-12-10

### Fixed

- Basis-Image `python:3.14-slim` auf neuen Digest-Pin `sha256:38252129…` erneuert (Kai 2026-12-10): neues Image enthaelt `libc-bin`/`libc6 2.41-12+deb13u6` (CVE-2026-136270 HIGH, DSA-6693-1) und `libzstd1 1.5.7+dfsg-1+deb13u1` (CVE-2026-124851) – Trivy-Gate im CI-Docker-Job war deshalb rot. openssl-Pin 3.5.10-1~deb13u1 bleibt (im neuen Image identisch).

### Added

- TR-064 Router-Detail Pack 2 (W20): FRITZ!Box-Dienste mit externem Port als `box_services` in `router_detail` – MyFRITZ!-Freigabe (`X_AVM-DE_MyFritz` `GetInfo`/`GetServiceByIndex`: myfritz.net-Adresse + externer Port, z. B. 41453) und HTTPS-Fernzugriff (`X_AVM-DE_RemoteAccess` `GetInfo`). UI: Port-Forwards heissen jetzt „Offene Ports (Internet)“ (Internet-Knoten und Router-Gerät), Scan-Ports „Offene Ports (lokal)“; i18n 6 Sprachen. IPv6-Portfreigaben bleiben dokumentierter Ausschluss (kein TR-064-Service dafür). Debug-Log der Port-Forward-Antworten je WAN-Service.

## [2.3.0] – 2026-12-06

### Changed

- Laufzeit (Kai 2026-12-06): Basis-Image von `python:3.12-slim` auf **`python:3.14-slim`** (Python 3.14.10,
  Debian trixie, per Index-Digest `f57c4c23…` gepinnt). 3.12 bekommt nur noch Sicherheitsfixes. CI testet jetzt die
  ausgelieferte Version 3.14 plus die nächste (3.15) als Vorwarnung statt 3.12/3.13; `release.yml`, ruff-/mypy-Ziel
  und `requires-python = ">=3.14"` ziehen nach (`uv.lock` ohne cp312/cp313-Wheels, keine Paketversion geändert).
  ruff formatiert `except`-Tupel jetzt ohne Klammern (PEP 758), zwei IPv6-Prüfungen in `discover.py` nutzen
  `isinstance` statt `.version == 6` (typeshed 3.14). Guard `test_python_version_consistent_across_image_ci_and_tools`
  in `tests/test_compose.py`
- Image-Härtung: Das Runtime-Image enthält kein System-pip mehr (samt `ensurepip`-Bundle). pip brachte eigene
  Kopien von urllib3, msgpack und setuptools mit (`pip/_vendor`), die Trivy im 3.14-Image als HIGH meldete; die App
  nutzt sie nie, sie läuft aus dem fertigen venv. Build-Prüfung im Dockerfile, CI-Runtime-Check und Regressionstest
  `test_runtime_image_has_no_system_pip`
- Karte (Kai 2026-12-06): In den Layouts **Automatisch** und **Hierarchisch** laufen Verbindungen jetzt gestuft
  statt als lange Diagonalen: senkrecht aus dem Elterngerät, unter dessen Beschriftung gebündelt waagerecht und mit
  runder Ecke senkrecht ins Kind. Mehrreihige Endgeräte stehen versetzt, damit die Kante zur unteren Reihe durch die
  Lücke läuft statt durch ein Gerät darüber. Organische Layouts (Kräfte, Kreis, Ringe, Raster) bleiben gerade; der
  Wechsel greift sofort. Test `tests/ui/edge_routing.mjs`
- Tabelle wie im Designvorschlag (Kai 2026-12-06): standardmäßig 8 Spalten (Hostname, IP, MAC, Kategorie, Status,
  Verbunden mit, Quelle, Zuletzt gesehen); IPv6, Hersteller, Subnetz, Standort, Raum, Ports und Notiz über das neue
  Menü **Spalten** zuschaltbar (gespeichert, „Standard wiederherstellen“; im Bearbeiten-Modus sind Notiz und Raum
  immer sichtbar). Hostname-Zelle mit Symbol-Kachel, fettem Namen und Hersteller darunter; Kategorie als Pille;
  „Verbunden mit“ zeigt den Namen des Elterngeräts (MAC im Tooltip); „Zuletzt gesehen“ formatiert und rechtsbündig;
  MAC und Quelle gedämpft. Texte in 6 Sprachen und in den 6 Handbüchern. Test `tests/ui/table_columns.mjs`
- Design-Feinschliff nach impeccable (Kai 2026-12-06): Einstellungen, Theme und Layout zurücksetzen zeigen
  SVG-Symbole im Stil der Gerätesymbole statt Schriftzeichen/Emoji (⚙, 🌗, ↺; je nach System unterschiedlich
  dargestellt). Die gewählte Gruppe in der Einstellungs-Navigation ist fett auf getöntem Grund statt mit farbigem
  Seitenbalken. Test `tests/ui/craft_icons.mjs`

### Fixed

- Tabelle: Der Kopf klebte beim Scrollen 12 px zu tief, Zeilen liefen sichtbar über ihm durch (Abstand oben lag als
  `padding-top` im Scrollbereich). Regressionstest in `tests/ui/table_columns.mjs`

## [2.2.3] – 2026-12-05

### Fixed

- Scanner (W19, Kai 2026-12-05): Default-Namen aus der TR-064-Hostliste (`PC-<IP>`, z. B. `PC-192-168-178-100`)
  werden durch DNS/mDNS-Namen ersetzt, sofern bekannt (z. B. `pupsnas` aus `pupsnas.fritz.box`). Und ein lokaler
  Ping/TCP-Treffer im aktuellen Scan markiert ein Gerät als **online**, auch wenn TR-064 `Active=0` meldet
  (z. B. NAS im Standby); `Active=0` wirkt nur noch bei reinen TR-064-/ARP-Einträgen ohne Ping. PTR/mDNS wird
  jetzt für alle Geräte mit IP abgefragt, nicht nur für „live“. 7 Regressionstests in `tests/test_w19_names_status.py`

## [2.2.2] – 2026-12-04

### Changed

- Einstellungen: Der Tab **Einstellungen** macht die Seitenleiste breit (bis 1000 px) und zeigt links eine **Navigation
  zu den Gruppen** (aus den Gruppenüberschriften, folgt der Sprache); Klick springt zur Gruppe und setzt den Fokus auf ihr
  erstes Feld, `aria-current` markiert die Gruppe. Details bleiben schmal. Schmale Anzeigen: Navigation als waagerechte
  Leiste. Text in 6 Sprachen und in den 6 Handbüchern. Test `tests/ui/settings_nav.mjs`.
- Tabelle: sinnvolle **Startbreiten je Spalte** (z. B. Hostname 200 px, Status 100 px), solange keine eigene Breite
  gezogen wurde; ist die Tabelle breiter als das Fenster, scrollt sie waagerecht statt Inhalte stark zu kürzen.
  Gezogene Breiten haben weiter Vorrang, Startwerte werden nicht gespeichert. Test `tests/ui/table_widths.mjs`
  (UI-Harness: neue Option `storage` für `localStorage` vor dem Laden der Skripte).
- Redesign Etappe 4 (Kai, 2026-12-04): **Tabelle** als Karte mit ruhigerem Kopf (sortierte Spalte hervorgehoben) und mehr
  Zeilenhöhe; IP, IPv6, MAC, Subnetz und Ports in JetBrains Mono; **Status als Badge** (Punkt + Text, offline gestrichelt)
  statt farbigem Punkt; ausgewählte Zeilen und die **Sammelaktionsleiste** werden bei Auswahl orange hervorgehoben.
  Neuer **Gerätezähler** rechts in der Filterleiste („15 Geräte · 14 online · 1 offline“, gefilterte Liste, Pluralform per
  `Intl.PluralRules`) in 6 Sprachen und in den 6 Handbüchern. Spalten, Sortierung, Verschieben und Breiten unverändert.
  Test `tests/ui/table_design.mjs`.
- Redesign Etappe 3 (Kai, 2026-12-04): **Karte** mit Geräten als abgerundete Kacheln statt Kreise, Beschriftung in Inter,
  Gateway-Ring in Fuchs-Orange (gestrichelter Außenring bleibt), Auswahl mit Akzentrand und weicher Unterlage, dezentes
  Punktraster im Hintergrund; Kanten bleiben gerade. **Detailbereich**: Kopf mit Name, Status-Badge, Kategorie und
  Herkunft, Angaben in den Gruppen Netz / Gerät / Zeit, Adressen in JetBrains Mono, „Verbunden mit“ nennt den Namen des
  Elterngeräts; Tabs mit oranger Unterstreichung, Seitenleiste 400 px. Neue Texte in 6 Sprachen. Tests
  `tests/ui/detail_sections.mjs` und neue Kartenstil-Checks in `ui_dom_check.mjs`.
- Neues Logo „Netz-Fuchs“ (Logo B aus dem Designvorschlag vom 2026-12-04, Wahl von Kai): Fuchskopf als Netz,
  die Ecken sind Netzknoten, die Augen hellblau. Ersetzt `app/static/favicon.svg` (Browser-Tab, Kopfzeile von App und
  Login). Ohne Verlauf, Skript oder externe Verweise; UI-Check prüft Form, Knotenzahl und das Fehlen externer Verweise.
- Redesign Etappe 2 (Kai, 2026-12-04): **Kopfzeile in einer Zeile** statt drei. Neu: Umschalter Karte/Tabelle/Log als
  Segmente, **Jetzt scannen** als orange Hauptaktion, Menü **Export** (JSON, CSV, PDF mit Ausrichtung, Drucken) und Menü
  **Konto** (Theme, Sprache, Logout) als Aufklappmenüs (Esc schließt, Fokus zurück, Klick außerhalb schließt), darunter
  die **Filterleiste** als Chips. Kartenwerkzeuge (Gruppieren, Ohne IP, Layout, ↺) schweben unten links auf der Karte.
  Alle Element-IDs bleiben gleich. Neue Texte in 6 Sprachen, Abschnitt in den 6 Benutzerhandbüchern angepasst.
  Test `tests/ui/header_menus.mjs`; Aufbau-Checks in `ui_dom_check.mjs` auf die neue Struktur umgestellt.
- Redesign Etappe 1 (Kai, 2026-12-04): neue Design-Tokens in `styles.css` für beide Themes (`--bg`, `--panel`, `--fg`,
  `--muted`, `--border`, `--line`, `--accent`, `--primary`, `--danger-strong`, `--ok`, Radien, `--ease-out`) und
  selbst gehostete Schriften Inter und JetBrains Mono (variabel, latin + latin-ext, OFL-1.1, ca. 190 KB, keine
  Anfragen an Dritte). Dunkler Grund `#0b1120`, Trennlinien dezenter; Karte und PDF nutzen denselben Hintergrund.
  `tests/test_design_tokens.py` rechnet alle Kontrastpaare beider Themes aus dem Stylesheet nach (WCAG 2.1 AA).

### Fixed

- Einstellungen: Passwortfelder (TR-064, SNMP-Community, API-Token-Secret) hatten keinen Formular-Stil und waren im
  dunklen Theme weiß und schmal; jetzt wie Textfelder (inkl. lesbarer Platzhalter). Regressionstest in
  `tests/ui/settings_nav.mjs`.
- Portugiesisch: Bereich „Embed-Token“ hieß „Token de incorporation“, jetzt „Token de incorporação“.
- Fehlerbanner (`#app-alert`) im dunklen Theme lesbar: weiße Schrift stand auf Hellrosa `#fca5a5` (ca. 1,9:1),
  jetzt auf `--danger-strong` `#b91c1c` (6,5:1). Regressionstest `test_fehlerbanner_lesbar`.

## [2.0.3] – 2026-12-04

### Security

- Image: `openssl`, `libssl3t64`, `openssl-provider-legacy` per Version-Pin auf `3.5.10-1~deb13u1` gehoben (CVE-2026-107494 + CVE-2026-124709, HIGH, DoS via QUIC; gefixt in deb13u1, Basis-Image-Pin traegt noch 3.5.9). Trivy-Gate (CRITICAL/HIGH mit Fix) war dadurch rot.

### Changed

- Auth (E-11, Port von fox_orgtool D-71/W27 via PR #89): **eine Kennung = eine aktive Sitzung** — jeder erfolgreiche Login beendet alle bisherigen Sessions derselben Kennung (neuere Anmeldung gewinnt); Sessions anderer Kennungen und Embed-Tokens bleiben unberührt. 2 Regressionstests in `tests/test_login_race.py`

## [2.0.2] – 2026-12-01

### Security

- Entwicklungswerkzeuge: `cross-spawn` im npm-Lockfile von 7.0.6 auf 7.1.2 angehoben (Dependabot-Hinweis #1, kritisch: Command Injection beim Start von Batch-Dateien unter Windows, behoben ab 7.1.0). Betrifft nur eslint im Gate und in der CI, nicht das Container-Image. Regressionstest `tests/test_npm_lock.py` hält bekannte Lücken aus dem Lockfile

### Changed

- Doku: Der frühere Runtipi-Test-Store ist entfallen; Übergabe, Archiv und Startplan nennen nur noch den direkten Weg nach `foxhole`
- Arbeitsprotokoll (`UEBERGABE.md` 9.7, `CLAUDE.md`): D-, W- und Review-Nummern erst direkt vor dem Push vergeben, bis dahin ein Platzhalter; bei Kollision nummeriert der spätere PR um. Guard in `tests/test_docs.py` (eindeutige Nummern in `docs/entscheidungen.md`, kein übrig gebliebener Platzhalter)
- Doku: konkretes WikiJS-Beispiel für die Einbettung (iframe-HTML-Block + Hinweis auf `NETZ_EMBED_ANCESTORS` gegen CSP-Blockierung) in allen 6 Benutzerhandbüchern ergänzt

## [2.0.1] – 2026-12-01

### Fixed

- Einstellungen: Wer einen TR-064-Endpunkt oder den Benutzer ändert, ohne das FRITZ!Box-Passwort erneut
  einzugeben, bekommt jetzt vor dem Speichern einen verständlichen Hinweis in der eingestellten Sprache; das
  Passwortfeld wird markiert (`aria-invalid`) und fokussiert. Vorher kam bei Passwort aus der Umgebung die
  technische Meldung „fritz_pass im selben PATCH“, bei in der App gespeichertem Passwort wurde es still
  verworfen. Die 422-Meldung des Servers ist ebenfalls verständlich formuliert. Regressionstests
  `tests/ui/tr064_pass_hint.mjs` und `test_fritz_endpoint_change_with_env_pass_rejected`; Hinweis in den
  6 Benutzerhandbüchern.

## [2.0.0] – 2026-11-30

### Changed

- Versionssprung 1.9.7 → 2.0.0 auf ausdrückliche Anweisung von Kai: kumulierte Änderungen seit v1.9.5 (W14 Log-Level, W15 Scan abbrechen, #159 TR-064-Fix, W16 Settings-Persistenz-Tests, W17 Container-Unterzeilen + NETZ_DOCKER_BRIDGE_SCAN, W18 Scan-Cancel-Logfix, Fix-Paket #168 aus den Review-Runden 2–6 und 8)

### Fixed

- TR-064 Hostliste (Review Runde 2): `X_AVM-DE_GetHostListPath` liefert einen Pfad; die Liste wird jetzt per
  GET von derselben Box geholt und als `List/Item` gelesen. Vorher griff der Bulk-Abruf auf echten Boxen nie
  (im Log „NewHostList fehlt“). Nur relative Pfade derselben Box, ohne Redirects, Größenlimit 5 MiB.
- TR-064 Router-Detail (Runde 3): Geräteinfos über `DeviceInfo:1` statt eines nicht existierenden Dienstes;
  `router_detail` in `/api/meta` (Seriennummer, Port-Forwards) nur noch mit Sitzung, nicht per Embed-Token.
- TR-064 WLAN (Runde 4): `X_AVM-DE_GetWLANDeviceListPath` liefert einen Pfad zu einer Liste über alle
  Funkbänder (`List/Item`, AVM TR-064_WLAN_Configuration 2.23); Rückfall `GetTotalAssociations` +
  `GetGenericAssociatedDeviceInfo` je Instanz 1–4. Band aus `X_AVM-DE_FrequencyBand` (die Instanznummer legt
  es laut AVM nicht fest). Anzeige der Geschwindigkeit in Mbit/s und der Signalqualität in % (AVM liefert 0–100, kein dBm; an Kais
  Repeater: 91 bei -45 dBm).
- Log-Level (Runde 5): Ein in der Oberfläche gewähltes Log-Level wirkt jetzt auch im Scanner-Container.
- Scan abbrechen (Runde 6): Der Abbruch greift zwischen den Pipeline-Stufen statt erst nach dem ganzen Scan.
- Geräte-Tabelle (Runde 8): Container in mehreren Ebenen (Docker im LXC-CT am PVE-Host) und gegenseitig
  verweisende Container verschwinden nicht mehr aus der Tabelle.
- Docker-Bridge-Fallback (Runde 8): Scannt nur noch vorhandene Bridges (`docker0`, `br-<id>`) statt 15 fester
  Netze 172.17–31.0.0/24, deren Pings für nicht vorhandene Bridges ins LAN gingen.
- CI gitleaks: Download mit `curl -f` und Wiederholung, SHA-256 des Archivs fest im Workflow (#164 und #166
  waren wegen einer gespeicherten Fehlerseite rot, nicht wegen eines Funds).

### Documentation

- Benutzerhandbuch (6 Sprachen) zum Fix-Paket #168: WLAN-Details (Band je Funkmodul, Kanal, Kanalbreite,
  Signalqualität in %, Mbit/s, Gast-WLAN) und Hinweis, Repeater als weiteren TR-064-Endpunkt einzutragen;
  Container-Unterzeilen über mehrere Ebenen; „Scan abbrechen“ wirkt zwischen den Scan-Stufen; neue Zeile in
  der Fehlerbehebung („WLAN-Werte fehlen“). Env-Tabelle: Beschreibungen für `NETZ_LOG_LEVEL` und
  `NETZ_FRITZ_URLS`, PVE-Rollenliste um `SDN.Audit`/`VM.GuestAgent.Audit` ergänzt. `CONTRIBUTING.md`/README:
  gitleaks-SHA-256 mit der Version pflegen.

## [1.9.7] – 2026-11-30

### Fixed

- Scanner: MAC-Konflikte ARP vs TR-064 („MAC-Konflikt bei <ip> … -> ARP gewinnt“) wurden auch bei
  veraltetem ARP-Eintrag zugunsten von ARP entschieden. Die ARP-Tabelle wird jetzt per `ip -4 neigh` mit
  Zustand und erst nach dem Ping-Sweep gelesen. Im Konflikt verliert ein inaktiver FRITZ!Box-Eintrag still;
  sonst fragt `arping -b` (ARP-Broadcast, nur `NET_RAW`, ändert keinen ARP-Cache, höchstens 16 Ziele pro
  Scan), wer die IP gerade hat. Ohne Antwort verliert ein unbestätigter ARP-Eintrag (`STALE`/`DELAY`/`PROBE`)
  oder eine MAC nur aus der Historie gegen aktives TR-064. Antworten beide MACs, meldet das Log einen echten
  IP-Konflikt. Image: `iputils-arping` mit Datei-Capability `cap_net_raw+ep`, Build- und CI-Check
  (Entscheidung E-10). Handbuch (6 Sprachen), `docs/03-sicherheit.md`. 21 Regressionstests

## [1.9.6] – 2026-11-30

### Added

- Backlog #112 #17: `NETZ_DOCKER_BRIDGE_SCAN` (Default `false`) - erreicht die Docker-API keinen Host
  (2375/2376 geschlossen), werden die Bridge-Netze des lokalen Hosts (172.17.0.0/24-172.31.0.0/24,
  Docker-Default-Pool) per ARP/Ping gescannt und als Geraete uebernommen (nur lokaler Host). Env +
  PATCH, Env-Referenz (05-betrieb.md) + Sicherheitskonzept 2.18; 3 Regressionstests in test_docker.py
- Backlog #112 #16: Container (Kategorie `Container`, Docker/PVE-CT) mit „Verbunden mit"-Host erscheinen
  in der Tabelle als eingerückte Unterzeilen (↳) direkt unter ihrem Host (aria-label „Untergerät von …",
  6 Sprachen); fehlt der Host im gefilterten Ergebnis, bleibt die Zeile flach. UI-Check
  tests/ui/container_subrows.mjs; Handbuecher Abschnitt 4 (6 Sprachen)
- Regressionstests (W16): gespeicherte Einstellungen ueberleben Updates/Migrationen - alte DB mit
  Settings-Zeilen (Scan-Werte, Secret, Legacy-Alias `subnet`, leere Altzeile) -> `init_db` ->
  Werte intact, Alias-Migration uebernimmt, nur leere Zeilen (C-2) werden entfernt; `effective_settings`
  liefert die gespeicherten Werte an Web+Scanner; Idempotenz bei erneutem Start. `fritz_url` bleibt seit
  #159 als TR-064-Hauptgeraet unveraendert stehen (kein Alias mehr). 2 Tests in `tests/test_migrations.py`
- Scan abbrechen (W15): Button **Scan abbrechen** im Header (nur sichtbar während ein Scan läuft) +
  `POST /api/scan/cancel` (409 wenn keiner läuft). Flag `scan_state.cancel_requested`; der Scanner bricht
  nach der Erkennung ab, schreibt nichts und setzt den Zustand sauber zurück. UI 6 Sprachen, Tests
  (Scanner-Loop + API + UI-Check), Handbücher
- Log-Level-Schalter `NETZ_LOG_LEVEL` / `log_level` (Default `info`, umstellbar auf `debug` per Env,
  Settings-UI oder PATCH `/api/settings`; wirksam sofort im Web und ab naechstem Scan im Scanner).
  TR-064-Fallback-Meldungen (Bulk-Call nicht verfuegbar) loggen jetzt auf DEBUG statt INFO. Doku: README,
  Env-Referenz (05-betrieb.md, regeneriert), 6 Handbuecher; Tests in test_logging.py/test_settings_api.py

### Fixed

- Scan abbrechen (W15): nach einem Cancel lieferte `run_once` `{"cancelled": True}` ohne `seen`/`new` -
  `main()` griff trotzdem auf `summary["seen"]` zu und loggte danach ERROR „Scan-Fehler“ + Traceback
  (KeyError). Cancel wird jetzt in `main()` erkannt und ohne Fehler-Log quittiert. 1 Regressionstest
  (test_scanner_loop.py, vorher rot)
- TR-064: Jedes Speichern der Einstellungen (z. B. nur des Proxmox-Secrets) loeschte das gespeicherte
  FRITZ!Box-Passwort, weil die UI Hauptgeraet, weitere Endpunkte und Benutzer immer mitschickt (S-7 pruefte
  „kommt vor“ statt „hat sich geaendert“). Jetzt nur bei echter Aenderung; mit Umgebungs-Passwort kein 422
  mehr beim Speichern ohne TR-064-Aenderung.
- TR-064: Der Start verschob das Hauptgeraet (`fritz_url`) per Alt-Alias-Migration nach „Weitere Endpunkte“
  (`fritz_urls`); nach dem naechsten Speichern stand es doppelt da und die FRITZ!Box wurde doppelt
  abgefragt. `fritz_url` ist kein Alias mehr (Nachtrag Q-16 in `docs/entscheidungen.md`), `init_db`
  entfernt doppelte Eintraege, der Scanner fragt jeden Host nur einmal ab.
- TR-064: Fehlen Benutzer oder Passwort bei konfiguriertem TR-064, steht im Log jetzt „TR-064 übersprungen:
  … fehlt“ statt nichts. 13 Regressionstests (`tests/test_tr064_settings.py`), 2 angepasst
  in `tests/test_settings_schema.py`
- Proxmox VE: HTTP 403 beim Guest-Agent (`.../agent/network-get-interfaces`) nennt im Log jetzt das fehlende
  Recht (`VM.GuestAgent.Audit` unter PVE 9, `VM.Monitor` unter PVE 8) und den ARP-Fallback; der allgemeine
  403-Hinweis erwaehnt, dass mit Privilege Separation auch der Benutzer selbst die Rolle braucht. Handbuch (6
  Sprachen): Agent-Recht in der Rollenliste, Hinweis zu eigenem Benutzer + Token. 2 Regressionstests

## [1.9.5] – 2026-11-29

### Fixed

- Proxmox VE: Leerzeichen/Zeilenenden am Anfang/Ende von Token-ID und Token-Secret (typisch beim Kopieren
  aus dem PVE-Dialog) fuehrten zu HTTP 401 bei `/nodes` und `/cluster/sdn/vnets`. Sie werden jetzt beim
  Speichern und beim Aufbau des `PVEAPIToken`-Headers entfernt. Das Log unterscheidet 401 (Anmeldung
  abgelehnt: Token-ID/Secret pruefen) von 403 (Rolle fehlt); der SDN.Audit-Hinweis erscheint nicht mehr
  bei 401. Handbuch (6 Sprachen): Schritt 3 als „API Token Permission", Fehlersuche mit `curl`-Gegenprobe.
  5 Regressionstests

### Added

- TR-064 WLAN pro Geraet (Backlog #112 #2): Geraete aus `X_AVM-DE_GetWLANDeviceListPath` (Fallback
  `GetGenericWLANDeviceEntry`) mit Standard/Band, Signal, Datenrate (down/up) landen als JSON in der
  neuen Spalte `devices.wlan` und erscheinen im Geraete-Detail-Panel (UI 6 Sprachen). 2 Regressionstests
  - UI-Check. Handbuecher aktualisiert

### Added

- TR-064 Router-Detail „Pack 1" (Backlog #112 #1): DeviceInfo (IGD `GetInfo`), WAN-Sync-Raten
  (`WANCommonInterfaceConfig` `GetCommonLinkProperties`) und Port-Forwards (`GetGenericPortMappingEntry`,
  Cap 256) landen als `router_detail` in den Settings und erscheinen via `/api/meta` im Detail-Panel
  des Internet-Knotens (Klick auf die Wolke); UI in 6 Sprachen. Einzelne SOAP-Calls duerfen fehlschlagen
  (Feld bleibt leer, Scan laeuft weiter). 2 Regressionstests + UI-Check. Handbuecher aktualisiert

## [1.9.4] – 2026-11-29

### Changed

- TR-064: Hostliste wird per Bulk-Call `X_AVM-DE_GetHostListPath` in einem SOAP-Call gelesen (statt
  `GetHostNumberOfEntries` + `GetGenericHostEntry` je Host); Boxen ohne AVM-Call fallen auf den
  Einzelabruf zurueck. 2 Regressionstests in `tests/test_scanner.py`. Backlog #112 #3

## [1.9.3] – 2026-11-29

### Added

- `CLAUDE.md` im Repo-Root: wird von Claude Code automatisch geladen, bindet `KONTEXT.md` und
  `AGENT-UEBERGABE.md` ein und fasst die stehenden Regeln aus `docs/produktionsreife/` zusammen
  (Praezedenz, harte Grenzen, Gate, Doku-Pflicht); keine Aenderung an App, Tests oder Abhaengigkeiten
- OUI-Online-Treffer werden automatisch in die lokale OUI-Datenbank uebernommen (`data/oui.txt`,
  Seed-Format; Duplikate werden nicht angehaengt) und stehen kuenftigen Scans offline zur Verfuegung -
  der Online-Fallback wird dadurch geschont. `load_oui_table` fuegt Seed und `data/oui.txt` zusammen
  (vorher: nur die erste vorhandene Datei). Schreibfehler auf `data/oui.txt` brechen den Scan nicht
  ab (WARN einmal pro Praefix, Treffer bleibt im `oui_cache`). 3 Regressionstests in `tests/test_scanner.py`
- Doku: `docs/01-anforderungen.md` Abschnitt 5 - doppelte Docker-/PVE-Zeilen entfernt, Online-OUI-Zeile
  korrigiert (Default aus seit v1.5.0, seit v1.9.3 lokale Persistenz in `data/oui.txt`); GitHub-Issue #112
  (Backlog) auf Stand 2026-11-29 / v1.9.3 aktualisiert, Punkt #13 (Proxmox VE) als umgesetzt markiert

### Changed

- `docs/produktionsreife/UEBERGABE.md` §9.1: Branch-Regel aus `coding_vorlage` übernommen und
  präzisiert – der Agent löscht keine Branches und überschreibt keinen bestehenden Branch
  (kein Force-Push); normale Pushes auf den eigenen Arbeits-Branch bleiben erlaubt
- Doku: `docs/produktionsreife/AGENT-UEBERGABE.md` Schritt 6 (foxhole nachziehen) praezisiert - Bump via
  `bun scripts/update-config.ts apps/fox_netmap/config.json X.Y.Z` (tipi_version+1 + updated_at; Runtipi
  erkennt Updates ueber `tipi_version`, nicht ueber `version`/`updated_at`) - Befund foxhole PR #51
- `docs/produktionsreife/`: Regel „Branch nach Merge löschen“ aus `coding_vorlage` (PR #2) übernommen — `UEBERGABE.md` §9.1/§9.7 und `AGENT-UEBERGABE.md` §2: Der Agent löscht nie Branches (auch nicht den eigenen Arbeits-Branch); nach dem Merge löscht Kai den Arbeits-Branch im UI (oder „Branch nach Merge löschen“ ist im Repo aktiviert)
- `docs/produktionsreife/`: Vorlagen-Sync aus `coding_vorlage` (`9f2acec`) – neu `KONTEXT.md`
  (Standard-Kontextfenster fuer alle teilnehmenden KIs) und `review.md` (Review-Runde
  Vibe → Claude → Vibe, siehe UEBERGABE 9.6); `UEBERGABE.md` Abschnitt 9 auf die generalisierte
  Fassung gehoben (Push nur auf Arbeits-Branch + Draft-PR, Kai merged im UI; Wellen starten erst
  nach explizitem Go von Kai; Artefakte/Scans pro PR und Release; `review.md` im Kampagnenstand),
  neu Abschnitt 13 Rahmenbedingungen (stehend, von Kai); Abschnitte 1–8 und 10–12 unveraendert

## [1.9.2] – 2026-11-28

### Fixed

- Docker-Image: `ip` (iproute2, `/usr/sbin/ip`) war seit v1.5.0 nicht mehr im Image: iproute2 haengt von
  libcap2-bin ab, und `apt-get purge libcap2-bin` entfernte iproute2 als Reverse-Dependency gleich mit -
  daher WARN `ip route nicht ausfuehrbar (FileNotFoundError)` und keine Gateway-/NDP-Erkennung. Jetzt per
  `dpkg --purge --force-depends libcap2-bin` (kein Cascade; libcap2 bleibt als .so fuer ip erhalten, kein
  autoremove mehr) plus Build-Check im Dockerfile
  (Build bricht ab, wenn ip/ping/snmpwalk fehlen) und Runtime-Check des gebauten Images im CI-docker-Job.
  Verifiziert am Image-Layer: v1.9.1 ohne `usr/sbin/ip`. 2 Regressionstests in `tests/test_compose.py`

## [1.9.1] – 2026-11-28

### Added

- Proxmox VE: SDN-Subnetze auslesen (`cluster/sdn/vnets/{vnet}/subnets`, read-only) und als Scan-Subnetze verwenden;
  pro VM/CT alle NICs (`net0..net31`) sowie cores/memory/ostype aus der Config im Geraetedetail. Ohne SDN-Rechte
  (403, Rolle ohne `SDN.Audit`) fail-safe mit einmaligem WARN. 5 weitere Tests in `tests/test_pve.py`

## [1.9.0] – 2026-11-28

### Fixed

- Systemprogramme (`ip`, `ping`, `snmpwalk`) werden jetzt auch gefunden, wenn das PATH des App-Benutzers kein `sbin` enthält (z. B. unter Runtipi/Compose): Auflösung über `app/netutil.py::find_bin` (PATH + Standard-verzeichnisse wie `/usr/sbin`) statt nur `shutil.which`; Entrypoint hängigt `sbin`-Verzeichnisse an den PATH an. Behebt WARN `ip route nicht ausführbar (FileNotFoundError) - Gateway unbekannt` und `ip -6 neigh nicht ausführbar` im Container (Gateway-Erkennung, NDP, lokale Subnetze). 6 Tests in `tests/test_binpath.py`

### Added

- Einstellungen für die Proxmox-VE-Anbindung (Backlog #112 #13, E-9): eigener Abschnitt "Proxmox VE" in den
  Einstellungen mit `NETZ_PVE_ENABLED` (default aus), `NETZ_PVE_URLS`, `NETZ_PVE_USER`, `NETZ_PVE_TOKEN_ID`,
  `NETZ_PVE_TOKEN_SECRET` (Secret, write-only) und `NETZ_PVE_INSECURE_TLS`; Validierung inkl. Querfeldprüfung
  (`app/validation.py`: PVE-URLs ohne Zugangsdaten, `user@realm`, Token-ID `user@realm!name`, aktiv nur mit
  kompletter Konfiguration); i18n in 6 Sprachen, docker-compose/.env, generierte Env-Referenz, Handbücher,
  `docs/03-sicherheit.md` §2.19; Schritt-für-Schritt-Anleitung zum read-only-API-Token in allen 6 Handbüchern (Abschnitt 8).
  Scanner-Stage (`app/scanner/pve.py`, read-only GETs auf Port 8006, Token-Auth): VMs/CTs als Geräte - MAC aus der
  VM/CT-Config, IP via QEMU-Guest-Agent/statische Config/ARP-Fallback, CT = Kategorie `Container`, VM =
  `Server/NAS`, Status aus der PVE-API, „verbunden mit" = PVE-Host; 12 Tests in `tests/test_pve.py`.

## [1.8.2] – 2026-11-28

### Changed

- Backlog-Doku: #16 (Container als Unterzeilen des Hosts in der Tabelle) und #17 (Docker-Bridge-Fallback bei geschlossener Engine-API) in Issue #112 und `docs/01-anforderungen.md` §5 (PR #126, #127). Enthält inhaltlich 1.8.1 (Docker-Scan #123 + OUI-Rate-Limit-Fix #125).

## [1.8.1] – 2026-11-28

### Fixed

- OUI-Online-Lookup: bei HTTP 429/5xx werden die Online-Lookups für den Rest des Scans pausiert (Budget geleert) statt jede MAC erneut zu fragen; Fehler loggen jetzt einmalig pro Präfix ohne Traceback (`warn_once` statt `log.warning(exc_info=True)`) – vorher ~196 Tracebacks pro Tag im Log bei Rate-Limit. 2 Regressionstests in `tests/test_scanner.py`

### Added

- Containerlandschaft-Scan über die Docker Engine API (read-only, E-8): `NETZ_DOCKER_ENABLED` (default aus), `NETZ_DOCKER_HOSTS`, `NETZ_DOCKER_INSECURE_TLS`, `NETZ_DOCKER_TOKEN` (Secret); Host-Autoerkennung über Ports 2375/2376; Container als Geräte mit synthetischer MAC `ip:<ip>`, neuer Kategorie `Container` (Icon + i18n 6 Sprachen), Anbindung „verbunden mit" = Docker-Host; Host-Network-Container werden übersprungen; 14 Tests (`tests/test_docker.py`)

## [1.7.0] – 2026-11-27

Release 1.7.0: Produktionsreife-Kampagne W0–W8 abgeschlossen (101 Befunde aus `docs/produktionsreife/UEBERGABE.md` erledigt, Details in `docs/produktionsreife/STAND.md`/`ARCHIV.md` und den Wave-Abschnitten unten). Highlights: zentrales Einstellungs-Schema mit Secrets nur als `configured`, gehärtete öffentliche API (Token-Scope, kein `/docs`/`/openapi.json`), nicht-destruktive Dedupe, transaktionale Scans + sauberes SIGTERM, scanner-seitige Fehler im Healthcheck sichtbar, UI-Accessibility + i18n (6 Sprachen), 423 Tests (cov 91 %) + `mypy --strict` + Mutationstests, Doku in 6 Sprachen + Runbook/Architektur + generierte Env-Referenz. Runtipi-App in `foxhole` auf 1.7.0 aktualisiert.

Produktionsreife Welle 1 (Bausteine, siehe docs/produktionsreife/UEBERGABE.md):

- Neues zentrales Einstellungs-Schema `app/settings_schema.py`; `GET /api/settings` liefert getypte Werte und Secrets nur noch als `{"configured": true}` (nie Klartext) (S-8)
- Gespeicherte Einstellungen werden beim Start von Web UND Scanner uebernommen (`effective_settings`, C-1); ungueltige DB-Werte loggen WARNING statt still auf Default zu fallen (SF-4); leerer String ueberschreibt Umgebung bewusst (C-2), leere Altzeilen werden migriert
- `auth_enabled` ist nicht mehr per UI/PATCH schaltbar, nur noch `NETZ_AUTH_ENABLED` (S-9/E-2) - der Schalter in den Einstellungen wirkungslos, UI-Anpassung folgt in W5
- TR-064-Endpunktwechsel verwirft ein gespeichertes `fritz_pass` bzw. verlangt bei Env-Passwort Neueingabe im selben PATCH (S-7); URLs mit Zugangsdaten (user:pass@) werden abgelehnt (S-8)
- `docker-compose.yml` reicht alle `NETZ_*`-Variablen durch, `.env.example` neu (D-2); `snmp_switches` wirkt jetzt auch im Scanner (N-2)
- Eine MAC-Normalisierung in `app/netutil.py`; API-Pfad `/api/device/{mac}` case-insensitive, `ip:`-Platzhalter unveraemmelt (Q-9, C-15, N-3)
- Logger `fox_netmap.notify`/`fox_netmap.mdns` landen in `netmap.log` und im Log-Reiter (Q-8)
- Welle 2 (Sicherheit): Embed-Token-Scope gilt ueberall - `/api/device/{mac}?token=` antwortet bei fremden Geraeten mit 404, Multi-Subnetz-Tokens zeigen alle erlaubten Subnetze, angefragte Werte ausserhalb erweitern den Scope nie (S-1/C-7/T-5)
- `/api/meta`, `/api/sites`, `/api/scan/status` und `/api/health` ohne Login nicht mehr erreichbar bzw. auf `{"status": "ok"}` gekuerzt (S-10); `POST /api/export/pdf` hatte keinen Login-Schutz (T-1)
- CSV-Export schuetzt Freitextfelder vor Formelinjection (`'`-Praefix bei =,+,-,@,Tab,CR) (S-3); PDF-Export deckelt Bilder auf 16 Megapixel und akzeptiert mit Embed-Token kein Bild, `mem_limit` in Compose (S-6)
- Login-Drossel zaehlt parallele Versuche mit (pending unter Lock), richtiges Passwort hebt eine Sperre auf (S-4/S-5); Embed-Tokens werden im uvicorn-Accesslog geschwaerzt (S-12); `X-Forwarded-For` wird ohne `NETZ_FORWARDED_ALLOW_IPS` nicht ausgewertet (S-13)
- mDNS-Rueckwaertsaufloesung akzeptiert nur passende Eigentuemer/Quellen und bereinigt Namen (S-11); Online-OUI ohne Redirects, 4-KB-Lesecap, 128 Zeichen, keine Loopback/Link-Local-Ziele, Protokollfehler brechen den Scan nicht mehr ab (S-14/N-5); TR-064 deckelt Host-Anzahl (4096) und Antwortgroesse (1 MB), kaputte Zahlen -> TR064Error (S-15)
- CSRF: unsichere Methoden mit Sitzungscookie brauchen passenden Origin/Referer (S-16); `umask 077` + DB/Log 0600 (S-17); `expires_hours` fuer Embed-Tokens validiert (C-10)
- E-3 (Kais Wahl C): TR-064-HTTPS-zu-HTTP-Fallback bleibt bestehen (WARN je Lauf); Restrisiko wird in W8 in `docs/03-sicherheit.md` Abschnitt 4 dokumentiert - kein Code-Eingriff in W2

Produktionsreife Welle 3 (Datenbank + Nebenlaeufigkeit, siehe docs/produktionsreife/UEBERGABE.md):

- Geraete-Zusammenfuehrung neu in `app/dedupe.py`: nur noch `ip:`-Platzhalter werden in die echte MAC derselben IP eingemischt (Quellen vereint, "online" gewinnt, juengster last_seen); zwei echte MACs auf derselben IP werden nie verschmolzen - sonst gaenge ein Geraet samt Notiz/Verlauf verloren (K-3/C-14); `init_db` sichert Schema + scan_state vor der Dedupe per Commit und rollt bei Fehler nur die Dedupe zurueck (K-12)
- `connect()` fuehrt die Journal-Schreibprobe (WAL/Fallback + BEGIN IMMEDIATE) nur noch einmal je Prozess und Pfad aus - reine Lesezugriffe und der Healthcheck nehmen keinen Schreib-Lock mehr (K-1); `set_oui_cache` committet sofort, der Scanner haelt keine offene Schreibtransaktion mehr (K-2); Migrationen ueberleben ein "duplicate column name" (Web + Scanner starten gleichzeitig) (K-4)
- Scanner: `apply_scan` nimmt sofort `BEGIN IMMEDIATE` und rollt bei einem Fehler den GANZEN Scan zurueck, statt einen halben Stand zu speichern (K-10/K-5); SIGTERM/SIGINT beendet die Scan-Schleife sauber (`init: true` in docker-compose) (K-8); Auto-Export schreibt atomar (tmp-Datei + os.replace) aus einem konsistenten Lese-Schnappschuss `db.read_snapshot` (K-8/K-11)
- Upsert: leere Felder ueberschreiben Hostname/Hersteller/IPv6/IP nicht mehr (COALESCE, C-6), und eine MAC mit gemeldeter IP leert die IP anderer (stale) Zeilen (N-1); `set_layout` schreibt spaltengenau per UPSERT, gleichzeitige Aenderungen anderer Spalten gehen nicht verloren (K-6)
- `scan_state` um Fehler-Spalten erweitert (`last_error`, `last_error_at`, `consecutive_failures`, `scan_started_at`) - Basis fuer die Scan-Fehleranzeige (SF-2) in W4

Produktionsreife Welle 4 (Scanner + stille Fehler, siehe docs/produktionsreife/UEBERGABE.md):

- Dual-Stack: IPv4 gewinnt bei `merge_sources` fuer `ip`, die IPv6-Adresse landet in `ip6` (vorher verlor ein Geraet mit v4+v6 seine IPv4); TR-064-IPv4 schlaegt erkannte IPv6 ebenfalls (C-4)
- Leere/gescheiterte Erkennung setzt bei online Bestand nichts mehr offline und loescht nichts mehr (SF-1): ERROR + Sperre nur wenn keine Subnetze bekannt oder Sonden-Binaerdateien fehlen, sonst WARNING und normaler Offline-Uebergang (ein wirklich leeres Netz zeigt weiter offline)
- Scanfehler landen in `scan_state` (`last_error`, `last_error_at`, `consecutive_failures`, bei Erfolg zurueckgesetzt) und in `/api/scan/status`; Docker-Healthcheck (nur lesende DB-Verbindung) ist ab 3 Fehlern unhealthy (SF-2); haengende Scans (`scanning=1` laenger als max(30 Min, 3x Intervall)) sind unhealthy und in `/api/scan/status` als `stale_scanning` markiert (SF-3/K-9)
- `last_seen` wird nur noch bei online gesetzt (C-5); die Aufbewahrung nutzt bei leerem `last_seen` das `first_seen`, sonst wuerden offline gemeldete TR-064-Hosts nie geloescht
- Benachrichtigungen: HTTP ab 300 (inkl. Redirects) und Verbindungsfehler gelten als Fehlschlag, `notify_new_devices` liefert bool, Zustellstatus liegt persistent in `last_notify_status`/`last_notify_at` (Anzeige in der UI folgt in W5) (SF-5)
- Grosse IPv6-Netze: die nach dem ff02::1-Multicast neu berechnete NDP-Tabelle geht ins Ergebnis ein (C-8); SNMP-CAM ignoriert Uplink-Ports (mehrere MACs) sowie MACs anderer Switches und des Gateways (C-9); eigene Portliste wird auf 1-65535 validiert, Maximum fuer `port_top` (1040) dokumentiert (C-13)
- Stille Fehler im Scanner loggen jetzt: fehlende Binaerdateien (ping/ip/snmpwalk/arp) einmal je Lauf als WARNING (`logsetup.warn_once`), erwartbare DNS/mDNS-Fehlschlaege und Sondenfehler als DEBUG mit exc_info (SF-8/TL-1); WAN-Werte werden bei TR-064-Ausfall geleert statt vom letzten Lauf zu stehen
- PDF-Export: nur Bild-Lesefehler (`UnidentifiedImageError`/OSError mit Bild) werden als 422 gemeldet, echte Serverfehler landen mit `log.exception` als 500 (N-4); Entrypoint meldet eine fehlgeschlagene chown-Rechtepruefung als WARN statt sie still zu uebergehen (SF-7); Auto-Exportziel bleibt per realpath-Pruefung im Datenverzeichnis (T-6)
- Tests: `run_once`/Hauptschleife abgedeckt (Notify nur fuer neue Nicht-VPN-Nicht-Whitelist, `scanning=0` nach Fehler, Schleife ruft `run_once`) (T-2), Retention-Grenzen 29/31 Tage + online bleibt + Ereignis-Grenze (T-3), Auto-Export-Dateien/Inhalt/Pfad (T-6)

Produktionsreife Welle 5 (Oberflaeche, siehe docs/produktionsreife/UEBERGABE.md):

- Neuer zentraler API-Client `app/static/api.js` (Q-10): `apiJson()` wirft `ApiError` bei `!ok` und Netzwerkfehlern; alle Speichervorgaenge zeigen Fehler sichtbar in `role="alert"` (`#app-alert`) mit Server-Detail, die Eingabe bleibt erhalten und es wird nicht neu geladen (F-3/SF-6); Netzwerkfehler zeigen ein Offline-Banner, `init()` bindet die Handler vor den Requests und stirbt nicht mehr an einem fehlenden `/api/meta` (F-4)
- Veraltete Antworten werden verworfen (Sequenzzähler in `loadDevices`/`showDetail`, F-1); Tabellen-Neuaufbau stellt Fokus, Wert und Cursor der bearbeiteten Zelle wieder her (F-2); Auto-Layout verwendet gespeicherte x/y je Knoten, nur unpositionierte landen im Baum (F-5); Karten-Refresh passt Zoom/Ausschnitt nicht mehr an und schliesst das Detailfenster, wenn das Geraet weg ist (F-6); Kinderzahlen werden einmal je Render berechnet statt pro Knoten `devices.some` (kubisch) - 1000 Geraete rendern unter 1 s (F-7)
- Tastatur/A11y: Enter auf Links/Buttons in Tabellenzeilen wird nicht mehr verschluckt, Kopfzellen sind fokussierbar mit `aria-sort` und per Enter sortierbar (F-8); Seitenleiste setzt den Fokus ins Panel, Escape schliesst und gibt den Fokus an den Opener zurueck, Edit-Felder haben `aria-label`, Tabs `aria-controls` (F-9)
- Kontrast: Log-Stufen und VPN-Badge haben in beiden Themes >= 4,5:1 (theme-abhaengige Farben, geprueft in `tests/test_a11y_css.py`), Druck erzwingt helle Variablen + `white-space: normal` (F-10/F-11); Embed-Ansicht blendet PDF/Export/Bearbeiten aus und haengt den Token an die Exportlinks (F-12)
- i18n: feste deutsche Texte in Schluessel umgezogen, Zeitstempel per `Intl.DateTimeFormat(LANG)` (F-13/F-14), Paritaets-Test: alle 6 Sprachen gleiche Schluesselmenge, jede Kategorie hat `cat.*` (Q-11); Sprach-Fallback in app.js und login.js angeglichen
- Einstellungen: werden einmal je Oeffnen geladen (Tabwechsel leert nichts mehr), `settings-msg` wird beim Tabwechsel geleert, gespeichertes Theme wird sofort angewandt (F-15); Secrets (TR-064-Passwort, SNMP-Community) werden als `{"configured": bool}` behandelt mit "Loeschen"-Button - explizites `null` im PATCH loescht den gespeicherten Wert serverseitig (Zeile weg, S-8); `auth_enabled`-Schalter aus der UI entfernt (S-9); Zustellstatus der Alarme in den Einstellungen sichtbar (SF-5, Wert kommt ueber `/api/scan/status`)
- Mobil: `100dvh` statt `100vh` + Breakpoint fuer schmale Anzeigen, `#log-status` mit Schreibschutz, keine ueberlappenden Scan-Status-Abfragen (F-16); toter Code entfernt (`groupOf`, ungenutzte catch-Variablen, TL-4)
- D-5: cytoscape steht jetzt in `package.json` (3.35.0, via Dependabot/npm ueberwacht), `npm run update:vendor` (`scripts/update_vendor.mjs`) kopiert `dist/cytoscape.min.js` mit SHA-256-Pruefung nach `app/static/vendor/`, THIRD_PARTY.md nennt Version + Hash; eslint ignoriert `vendor/`
- Tests: `tests/ui/` (12 Dateien, laufen in `tests/ui_dom_check.mjs` mit): api_errors, table_edit, layout_positions, map_refresh, keyboard, focus_a11y, render_perf, embed_mode, i18n_parity, layout_responsive, settings_form, vendor_version; plus Kontrast-/Print-Tests in `test_a11y_css.py` und Secret-Null-Test in `test_settings_api.py`

Produktionsreife Welle 6 (Testluecken + Mutanten, siehe docs/produktionsreife/UEBERGABE.md):

- `scripts/mutants.sh` neu: Kill-Liste M10, B2, B3, M11, R1, R2, R3, F4, F5, F6, F7 - jeder Mutant wird einzeln auf eine Repo-Kopie gepatcht und gegen die zugehoerigen Tests gejagt; kompletter Lauf: ALLE 11 MUTANTEN GETOETET (F7 haengt ohne run_once -> Timeout zaehlt als Kill)
- T-4/T-15: `tests/test_session_expiry.py` - abgelaufene Sitzung wird auch ohne Prune mit 401 abgelehnt (M10-Killer: `test_expired_session_rejected_without_prune`); autouse-Fixture `clean_auth_state` in `tests/conftest.py` leert `auth.SESSIONS` und den Prune-Zeitpunkt zwischen Tests (`test_sessions_isolated_between_tests`)
- B2/B3: Struktur-Test `tests/test_public_surface.py::test_jede_schreibende_api_route_traegt_require_auth` - jede mutierende /api-Route muss `require_auth`/`require_auth_or_token` als explizite Dependency tragen (die Middleware allein ist kein ausreichender Nachweis)
- T-16: jsdom `tests/ui/scan_indicator.mjs` (scanning=1 -> Klasse `running` + Text; Wechsel auf 0 mit neuem last_scan ruft `loadDevices()` - b454ca8), `tests/ui/hidden_css.mjs` (`[hidden]{display:none!important}` - 40f10cb), TCP-Sonde gegen lokalen Socket (`tests/test_network_paths.py::test_tcp_probe_sweep_against_local_socket` - e885216), PDF-Umbruch langer Zellen (`tests/test_pdf_errors.py::test_pdf_long_text_is_wrapped_not_overlapping` - 3846cc9)
- T-7: `tests/test_e2e_scan_api.py::test_scan_result_visible_via_api` - collect_devices gepatcht, `run_once`, dann GET /api/devices, /api/device/{mac}, Export JSON + PDF, /api/scan/status
- T-9: `tests/test_network_paths.py` - `tcp_probe`/`tcp_probe_sweep`/`scan_ports` gegen echte Sockets auf 127.0.0.1; aufgezeichnete Ausgaben von `ip addr`/`ip -6 neigh`/`ping`/`snmpwalk` als Fixtures in `tests/fixtures/net/`; `ports.py` und `snmp.py` jetzt je 96% Coverage (>80%)
- T-11: `tests/test_parsers_property.py` (hypothesis, bereits im Dev-Set): `mdns.parse_packet`/`parse_mdns_answers`/`_decode_name` werfen bei Zufallsbytes nie und haengen nie, SOAP-Antworten werfen nur `TR064Error`, `normalize_mac` idempotent
- T-8/T-14: jsdom wartet in `tests/ui_dom_check.mjs` auf Bereitschaft (GET /api/devices) statt festem 200-ms-sleep; Literal-/Konstanten-Tests (test_a11y_css, test_hardening, test_security_v160) als billige Wachposten markiert; `check_web` in test_hardening nutzt einen frei gewaehlten geschlossenen Port statt Port 1
- T-12/T-13: `tests/test_load.py::test_500_devices_list_under_budget` (500 Geraete: Liste/Export/Detail je unter 10 s), `tests/test_api_contract.py` (Schluessel-Snapshots von /api/devices, /api/meta, /api/settings; Secrets nur als `{"configured": bool}`); jsdom-Fixture aus der echten API erzeugt und committet (`tests/fixtures/api_devices_sample.json`), DEVS liegt in `tests/ui/devs_fixture.mjs`, Paritaets-Test `tests/ui/fixture_parity.mjs`
- Stand nach W6: 385 pytest (Coverage 90,1%, Schwelle 84%), ALL UI CHECKS PASSED (15 tests/ui-Module), `scripts/gate.sh` 10x aufeinanderfolgend gruen

Produktionsreife Welle 7 (Struktur + Typen, siehe docs/produktionsreife/UEBERGABE.md) - Verhalten bleibt identisch (Charakterisierungstests pinnen alte Ausgaben):

- Q-3: Scanner-Pipeline neu in `app/scanner/pipeline.py` - reine Stufen (`gather_raw`, `endpoints_for`, `fetch_tr064_stage`, `port_plan_for`, `scan_ports_stage`, `names_mdns_stage`, `snmp_stage`, `finalize`); `run.py` haelt nur noch `run_once`/`apply_scan`/`apply_retention`/`main` und re-exportiert die Pipeline-Namen (bestehende Imports/Patches greifen weiter). Charakterisierung: `tests/test_pipeline.py::test_collect_devices_output_unchanged`
- Q-14: `discover` je Sonde zerlegt (`_probe_subnet_v4`/`_probe_subnet_v6`/`_devices_from_live`), `classify` in Score-Helfer mit den bestehenden Regeltabellen (`_score_gateway_mesh`/`_score_mdns`/`_score_hostname`/`_score_vendor`/`_score_ports`/`_pick_best`), `tr064.parse_mesh` in `_parse_nodes`/`_parse_links`/`_resolve_attachment`/`_node_summary`; Charakterisierung: `tests/test_categorize.py::test_rule_order_unchanged` + Snapshot-Parametrisierung. Alle `noqa: C901` entfernt - keine Funktion ueber Komplexitaet 15 (ruff C90)
- Q-4: `api.py` ist nur noch Compat-Re-Export; Routen liegen in `app/routers/` (devices, scan, export, settings, tokens, meta), Registrierung in `app/web.py`; Fachlogik in `app/services/` (`authz.py` Token-Scope, `devices.py` Listenfilter + `check_parent`); neue db-Helfer `device_exists`, `list_rooms`, `update_device`, `reset_layout`, `parent_chain`; `web.py::create_app` in `_register_middleware`/`_register_pages` zerlegt. Routentabelle gepinnt: `tests/test_routes_inventory.py::test_route_table_unchanged` + `test_no_unreferenced_routes` (`/api/health` Healthcheck, `/api/rooms` bewusst gehalten - siehe docs/entscheidungen.md)
- Q-2: `validate_settings` als `validation.validate_patch(data)` mit einzelnen Check-Helfern; Meldungen woertlich gleich
- TL-5: `app/types.py` mit `DeviceRow`/`Device`/`DeviceDetail` (TypedDict) + `response_model=` an devices/device/meta/health/categories/sites/scan-status/tokens/rooms; `uv run mypy --strict app` gruen (war 162 Fehler), neuer Gate-Schritt
- Q-16: DB-Alt-Aliase `subnet`/`fritz_url` werden beim Start auf `subnets`/`fritz_urls` migriert (`db._migrate_setting_aliases`, Tests `test_legacy_alias_migrated*`); env-Aliase bleiben deprecated (docs/entscheidungen.md)
- Q-13: nur als Entscheidungsvermerk in `docs/entscheidungen.md` (Kategorienamen, Logger, NETZ\_-Praefix bleiben in dieser Kampagne)
- Stand nach W7: 416 pytest, `mypy --strict app` 0 Fehler, ruff C90 ohne Ausnahmen, gate gruen

Produktionsreife Welle 8 (Doku, siehe docs/produktionsreife/UEBERGABE.md) - kein Laufzeitverhalten geaendert ausser D-3:

- N-6: `docs/03-sicherheit.md` korrigiert - oeffentliche Endpunkte beschrieben (S-10), globale Login-Sperre hinter Proxy + `X-Forwarded-For`/`NETZ_FORWARDED_ALLOW_IPS` (S-13/S-5), Dateirechte 0600 und Klartext-Secrets in der DB (S-17), `GET /api/settings` ohne Klartext-Secrets + Token-Scope mit 404 auf Detail (S-8/S-1), Token-Redaction im Zugriffslog (S-12), Lieferkette aktualisiert (uv.lock, zweistufiges Dockerfile ohne `apt-get upgrade`); Restrisiko TR-064 HTTPS-zu-HTTP-Fallback (S-2, E-3=C) in Abschnitt 4 aufgenommen
- D-1: README/README.en ohne gepinnte Versionen (Platzhalter `<X.Y.Z>`), Version zentral in `app/__init__.py` dokumentiert
- D-3: `/docs` und `/openapi.json` abgeschaltet (`docs_url=None, openapi_url=None` in `app/web.py`), in `docs/entscheidungen.md` dokumentiert; `[Unreleased]` im CHANGELOG bleibt
- D-4: Umgebungsvariablen-Referenz generiert aus `app/settings_schema.py` (`scripts/gen_env_table.py` -> `docs/05-betrieb.md` Abschnitt 7), verlinkt aus README, allen 6 Handbuechern und `docs/01-anforderungen.md`; `/api/logout` und `GET /api/rooms` in den API-Tabellen ergaenzt; Handbuch-Korrekturen zu Dedupe (K-3), TR-064-Fallback (E-3=C: WARN je Lauf + Port 49443), Health ohne Metadaten, token-geschuetzten Pfaden
- D-10: neue `docs/05-betrieb.md` (Runbook: WAL-sicheres Backup, Upgrade, Rollback, Monitoring, Env-Referenz) und `docs/06-architektur.md` (Komponenten, Datenfluss, Modulstruktur, Sicherheitsgrenzen, Teststrategie); Release-Checkliste in CONTRIBUTING.md
- neue `tests/test_docs.py` (README-Version, `[Unreleased]`, Env-Referenz-Deckung + Aktualitaet, Ops-Doku, Sicherheitsdoku 2.3, Handbuch-Paritaet 6 Sprachen, docs_url aus); `prettier --check` (Markdown) als neuer Gate-Schritt

## [1.6.17] – 2026-11-26

TR-064 TLS-Zertifikatsprüfung auch in der Web-UI schaltbar (PR #108).

## [1.6.18] – 2026-11-26

TR-064 https→http-Fallback jetzt auch für WAN und Mesh + Port-Hinweis 49443 (PR #111).

### Behoben

- **TR-064 https→http-Fallback jetzt für alle Calls:** Bisher nur die Hostliste; WAN (`fetch_wan`) und Mesh (`fetch_mesh`) schlugen bei `https://…:49000` (Klartext-Port, `SSL: WRONG_VERSION_NUMBER`) fehl. Neu: `fetch_wan_with_fallback`/`fetch_mesh_with_fallback` + `tr064_tls_hint()` — Log-WARN enthält bei TLS/Port-Problemen den Hinweis „HTTPS-Port ist 49443, nicht 49000", zusätzlich Endpunkt-Warnung beim Scan-Start, wenn ein Endpunkt `https://…:49000` nutzt. 3 Tests. Doku: Handbuch 6 Sprachen (Port-Warnung im HTTPS-Absatz), READMEs.

### Dokumentiert

- **TR-064 HTTP 401 trotz korrektem Passwort — Ursache Sperre nach Fehlversuchen + Lösung dokumentiert:** `tr064_401_hint()` im Log ergänzt um den Hinweis, dass die FRITZ!Box den Benutzer nach mehreren Fehlversuchen kurzzeitig sperrt (Brute-Force-Schutz) und eine erfolgreiche Anmeldung als TR-064-Benutzer im Web-UI die Sperre aufhebt (alternativ einige Minuten warten; System → Ereignisse). Handbuch (6 Sprachen: Mesh-Absatz + Troubleshooting-Tabelle) und READMEs ergänzt. 1 Test-Assertion erweitert.

### Hinzugefügt

- **TR-064 TLS-Option jetzt auch in der Web-UI:** Häkchen „TLS-Zertifikatsprüfung abschalten“ (`NETZ_TR064_INSECURE_TLS`) in den Einstellungen, Gruppe TR-064, mit MITM-Warnhinweis (i18n 6 Sprachen); serverseitig in `SAFE_SETTINGS`/`SettingsPatch`/`OVERRIDABLE` (runtime ohne Neustart). Tests: API-Roundtrip + UI-DOM. Doku: Handbuch-Tabelle 6 Sprachen, READMEs.

Alle relevanten Änderungen an fox_netmap. Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
Versionierung nach [SemVer](https://semver.org/lang/de/). Frühere Versionen siehe
[GitHub-Releases](https://github.com/KaiDeWitzka/fox_netmap/releases).

## [1.6.16] – 2026-11-26

TR-064 über HTTPS nutzbar (PR #106): TLS-Abschwächung bewusst wählbar via `NETZ_TR064_INSECURE_TLS`.

### Hinzugefügt

- **TR-064 über HTTPS nutzbar, TLS-Abschwächung bewusst wählbar:** Neues Setting `NETZ_TR064_INSECURE_TLS` (Default `false` = Zertifikatsprüfung an). Bei `true` wird `verify=False` nur für die TR-064-Calls (Hosts, WAN, Mesh) gesetzt, damit das selbstsignierte FRITZ!Box-Zertifikat an `NETZ_FRITZ_URL=https://…:49443` akzeptiert wird. Risiko (MITM im LAN) wird beim Scan als WARN geloggt und in der Doku benannt (Handbuch 6 Sprachen, READMEs). 5 Tests (verify-Default/-Weitergabe in Hosts/WAN/Mesh, Settings-Parsing).

## [1.6.15] – 2026-11-25

VPN-Pool automatisch bei TR-064 (PR #103) + klarerer HTTP-401-Hinweis im Log (PR #104).

### Verbessert

- **VPN-Erkennung ohne manuelle Konfiguration:** Bei konfiguriertem TR-064 (FRITZ!Box mit User/Pass) und `NETZ_VPN_POOL=off` wird automatisch `auto` angenommen (FRITZ!-Konvention: letzte Oktett ≥ 201 im Gateway-/24). WireGuard-Peers (.201+), die nicht in TR-064 auftauchen, bekommen so ohne extra Einstellung das VPN-Badge, den gestrichelten Rand, keinen „neues Gerät“-Alarm und werden nicht als Ziel der Internet-Kante verwendet (Kategorie „Router“ bei Hostname fritz.box @ .201). Explizit konfigurierter Pool gewinnt weiterhin. Log-Hinweis im Scanner. Hinweis: TR-064 meldet den DHCP-Bereich der Box nicht — bei erweitertem DHCP-Pool (z. B. bis .220) ist `auto` unzutreffend, dann expliziten Bereich setzen (z. B. `192.168.178.221-192.168.178.254`). 1 Test + Doku (Handbuch 6 Sprachen, READMEs).
- **TR-064 HTTP 401 im Log verstaendlicher:** `tr064_401_hint()` haengt an die WARN-Meldungen (Mesh + allgemein) einen konkreten Hinweis an: TR-064-Benutzer braucht laut AVM die Berechtigung „App“/„Phone“ (am einfachsten Admin-Rechte) plus die globalen Schalter „Zugriff fuer Anwendungen zulassen“ und „Statusinformationen ueber UPnP uebermitteln“ (Heimnetz → Netzwerk → Netzwerkeinstellungen); manche Modelle lehnen einzelne Actions mit 401 ab. 1 Test. Doku: Mesh-Absatz im Handbuch (6 Sprachen).

## [1.6.14] – 2026-11-25

Räume/Ebenen pro Gerät + Karten-Performance (PR #98 Clutter-Skalierung, PR #99 room-Feature + Performance >200 Geräte).

### Neu

- **Räume/Ebenen pro Gerät:** neues Feld `room` (DB-Migration, max. 64 Zeichen) — setzbar im Geräte-Detail (`ed-room`) und per `PATCH /api/device/{mac}`; Liste via `GET /api/rooms`. Sichtbar als Tabellen-Spalte („Raum“), im JSON/CSV-Export (`room`), als Filter in der Filterleiste (`room`-Parameter in `/api/devices` + Exports) reine Zusatzinformation für die Tabelle (Spalte, Export, API-Filter `room`; Menüleiste ohne Raum-Filter; Karte unberührt). Dazu **Bearbeiten-Modus der Tabelle** (Button „Bearbeiten“: Kategorie/Notiz/Raum direkt in der Tabelle editieren, sofort per PATCH gespeichert). Scanner überschreibt `room` nicht. i18n in 6 Sprachen.

### Verbessert

- **Performance ab ~200 Geräten:** Tabelle rendert per DocumentFragment, gespeicherte Positionen laden ohne Animation (`preset animate:false`). Karten-Layout unverändert wie in v1.6.13 (fixe Knotengröße/Abstände).

### Doku

- Handbuch (alle 6 Sprachen, Abschnitt 6 „Räume/Ebenen“) + README (de/en): Doku zum Raum-Feature; Karte-Gruppierung nach Raum, Raum-Filter, Exporte.

## [1.6.13] – 2026-11-25

Karten-Fix (PR #96): Internet-Kante landet nicht mehr am VPN-Knoten; Doku-Empfehlung zu `NETZ_VPN_POOL` in Handbuch (6 Sprachen) + READMEs.

### Behoben

- **Karte: Internet-Kante landet am VPN-Knoten statt am Router:** `routerTargetId()` hat per TR-064-Endpunkt-Hostname (z. B. `fritz.box`) auch VPN-Clients (`.201+`, `vpn=1`) als Router-Ziel akzeptiert. VPN-Knoten werden jetzt in allen Fallbacks ausgeschlossen; ohne Gerätetrefffer landet die Kante am Gateway (Gerät mit Gateway-IP bzw. virtueller Gateway-Knoten). 1 UI-Test.

### Doku

- Handbuch (alle 6 Sprachen) + README (de/en): Empfehlung zu `NETZ_VPN_POOL` ergänzt — `auto` bei FRITZ!Box-VPN-Clients (.201+ im Gateway-/24), eigenes VPN-Subnetz als CIDR (z. B. `192.168.179.0/24`).

## [1.6.12] – 2026-11-24

SQLite-Thread-Fix (PR #94): `check_same_thread=False` gegen `ProgrammingError` im Web-Container; Doku zu `NETZ_SQLITE_JOURNAL` in den READMEs (PR #93).

### Behoben

- **SQLite `ProgrammingError: ... can only be used in that same thread` im Web-Container (`/api/scan/status` -> 500):** FastAPI/anyio fuehrt synchrone Generator-Depends (`get_conn`) mit Enter und Exit in unterschiedlichen Worker-Threads aus. `db.connect()` setzt jetzt `check_same_thread=False` (pro Request eine Connection, sequentiell genutzt; Locking ueber Datei + busy timeout). 1 Test.

### Doku

- README (de/en): `NETZ_SQLITE_JOURNAL` in die Env-Liste aufgenommen + Troubleshooting-Hinweis (`disk I/O error` auf Docker-Desktop-/NAS-Mounts -> `delete`).

## [1.6.11] – 2026-11-24

SQLite-Fix v2 (PR #91): echte Schreibprobe beim Connect, WAL->DELETE-Fallback, klare Fehlermeldung bei nicht beschreibbarem Datenverzeichnis; Dedupe nicht mehr fatal.

### Behoben

- **SQLite `disk I/O error` (RunTipi: beide Container crashen beim ersten DB-Schreibzugriff):** Journal-Modus wird per echter Schreibprobe (`BEGIN IMMEDIATE`) geprueft, bei Fehler Fallback WAL -> `journal_mode=DELETE`; schlaegt auch das fehl, klare Fehlermeldung im Log (Datenverzeichnis nicht beschreibbar -> Volume-Mount /data rw pruefen). Ausserdem ist das Dedupe beim Start nicht mehr fatal. Erzwingen mit `NETZ_SQLITE_JOURNAL=wal|delete|auto`. 6 Tests.

## [1.6.10] – 2026-11-24

SQLite-Stabilität im Container (PR #89): WAL-Fallback auf `journal_mode=DELETE` bei `disk I/O error`.

### Behoben

## [1.6.9] – 2026-11-24

Karte: Internet-Knoten wird bei TR-064-WAN mit dem Router verbunden (PR #86); CI image-scan gegen leere IMAGE-Env gehärtet (PR #87).

### Neu

- **Internet ↔ Router auf der Karte:** Liest TR-064 den WAN-Status (z. B. FRITZ!Box), verbindet die Karte den Internet-Knoten mit dem Router — über die Gateway-IP oder den TR-064-Endpunkt (Hostname/IP wie „fritz.box“, auch wenn das Gateway nicht in der Geräteliste steht; neues Feld `wan_endpoint` in `/api/meta`). WAN-Status ≠ „Connected“ → Internet-Knoten offline.

### Behoben

- **CI `image-scan.yml`:** `docker pull`/Trivy gegen leere `IMAGE`-Env gehärtet (Fallback auf `ghcr.io/kaidewitzka/fox_netmap` hartkodiert, Pulls einzeln mit `set -x`) — der Scheduled-Run 2026-11-23 schlug sonst mit „docker pull requires 1 argument“ fehl.

## [1.6.8] – 2026-11-23

CI-Security nach dem Go-public: CodeQL-Workflow im Repo (SHA-gepinnt) + CodeQL-Alert #1 gefixt (PRs #83, #84).

### Neu

- **CodeQL-Workflow im Repo:** `.github/workflows/codeql.yml` (Python + JavaScript, push/PR auf `main` + woechentlich; `github/codeql-action` v4.39.4 per SHA gepinnt). Default-Setup in den GitHub-Settings deaktiviert; Alerts landen im Security-Tab.

### Behoben

- **CodeQL `js/bad-tag-filter` (Security-Alert #1):** Test-Regex in `tests/ui_dom_check.mjs` jetzt case-insensitive (`/<script>/i`) — erkennt auch `<SCRIPT>`-Tags; UI-Checks weiterhin grün.

## [1.6.7] – 2026-11-23

Go-public (PR #81): Repository öffentlich (MIT), Anonymisierung von Tests/Doku/Screenshots, Secret-Scan-CI (gitleaks, volle History), Community-Dateien.

### Go-public-Vorbereitung

- **Anonymisierung:** echte WAN-IP, v6-Präfix, Hostnamen (`mrrobot`) und MACs aus Tests, Doku
  und Screenshots entfernt (TEST-NET-Adressen `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.10`,
  `2001:db8::/32`, Beispiel-MACs `02:00:00:…`); echte Screenshot-PNGs entfernt, Doku verweist auf
  die schematischen SVGs
- **Secret-Scan in der CI:** `.gitleaksignore` (False Positive `auth_pass="secret"` in
  `tests/conftest.py`) + Workflow `gitleaks.yml`: gitleaks-Binary aus gepinntem Release v8.24.3 mit SHA-256-Checksummen-Prüfung (gitleaks-action v3 ignoriert `--log-opts`), volle History via
  `--log-opts="--all"`)
- **Community-Dateien:** `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, Issue-Templates (Bug/Feature),
  PR-Template
- **SECURITY.md:** Supported Versions aktualisiert (1.6.x), Meldung via Private Vulnerability Reporting
- **READMEs:** GHCR-Paket öffentlich — `docker pull` ohne Login
- **Repository public:** MIT-Lizenz, GitHub Secret Protection + Push Protection + Private Vulnerability Reporting + Dependabot in den Settings aktiviert, GHCR-Paket `fox_netmap` public (Pull ohne Login)

## [1.6.6] – 2026-11-22

Karte: Subnetz-Gruppen starten auf Raster (keine Überlappung), Geräte ohne IP erst per Haken sichtbar (PR #79).

### Geändert

- **Karte: Subnetz-Gruppen überlappen nicht mehr zu Beginn** — beim Gruppieren bekommen die
  Rahmen ein eigenes Raster (Position pro Subnetz), Kinder ohne gespeicherte Position stehen
  ringförmig um das Gruppenzentrum.
- **Karte: Geräte ohne IP erst auf Wunsch sichtbar** — neue Checkbox „Ohne IP ausblenden“
  (Gruppe „Karte“, Default an, persistiert in `fox_noip`): Geräte ohne IP (z. B. nur per TR-064
  bekannte Namen wie `PC-76-84-…`) erscheinen erst auf der Karte, wenn man den Haken entfernt;
  in der Tabelle bleiben sie immer sichtbar.

## [1.6.5] – 2026-11-22

IPv6-Fund in großen v6-Netzen (SLAAC/EUI-64, ff02::1, DNS-AAAA), README zweisprachig (de/en), Settings-Menü nach Schwerpunkten gruppiert (PRs #76, #77).

### Geändert

- **Einstellungen nach Schwerpunkten gruppiert:** Das Settings-Formular ist jetzt in 7
  `<fieldset>`-Gruppen mit Legende gegliedert (Allgemein · Scan · TR-064 · SNMP · Alarme ·
  Exporte/Standorte/VPN · OUI), i18n in allen 6 Sprachen. Alle Feld-IDs unverändert.

### Neu

- **IPv6-Fund bei großen Netzen verbessert:** zusätzlich zu NDP/Gateway jetzt `ff02::1`-Multicast-Ping,
  **SLAAC/EUI-64-Kandidaten pro bekannter MAC** (aus ARP/TR-064) im konfigurierten v6-Subnetz per `ping6`
  und **DNS-AAAA pro Hostname** (per ping6 verifiziert). Gefundene globale v6-Adressen landen in
  `devices.ip6` und erscheinen in Tabelle, Detail-Panel und Export. (Bisher war die NDP-Tabelle oft nur
  mit Link-Local-Einträgen gefüllt → scheinbar „keine IPv6“.)
- **README zweisprachig:** `README.md` (Deutsch) + `README.en.md` (Englisch), mit gegenseitigem Sprach-Link.

## [1.6.4] – 2026-11-22

App-Icon (Fuchs + Netzwerk) und IPv6-Spalte in der Tabelle (PR #74).

### Neu

- **App-Icon:** Fuchs-Kopf mit Netzwerk-Motiv als SVG (`app/static/favicon.svg`) — Favicon in `index.html` und `login.html`, Logo im Header und auf der Login-Seite.
- **IPv6 in der Tabelle:** neue Spalte „IPv6“ direkt nach der IP-Spalte (Wert aus `devices.ip6` via NDP-MAC-Match, „–“ wenn keine bekannt).

## [1.6.3] – 2026-11-22

VPN-Erkennung, `link_port` im Export, Scan & gehärtetes Image bei jedem Merge auf `main`, zweizeiliger Header (PRs #69–#72).

### Geändert

- **Header zweizeilig nach Themenschwerpunkten gruppiert:** Zeile 1 „Ansicht“ (Logo + Versionsnummer,
  Karte/Tabelle/Log, Suche, Filter, Nur online, Scan-Status), Zeile 2 „Karte“ (Gruppierung, Layout),
  „Aktionen“ (Scan, JSON/CSV/PDF, Drucken) und „App“ (Theme, Sprache, Einstellungen, Logout).
  Der **Einstellungen-Button** ist jetzt deutlich sichtbar (⚙-Icon + Label, Akzent-Rahmen).

### Neu

- **VPN-Erkennung:** TR-064-Schnittstellentyp „VPN“ (z. B. FRITZ!Box IPSec .201) markiert Geräte als
  VPN-Client — protokollbasiert, ohne Pool-Annahme. Optional zusätzlich Adresspool-Heuristik über das
  neue Setting `vpn_pool` (`NETZ_VPN_POOL`, Default `off`; `auto` = FRITZ!-Konvention: letzte Oktett ≥ 201
  im /24 des Gateways; auch CIDRs und Bereiche `a-b`, kommagetrennt). Damit lassen sich auch
  WireGuard-Peers (.202) erfassen, die TR-064 nicht meldet.
- **Anzeige:** VPN-Geräte tragen ein „VPN"-Badge in der Tabelle, einen gestrichelten Rand in der Karte,
  eine Zeile „VPN-Verbindung“ im Detail-Panel und ein `vpn`-Feld in JSON/CSV/API. Neue Spalte
  `devices.vpn` (DB-Migration automatisch).
- **Alarme:** VPN-Geräte lösen keinen „neues Gerät“-Alarm aus (kommen und gehen mit dem Tunnel);
  sie werden stattdessen als „neues VPN-Gerät (kein Alarm)“ ins Log geschrieben.
- **Export:** `link_port` (konkreter Anschluss am Elternknoten aus dem FRITZ!Box-Mesh, z. B. `LAN:2`
  oder `AP:5G:0`) ist jetzt auch in JSON- und CSV-Export enthalten.

### CI / Supply Chain

- **Scan & Image bei jedem Merge auf `main`:** neuer Workflow `main-scan.yml` baut das gehärtete Image,
  führt das Trivy-Gate aus (fixbare CRITICAL/HIGH → Abbruch), erzeugt SBOM (CycloneDX + SPDX) und
  Trivy-Bericht als Artefakt (30 Tage) und pusht das Multi-Arch-Image als `:main` / `:sha-<sha>` nach
  GHCR (mit SBOM-/Provenance-Attestierung) — nur nach grünem Gate.
- **Wöchentlicher Nachscan** (`image-scan.yml`) prüft jetzt `:latest` **und** `:main`.
- Doku aktualisiert: README (Releases), `docs/03-sicherheit.md` §2.9.

## [1.6.2] – 2026-11-22

Versionsnummer im UI-Header und IPv6-Adresse pro Gerät (PR #67).

### Neu

- **Versionsnummer im Header:** `fox_netmap vX.Y.Z` neben dem Titel; die Nummer kommt aus `/api/meta`
  und ändert sich mit jedem Release automatisch.
- **IPv6 pro Gerät:** IPv6-Adresse aus dem NDP-Cache über die MAC-Adresse zugeordnet (Link-Local-Adressen
  `fe80::` ausgeschlossen) in neuer Spalte `devices.ip6`. Sichtbar im Detail-Panel, in JSON/CSV-Export
  und API. Die Datenbank-Migration legt die Spalte beim Start automatisch an.

### Hinweise zum Update

- Keine Konfigurationsänderung nötig; bestehende Datenbanken werden migriert (`devices.ip6`).

## [1.6.1] – 2026-11-22

Neues Knotendesign der Karte nach dem Soll-Entwurf ([Plan](docs/plaene/v1.6.1-knotendesign.md)).

### Geändert

- **Knoten:** neutraler Kreis mit Kategorie-Symbol (Lucide, lokal in `app/static/icons.js`) statt farbiger Fläche
  und Emoji. Hubs (Router, Switch, Repeater/AP, Server/NAS, Internet) 40 px, Endgeräte 34 px. Für Clients
  Feinsymbole Laptop, Tablet und Spielkonsole.
- **Beschriftung zweizeilig:** Name (ab 20 Zeichen gekürzt, voller Name als Tooltip) und `IP · Kategorie`,
  dazu `(+N)` und `· offline`. Internet-Knoten mit `WAN <IP>`. Emojis aus allen sechs Sprachen entfernt.
- **Gateway als Wurzel** mit Ring in Akzentfarbe, nur für das Gerät mit der Gateway-IP. Repeater mit hellem Rand.
- **Offline:** Körper abgeblendet und gestrichelt, Beschriftung bleibt lesbar (vorher Deckkraft auf alles).
- **Kanten:** gerade, LAN durchgezogen, WLAN gestrichelt, Powerline gepunktet, zwischen Standorten blasser.
- **Subnetz-Rahmen:** Beschriftung `Subnetz · Standort (Anzahl)`.
- **Baum-Layout:** größere Abstände für die zweizeiligen Beschriftungen.
- **Übergänge** 150 ms für Auswahl und Hervorhebung, entfallen bei „Bewegung reduzieren“.

### Neu

- **Legende** unten links, einklappbar (`<details>`, Zustand in `localStorage` `fox_legend`, standardmäßig zu).
- **Tabelle:** Kategorie-Symbol vor dem Text; Druckansicht ohne Auswahlspalte und Mehrfach-Leiste.
- `THIRD_PARTY.md` mit den Lizenzen von Cytoscape.js, Lucide und Feather.

### Barrierefreiheit

- Kategorie nicht mehr nur über Farbe erkennbar (WCAG 1.4.1). Kontraste in beiden Themes automatisch geprüft:
  Text ≥ 4,5:1, Ränder und Symbole ≥ 3:1 (WCAG 1.4.3, 1.4.11).

### Sicherheit und Datenschutz

- Keine externen Quellen: Symbole als `data:`-URI aus festen Pfaden, CSP unverändert. Karten-Snapshot für den
  PDF-Export funktioniert weiter. Sicherheitskonzept §2.17, Datenschutzhinweis ergänzt.

### Dokumentation

- Benutzerhandbuch in sechs Sprachen (§2, §3, §18) mit echten Karten-Aufnahmen hell und dunkel, README mit Bild.

### Hinweise zum Update

- Keine Datenbank- oder Konfigurationsänderung. Gespeicherte Kartenpositionen bleiben; wer das neue Baum-Layout mit
  den größeren Abständen sehen will, nutzt den Knopf **↺ Layout**.
- Die API ist unverändert; Emojis gab es nur in der Oberfläche.

## [1.6.0] – 2026-11-22

Fasst die Vorab-Versionen rc.1 bis rc.3 zusammen und ergänzt die Mehrfach-Zuordnung. Erste Version der Reihe 1.6
mit `latest`.

### Überblick

- **Topologie:** FRITZ!Box-Mesh über TR-064, Anzeige von Anschluss und WLAN-Band, Switch-Heuristik (rc.1).
- **Gerätekategorien:** Punktesystem, mDNS-Dienstsuche, drei neue Kategorien, „Erkannt über“ (rc.2).
- **Sicherheit und Datenschutz:** Löschfrist für Ereignisse, gehashte Embed-Tokens, Gotify-Token im Header, SNMP
  ohne Standard-Community (rc.3).

### Neu: Mehrfach-Zuordnung von Hand

- In der Tabelle lassen sich Geräte über eine Auswahlspalte markieren (Kopf-Kästchen = alle) und gemeinsam einem
  Router, Switch oder Repeater zuordnen; `auto` hebt die manuelle Zuordnung auf. Neue Schnittstelle
  `POST /api/devices/connect`.
- Alles oder nichts in einer Transaktion. Unbekannte Geräte, unbekannte Ziele, Selbstbezug und Kreise werden
  abgelehnt; der Kreis-Test folgt der Kette über MAC und IP.
- Barrierefreiheit: Kästchen mit eindeutiger Beschriftung je Gerät, Leiste als beschriftete Gruppe, Ergebnis per
  `role="status"`, bedienbar mit Tab und Leertaste, ohne die Detailansicht zu öffnen.

### Geändert

- Die Einzelzuordnung im Detail-Panel (`PATCH /api/device/{mac}`) prüft jetzt ebenfalls, ob das Ziel existiert und
  keinen Kreis bildet. Vorher wurde jeder Wert gespeichert.

### Hinweise zum Update

- Gilt alles aus den Abschnitten rc.1 bis rc.3, vor allem: `NETZ_SNMP_COMMUNITY` setzen, wenn SNMP genutzt wird;
  vorhandene Embed-Tokens bleiben gültig, sind aber nicht mehr anzeigbar; Ereignisse älter als 90 Tage werden
  gelöscht (`NETZ_EVENT_RETENTION_DAYS=0` behält sie).
- Wer per API eine Zuordnung auf eine IP oder ein nicht vorhandenes Gerät setzt, erhält jetzt `422`. Bereits
  gespeicherte Zuordnungen bleiben unverändert.

## [1.6.0-rc.3] – 2026-11-22

Dritte Vorab-Version. Wird nicht als `latest` markiert.

### Sicherheit und Datenschutz

- **Löschfrist für Ereignisse:** Ereignisse werden nach `NETZ_EVENT_RETENTION_DAYS` Tagen gelöscht (Standard 90,
  `0` = nie), auch bei Geräten, die weiter online sind. Einstellbar in der Oberfläche.
- **Embed-Tokens gehasht:** In der Datenbank liegt nur noch ein SHA-256-Hash. Das Token wird nur einmal nach dem
  Anlegen angezeigt, die Liste zeigt die ersten 6 Zeichen. Löschen über `DELETE /api/tokens/{id}`.
- **Gotify-Token im Header** `X-Gotify-Key` statt in der URL. Benachrichtigungen folgen keinen Weiterleitungen;
  Fehler werden ohne URL und Token protokolliert statt still verworfen.
- **SNMP ohne Standard-Community:** `NETZ_SNMP_COMMUNITY` ist standardmäßig leer statt `public`. Ohne Community
  wird SNMP übersprungen, mit Hinweis im Log und in den Einstellungen.

### Hinweise zum Update

- Wer SNMP mit `public` genutzt hat, ohne die Community zu setzen, muss `NETZ_SNMP_COMMUNITY` jetzt setzen
  (Umgebung oder Einstellungen). In der Oberfläche gespeicherte Werte bleiben erhalten.
- Vorhandene Embed-Tokens werden beim Start gehasht. Bestehende Links bleiben gültig, das vollständige Token ist in
  der Liste aber nicht mehr sichtbar. Wer es nicht mehr hat, legt ein neues an.
- Beim ersten Scan werden Ereignisse älter als 90 Tage gelöscht. Wer sie behalten will, setzt vorher
  `NETZ_EVENT_RETENTION_DAYS=0`.

## [1.6.0-rc.2] – 2026-11-22

Zweite Vorab-Version. Wird nicht als `latest` markiert.

### Gerätekategorien

- **Drei neue Kategorien:** Repeater/AP, Mobilgerät, Multimedia (TV, Streaming, Konsole, Lautsprecher).
- **Punktesystem statt „erster Treffer gewinnt“:** Standard-Gateway > FRITZ!Box-Mesh-Rolle > mDNS-Modell > Hostname >
  mDNS-Dienst > Hersteller > Ports > private WLAN-Adresse. Details im Handbuch §11.
- **mDNS-Dienstsuche (DNS-SD):** eine Anfrage im lokalen Netz erkennt Drucker (`_ipp`), Cast-Geräte, AirPlay,
  HomeKit, Sonos und Apple-Modelle (`iPhone…`, `MacBook…`, `AppleTV…`).
- **Hostnamen nur am Wortanfang:** `string` ist kein Ring-Gerät, `honest` kein Nest mehr. Neue Muster u. a. für
  iPhone, iPad, Mac, PS5, webOS-TV, MagentaTV, HP-Standardnamen (`NPI…`) und Brother (`BRW…`).
- **Ports:** 53 allein macht kein Gerät mehr zum Router, SMB (445) allein gilt als Client. Zusätzlich werden 15
  eindeutige hohe Ports geprüft (z. B. 62078 iOS, 8009 Cast, 1400 Sonos), außer bei eigener Liste in `NETZ_PORTS`.
- **AVM-Geräte** außer dem Gateway gelten als Repeater/AP statt als Router.
- **„Erkannt über“** in der Detailansicht zeigt das entscheidende Signal (neue Spalte `devices.category_reason`).
  Eine von Hand gesetzte Kategorie hat weiter Vorrang.
- Repeater/AP zählt in Karte und Details als Netzknoten (Kinder-Liste, Baum).

### Hinweis zum Update

Beim ersten Scan nach dem Update werden alle Geräte ohne manuelle Kategorie neu eingeordnet. Durch die zusätzlichen
Ports kann einmalig das Ereignis „Ports geändert“ erscheinen.

### Sicherheit

- **Behoben:** Ein manipuliertes mDNS-Paket mit Zeiger-Schleife konnte den Hostnamen-Parser in eine Endlosschleife
  bringen. Jetzt höchstens 16 Sprünge; dazu Grenzen für Paketgröße, Paketzahl, Datensätze und TXT-Länge.

## [1.6.0-rc.1] – 2026-11-22

Vorab-Version zum Testen an einer echten FRITZ!Box. Wird nicht als `latest` markiert.

### Topologie

- **FRITZ!Box-Mesh über TR-064:** fox_netmap liest die Mesh-Liste der Box (`X_AVM-DE_GetMeshListPath`) und ordnet
  Geräte ihrem tatsächlichen Anschluss zu: Repeater, LAN-Port oder WLAN-Band. Priorität jetzt manuell > SNMP >
  Mesh > TR-064-Repeater > WLAN > Gateway. Abschaltbar mit `NETZ_FRITZ_MESH=false`. Benötigt laut AVM das Recht
  „App“ oder „Phone“ für den TR-064-Benutzer.
- **Switch-Heuristik:** Sieht die Box an einem LAN-Port mehrere Geräte und ist genau eines davon ein Switch, hängen
  die übrigen am Switch. Bei zwei Switches am selben Port bleibt alles beim Router.
- **Anschluss in der Detailansicht**, z. B. `WLAN · 5 GHz` oder `LAN · LAN 1` (neue Spalte `devices.link_port`,
  automatische Migration).

### Behoben

- **WLAN-Erkennung über TR-064 griff nie:** Die Box meldet den Schnittstellentyp als `802.11`, nicht als `wlan`.
  Jetzt werden `Ethernet`, `802.11` und `HomePlug` korrekt als `lan`, `wlan` und `plc` erkannt.

### Sicherheit

- Mesh-Abruf nur über relative Pfade (SSRF-Schutz), ohne Weiterleitungen, max. 5 MB; Session-ID wird nicht protokolliert.

### CI

- Tags mit Vorab-Kennung (z. B. `v1.6.0-rc.1`) erzeugen ein GitHub-Pre-Release und kein `latest`-Image.

## [1.5.4] – 2026-11-22

### Karte

- **Baum als Standard-Layout:** `auto` ordnet die Karte jetzt hierarchisch nach der Topologie an (Internet → Router →
  Switch/Repeater → Endgeräte), wie in den Anforderungen festgelegt. Bisher lief ein Kräfte-Layout (`cose`), das ein
  Netz mit vielen Geräten an einem Knoten als Strahlenkranz mit überlappenden Labels zeigte. Viele Endgeräte an
  einem Knoten stehen kompakt im Raster darunter, Geräte ohne Zuordnung unter dem Baum. `tree` nutzt dasselbe
  Verfahren, `force` bleibt als Kräfte-Layout wählbar. Gespeicherte Positionen haben in `auto` weiter Vorrang.
- **Kanten zeigen vom Vorgänger zum Gerät** (vorher umgekehrt). WLAN-Kanten gestrichelt, Internet-Anbindung kräftiger.

### Behoben

- **Router erschien doppelt als virtueller „Gateway“-Knoten:** Ein `connected_to` mit IP-Adresse wurde nicht auf das
  passende Gerät abgebildet. Jetzt gilt: MAC, IP, dann Hostname eines bekannten Geräts; nur ohne Treffer entsteht ein
  virtueller Gateway-Knoten. Die FRITZ!Box ist damit die Wurzel unter „Internet“.
- **Subnetz-Gruppierung blendete Kanten aus:** Bei aktiver Gruppierung (ab 25 Geräten automatisch) entfielen alle Kanten
  innerhalb eines Subnetzes; Kanten zwischen Subnetzen liefen nur von Rahmen zu Rahmen. Die Kanten zwischen Geräten
  bleiben jetzt erhalten.
- Kanten zu ausgeblendeten Geräten (z. B. „Nur online“) erzeugen keine falschen „Gateway“-Knoten mit MAC-Adresse mehr.

### Aus PR #59 (nach v1.5.3 gemergt)

- Auto-Subnetzgruppen ab > 25 Geräten, Labels unter Zoom 0,85 nur für Hubs, „Nur online“ standardmäßig an.

### Dokumentation

- Handbuch §3 und §12 (6 Sprachen): Layout, Kantenrichtung, Gruppierung; Steuerzeichen im deutschen Handbuch entfernt.

## [1.5.3] – 2026-11-21

Nachgetragen (Releases aus PR #55, #57, #58).

### Geändert

- PDF-Export ohne Überlappung, Ausrichtung hoch/quer wählbar (`POST /api/export/pdf`).
- Log-Ansicht mit Level-Farben (XSS-sicher), Karten-Entzerrung (kompaktere Knoten, dünnere Kanten, Labels ab Zoom 0,85).

## [1.5.2] – 2026-11-21

### Barrierefreiheit

- **`prefers-reduced-motion`:** Bei aktivierter Betriebssystem-Einstellung „Bewegung reduzieren“ keine Animationen
  und Übergänge mehr (WCAG 2.3.3). Der laufende Scan bleibt als ruhiger Punkt plus Text erkennbar.
- **Scan-Animation begrenzt:** Der Punkt pulsiert nicht mehr endlos, sondern dreimal (4,8 s) und bleibt dann stehen
  (WCAG 2.2.2 Pausieren, Beenden, Ausblenden).
- **Live-Region:** Der Scan-Status wird nur noch bei echter Änderung neu geschrieben; Screenreader lesen ihn nicht
  mehr alle 5 Sekunden vor.

### Datenschutz

- **Neuer [Datenschutzhinweis](docs/04-datenschutz.md):** erhobene Daten, Speicherort, Löschfristen, Datenflüsse
  nach außen, Hinweise für den Einsatz in Organisationen (DSGVO, Mitbestimmung), datensparsame Konfiguration.
- **Gerät löschen** (Recht auf Löschung, Art. 17 DSGVO): Knopf im Detail-Panel und `DELETE /api/device/{mac}`;
  entfernt Ports, Layout, Verlauf und Ereignisse und löst manuelle Zuordnungen anderer Geräte. Nur mit Login,
  nicht über Embed-Tokens.

### Design

- Druck-Feedback für Knöpfe (`scale(0.97)`, 160 ms, ease-out) – nur ohne „Bewegung reduzieren“.
- Tabellarische Ziffern (`tabular-nums`) in Gerätetabelle und Scan-Status, damit Zahlen beim Aktualisieren nicht springen.

### Dokumentation

- Handbuch (6 Sprachen): Bewegung reduzieren, Datenschutz, Gerät löschen, API-Tabelle; veraltete Angabe
  `NET_ADMIN` für den Scanner entfernt (seit v1.5.0 nur `NET_RAW`).

## [1.5.1] – 2026-11-21

### Lieferkette (Supply Chain)

- **Container-Image in GHCR:** Release-Tags veröffentlichen `ghcr.io/kaidewitzka/fox_netmap` für `linux/amd64` und
  `linux/arm64` (Tags `X.Y.Z`, `X.Y`, `X`, `latest`, `sha-…`) mit SBOM- und Provenance-Attestierung.
- **Trivy-Gate** in CI und Release: Abbruch bei fixbaren `CRITICAL`/`HIGH`-Schwachstellen im Image sowie bei
  Fehlkonfigurationen und Secrets im Repository. Trivy läuft aus einem per Digest gepinnten Image
  (`scripts/trivy.sh`), nicht über `trivy-action` (Kompromittierung März 2026).
- **SBOM** (CycloneDX und SPDX) als CI-Artefakt und als Anhang jedes GitHub-Releases, zusammen mit dem Trivy-Bericht.
- **Wöchentlicher Nachscan** des veröffentlichten Images (`image-scan.yml`).
- **Dependabot** für pip, npm, Docker und GitHub Actions (wöchentlich, gruppiert, 7 Tage Cooldown).
- **Reproduzierbarer Build:** Python-Abhängigkeiten mit SHA-256-Hashes (`pip-compile`, `--require-hashes`),
  Basis-Image per Digest, alle Actions per Commit-SHA gepinnt, `npm ci` statt `npm install`, `apt-get upgrade` im Image.
- OCI-Labels im Image (Quelle, Lizenz, Version); Release prüft, dass Tag und `app.__version__` übereinstimmen.

### Geändert

- `requirements.txt` ist jetzt eine generierte Lock-Datei; Versionsbereiche stehen in `requirements.in`.
- `release.yml` macht zusätzlich einen Probelauf (ohne Push) in Pull Requests, die Build-Dateien ändern.

## [1.5.0] – 2026-11-21

### Sicherheit

- **Container ohne root:** Web-Oberfläche und Scanner laufen als UID/GID 10001. Der Entrypoint übernimmt
  Bestandsdaten in `./data` automatisch, entfernt alle Capabilities (Scanner: nur `NET_RAW`) und startet per `setpriv`.
  Web zusätzlich mit `no-new-privileges`; beide mit schreibgeschütztem Root-Dateisystem. `NET_ADMIN` entfällt.
- **Docker-Healthcheck** (`python -m app health`): Web prüft `/api/health`, Scanner prüft, ob die Scan-Schleife läuft.
- **Passwort-Hash** PBKDF2-SHA256 mit 600.000 statt 100.000 Iterationen; alte Hashes werden beim Login umgestellt.
  Dummy-Prüfung für unbekannte Benutzer gegen User-Enumeration.
- **Sessions** werden aufgeräumt (abgelaufen, max. 200); Cookie mit `Secure` bei HTTPS (`NETZ_COOKIE_SECURE`).
- **Startpasswort** ohne `NETZ_AUTH_PASS` nur beim ersten Start, in `data/initial-admin-password.txt` (0600) statt im Log.

### Datenschutz

- Online-Herstellerabfrage (`NETZ_OUI_ONLINE_ENABLED`) standardmäßig **aus** (Privacy by Default).

### Geändert (bitte beachten)

- Dateien in `./data` gehören nach dem Update UID 10001; auf dem Host ggf. `sudo` zum Lesen nutzen.
- Ohne `NETZ_AUTH_PASS` bleibt das Passwort jetzt über Neustarts gleich (vorher bei jedem Start neu).

### CI

- Neuer Job `docker`: baut das Image, simuliert ein Upgrade mit root-eigenen Daten und prüft im laufenden
  Stack UID, Capabilities, `NoNewPrivs`, Schreibschutz, ping, Healthcheck und Login.

### Dokumentation

- Sicherheitskonzept um Passwort/Sessions, Container-Härtung und Datenschutz ergänzt; Handbuch in 6 Sprachen aktualisiert.

## [1.4.1] – 2026-11-21

### Sicherheit

- **Gespeichertes XSS in der Detailansicht behoben.** Hostname, Hersteller, Notiz, Dienstnamen und
  Ereignistexte stammen aus dem Netz (mDNS, DNS, TR-064, OUI-Online-Lookup) und wurden ungeprüft per
  `innerHTML` eingesetzt. Ein Gerät im Netz konnte so über einen präparierten Hostnamen JavaScript
  im Browser eines angemeldeten Admins ausführen. Alle Werte laufen jetzt durch `esc()`, Links nur `http(s)`.
- **HTTP-Security-Header** auf allen Antworten: Content-Security-Policy (`script-src 'self'`),
  `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`,
  `Permissions-Policy`, `Cross-Origin-Opener-Policy`.
- `/embed` darf weiterhin eingebettet werden; erlaubte Einbetter über neue Variable `NETZ_EMBED_ANCESTORS` (Default `*`).
- **Login-Drosselung:** 5 Fehlversuche je IP+Benutzer bzw. 20 je IP in 15 Minuten → 15 Minuten Sperre (HTTP 429).
- Längenbegrenzung für Login-Felder und Gerätenotizen.
- Inline-Skript der Login-Seite nach `static/login.js` ausgelagert (Voraussetzung für die strikte CSP).

### Behoben

- Kategorie ändern im Detail-Panel schlug in nicht-deutschen Sprachen fehl (übersetzter Name statt Schlüssel gesendet).

### Barrierefreiheit

- Beschriftungen in der Detailtabelle sind jetzt Zeilenüberschriften (`<th scope="row">`).

### Dokumentation

- Neu: [Sicherheitskonzept](docs/03-sicherheit.md) mit Bedrohungsmodell, Grundschutz-Bezug und Restrisiken.
- Neu: `SECURITY.md`, dieser Changelog. README-Versionsangabe korrigiert.
