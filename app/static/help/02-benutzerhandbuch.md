# fox_netmap — Benutzerhandbuch

Stand: November 2026 · App-Version: `app/__init__.py` bzw. `/api/meta`

> Sprachen / Languages : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

fox_netmap ist eine interaktive, durchsuchbare Netzwerkkarte für das Heimnetz: bis zu ~200 Geräte
über mehrere Subnetze/VLANs, mit Topologie („Verbunden mit“), offenen Ports, Verlauf, Alarmen und
Exporten (JSON/CSV/PDF-Druck). Daten liegen persistent in SQLite, Scans laufen zyklisch oder manuell (Button **Jetzt scannen**; laufender Scan ueber **Scan abbrechen** stoppbar, `POST /api/scan/cancel`; der Abbruch greift zwischen den Scan-Stufen).

> Die Kartenbilder `docs/screenshots/01-karte.svg` und `01-karte-dunkel.png` sind schematische Darstellungen
> von v1.6.1 mit Testdaten. Die übrigen Abbildungen (`*.svg`) sind schematische Darstellungen der
> Oberfläche (Dark Theme); Aufbau und Elemente entsprechen der App.

**Inhaltsverzeichnis**

1. [Schnellstart](#1-schnellstart)
2. [Die Oberfläche](#2-die-oberfläche)
3. [Karte bedienen](#3-karte-bedienen)
4. [Tabelle](#4-tabelle)
5. [Log-Ansicht](#5-log-ansicht)
6. [Gerätedetails](#6-gerätedetails)
7. [Suchen & Filtern](#7-suchen--filtern)
8. [Einstellungen](#8-einstellungen)
9. [Embed (einbettbar, read-only)](#9-embed-einbettbar-read-only)
10. [Exporte](#10-exporte)
11. [Scanner & Datenmodell](#11-scanner--datenmodell)
12. [Topologie („Verbunden mit“)](#12-topologie-verbunden-mit)
13. [Mehrere Standorte & IPv6](#13-mehrere-standorte--ipv6)
14. [Sicherheit](#14-sicherheit)
15. [Betrieb & Deployment](#15-betrieb--deployment)
16. [REST-API (Kurzüberblick)](#16-rest-api-kurzüberblick)
17. [Fehlerbehebung](#17-fehlerbehebung)
18. [Barrierefreiheit](#18-barrierefreiheit)
19. [Glossar](#19-glossar)

---

## 1. Schnellstart

**Voraussetzungen:** Docker + Docker Compose auf dem Host (Scanner braucht `network_mode: host`,
damit ARP/Ping im echten Netz arbeiten).

```bash
git clone https://github.com/KaiDeWitzka/fox_netmap.git
cd fox_netmap
cp docker-compose.yml .   # liegt schon im Repo
# optional: .env anlegen, z. B.
#   NETZ_SUBNETS=192.0.2.0/24,198.51.100.0/24
#   NETZ_FRITZ_URL=http://192.0.2.1:49000
#   NETZ_FRITZ_USER=…   NETZ_FRITZ_PASS=…
docker compose up -d --build
```

- Web-UI: **http://localhost:8399**
- Beim ersten Start mit leerem `NETZ_AUTH_PASS` wird einmalig ein zufälliges Passwort erzeugt und in
  `./data/initial-admin-password.txt` abgelegt (nur für den Besitzer lesbar, nicht im Log). Login default: `admin`.
  Danach `NETZ_AUTH_PASS` setzen – die Datei wird dann automatisch gelöscht.
- Erster Scan läuft automatisch nach `NETZ_SCAN_INTERVAL` (Default 900 s) oder sofort über
  **Jetzt scannen** in der Kopfzeile.
- Daten liegen im Volume `./data` (SQLite `netmap.db`, Log `netmap.log`, Exporte) und überleben
  `docker compose up -d --build` (Recreate). **`down -v` löscht die Daten!**

> Nach Code-Updates immer `docker compose up -d --build` ausführen (neues Image + Recreate).

---

## 2. Die Oberfläche

![Karte v1.6.1, helles Theme: Subnetz-Gruppen Zuhause und Remote, Gateway mit Ring, offene Legende](screenshots/01-karte.svg)

![Karte v1.6.1, dunkles Theme: Baum mit Repeater, Switch und Endgeräten, Legende eingeklappt](screenshots/01-karte.svg)

Schematische Übersicht mit Detail-Panel: [01-karte.svg](screenshots/01-karte.svg)

Die **Kopfzeile** ist eine Zeile (seit dem Redesign 2026-12): Logo mit **Versionsnummer** (kommt aus `/api/meta`,
ändert sich mit jedem Release), Umschalter **Karte / Tabelle / Log**, Suche, Scan-Status, **Jetzt scannen** (orange,
die Hauptaktion), das Menü **Export** (JSON, CSV, PDF mit Ausrichtung, Drucken), **⚙ Einstellungen** und das Menü
**Konto** (Theme 🌗, Sprache, Logout). Die Menüs öffnen per Klick oder Enter; **Esc** schließt sie und setzt den Fokus
zurück auf den Menüknopf. Darunter liegt die **Filterleiste** (Kategorie, Status, Standort, **Nur online**) mit einem Gerätezähler rechts (z. B. „15 Geräte · 14 online · 1 offline“, bezogen auf die aktuell gefilterte Liste). Die
**Kartenwerkzeuge** (Subnetze gruppieren, Ohne IP ausblenden, Layout-Auswahl, ↺ Layout) schweben unten links auf der
Karte, die Legende darüber.

Rechts öffnet sich bei Klick auf ein Gerät (oder über ⚙) die Seitenleiste mit den Tabs
**Details** und **Einstellungen**. Im Tab **Einstellungen** wird die Seitenleiste breit und zeigt links eine Navigation zu den Gruppen (Allgemein, Scan, TR-064, SNMP, Proxmox VE, Alarme, Exporte, OUI, Embed-Token); ein Klick springt zur Gruppe und setzt den Cursor in ihr erstes Feld.

---

## 3. Karte bedienen

- **Zoom/Pan:** Mausrad zoomen, Hintergrund ziehen verschiebt. Positionen der Geräte werden
  gespeichert (Ziehen eines Knotens → wird per API persistiert).
- **Klick auf Gerät:** Spotlight — das Gerät und seine direkten Verbindungen werden hervorgehoben,
  der Rest wird abgedunkelt; Details öffnen sich rechts. Erneuter Klick auf Hintergrund hebt auf.
- **„Nur online":** Blendet offline-Geräte aus (persistiert in localStorage).
- **„Subnetze gruppieren":** Geräte werden pro Subnetz in einen Rahmen gruppiert
  (Label `Subnetz · Standort (Anzahl)`). Die Kanten bleiben zwischen den Geräten
  erhalten, auch über Subnetzgrenzen.
  **Zu Beginn liegen die Rahmen auf einem Raster** (eigene Position pro Subnetz, Kinder
  ringförmig um das Gruppenzentrum) — keine Überlappung mehr am selben Punkt.
- **„Ohne IP ausblenden“ (Default an):** Geräte ohne IP-Adresse (z. B. nur per TR-064
  bekannte Namen wie `PC-76-84-…`) erscheinen erst auf der Karte, wenn man den Haken
  entfernt; in der Tabelle bleiben sie immer sichtbar.
- **Kinder aus-/einblenden:** Im Detail-Panel von Router/Switch blendet ein Button alle direkt
  angebundenen Geräte aus; der Knoten zeigt dann `(+N)`.
- **Layout:** `auto` (Default) ordnet die Karte als Baum nach der Topologie an: Internet oben, darunter
  Router, Switche/Repeater und Endgeräte. Hängen viele Endgeräte an einem Knoten, stehen sie kompakt im
  Raster darunter; Geräte ohne Zuordnung stehen unter dem Baum. Sind für alle Geräte Positionen gespeichert
  (Ziehen), nutzt `auto` diese. Weitere Layouts: `tree` (immer Baum), `force` (Physik), `concentric`,
  `circle`, `grid`. **Reset** setzt gespeicherte Positionen zurück.
- **Knoten (seit v1.6.1):** neutraler Kreis mit Kategorie-Symbol (Lucide-Symbole, siehe `THIRD_PARTY.md`)
  statt Farbe und Emoji. Router, Switch, Repeater/AP, Server/NAS und Internet sind 40 px groß, Endgeräte 34 px.
  Für Clients unterscheidet die Karte anhand von Name und Erkennungsgrund Laptop, Tablet und Spielkonsole.
- **Beschriftung zweizeilig:** Zeile 1 der Name (ab 20 Zeichen mit „…“ gekürzt, der volle Name erscheint
  als Tooltip beim Überfahren), Zeile 2 `IP · Kategorie`, bei eingeklappten Kindern `(+N)`, bei
  offline-Geräten `· offline`. Der Internet-Knoten zeigt `Internet` und `WAN <IP>` (ohne TR-064 „?“).
  Beide Zeilen haben dieselbe Farbe, weil die Kartenbibliothek Cytoscape keine Farbe pro Zeile kennt.
- **Gateway als Wurzel:** Nur das Gerät mit der Gateway-IP (aus TR-064 oder Routing) bekommt einen
  kräftigen Ring in Akzentfarbe mit gestricheltem Außenring. Repeater/AP haben einen hellen Rand.
- **Offline:** Körper und Symbol abgeblendet, Rand gestrichelt; die Beschriftung bleibt lesbar und nennt
  „offline“, die Information hängt also nicht an der Farbe.
- **Kanten:** gerade Linien, LAN durchgezogen, WLAN gestrichelt, Powerline gepunktet. Verbindungen
  zwischen verschiedenen Standorten sind blasser. Die Internet-Anbindung ist etwas kräftiger.
- **Legende:** unten links, einklappbar (Zustand wird im Browser gespeichert, standardmäßig eingeklappt).
  Sie zeigt alle Symbole mit Kategorienamen sowie Gateway-Ring, offline und die Linienarten.
- **Automatisch aufgeräumt:** Labels erst ab Zoom ≥ 0,85 vollständig sichtbar (darunter nur Hubs:
  Router/Switch/Gateway/Internet), sehr kleine Schrift wird gar nicht gezeichnet; ab > 25 Geräten werden
  Subnetz-Gruppen automatisch aktiviert; „Nur online“ ist standardmäßig aktiv (umschaltbar).
- Virtuelle Knoten: **Internet** (mit WAN-IP), **Gateway** (falls das Gateway selbst nicht in der
  Geräteliste ist) und **wlan:…** für WLAN-Geräte ohne eigenen Knoten.
- **Internet ↔ Router:** Liest TR-064 den WAN-Status aus (z. B. von der FRITZ!Box), verbindet die Karte den Internet-Knoten mit dem Router — über die Gateway-IP oder den TR-064-Endpunkt (Hostname/IP wie „fritz.box“), auch wenn das Gateway nicht in der Geräteliste steht (`wan_endpoint` in `/api/meta`). WAN-Status ≠ „Connected“ → Internet-Knoten offline.
- **Router-Details:** Klick auf den Internet-Knoten zeigt TR-064-Router-Details: Hersteller/Modell/Seriennummer/Firmware (DeviceInfo), WAN-Status, Sync-Raten Download/Upload, **Offene Ports (Internet)** (Port-Forwards) und **FRITZ!Box-Dienste** (MyFRITZ!-Freigabe inkl. externem Port, HTTPS-Fernzugriff) (`router_detail` in `/api/meta`, nur mit Anmeldung, nicht in eingebetteten Ansichten). Das Router-Gerät im Detail-Panel zeigt dazu seine gescannten **Offenen Ports (lokal)** und die Forwards als **Offene Ports (Internet)**. IPv6-Portfreigaben werden nicht ausgelesen (kein TR-064-Service dafür).
- **Portfreigaben aus der FRITZ!Box-Oberfläche (experimentell):** TR-064 meldet nur _selbstständige_ Portfreigaben (von Geräten per UPnP angelegt), keine in der Oberfläche angelegten und keine IPv6-Freigaben. Wer sie trotzdem sehen will, schaltet unter **Einstellungen → Experimentell** „Portfreigaben aus der FRITZ!Box-Oberfläche lesen“ ein (`NETZ_FRITZ_WEB_PORTFORWARDS`, Default aus). netmap meldet sich dann bei jedem Scan mit dem TR-064-Benutzer an der Oberfläche des Internet-Routers an (AVM-Verfahren `login_sid.lua` mit PBKDF2), liest _Internet → Freigaben → Portfreigaben_ (IPv4 und IPv6) und meldet sich sofort wieder ab. Ergebnis: am Internet-Knoten eine Liste je Gerät (z. B. `8006/tcp · IPv4 + IPv6 · Proxmox`, extern → intern bei abweichenden Ports), am Router-Gerät unter **Offene Ports (Internet)** und an jedem betroffenen Gerät **Freigaben im Router** (Zuordnung über die MAC). Exposed Host und eine für das ganze IPv6-Präfix geöffnete Firewall werden deutlich markiert. Voraussetzungen und Grenzen: Der Benutzer braucht das Recht „FRITZ!Box Einstellungen“; verschlüsselt ist die Sitzung nur, wenn die TR-064-URL `https://…:49443` lautet; keine offizielle AVM-Schnittstelle (getestet mit FRITZ!OS 8.51), nach einem FRITZ!OS-Update kann sie ausfallen – dann steht eine Warnung im Log und der Scan läuft normal weiter. Externe Adressen (WAN-IP, globale IPv6-Adressen) werden nicht gespeichert.
- **WLAN pro Gerät:** TR-064 liefert WLAN-Details je Gerät — Band (2,4/5/6 GHz, laut FRITZ!Box je Funkmodul), Standard, Kanal und Kanalbreite, Signalqualität in % (AVM liefert 0–100, kein dBm), Geschwindigkeit in Mbit/s und ob das Gerät im Gast-WLAN ist — im Geräte-Detail sichtbar (`wlan` in `/api/device/{mac}`). Jede FRITZ!Box und jeder Repeater kennt nur die Geräte an den eigenen Funkmodulen: Für Geräte an einem Repeater den Repeater unter **Weitere TR-064-Endpunkte** eintragen (z. B. `https://192.0.2.14:49443`; im Mesh gilt meist dasselbe TR-064-Konto).
- **Tabelle und Druck:** Die Kategoriezelle zeigt dasselbe Symbol wie die Karte plus Text. Die Filter und
  das Kategorie-Auswahlfeld sind native Auswahllisten und zeigen nur Text.

---

## 4. Tabelle

![Tabelle](screenshots/02-tabelle.svg)

- **Spalten ein- und ausblenden:** Menü **Spalten** über der Tabelle. Standardmäßig sichtbar: Hostname (mit Symbol und Hersteller darunter), IP, MAC, Kategorie, Status, Verbunden mit (Name des Elterngeräts, MAC als Tooltip), Quelle und Zuletzt gesehen. IPv6, Hersteller, Subnetz, Standort, Raum, Ports und Notiz lassen sich zuschalten; die Auswahl wird gespeichert (localStorage), **Standard wiederherstellen** setzt sie zurück. Im **Bearbeiten-Modus** sind Notiz und Raum immer eingeblendet.
- **Spalten verschieben:** Header-Zelle ziehen — Reihenfolge wird gespeichert (localStorage).
- **Spaltenbreite:** Trennlinie im Header ziehen — Breite wird gespeichert.
- **Sortieren:** Klick auf Spaltenkopf.
- **Kategorie direkt ändern:** Dropdown in der Kategorie-Spalte.
- Hostname/IP mit Web-UI-Ports (80/8080/443/8443) werden als klickbare Links (http + https,
  IPv6 in `[…]`) angezeigt.
- **IPv6-Spalte:** gefundene v6-Adresse (NDP-MAC-Match, Spalte „IPv6“) direkt in der Tabelle, „–“ wenn keine bekannt.
- Geräte ohne MAC (z. B. reine IP-Funde aus dem VPN-Subnetz) zeigen als MAC „–“.
- **Container als Unterzeilen:** Geräte der Kategorie `Container` (Docker-Container, PVE-CT) mit „Verbunden mit“-Host erscheinen eingerückt (↳) direkt unter ihrem Host. Das gilt auch über mehrere Ebenen (z. B. Docker-Container in einem LXC-CT am PVE-Host, jede Ebene weiter eingerückt). Fehlt der Host im gefilterten Ergebnis, bleibt die Zeile flach.

---

## 5. Log-Ansicht

![Log](screenshots/04-log.svg)

Die **Log**-Ansicht zeigtDie Level werden farbig dargestellt (INFO blau, WARN amber, ERROR rot). `netmap.log` (rotierend, 1 MB × 3) mit Auto-Refresh alle 5 s,
Filter nach Level, und Download der kompletten Datei. Dasselbe liefern die API-Endpunkte
`/api/logs` und `/api/logs/download`.

---

## 6. Gerätedetails

### Räume/Ebenen

Jedes Gerät kann einen **Raum** erhalten (z. B. „EG Wohnzimmer“, max. 64 Zeichen) — im Detail-Panel oder direkt in der Tabelle im **Bearbeiten-Modus** (API: `PATCH /api/device/{mac}` mit `room`, Liste: `GET /api/rooms`). Der Raum ist reine Zusatzinformation für die **Tabelle**: Spalte „Raum“, JSON/CSV-Export (`room`-Feld) sowie serverseitig filterbar (`room`-Parameter in `/api/devices` und den Exports). **Die Karte bleibt davon unberührt.** Der Scanner überschreibt den Raum beim Scan nicht.

**Bearbeiten-Modus der Tabelle:** Button „Bearbeiten“ oben in der Tabellenansicht (Zustand wird im Browser gespeichert). Danach sind die Zellen **Kategorie** (Auswahlliste), **Notiz** und **Raum** direkt editierbar; jede Änderung wird sofort per `PATCH` gespeichert und die Ansicht aktualisiert. Ohne Bearbeiten-Modus ist die Tabelle read-only (abgesehen von der Auswahlbox für „Verbunden mit“).

## 7. Suchen & Filtern

- **Suche:** durchsucht Hostname, IP, MAC, Hersteller, Notiz (Live-Filter).
- **Filter:** Kategorie, Status (online/offline), Standort — kombinierbar, wirken auf Karte
  und Tabelle.
- **Nur online:** quick toggle im Header.

---

## 8. Einstellungen

![Einstellungen](screenshots/03-einstellungen.svg)

Das Formular ist nach **Themenschwerpunkten gruppiert** (Allgemein · Scan · TR-064 · SNMP · Alarme · Exporte/Standorte/VPN · OUI)· Proxmox VE).

Alle hier änderbaren Werte wirken **beim nächsten Scan ohne Container-Neustart** (die Compose-
Env-Werte bleiben Default für frische Installationen; leer = Env-Default).

| Feld                                                                       | Env-Äquivalent                                                                           | Bedeutung                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| -------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Subnetze                                                                   | `NETZ_SUBNETS`                                                                           | kommagetrennt, IPv4- und IPv6-CIDR (z. B. `192.0.2.0/24, 2003:db8::/64`)                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| Scan-Intervall / Timeout                                                   | `NETZ_SCAN_INTERVAL` / `NETZ_SCAN_TIMEOUT`                                               | Sekunden; Intervall 30–86400                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Port-Umfang / Eigene Ports                                                 | `NETZ_PORT_TOP` / `NETZ_PORTS`                                                           | Top-N (0 = alle) oder eigene Liste `80,443,…`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| SNMP aktiv / Switches / Community                                          | `NETZ_SNMP_ENABLED` / `_SWITCHES` / `_COMMUNITY`                                         | CAM-Tabelle + LLDP der Switches (161/udp). Community ohne Standardwert (seit v1.6.0), ohne Community kein SNMP                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Proxmox VE aktiv / URLs / Benutzer / Token-ID / Token-Secret / TLS-Prüfung | `NETZ_PVE_ENABLED` / `_URLS` / `_USER` / `_TOKEN_ID` / `_TOKEN_SECRET` / `_INSECURE_TLS` | VMs/CTs per PVE-API (nur lesende GETs, Port 8006): MAC/IP aus der VM-Config, IP auch via QEMU-Guest-Agent oder ARP; CT = Kategorie `Container`, VM = `Server/NAS`; Status (running/stopped) und „verbunden mit" = PVE-Host. Auth per API-Token, kein Passwort; Token-Secret write-only (leer = unverändert, Löschen entfernt es). Default **aus** (API-Token kann admin-äquivalent sein); TLS-Prüfung nur im eigenen LAN abschalten (MITM) SDN-Subnetze (VNet/Subnets) werden mit ausgelesen und als Scan-Subnetze verwendet (Rolle: `SDN.Audit`). |
| TR-064 Hauptgerät / weitere Endpunkte / Benutzer / Passwort                | `NETZ_FRITZ_URL` / `_URLS` / `_USER` / `_PASS`                                           | URL oder `host:port`; Repeater als weitere Endpunkte; Passwort ist **write-only** (wird nie per GET ausgeliefert, leer = unverändert); nur wenn sich Endpunkt oder Benutzer ändern, muss es neu eingegeben werden, sonst bleibt es beim Speichern erhalten                                                                                                                                                                                                                                                                                         |
| TR-064 TLS-Zertifikatsprüfung abschalten (Häkchen)                         | `NETZ_TR064_INSECURE_TLS`                                                                | nur bei `https://…:49443` (selbstsigniertes Zertifikat) nötig — **nur im eigenen LAN** (MITM-Risiko); Default aus; WARN im Log                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Alarm-URLs (Webhook/Gotify/Ntfy)                                           | `NETZ_NOTIFY_*`                                                                          | `http(s)://…`; Tokens sind write-only Secret-Felder in den Settings (`NETZ_NOTIFY_*_TOKEN`; GET zeigt nur `{"configured": true}`, leer = löschen)                                                                                                                                                                                                                                                                                                                                                                                                  |
| Whitelist                                                                  | `NETZ_ALARM_WHITELIST`                                                                   | MACs/IPs, die keinen „neues Gerät“-Alarm auslösen                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Standorte                                                                  | `NETZ_SITES`                                                                             | `Name:Subnetz; …` z. B. `Zuhause:192.0.2.0/24; Remote:198.51.100.0/24`                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| VPN-Adresspool                                                             | `NETZ_VPN_POOL`                                                                          | Default `off` (bei konfiguriertem TR-064 automatisch `auto`). `auto` = FRITZ!-Konvention: im Gateway-/24 letzte Oktett ≥ 201; auch CIDRs (`10.8.0.0/24`) und Bereiche (`192.0.2.201-192.0.2.254`), kommagetrennt                                                                                                                                                                                                                                                                                                                                   |
| Historie / Retention                                                       | `NETZ_HISTORY_HOURS` / `NETZ_DEVICE_RETENTION_DAYS`                                      | Verlauf in Stunden; offline-Geräte nach N Tagen löschen (0 = nie)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Ereignis-Löschfrist                                                        | `NETZ_EVENT_RETENTION_DAYS`                                                              | Ereignisse nach N Tagen löschen, Standard 90 (0 = nie)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Auto-Export / Intervall / Ordner                                           | `NETZ_AUTO_EXPORT` / `_INTERVAL_HOURS` / `_DIR`                                          | JSON+CSV automatisch; Intervall in h (0 = nach jedem Scan)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| mDNS                                                                       | `NETZ_MDNS_ENABLED`                                                                      | Hostnamen per mDNS-PTR als Fallback (+ DNS-SD, v1.6.0)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Online-OUI-Fallback / max. Lookups pro Scan / API-URL                      | `NETZ_OUI_ONLINE_ENABLED` / `_MAX` / `_URL`                                              | Hersteller unbekannter MACs online nachschlagen (Default `https://api.macvendors.com`), **Default aus** (Datenschutz: MAC-Präfixe gehen an einen Drittanbieter), gecacht in der DB                                                                                                                                                                                                                                                                                                                                                                 |
| Login aktiv                                                                | `NETZ_AUTH_ENABLED`                                                                      | env-only — nicht per UI änderbar (E-2); User/Pass env-only                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Theme / Sprache                                                            | `NETZ_THEME` / `NETZ_LANG`                                                               | dark/light; de/en/fr/es/it/pt                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Log-Level                                                                  | `NETZ_LOG_LEVEL`                                                                         | `info`/`debug`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | -   | -   | bei `debug` mehr Scanner-Details im Log (z. B. TR-064-Fallbacks) |

**Vollständige Referenz aller `NETZ_*`-Variablen** (inkl. env-only, Defaults, Secret-/PATCH-Flags), generiert aus `app/settings_schema.py` (`scripts/gen_env_table.py`): [Umgebungsvariablen-Referenz](05-betrieb.md#7-umgebungsvariablen).

**Plausibilitätsprüfung:** Ungültige Eingaben (z. B. `keine-ip` als Subnetz, Port `abc`,
Webhook ohne `https://`) werden sofort im Frontend gemeldet und vom Backend mit HTTP 422
abgewiesen.

#### Proxmox VE: API-Token anlegen (Beispiel)

Damit fox_netmap VMs/CTs auslesen darf, ohne ein Passwort zu speichern:

1. In Proxmox VE: **Datacenter → Permissions → Roles → Create** - Role-ID `fox_netmap`, Privileges `VM.Audit` und `Sys.Audit` (nur lesend; bei SDN-Nutzung zusätzlich `SDN.Audit` für die Subnetze). Für IP-Adressen aus dem QEMU Guest Agent zusätzlich `VM.GuestAgent.Audit` (PVE 9); unter PVE 8 heißt das Recht `VM.Monitor` und ist nicht rein lesend - ohne es ermittelt fox_netmap die IPs per ARP.
2. **Datacenter → Permissions → API Tokens → Add** - User `root@pam`, Token-ID `fox_netmap`, **Privilege Separation eingeschaltet lassen** (Default). Das Secret wird nur einmal angezeigt - kopieren!
3. **Datacenter → Permissions → Add → API Token Permission** - Path `/`, User `root@pam!fox_netmap`, Role `fox_netmap` (damit das Token trotz `root@pam` nur Lesezugriff hat).
4. In fox_netmap unter **Einstellungen → Proxmox VE** eintragen: URL `https://<pve-ip>:8006`, Benutzer `root@pam`, Token-ID `root@pam!fox_netmap`, Secret = kopiertes Secret. Scan aktivieren.

Alternativ statt `root@pam` einen eigenen User (z. Mit Privilege Separation darf das Token nur, was Benutzer **und** Token gemeinsam dürfen: Die Role dann zusätzlich als **User Permission** auf `/` dem Benutzer selbst zuweisen (`pveum acl list` zeigt danach zwei Einträge); Token-ID in fox_netmap ist `<user>!fox_netmap`. B. `monitor@pve`) mit derselben Role verwenden. `NETZ_PVE_INSECURE_TLS` nur im eigenen LAN aktivieren (MITM-Risiko).

**Fehlersuche:** HTTP 401 im Log heißt, PVE lehnt die Anmeldung ab (Token-ID oder Secret falsch, Token abgelaufen oder gelöscht) - das ist keine Rechtefrage; Token neu anlegen und das Secret neu einsetzen. HTTP 403 bzw. keine Knoten heißt: angemeldet, aber die Role fehlt (Schritt 3 als **API Token Permission**, nicht als User Permission). Leerzeichen am Anfang/Ende von Token-ID und Secret entfernt fox_netmap beim Speichern. Gegenprobe vom Docker-Host (einfache Anführungszeichen wegen `!`): `curl -sk -o /dev/null -w '%{http_code}\n' -H 'Authorization: PVEAPIToken=root@pam!fox_netmap=<secret>' https://<pve-ip>:8006/api2/json/nodes` - `200` = Token in Ordnung.

---

## 9. Embed (einbettbar, read-only)

In den Einstellungen (Bereich **Embed-Tokens**) Token anlegen — optional mit Ablaufdatum und
Filtern (Subnetze/Kategorien). Einbettung per:

```html
<iframe
  src="https://netmap.example.de/embed?token=ABC123&lang=de"
  width="100%"
  height="600"
></iframe>
```

Das Token wird nur direkt nach dem Anlegen angezeigt, gespeichert wird nur ein Hash (seit v1.6.0). Bitte sofort kopieren; die Liste zeigt danach nur die ersten 6 Zeichen.

Der Embed ist read-only (keine Bearbeitung, keine Settings), respektiert die Token-Filter und
kann über `?theme=dark|light` und `?lang=…` angepasst werden.

**Beispiel WikiJS:** Auf der WikiJS-Seite einen HTML-Block („Embed") einfügen (ggf. in der
WikiJS-Administration iframes/HTML-Einbettung erlauben):

```html
<iframe
  src="https://netmap.example.de/embed?token=ABC123&lang=de"
  width="100%"
  height="600"
  style="border:0"
></iframe>
```

Damit der Browser das iframe nicht per CSP blockiert, muss die WikiJS-Origin in
`NETZ_EMBED_ANCESTORS` eingetragen sein (z. B. `NETZ_EMBED_ANCESTORS='https://wiki.example.de'`
in der `.env` — siehe `05-betrieb.md`, Abschnitt Umgebung).

---

## 10. Exporte

- **JSON / CSV** im Menü **Export**: kompletter Export aller Geräte inkl. Ports, Verlauf, Verbindungen,
  Standorte, Anschluss am Elternknoten (`link_port`, z. B. `LAN:2` / `AP:5G:0` aus dem FRITZ!Box-Mesh)
  und VPN-Kennzeichen (`vpn`). CSV mit wählbarem Trennzeichen (`/api/export/csv?sep=;`).
- **Drucken → PDF:** druckoptimierte Ansicht (Browser „Als PDF speichern“).
- **Auto-Export:**
- **PDF (serverseitig):** Button **PDF** im Header — Karten-Snapshot (PNG) + Geräte-Tabelle als echtes PDF via `POST /api/export/pdf` (auch mit Embed-Token, Filter via Query-Parameter). Ausrichtung hoch/quer per Select neben dem Button wählbar und gemerkt (`orientation` im POST-Body); lange Zellen werden umgebrochen statt zu überlappen. in den Einstellungen aktivieren; schreibt JSON+CSV nach jedem Intervall in
  den Export-Ordner (relativ zum Daten-Volume, Default `exports`).

---

## 11. Scanner & Datenmodell

Zwei Compose-Services teilen sich das Volume `./data`:

- `netmap` — Web/API (Port 8399)
- `netmap-scanner` — `command: ["scanner"]`, `network_mode: host`, Caps `NET_RAW`

**Quellen pro Scan (Merge-Priorität):** Ping-Sweep + ARP (`/proc/net/arp`) + TCP-Probe
(80/443/22/445/8080) für ICMP-blockierte Hosts (z. B. VPN-Subnetz) → TR-064 (Hauptgerät +
`NETZ_FRITZ_URLS`, Merge nach IP, Repeater via `tr064_parent`) → SNMP (CAM/LLDP) → mDNS/DNS.
MAC-Konflikte (gleiche IP, ARP und TR-064 melden verschiedene MACs): Ein inaktiver FRITZ!Box-Eintrag verliert; sonst fragt der Scanner per `arping` (ARP-Broadcast, nur `NET_RAW`, ändert keinen ARP-Cache), wer die IP gerade hat. Ohne Antwort entscheidet der ARP-Zustand: unbestätigt (`STALE`/`DELAY`/`PROBE`) → TR-064 gewinnt, bestätigt (`REACHABLE`) → ARP gewinnt mit Warnung. Antworten beide MACs, meldet das Log einen echten IP-Konflikt. Duplikate (gleiche IP): Beim Start wird nur ein `ip:<ip>`-Platzhalter in die echte MAC derselben IP eingemischt; zwei echte MACs werden nie verschmolzen (beide bleiben erhalten, die IP des älteren Offline-Geräts wird geleert).

**Zyklus:** Default alle 900 s + manueller Trigger (▶ Scan). Jeder Scan schreibt Verlauf
(`device_history`), Ereignisse (`device_events`, inkl. online/offline/Port-Änderungen/neu) und
löst Alarme aus (Webhook/Gotify/Ntfy bei neuem Gerät — außer Whitelist).

**Retention:** offline-Geräte werden nach `NETZ_DEVICE_RETENTION_DAYS` (Default 30, 0 = nie)
gelöscht.

**Gerätekategorien (ab v1.6.0):** Router, Repeater/AP, Switch, Server/NAS, Client, Mobilgerät, Multimedia, Drucker,
Smart-Home/IoT, Unbekannt. Jedes Signal vergibt Punkte, die höchste Summe gewinnt:
Standard-Gateway (100) > FRITZ!Box-Mesh-Rolle (50) > mDNS-Modell, z. B. `iPhone14,2` (8) > Hostname (6) >
mDNS-Dienst, z. B. `_ipp._tcp` (4) > Hersteller laut OUI (3) > offene Ports (1–5) > private WLAN-Adresse (1).
Hostnamen zählen nur am Wortanfang (`ring-tuer` ja, `string` nein). Port 53 allein macht ein Gerät nicht mehr zum
Router, SMB (445) allein gilt als Client. Mehrdeutige Hersteller wie Apple, Samsung oder TP-Link werden nicht
gewertet. Zusätzlich zur Portliste prüft der Scanner einige hohe Ports, die eindeutig sind (z. B. 62078 iOS,
8009 Google Cast, 1400 Sonos, 8006 Proxmox), außer bei einer eigenen Liste in `NETZ_PORTS`. Die Detailansicht
zeigt unter **Erkannt über**, welches Signal entschieden hat. Eine von Hand gesetzte Kategorie hat immer Vorrang.
Die mDNS-Dienstsuche ist eine einzelne Anfrage im lokalen Netz und hängt an `NETZ_MDNS_ENABLED`.

---

## 12. Topologie („Verbunden mit“)

Priorität: **manuell** (Detail-Panel) > **SNMP** (CAM+LLDP) > **FRITZ!Box-Mesh** (TR-064) > **TR-064** (Repeater/Hotspot-Geräte) >
**WLAN** (`wlan:…`, wenn TR-064 den Host als WLAN markiert) > **Gateway**.
Verbindungsart `lan`/`wlan`/`plc` wird mitgespeichert. Kanten im UI zeigen vom Vorgänger zum Gerät
(Grundlage des Baum-Layouts). Ist `Verbunden mit` eine IP oder ein Hostname, wird sie auf das passende Gerät
abgebildet; nur wenn keines existiert, entsteht ein virtueller Gateway-Knoten.

**Mehrere Geräte zuordnen (seit v1.6.0):** In der Tabelle die Geräte über die Kästchen in der ersten Spalte markieren (das Kästchen im Kopf wählt alle), oben unter **Verbunden mit** den Router, Switch oder Repeater wählen und **Setzen** drücken. **auto** entfernt die manuelle Zuordnung. Die Änderung gilt für alle markierten Geräte oder für keines. Zuordnungen, die einen Kreis ergeben würden, werden abgelehnt. Die Kästchen sind per Tab und Leertaste bedienbar, das Ergebnis wird für Screenreader angesagt.

**FRITZ!Box-Mesh (ab v1.6.0):** Über TR-064 (`X_AVM-DE_GetMeshListPath`) liest fox_netmap die Mesh-Topologie der
Box: welches Gerät an welchem Repeater oder LAN-Port hängt, per LAN oder WLAN (Band). Die Detailansicht zeigt den
Anschluss, z. B. `WLAN · 5 GHz` oder `LAN · LAN 1`. Der TR-064-Benutzer braucht laut AVM-Spezifikation die
Berechtigung „App“ oder „Phone“. Abschalten mit `NETZ_FRITZ_MESH=false`. Die Mesh-Liste wird nur aus dem lokalen Netz geladen
(nur relativer Pfad, keine Weiterleitungen, max. 5 MB); die Session-ID im Pfad wird nicht protokolliert. Im Log steht
`Mesh: X Knoten, Y Repeater, Z Zuordnungen`. Bei `HTTP 401` im Log fehlt dem TR-064-Benutzer die Berechtigung (laut AVM „App“ oder „Phone“, am einfachsten Admin-Rechte) bzw. es fehlen die globalen Schalter „Zugriff für Anwendungen zulassen“ und „Statusinformationen über UPnP übermitteln“ (Heimnetz → Netzwerk → Netzwerkeinstellungen); manche Modelle lehnen einzelne Actions trotz korrekter Zugangsdaten mit 401 ab.

**HTTP 401 trotz korrektem Passwort:** Nach mehreren fehlgeschlagenen Anmeldeversuchen sperrt die FRITZ!Box den Benutzer kurzzeitig (Brute-Force-Schutz) — auch TR-064-Calls mit korrektem Passwort schlagen dann mit 401 fehl. Lösung: einmal erfolgreich als TR-064-Benutzer im Web-UI der FRITZ!Box anmelden (hebt die Sperre auf), alternativ einige Minuten warten; **System → Ereignisse** zeigt die Fehlversuche. Danach erneut scannen.

**TR-064-Endpunkt oder Benutzer ändern:** Wer Hauptgerät, weitere Endpunkte oder den TR-064-Benutzer ändert, muss im selben Schritt das FRITZ!Box-Passwort erneut eingeben. Fehlt es, speichern die Einstellungen nicht, zeigen einen Hinweis und markieren das Passwortfeld. Grund: Ein hinterlegtes Passwort wird nie an geänderte Endpunkte gesendet (Schutz davor, dass es an einen fremden Host geht). Das eingegebene Passwort wird in der App gespeichert und hat danach Vorrang vor `NETZ_FRITZ_PASS`; ändert sich das FRITZ!Box-Passwort später, muss es deshalb auch in den Einstellungen neu eingetragen werden.

**TR-064 über HTTPS (Port 49443):** Statt `http://…:49000` kann `NETZ_FRITZ_URL=https://192.168.178.1:49443` (oder `https://fritz.box:49443`) gesetzt werden — die SOAP-Calls laufen dann verschlüsselt. Das FRITZ!Box-Zertifikat ist selbstsigniert, deshalb schlägt die Zertifikatsprüfung fehl; mit **`NETZ_TR064_INSECURE_TLS=true`** wird die TLS-Prüfung _nur für die TR-064-Calls_ (Hosts, WAN, Mesh) abgeschaltet (Default `false` = Prüfung an). **Risiko bewusst in Kauf nehmen:** nur im eigenen LAN aktivieren — dort kann die Verbindung mitgeschnitten oder ein Angreifer kann sich als FRITZ!Box ausgeben (MITM). Solange die Option aktiv ist, wird bei jedem Scan eine WARN im Log ausgegeben. Ohne HTTPS bleibt TR-064 auf `http://…:49000` (laut AVM nur aus dem LAN erreichbar, Digest-Auth — Passwort nicht im Klartext). **Achtung Port:** HTTPS läuft auf **49443**, nicht 49000 — `https://…:49000` schlägt mit `SSL: WRONG_VERSION_NUMBER` fehl (Klartext-Port); dafür greift weiterhin ein http-Fallback für Hosts, WAN und Mesh - jeder betroffene Lauf loggt **WARN mit Port-Hinweis (49443)** (Restrisiko: [Sicherheitskonzept §4](03-sicherheit.md#4-bekannte-restrisiken)).

**Switch-Heuristik:** Nicht verwaltete Switches sind für die Box unsichtbar. Sieht sie an einem LAN-Port mehrere
Geräte und ist genau eines davon als Switch kategorisiert, werden die übrigen diesem Switch zugeordnet. Hängen zwei
Switches am selben Port, bleibt die Zuordnung beim Router; dann hilft die manuelle Zuordnung.

---

## 13. Mehrere Standorte & IPv6

Beispiel (VPN-Standort wie im eigenen Netz):

```env
NETZ_SUBNETS=192.0.2.0/24,198.51.100.0/24
NETZ_SITES=Zuhause:192.0.2.0/24; Remote:198.51.100.0/24
```

→ Standort-Filter im Header, Spalte „Standort“ in der Tabelle, Standort-Label in den
Subnetz-Gruppen, `site`-Feld im Export. Das Remote-Subnetz wird per TCP-Probe gefunden, auch
wenn ICMP blockiert ist.

IPv6: v6-CIDR einfach in die Subnetze aufnehmen; Fund bei großen Netzen via NDP + Gateway-Ping,
bei kleinen zusätzlich Sweep; Gateway-v6 für die Topologie; Web-Links als `[2003:db8::10]:8080`. Bei großen Netzen (z. B. /64) zusätzlich: ff02::1-Multicast-Ping, SLAAC/EUI-64-Kandidaten pro bekannter MAC (ping6) und DNS-AAAA pro Hostname — gefundene globale v6-Adressen landen in `devices.ip6` (Tabelle, Detail, Export).

**VPN-Clients (z. B. FRITZ!Box IPSec/WireGuard .201/.202):** TR-064 meldet VPN-Verbindungen mit
Schnittstellentyp „VPN“ — solche Geräte werden automatisch als VPN markiert (Badge „VPN“ in Tabelle
und Karte, Zeile „VPN-Verbindung“ im Detail-Panel, `vpn`-Feld in JSON/CSV/API). WireGuard-Peers
erscheinen nicht in TR-064; dafür greift der konfigurierbare **VPN-Adresspool** (z. B. `auto`).
VPN-Geräte lösen keinen „neues Gerät“-Alarm aus, weil sie mit dem Tunnel kommen und gehen.

**Empfehlung:** Bei FRITZ!Box mit VPN-Clients (IPSec/WireGuard) `NETZ_VPN_POOL=auto` setzen, damit VPN-Adressen (.201+) im Gateway-/24 als VPN markiert werden; liegt das VPN in einem eigenen Subnetz (z. B. `192.168.179.0/24`), dieses als CIDR eintragen. So erscheinen VPN-Knoten nicht als zusätzlicher „Router“ an der Internet-Kante, sondern mit VPN-Badge und gestricheltem Rand. Bei konfiguriertem TR-064 (FRITZ!Box) und Default `off` wird automatisch `auto` angenommen — kein manuelles Setzen nötig.

---

## 14. Sicherheit

- **Seit v1.5.0:** Passwort-Hash PBKDF2-SHA256 mit 600.000 Runden (alte Hashes werden beim nächsten Login automatisch umgestellt); abgelaufene Sessions werden aufgeräumt; Session-Cookie bei HTTPS mit `Secure` (`NETZ_COOKIE_SECURE=auto|true|false`); Online-Herstellerabfrage standardmäßig aus.
- **Seit v1.4.1:** Alle Netz- und Benutzerdaten werden vor der Anzeige HTML-codiert (XSS-Schutz); Security-Header (CSP, `X-Frame-Options`, `Referrer-Policy: no-referrer`) auf allen Antworten; Login-Sperre nach 5 Fehlversuchen (IP+Benutzer) bzw. 20 (IP) für 15 Minuten (HTTP 429).
- `NETZ_EMBED_ANCESTORS` legt fest, welche Seiten `/embed` per iframe einbinden dürfen (Default `*`; Empfehlung: eigene Domains eintragen).
- Details: [Sicherheitskonzept](03-sicherheit.md).
- Session-Login (PBKDF2, Cookie `fox_session`), default an; `NETZ_AUTH_ENABLED=false` schaltet ab.
- `NETZ_AUTH_USER`/`NETZ_AUTH_PASS` sind env-only; leeres Passwort → zufälliges Startpasswort in `./data/initial-admin-password.txt` (seit v1.5.0 nicht mehr im Log).
- `GET /api/settings` liefert **keine Secrets im Klartext** (Test abgesichert): `fritz_pass`, `snmp_community` und `notify_*_token` nur als `{"configured": true}`; `auth_pass` gar nicht sichtbar. Leerer Wert beim PATCH löscht das Secret serverseitig.
- Embed-Tokens: ablauffähig, filterbar, read-only; token-geschützte API-Pfade nur
  `/api/devices`, `/api/device/…`, `/api/export/…`, `/api/meta`, `/api/sites`, `/api/scan/status`.
- Scanner läuft mit minimalen Caps (`NET_RAW`), read-only auf das Netz.
- **Datenschutz:** welche Daten erhoben, gespeichert und nach außen gesendet werden, steht im [Datenschutzhinweis](04-datenschutz.md). Einzelne Geräte lassen sich seit v1.5.2 im Detail-Panel unter **Gerät löschen** samt Verlauf, Ports und Ereignissen entfernen (Rückfrage vor dem Löschen). Ist das Gerät weiter im Netz, erscheint es beim nächsten Scan neu.

---

## 15. Betrieb & Deployment

```bash
docker compose up -d --build     # nach jedem Update (Recreate, Daten bleiben in ./data)
docker compose logs -f netmap-scanner   # Scanner-Log live
docker compose down               # Stop (Daten bleiben)
docker compose down -v            # ACHTUNG: löscht ./data (DB, Log, Exporte)!
```

- Health: `GET /api/health` → `{ "status": "ok" }`
- Container laufen seit v1.5.0 **nicht mehr als root**, sondern als UID/GID `10001`. Die Web-Oberfläche hat keine Capabilities und ein schreibgeschütztes Root-Dateisystem; der Scanner behält nur `NET_RAW` für ping.
- Beim ersten Start nach dem Update übernimmt der Container vorhandene Dateien in `./data` automatisch für UID 10001. Auf dem Host danach `sudo` zum Lesen nutzen oder den eigenen Benutzer in eine Gruppe mit GID 10001 aufnehmen.
- Docker-Healthcheck: `docker compose ps` zeigt `healthy`/`unhealthy` (Web: `/api/health`, Scanner: Scan-Schleife läuft).
- Volumes: `./data:/data` (SQLite-WAL, `netmap.log` rotierend, `exports/`)
  Journal-Modus: WAL mit automatischem Fallback auf `delete` bei `disk I/O error` (z. B. Bind-Mount ueber Docker Desktop/NAS); erzwingen mit `NETZ_SQLITE_JOURNAL=wal|delete|auto`.
- Ports: `NETMAP_PORT` (Host) → 8399 (Container)
- Zeitzone: `TZ=Europe/Berlin`
- Releases: SemVer-Tags `vX.Y.Z` laufen durch `release.yml` (ruff + pytest + UI-Tests) und
  erzeugen automatisch ein GitHub-Release.
- Fertiges Image (seit v1.5.1): `docker pull ghcr.io/kaidewitzka/fox_netmap:latest` (amd64/arm64). Bei privatem Repository vorher `docker login ghcr.io` mit Token (`read:packages`). In der Compose `build: .` durch `image: ghcr.io/kaidewitzka/fox_netmap:<version>` ersetzen. Jedes Image ist mit Trivy geprüft; SBOM und Scan-Bericht hängen am GitHub-Release.
- Runbook (Backup, Upgrade, Rollback) und vollständige Umgebungsvariablen-Referenz: [05-betrieb.md](05-betrieb.md) · Architektur und Datenfluss: [06-architektur.md](06-architektur.md).

---

## 16. REST-API (Kurzüberblick)

| Endpunkt                                                           | Zweck                                                                              |
| ------------------------------------------------------------------ | ---------------------------------------------------------------------------------- |
| `GET /api/health`                                                  | Health, nur `{"status": "ok"}` (öffentlich, ohne Metadaten)                        |
| `GET /api/devices?q=&category=&status=&subnet=&site=`              | Geräteliste, filterbar                                                             |
| `PATCH /api/device/{mac}`                                          | Kategorie/Notiz/„Verbunden mit“/Position bearbeiten                                |
| `DELETE /api/device/{mac}`                                         | Gerät samt Verlauf, Ports und Ereignissen löschen (Login nötig)                    |
| `GET /api/device/{mac}`                                            | Details inkl. Ports/Verlauf/Ereignisse                                             |
| `POST /api/scan` · `GET /api/scan/status`                          | Scan auslösen / Status                                                             |
| `GET /api/settings` · `PATCH /api/settings`                        | Settings lesen (ohne Secrets) / ändern (422 bei ungültig)                          |
| `GET/POST /api/tokens` · `DELETE /api/tokens/{id}`                 | Embed-Tokens verwalten                                                             |
| `POST /api/devices/connect`                                        | Mehrfach-Zuordnung: `{"macs": [...], "connected_to": "<MAC>"}`, `""` = automatisch |
| `GET /api/export/json` · `GET /api/export/csv?sep=,`               | Exporte                                                                            |
| `GET /api/logs?lines=200&level=WARNING` · `GET /api/logs/download` | Log                                                                                |
| `GET /api/meta`                                                    | WAN-IP, Gateway, Version, Subnetze (Login oder Embed-Token nötig)                  |
| `GET /api/sites`                                                   | Standorte (Login/Token)                                                            |
| `GET /api/categories`                                              | Kategorien (öffentlich)                                                            |
| `POST /api/layout/reset`                                           | gespeicherte Knoten-Positionen löschen                                             |

Auth: Session-Cookie nach `POST /api/login` (Abmelden: `POST /api/logout`); Embed-Token statt Session für die Token-Pfade. Räume: `GET /api/rooms`.

---

## 17. Fehlerbehebung

| Symptom                                                                               | Ursache / Lösung                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| „Zu viele Fehlversuche“ beim Login                                                    | Login-Sperre aktiv (HTTP 429). 15 Minuten warten oder Container neu starten (`docker compose restart netmap`).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Embed wird im iframe nicht angezeigt                                                  | `NETZ_EMBED_ANCESTORS` enthält die einbettende Seite nicht. Domain ergänzen und `docker compose up -d`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Gerät fehlt im VPN-Subnetz                                                            | ICMP blockiert → TCP-Probe greift automatisch; im Log (`WARN … TCP-Probe ok`) sichtbar. Subnetz in den Settings eintragen.                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| TR-064-Fehler im Log                                                                  | bei TLS-Fehler http-Fallback mit WARN je Lauf + Port-Hinweis 49443; URL/User/Pass in den Settings prüfen (Passwort write-only). SOAP-Fehler werden als Klartext geloggt. HTTP 401 trotz korrektem Passwort: Nach mehreren Fehlversuchen sperrt die FRITZ!Box den Benutzer kurzzeitig (Brute-Force-Schutz) — einmal erfolgreich als TR-064-Benutzer im Web-UI anmelden (hebt die Sperre auf) oder einige Minuten warten; System → Ereignisse zeigt die Fehlversuche; dann erneut scannen.                                                                                                      |
| WLAN-Werte fehlen bei einem Gerät                                                     | Gerät hängt an einem Repeater → Repeater unter „Weitere TR-064-Endpunkte“ eintragen (WLAN-Daten je Endpunkt).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Switch ohne Nachbarn                                                                  | TL-SG108E o. Ä. ohne SNMP → Port 80 only; Topologie dann manuell im Detail-Panel setzen.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| „Doppeltes“ Gerät                                                                     | Gleiche IP mit zwei MACs → arping/ARP-Zustand entscheidet; nur `ip:`-Platzhalter werden in die echte MAC eingemischt, zwei echte MACs bleiben getrennt (siehe §11).                                                                                                                                                                                                                                                                                                                                                                                                                           |
| Alte Geräte verschwinden                                                              | Retention aktiv (Default 30 Tage offline) — in den Settings auf `0` = nie stellen.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Karte unübersichtlich                                                                 | „Subnetze gruppieren“ + Router/Switch „Kinder ausblenden“ + Layout `tree`/`grid` testen.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Login vergessen                                                                       | `NETZ_AUTH_PASS` in der Compose/.env setzen und `docker compose up -d --build`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| WARN `ip route nicht ausführbar` / `ip -6 neigh nicht ausführbar` (FileNotFoundError) | Das PATH des App-Benutzers enthält kein `sbin` (z. B. von Compose/Runtipi übernommen) — `ip` liegt in `/usr/sbin`. Seit v1.9.2 ist das Binary zusätzlich wieder im Image (Dockerfile: `apt-mark manual` vor `autoremove` + Build-Check; CI prüft das gebaute Image auf `ip`/`ping`/`snmpwalk`); außerdem wird das Binary über die Standard-verzeichnisse aufgelöst (`app/netutil.py::find_bin`) und der Entrypoint hängt `sbin` an den PATH an - Gateway/NDP funktionieren damit in jedem Fall. Ohne `ip` bleiben Gateway-Erkennung (TR-064-Auto-Endpunkt, VPN-Pool `auto`) und NDP-MACs aus. |
| Alles neu aufsetzen                                                                   | `docker compose down -v && docker compose up -d --build` — löscht DB! Exporte vorher sichern.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |

Log-Seite (Tab **Log**) + `docker compose logs netmap-scanner` zeigen jeden Scan-Schritt.

---

## 18. Barrierefreiheit

- Tastaturbedienung: Tab-Navigation durch Header/Views, Enter aktiviert; Fokus-Ringe sichtbar.
- Kontraste im Dark/Light Theme geprüft, Status zusätzlich zur Farbe textlich („online/offline“).
- aria-labels auf icon-only-Buttons, Live-Region für Statusmeldungen.
- Restliche BITV-2.1-Konformität ist Ziel, Feedback willkommen (Issue im Repo).
- **Bewegung reduzieren (seit v1.5.2):** Ist im Betriebssystem „Bewegung reduzieren“ aktiv (`prefers-reduced-motion`), zeigt fox_netmap keine Animationen und Übergänge; der laufende Scan ist dann als ruhiger Punkt plus Text erkennbar. Ohne diese Einstellung pulsiert der Punkt nur dreimal (unter 5 Sekunden) und bleibt dann stehen (WCAG 2.2.2, 2.3.3). Die Karte wird grundsätzlich ohne Animation aufgebaut.
- **Karte (seit v1.6.1):** Kategorien sind als Symbol plus Text erkennbar, nicht nur über Farbe (WCAG 1.4.1).
  Geprüfte Kontraste beider Themes: Beschriftung mindestens 4,5:1 (auch offline), Knotenränder und
  Symbole mindestens 3:1 gegen den Hintergrund (WCAG 1.4.3, 1.4.11). Die Legende ist ein natives
  `<details>`-Element und per Tastatur bedienbar; Symbole darin und in der Tabelle sind dekorativ
  (`alt=""`), weil der Kategorietext daneben steht. Gekürzte Namen sind als Tooltip, in der Tabelle und
  im Detail-Panel vollständig lesbar. Übergänge (150 ms) entfallen bei „Bewegung reduzieren“.
- Der Scan-Status wird Screenreadern nur bei echten Änderungen angesagt, nicht bei jeder Abfrage.

---

## 19. Glossar

- **OUI** — Herstellerkennung anhand der ersten 3 MAC-Bytes (lokale DB `app/data/oui_seed.txt`; `data/oui.txt` gewinnt, erfolgreiche Online-Treffer werden automatisch dort übernommen).
- **TR-064** — AVM-SOAP-Schnittstelle der FRITZ!Box (Hostliste, WAN-IP, WLAN-Clients).
- **CAM-Tabelle** — Switch-MAC-Port-Tabelle via SNMP (Q-BRIDGE/BRIDGE-MIB).
- **LLDP** — Nachbarerkennung via SNMP (LLDP-MIB), z. B. `lldpRemChassisId`.
- **Retention** — automatische Löschung lange offline gewesener Geräte.
- **Spotlight** — Hervorhebung eines Geräts + seiner direkten Verbindungen auf der Karte.
- **Standort** — benannter Name für ein Subnetz (`NETZ_SITES`), z. B. „Remote“ für das VPN-Netz.

---

_Fragen oder Fehler? Issue im Repo `KaiDeWitzka/fox_netmap` anlegen — Anforderungen stehen in
`docs/01-anforderungen.md`._
