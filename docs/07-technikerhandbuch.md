# fox_netmap – Technikerhandbuch

> Sprachen / Languages : [Deutsch](07-technikerhandbuch.md) · [English](07-technikerhandbuch.en.md)

Dieses Handbuch richtet sich an die Person, die fox_netmap **installiert, anbindet und betreut**. Die Bedienung
der Oberfläche steht im [Benutzerhandbuch](02-benutzerhandbuch.md). Für Einzelheiten verweist dieses Handbuch auf
die Fachdokumente:

| Dokument                                | Inhalt                                                                      |
| --------------------------------------- | --------------------------------------------------------------------------- |
| [Betrieb (Runbook)](05-betrieb.md)      | Backup, Upgrade, Rollback, Monitoring, **alle Umgebungsvariablen**          |
| [Sicherheitskonzept](03-sicherheit.md)  | Bedrohungsmodell, Maßnahmen je Anbindung, IT-Grundschutz, Restrisiken       |
| [Datenschutzhinweis](04-datenschutz.md) | erhobene Daten, Speicherdauer, Datenflüsse nach außen, datensparsame Config |
| [Architektur](06-architektur.md)        | Komponenten, Datenfluss pro Scan, Module, Datenbank                         |
| [Entscheidungen](entscheidungen.md)     | begründete Architektur- und Sicherheitsentscheidungen                       |

Alle Adressen in Beispielen sind Platzhalter (`<server>`, `<fritzbox>`, `<pve-ip>`) oder Dokumentationsnetze
(`192.0.2.0/24`, `198.51.100.0/24`, `2001:db8::/32`).

**Inhalt**

1. [Aufbau in Kürze](#1-aufbau-in-kürze)
2. [Installation](#2-installation)
3. [Erste Anmeldung und Zugang](#3-erste-anmeldung-und-zugang)
4. [Konfiguration: Oberfläche oder Umgebungsvariable](#4-konfiguration-oberfläche-oder-umgebungsvariable)
5. [Netzbereiche, Standorte und VPN](#5-netzbereiche-standorte-und-vpn)
6. [FRITZ!Box anbinden (TR-064)](#6-fritzbox-anbinden-tr-064)
7. [Proxmox VE anbinden](#7-proxmox-ve-anbinden)
8. [Docker-Hosts anbinden](#8-docker-hosts-anbinden)
9. [Switche per SNMP](#9-switche-per-snmp)
10. [Namen, Hersteller und Kategorien](#10-namen-hersteller-und-kategorien)
11. [Topologie: wie „Verbunden mit“ entsteht](#11-topologie-wie-verbunden-mit-entsteht)
12. [Alarme und automatischer Export](#12-alarme-und-automatischer-export)
13. [Einbetten (Embed)](#13-einbetten-embed)
14. [Betrieb: Update, Backup, Überwachung](#14-betrieb-update-backup-überwachung)
15. [Fehlersuche](#15-fehlersuche)
16. [REST-API](#16-rest-api)
17. [Sicherheit und Datenschutz im Betrieb](#17-sicherheit-und-datenschutz-im-betrieb)

---

## 1. Aufbau in Kürze

fox_netmap besteht aus **einem Image** und **zwei Diensten**, die sich das Datenverzeichnis `./data` teilen:

| Dienst           | Aufgabe                              | Netz                 | Rechte                                           |
| ---------------- | ------------------------------------ | -------------------- | ------------------------------------------------ |
| `netmap`         | Weboberfläche und API, Port 8399     | Bridge               | UID 10001, keine Capabilities, Root-FS read-only |
| `netmap-scanner` | Scan-Schleife (Ping, ARP, TR-064, …) | `network_mode: host` | UID 10001, nur `NET_RAW` (für Ping/arping)       |

Der Scanner braucht das Host-Netz, damit ARP und Ping das echte LAN sehen. Im Datenverzeichnis liegen
`netmap.db` (SQLite), `netmap.log` (rotierend, 1 MB × 3), `exports/` und beim ersten Start
`initial-admin-password.txt`.

Ein Scan läuft in Stufen: Ping/ARP/TCP-Probe → TR-064 (Hosts, WAN, Mesh) → Zusammenführen → Port-Scan →
mDNS/DNS-Namen → SNMP → Docker → Proxmox VE → Kategorien und Topologie → Datenbank → Ereignisse und Alarme →
Auto-Export. Details: [Architektur §2](06-architektur.md#2-datenfluss-pro-scan).

fox_netmap **liest nur** – auch an FRITZ!Box, Proxmox und Docker werden ausschließlich lesende Anfragen
gestellt. Aus dem App-Code gehen keine Anfragen an Dritte, außer an Ziele, die Sie ausdrücklich einschalten
(Online-Herstellersuche, Alarm-Dienste).

---

## 2. Installation

**Voraussetzungen:** Linux-Host (amd64 oder arm64) mit Docker und Docker Compose im zu kartierenden Netz.
Docker Desktop auf macOS/Windows eignet sich nicht für den Scanner, weil `network_mode: host` dort nicht das
echte LAN erreicht.

### Variante A: Docker Compose mit fertigem Image (empfohlen)

```bash
git clone https://github.com/KaiDeWitzka/fox_netmap.git
cd fox_netmap
# in docker-compose.yml bei beiden Diensten "build: ." ersetzen durch:
#   image: ghcr.io/kaidewitzka/fox_netmap:<X.Y.Z>
cat > .env <<'EOF'
NETZ_SUBNETS=192.0.2.0/24
EOF
docker compose pull && docker compose up -d
```

Das Image ist öffentlich (kein Login nötig), signiert mit Provenance- und SBOM-Attestierung und von Trivy geprüft;
SBOM und Scan-Bericht hängen an jedem [GitHub-Release](https://github.com/KaiDeWitzka/fox_netmap/releases).
Feste Versionen (`X.Y.Z`) statt `latest` verwenden, damit Updates bewusst passieren.

### Variante B: selbst bauen

`docker compose up -d --build` im geklonten Repository. Nach jedem `git pull` erneut ausführen.

### Variante C: Runtipi

fox_netmap ist im Runtipi-App-Store [foxhole](https://github.com/KaiDeWitzka/foxhole) enthalten. Store in
Runtipi hinzufügen und die App installieren. Das Installationsformular enthält die wichtigsten Variablen
(Netzbereiche, TR-064, SNMP, Docker, Proxmox, Login, Alarme); alle Felder sind optional und lassen sich später
auch in der Oberfläche setzen. Neue Versionen erscheinen nach **Update App Stores** in Runtipi.

### Prüfen

```bash
docker compose ps                         # beide Dienste "healthy"
curl -s http://localhost:8399/api/health  # {"status":"ok"}
docker compose logs netmap-scanner | tail # "Scan gestartet (Subnetze: …)"
```

> **Achtung:** `docker compose down -v` löscht `./data` und damit alle Geräte, Einstellungen und Logs.

---

## 3. Erste Anmeldung und Zugang

- Benutzer ist standardmäßig `admin`. Ist `NETZ_AUTH_PASS` leer, erzeugt fox_netmap beim ersten Start ein
  Zufallspasswort und legt es in `./data/initial-admin-password.txt` ab (nur für UID 10001 lesbar, nicht im
  Log):
  ```bash
  sudo cat data/initial-admin-password.txt
  ```
- Danach `NETZ_AUTH_PASS` in der `.env` setzen und `docker compose up -d` – die Datei wird dann gelöscht.
- Benutzer, Passwort und das Abschalten des Logins (`NETZ_AUTH_ENABLED=false`, nur in abgeschotteten Netzen)
  sind **nur per Umgebungsvariable** möglich, nicht über die Oberfläche.
- Login-Sperre: 5 Fehlversuche je IP und Benutzer bzw. 20 je IP innerhalb von 15 Minuten sperren für
  15 Minuten (HTTP 429). Ein Neustart von `netmap` hebt die Sperre auf.
- Eine Kennung = eine aktive Sitzung (E-11): Jede erfolgreiche Anmeldung beendet die bisherigen Sitzungen
  derselben Kennung; die alte Oberfläche landet beim nächsten Aufruf auf `/login`. Sitzungen liegen im RAM
  (12 h Laufzeit, Neustart von `netmap` meldet alle ab), Embed-Tokens sind nicht betroffen
  ([Sicherheit §2.4](03-sicherheit.md)).
- **Passwort vergessen:** neues `NETZ_AUTH_PASS` setzen und `docker compose up -d`.
- **HTTPS:** fox_netmap selbst spricht HTTP. Für Zugriff über das LAN hinaus einen Reverse Proxy mit TLS
  (Caddy, nginx, Traefik) davorsetzen. Nur bei vertrauenswürdigem Proxy `NETZ_FORWARDED_ALLOW_IPS=<proxy-ip>`
  setzen, sonst greift die Login-Sperre faktisch für alle gemeinsam
  ([Betrieb §6](05-betrieb.md#6-netzwerk-und-ports)). `NETZ_COOKIE_SECURE=auto` setzt das `Secure`-Flag, sobald
  HTTPS erkannt wird.

---

## 4. Konfiguration: Oberfläche oder Umgebungsvariable

Fast alle Einstellungen gibt es auf zwei Wegen:

1. **Umgebungsvariable** `NETZ_*` in der `.env` bzw. Compose – Startwert für eine frische Installation.
2. **Oberfläche** (Zahnrad → Einstellungen) – gespeichert in der Datenbank, hat danach **Vorrang** vor der
   Umgebungsvariable und wirkt ab dem nächsten Scan ohne Neustart.

Ein leeres Feld in der Oberfläche bedeutet „Wert aus der Umgebung“. Geheimnisse (FRITZ!Box-Passwort,
SNMP-Community, Proxmox-Secret, Alarm-Tokens) sind **write-only**: Die API liefert sie nie aus, die Oberfläche zeigt
nur „gesetzt“. Leer lassen = unverändert, Knopf **Löschen** = entfernen.

**Nur per Umgebungsvariable** (bewusst weder in der Oberfläche noch über die API änderbar): Login
(`NETZ_AUTH_*`), `NETZ_EMBED_ANCESTORS`, `NETZ_COOKIE_SECURE`, `NETZ_FORWARDED_ALLOW_IPS`, `NETZ_SQLITE_JOURNAL`,
`NETZ_DATA_DIR`, `NETZ_HOST`, `NETZ_PORT`. **Ohne Feld in der Oberfläche**, aber per `PATCH /api/settings`
änderbar: Docker-Anbindung (`NETZ_DOCKER_*`) und `NETZ_FRITZ_MESH`.

Die **vollständige Liste aller Variablen** mit Standardwerten wird aus dem Code erzeugt und steht in
[Betrieb §7](05-betrieb.md#7-umgebungsvariablen). Nach Änderungen an `.env` oder Compose immer
`docker compose up -d` (ein `restart` übernimmt keine neuen Variablen).

Eingaben werden doppelt geprüft (Browser und Server, HTTP 422 mit deutscher Fehlermeldung). URLs mit Zugangsdaten
(`http://user:pass@host`) werden abgelehnt.

---

## 5. Netzbereiche, Standorte und VPN

- **`NETZ_SUBNETS`** (Einstellungen → Scan): kommagetrennte IPv4- und IPv6-Netze, z. B.
  `192.0.2.0/24, 2001:db8::/64`. Nur diese Netze werden gescannt. Große IPv6-Netze werden nicht durchprobiert,
  sondern über NDP, Multicast-Ping auf `ff02::1`, SLAAC/EUI-64-Kandidaten bekannter MACs und DNS-AAAA gefunden.
- **Scan-Intervall** (`NETZ_SCAN_INTERVAL`, Standard 900 s, 30–86400), **Ping-Timeout** (`NETZ_SCAN_TIMEOUT`,
  1,0 s), **Ports** (`NETZ_PORT_TOP` = die häufigsten N Ports, Standard 1000, 0 = alle; oder eigene Liste
  `NETZ_PORTS`). Hosts, die Ping blockieren, findet eine TCP-Probe auf 22/80/443/445/8080.
- **Aufbewahrung:** Verlauf `NETZ_HISTORY_HOURS` (720 h), Offline-Geräte löschen nach
  `NETZ_DEVICE_RETENTION_DAYS` (30 Tage, 0 = nie), Ereignisse nach `NETZ_EVENT_RETENTION_DAYS` (90 Tage).
- **Standorte** (`NETZ_SITES`): `Zuhause:192.0.2.0/24; Ferienwohnung:198.51.100.0/24`. Ergibt Standort-Filter,
  Spalte und Gruppenbeschriftung. Ein entferntes Netz (z. B. über Site-to-Site-VPN) wird auch ohne Ping per
  TCP-Probe gefunden, solange es geroutet ist.
- **VPN-Clients** (`NETZ_VPN_POOL`): FRITZ!Box-VPN (IPsec) meldet TR-064 selbst als VPN. WireGuard-Peers nicht –
  dafür den Adresspool angeben: `auto` (FRITZ!-Konvention: letztes Oktett ≥ 201 im Gateway-/24), ein CIDR wie
  `10.8.0.0/24` oder einen Bereich `192.0.2.201-192.0.2.254`. Ist TR-064 konfiguriert und der Pool `off`, gilt
  automatisch `auto`. VPN-Geräte lösen keinen „neues Gerät“-Alarm aus.

- **IPv6-Adressen je Gerät (W29):** fox_netmap sammelt alle globalen Adressen (2000::/3) und ULAs (fc00::/7)
  einer MAC aus der NDP-Tabelle, der SLAAC/EUI-64-Probe und DNS-AAAA. **Gespeichert werden nur stabile Adressen**,
  temporäre (Privacy Extensions, RFC 8981) nur gezählt. Stabil ist eine Adresse, wenn ihre Interface-ID aus der MAC
  abgeleitet ist (EUI-64), klein ist (obere 32 Bit null: manuell oder DHCPv6), der Hostname per DNS auf sie zeigt
  oder sie länger als 7 Tage beobachtet wird und dann noch auf ping6 antwortet (temporäre Adressen sind höchstens
  7 Tage gültig). Zufällige stabile Adressen (RFC 7217: Windows, macOS, Android) erscheinen daher erst nach gut
  einer Woche. Für diese Altersprüfung merkt sich fox_netmap nur einen HMAC aus MAC und Adresse (Schlüssel pro
  Installation, Tabelle `ip6_seen`), nie die Adresse selbst; Einträge verfallen nach 9 Tagen. Eine gespeicherte
  Adresse bleibt 48 Stunden stehen, wenn sie kurz aus der NDP-Tabelle fällt, und unverändert, solange das Gerät
  stumm ist. Beim Update auf diese Version wird die bisherige Einzeladresse geleert, weil sie temporär sein konnte;
  der nächste Scan setzt sie neu. Suche, JSON/CSV-Export (`ip6_addrs`, `ip6_temp`, `ports6`) und Gerätedetail
  zeigen alle stabilen Adressen.
- **IPv6-Präfix automatisch** (`NETZ_IPV6_AUTO_PREFIX`, Einstellungen → Scan, Standard an, W30): Die Präfixe
  der globalen IPv6-Adressen des Scanner-Hosts (`ip -o -6 addr show scope global`) werden zusätzlich zu
  `NETZ_SUBNETS` gescannt; Container- und Brückenschnittstellen (`docker*`, `br-*`, `veth*`, `virbr*`, `cni*`,
  `podman*`) werden übergangen, `/128` aus DHCPv6 wird auf `/64` gekürzt. Schon abgedeckte Netze kommen nicht
  doppelt dazu. Der wechselnde Provider-Präfix muss so nicht gepflegt werden. Das Präfix steht im Internet-Panel
  („IPv6-Präfix (LAN)“, nur mit Sitzung, nicht über Embed-Tokens). Geräte, die nur IPv6 sprechen, bekommen als IP
  ihre stabile Hauptadresse, nie eine temporäre; nur temporär adressierte Geräte stehen ohne IP in der Tabelle.
- **IPv6-Portscan** (`NETZ_IPV6_PORTSCAN`, Einstellungen → Scan, Standard an): dieselben Ports wie bei IPv4 auf
  der ersten stabilen globalen Adresse jedes online-Geräts, aus dem LAN. ULAs und temporäre Adressen werden nie
  gescannt. Das zeigt, was ein Gerät per IPv6 anbietet – ob es von außen erreichbar ist, entscheidet die
  IPv6-Firewall des Routers. Mit den experimentellen Portfreigaben ([Abschnitt 6](#6-fritzbox-anbinden-tr-064))
  gleicht das Gerätedetail beides ab: freigegebene offene Ports werden markiert, IPv6-Freigaben ohne Antwort
  ebenfalls, und bei Exposed Host bzw. offener Präfix-Firewall gilt jeder offene IPv6-Port als erreichbar.
  IPv6-Port-Änderungen erzeugen (noch) keine Ereignisse. **Eigener Abstand** `NETZ_IPV6_PORTSCAN_HOURS` (Standard 6, 0 = bei jedem Scan, höchstens 168): dazwischen bleiben die zuletzt gefundenen IPv6-Ports stehen, das Detail zeigt „zuletzt geprüft“. Sofort geprüft wird, wenn sich die stabile globale Adresse eines Geräts ändert oder sich seine IPv6-Freigaben bzw. die Merkmale Exposed Host IPv6 / Präfix offen ändern (Signatur je Gerät). Offline-Geräte behalten ihr letztes Ergebnis; ohne globale Adresse oder bei abgeschaltetem Scan werden die IPv6-Ports geleert. IPv4- und IPv6-Portscan prüfen bis zu 4 Geräte parallel.

---

## 6. FRITZ!Box anbinden (TR-064)

TR-064 liefert Gerätenamen, aktiv/inaktiv, WLAN-Daten, die Mesh-Topologie und Internet-Daten. Ohne TR-064 bleibt
die Karte flach (alle Geräte am Gateway).

### In der FRITZ!Box

1. **Heimnetz → Netzwerk → Netzwerkeinstellungen:** „Zugriff für Anwendungen zulassen“ und
   „Statusinformationen über UPnP übermitteln“ einschalten.
2. **System → FRITZ!Box-Benutzer:** eigenen Benutzer für fox_netmap anlegen (nicht den Admin mit
   Zwei-Faktor-Anmeldung). Rechte laut AVM mindestens „App“ oder „Phone“; für die experimentellen Portfreigaben
   (unten) zusätzlich „FRITZ!Box Einstellungen“.

### In fox_netmap (Einstellungen → TR-064)

| Feld                     | Beispiel                   | Hinweis                                                        |
| ------------------------ | -------------------------- | -------------------------------------------------------------- |
| Hauptgerät               | `https://<fritzbox>:49443` | der Internet-Router; ohne HTTPS `http://<fritzbox>:49000`      |
| Weitere TR-064-Endpunkte | `http://<repeater>:49000`  | Repeater: liefern die WLAN-Daten ihrer Clients                 |
| Benutzer / Passwort      | `fox_netmap` / …           | Passwort write-only                                            |
| TLS-Prüfung abschalten   | an bei `https://…:49443`   | selbstsigniertes Zertifikat; nur im eigenen LAN (WARN je Scan) |

- **HTTPS-Port ist 49443**, nicht 49000. `https://…:49000` scheitert mit `SSL: WRONG_VERSION_NUMBER`; fox_netmap
  fällt dann für Hosts, WAN und Mesh auf HTTP zurück und schreibt je Scan eine WARN mit Port-Hinweis.
- **Endpunkt oder Benutzer geändert?** Dann muss im selben Schritt das Passwort neu eingegeben werden – ein
  gespeichertes Passwort wird nie an einen geänderten Host geschickt. Ein in der Oberfläche eingegebenes
  Passwort hat Vorrang vor `NETZ_FRITZ_PASS`; ändern Sie es in der FRITZ!Box, ändern Sie es auch hier.
- **Mesh** (`NETZ_FRITZ_MESH`, Standard an): Die Box liefert, welches Gerät an welchem Repeater oder LAN-Port
  hängt. Log: `Mesh: X Knoten, Y Repeater, Z Zuordnungen`. Das Detail-Panel zeigt zusätzlich letzte/maximale
  RX/TX-Raten (im JSON als kbit/s), RX/TX-dBm, Band und unterstützten WLAN-Standard sowie Modell, Hersteller und
  Firmware der Mesh-Knoten. RX/TX und RCPI werden aus Sicht des Kindgeräts normalisiert, unabhängig von der
  Knotenreihenfolge. Ein erfolgreicher Abruf ersetzt alte Mesh-Werte auch durch `{}`; bei Fehler oder deaktiviertem
  Abruf bleibt der letzte Stand erhalten. `current_channel_info.primary_freq` (kHz) hat Vorrang vor dem Interface-Namen;
  `phymodes` bezeichnen unterstützte Fähigkeiten, nicht zwingend die ausgehandelte Verbindung. Uplink-Kandidaten
  zum aktuellen Elternknoten werden nach aktiv, LAN und der kleineren maximalen RX/TX-Rate sortiert und auf 32 begrenzt. `GET /api/device/{mac}`
  liefert sie als Objekt `mesh` sowie den Abrufzeitpunkt als `mesh_updated_at`; die Liste `/api/devices` lässt beide
  Felder aus, um große Antworten zu vermeiden. Nur ein erfolgreicher Abruf aktualisiert `mesh_updated_at`; bei Fehler
  oder deaktiviertem Abruf bleiben Wert und Zeitstempel erhalten. Beim Upgrade werden Bestandswerte einmalig aus
  `last_seen` (Fallback `first_seen`) datiert. Unabhängig vom Gerätestatus heißt das RX/TX-Feld „Letzte Mesh-Rate“
  (auch in der Uplink-Liste); „Mesh-Rate maximal“ und „Mesh-Datenstand“ bleiben.
- **Platzhalternamen:** Die Box nennt namenlose Geräte `PC-<IP>` bzw. `PC-<MAC>`. fox_netmap bevorzugt dann den
  DNS- oder mDNS-Namen; ein Platzhalter ersetzt nie einen anderen. Dauerhaft hilft ein Name in der Box
  (Heimnetz → Netzwerk). Regeln: [Betrieb §8](05-betrieb.md#8-status--und-namensregeln-beim-scan-w19).

### IPv6 am Anschluss (W30)

- **IPv6-WAN-Adresse:** `X_AVM-DE_AppSetup` → `GetAppRemoteInfo` (`/upnp/control/x_appsetup`, Recht „App“).
  Übernommen wird nur `NewExternalIPv6Address`; DynDNS-Domain und MyFRITZ-Name aus derselben Antwort (und aus
  den FRITZ!Box-Diensten, Kai 2026-12-12) werden
  verworfen.
- **IPv6-Status:** `GetInfo` desselben WAN-Dienstes, der die IPv4-Verbindung liefert (bei DSL/PPPoE
  `WANPPPConnection`; `WANIPConnection` ist dort oft die IPTV-Verbindung), Felder
  `X_AVM-DE_IPv6ConnectionStatus` und `X_AVM-DE_IPv6Uptime`. AVM hat sie im Dezember 2025 ergänzt; ältere FRITZ!OS
  liefern sie nicht, dann bleibt die Zeile leer. `GetInfo` enthält auch den **PPPoE-Benutzernamen** (Zugangskennung)
  und DNS-Server – davon wird nichts übernommen, gespeichert oder geloggt (Test `tests/test_w30_ipv6_wan.py`).
- Beides erscheint im Internet-Panel als „IPv6 (WAN)“. Das delegierte Präfix und den IPv6-Firewall-Status liefert
  AVM nur über den UPnP-IGD-Dienst (HTTP 49000, ohne Anmeldung); den nutzt fox_netmap bewusst nicht.

### Experimentell: Portfreigaben aus der Oberfläche

TR-064 kennt nur UPnP-Freigaben. Mit **Einstellungen → Experimentell** (`NETZ_FRITZ_WEB_PORTFORWARDS`, Standard
aus) meldet sich fox_netmap einmal je Scan an der Weboberfläche des Internet-Routers an (PBKDF2-Verfahren,
`login_sid.lua?version=2`), liest _Internet → Freigaben → Portfreigaben_ und meldet sich sofort wieder ab.

- Keine offizielle AVM-Schnittstelle – kann nach einem FRITZ!OS-Update ausfallen (dann eine WARN je Scan, der
  übrige Scan läuft weiter).
- Verschlüsselt nur mit `https://…:49443` als Hauptgerät; bei `http://` WARN je Scan.
- Ist die Box nach Fehlversuchen gesperrt, versucht fox_netmap keine Anmeldung (die Sperre würde sonst verlängert).
- Gespeichert werden nur Gerät, Freigabename, Protokoll, Ports und die Warnmerkmale _Exposed Host_ und
  _IPv6-Präfix offen_. Details: [Sicherheitskonzept §2.20](03-sicherheit.md#220-fritzbox-weboberfläche-portfreigaben-lesen-experimentell-default-aus).

---

## 7. Proxmox VE anbinden

fox_netmap liest Knoten, VMs und Container (MAC, IP, Status) und ordnet sie dem Proxmox-Host zu. Container
erscheinen als Kategorie `Container`, VMs als `Server/NAS`. SDN-Netze werden als zusätzliche Scan-Netze genutzt.

**Read-only-Token anlegen:**

1. **Datacenter → Permissions → Roles → Create:** Role `fox_netmap` mit `VM.Audit` und `Sys.Audit`. Mit SDN
   zusätzlich `SDN.Audit`. Für IPs aus dem QEMU Guest Agent `VM.GuestAgent.Audit` (PVE 9); unter PVE 8 heißt das
   Recht `VM.Monitor` und ist nicht rein lesend – ohne es bleiben die übrigen Quellen (siehe unten).
2. **Datacenter → Permissions → API Tokens → Add:** User `root@pam`, Token-ID `fox_netmap`, **Privilege
   Separation eingeschaltet lassen**. Das Secret wird nur einmal angezeigt.
3. **Datacenter → Permissions → Add → API Token Permission:** Path `/`, Token `root@pam!fox_netmap`, Role
   `fox_netmap`.
4. In fox_netmap (Einstellungen → Proxmox VE): URL `https://<pve-ip>:8006`, Benutzer `root@pam`, Token-ID
   `root@pam!fox_netmap`, Secret einfügen, aktivieren. Bei selbstsigniertem Zertifikat „TLS-Prüfung abschalten“
   (nur im eigenen LAN).

Statt `root@pam` geht ein eigener Benutzer (z. B. `monitor@pve`). Mit Privilege Separation darf das Token nur,
was Benutzer **und** Token gemeinsam dürfen – die Role dann zusätzlich als **User Permission** auf `/` dem
Benutzer zuweisen.

**Gegenprobe** vom Docker-Host (einfache Anführungszeichen wegen `!`):

```bash
curl -sk -o /dev/null -w '%{http_code}\n' \
  -H 'Authorization: PVEAPIToken=root@pam!fox_netmap=<secret>' \
  https://<pve-ip>:8006/api2/json/nodes      # 200 = Token in Ordnung
```

HTTP 401 = Token-ID oder Secret falsch bzw. Token gelöscht. HTTP 403 oder „0 Knoten“ = angemeldet, aber die Role
fehlt (Schritt 3 als _API Token Permission_). Im Log: `Proxmox VE: <url> erreichbar, N Knoten` und
`Proxmox VE: N VMs/CTs erkannt`.

**Woher die IP eines Gasts kommt** (erster Treffer gewinnt, nur IPv4):

| Quelle                                 | gilt für                       | Voraussetzung                                                                                           |
| -------------------------------------- | ------------------------------ | ------------------------------------------------------------------------------------------------------- |
| feste IP in der Netzwerkkarte (`net0`) | Container                      | `VM.Audit`                                                                                              |
| QEMU Guest Agent                       | laufende VMs                   | Agent im Gast installiert, VM-Option „QEMU Guest Agent“ an, `VM.GuestAgent.Audit` (PVE 8: `VM.Monitor`) |
| Schnittstellen des Containers          | laufende Container, z. B. DHCP | `VM.Audit`, neueres PVE 8 oder PVE 9                                                                    |
| feste IP aus Cloud-Init (`ipconfigN`)  | VMs                            | `VM.Audit`                                                                                              |
| PVE-IPAM                               | SDN-Netze mit DHCP             | `SDN.Audit`, PVE ab 8.1                                                                                 |
| ARP-Tabelle des fox_netmap-Servers     | alle                           | Gast im selben Netz wie der Server                                                                      |

Der Agent liefert zuerst die Adresse der Karte, deren MAC in der VM-Konfiguration steht, nicht die einer
Docker-Bridge im Gast. Bleibt ein laufender Gast ohne IP, nennt das Gerätedetail den Grund (Option aus, Agent
antwortet nicht, Recht fehlt, keine IPv4-Adresse). Auf dem Knoten prüfen: `qm config <vmid> | grep agent` und
`qm agent <vmid> ping`. Gäste in Netzen, die der Server nicht erreicht, bekommen eine IP, aber keinen Portscan.

---

## 8. Docker-Hosts anbinden

Container auf Docker-Hosts werden über die Docker Engine API gelesen (`/version`, `/containers/json`,
`/networks`) und unter ihrem Host eingerückt dargestellt. Die Anbindung hat **kein Feld in der Oberfläche**
(Umgebungsvariable, im Runtipi-Formular oder per API) und ist standardmäßig **aus**, weil die Engine-API
root-äquivalent ist.

| Variable                   | Standard | Bedeutung                                                                    |
| -------------------------- | -------- | ---------------------------------------------------------------------------- |
| `NETZ_DOCKER_ENABLED`      | aus      | Docker-Scan einschalten                                                      |
| `NETZ_DOCKER_HOSTS`        | leer     | Hosts, z. B. `192.0.2.10,192.0.2.11` (zuerst 2376/TLS, dann 2375/HTTP)       |
| `NETZ_DOCKER_TOKEN`        | leer     | Bearer-Token, falls ein Proxy davor sitzt (Secret)                           |
| `NETZ_DOCKER_INSECURE_TLS` | aus      | selbstsignierte Zertifikate akzeptieren (nur im eigenen LAN)                 |
| `NETZ_DOCKER_BRIDGE_SCAN`  | aus      | ohne API: vorhandene lokale Bridges (`docker0`, `br-…`) per ARP/Ping scannen |

Der Docker-Socket wird **nie** gemountet. Empfehlung: die Engine-API nicht offen ins LAN stellen, sondern nur per
TLS mit Client-Zertifikat oder über einen Socket-Proxy, der ausschließlich lesende Endpunkte erlaubt.

---

## 9. Switche per SNMP

Verwaltete Switche liefern per SNMP v2c ihre MAC-Tabelle (CAM) und LLDP-Nachbarn – daraus ergibt sich, welches
Gerät an welchem Switch hängt.

- Einstellungen → SNMP: aktivieren, Switch-Adressen eintragen, **Community** setzen. Es gibt keinen
  Standardwert; ohne Community fragt fox_netmap nichts ab (Log: `SNMP übersprungen: keine Community gesetzt`).
- Port 161/udp muss vom Scanner-Host erreichbar sein; im Switch nur Lesezugriff vergeben.
- Einfache „Easy Smart“-Switche ohne SNMP bleiben unsichtbar; dann hilft die manuelle Zuordnung im Gerätedetail.
  Hängen an einem FRITZ!Box-Port mehrere Geräte und ist genau eines davon ein Switch, ordnet fox_netmap die
  übrigen diesem Switch zu.

---

## 10. Namen, Hersteller und Kategorien

**Namen:** TR-064-Name, sonst DNS-PTR, sonst mDNS (`NETZ_MDNS_ENABLED`, Standard an; eine einzelne Anfrage im
lokalen Segment, auch DNS-SD-Dienste). Platzhalter siehe [Abschnitt 6](#6-fritzbox-anbinden-tr-064).

**Hersteller:** aus der eingebauten OUI-Liste. Optional `NETZ_OUI_ONLINE_ENABLED` (Standard aus) – dann gehen
MAC-Präfixe unbekannter Geräte an `NETZ_OUI_ONLINE_URL` (Standard `https://api.macvendors.com`), höchstens
`NETZ_OUI_ONLINE_MAX` (10) je Scan, Ergebnisse werden gecacht. **Das ist eine Datenübermittlung an Dritte**
([Datenschutz §5](04-datenschutz.md#5-wann-verlassen-daten-das-lokale-netz)).

**Kategorien** werden aus Signalen mit Punkten bestimmt, die höchste Summe gewinnt:

| Signal                           | Punkte |
| -------------------------------- | ------ |
| Standard-Gateway                 | 100    |
| Rolle im FRITZ!Box-Mesh          | 50     |
| mDNS-Modell (z. B. `iPhone14,2`) | 8      |
| Hostname (nur am Wortanfang)     | 6      |
| mDNS-Dienst (z. B. `_ipp._tcp`)  | 4      |
| Hersteller laut OUI              | 3      |
| offene Ports                     | 1–5    |
| private WLAN-Adresse             | 1      |

Mehrdeutige Hersteller (Apple, Samsung, TP-Link …) zählen nicht. Zusätzlich prüft der Scanner einige eindeutige
hohe Ports (z. B. 62078 iOS, 8009 Google Cast, 1400 Sonos, 8006 Proxmox), außer bei einer eigenen Portliste.
Das Gerätedetail zeigt unter **Erkannt über** das entscheidende Signal. Eine von Hand gesetzte Kategorie hat
immer Vorrang.

**Online/offline:** online ist, wer im aktuellen Scan per Ping oder TCP-Port antwortet **oder** von der FRITZ!Box
als aktiv gemeldet wird.

**MAC-Konflikte** (gleiche IP, ARP und TR-064 melden verschiedene MACs): Ein inaktiver Box-Eintrag verliert;
sonst fragt der Scanner per `arping`, wer die IP gerade hat. Antworten beide, meldet das Log einen echten
IP-Konflikt. Zwei echte MACs werden nie verschmolzen.

---

## 11. Topologie: wie „Verbunden mit“ entsteht

Priorität, von hoch nach niedrig:

1. **manuell** (Gerätedetail oder Mehrfachzuordnung in der Tabelle)
2. **SNMP** (CAM-Tabelle und LLDP)
3. **FRITZ!Box-Mesh**
4. **TR-064** (Repeater- und Hotspot-Geräte)
5. **WLAN** (TR-064 meldet den Host als WLAN-Gerät)
6. **Gateway**

VMs und Container hängen an ihrem Proxmox- bzw. Docker-Host. Gespeichert werden auch Verbindungsart
(`lan`/`wlan`/`plc`) und Anschluss (z. B. `LAN:2`, `AP:5G:0`). Zuordnungen, die einen Kreis ergäben, lehnt
fox_netmap ab.

---

## 12. Alarme und automatischer Export

**Alarme** bei neuen Geräten (Einstellungen → Alarme): Webhook (`NETZ_NOTIFY_WEBHOOK`), Gotify
(`NETZ_NOTIFY_GOTIFY` + Token) und ntfy (`NETZ_NOTIFY_NTFY` + optional Token). Nur `http(s)://`-Ziele; Tokens
sind write-only. Geräte in `NETZ_ALARM_WHITELIST` (MACs oder IPs) und VPN-Geräte lösen keinen Alarm aus.
Alarm-Dienste außerhalb des eigenen Netzes bedeuten eine Datenübermittlung (Gerätename, IP, MAC).

**Auto-Export** (Einstellungen → Exporte, Standorte & VPN): `NETZ_AUTO_EXPORT` schreibt JSON und CSV nach
`./data/<NETZ_AUTO_EXPORT_DIR>` (Standard `exports`), alle `NETZ_AUTO_EXPORT_INTERVAL_HOURS` Stunden (24; 0 = nach
jedem Scan). Ältere Dateien räumt fox_netmap nicht auf.

---

## 13. Einbetten (Embed)

Für eine schreibgeschützte Karte in einem Wiki oder Dashboard:

1. Einstellungen → **Embed-Token** → Token anlegen, optional mit Ablauf (Stunden) und Filter nach Subnetzen oder
   Kategorien. Das Token wird **nur einmal** angezeigt; gespeichert wird nur ein Hash.
2. Einbinden:
   ```html
   <iframe
     src="https://<server>/embed?token=<token>&lang=de&theme=light"
     width="100%"
     height="600"
     style="border:0"
   ></iframe>
   ```
3. `NETZ_EMBED_ANCESTORS` auf die einbettende Seite setzen, z. B. `https://wiki.example.org` (Standard `*`
   erlaubt jede Seite). Sonst blockiert der Browser den iframe per CSP.

Mit Token sind nur Geräteliste, Gerätedetail, Exporte, Meta (ohne Router-Details), Standorte und Scan-Status
lesbar – keine Einstellungen, keine Änderungen.

---

## 14. Betrieb: Update, Backup, Überwachung

| Aufgabe    | Kurzfassung                                                                         | Details                                                  |
| ---------- | ----------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Update     | Image-Tag erhöhen, `docker compose pull && docker compose up -d`                    | [Betrieb §3](05-betrieb.md#3-upgrade)                    |
| Backup     | Scanner stoppen und `./data` kopieren oder Online-Backup per SQLite-API             | [Betrieb §2](05-betrieb.md#2-backup-wal-sicher)          |
| Rollback   | alten Tag pinnen, bei Schemaänderung Backup zurückspielen                           | [Betrieb §4](05-betrieb.md#4-rollback)                   |
| Überwachen | `docker compose ps` (healthy), `/api/health`; ab 3 Scanfehlern in Folge `unhealthy` | [Betrieb §5](05-betrieb.md#5-monitoring-und-healthcheck) |

- Datenbank-Migrationen laufen beim Start automatisch.
- **Dateirechte:** alles in `./data` gehört UID 10001 mit Rechten `0600`. Auf dem Host mit `sudo` lesen oder den
  eigenen Benutzer in eine Gruppe mit GID 10001 aufnehmen.
- **SQLite-Journal:** WAL; bei `disk I/O error` (Bind-Mount über NAS oder Docker Desktop) automatischer Rückfall auf
  `delete`. Erzwingen mit `NETZ_SQLITE_JOURNAL=wal|delete|auto`. Der Scanner startet erst, wenn die
  Weboberfläche healthy ist (`depends_on`, seit 2.8.1).
- **Log-Level:** Einstellungen → Allgemein (`info` oder `debug`). `debug` zeigt mehr Scanner-Details, z. B.
  TR-064-Rückfälle.
- Backups enthalten personenbeziehbare Daten (MACs, Namen, Anwesenheitszeiten) – genauso schützen wie das
  Original.

---

## 15. Fehlersuche

Erste Anlaufstelle ist das Log: in der Oberfläche **Log** (Filter WARN/ERROR) oder
`docker compose logs -f netmap-scanner`. Jeder Scan beginnt mit `Scan gestartet (Subnetze: …)` und endet mit
`Scan fertig in N s: X Geraete gesehen, Y neu`.

| Symptom / Logzeile                                   | Ursache und Lösung                                                                                                                                                                                                                                      |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Karte leer, Scan findet nichts                       | `NETZ_SUBNETS` prüfen; läuft `netmap-scanner` mit `network_mode: host`? Unter Docker Desktop sieht der Scanner das LAN nicht.                                                                                                                           |
| TR-064 `HTTP 401` trotz richtigem Passwort           | Box sperrt den Benutzer nach Fehlversuchen: einmal als dieser Benutzer in der Weboberfläche anmelden oder einige Minuten warten (System → Ereignisse).                                                                                                  |
| TR-064 `HTTP 401` dauerhaft                          | Recht „App“/„Phone“ fehlt oder Schalter „Zugriff für Anwendungen“ / „Statusinformationen über UPnP“ aus ([Abschnitt 6](#6-fritzbox-anbinden-tr-064)).                                                                                                   |
| `SSL: WRONG_VERSION_NUMBER`                          | HTTPS auf Port 49000 – richtig ist `https://…:49443`.                                                                                                                                                                                                   |
| `TR-064: NETZ_TR064_INSECURE_TLS=1 …` je Scan        | Hinweis, kein Fehler: Zertifikatsprüfung bewusst aus.                                                                                                                                                                                                   |
| Einstellungen speichern nicht, Passwortfeld markiert | TR-064-Endpunkt oder -Benutzer geändert – Passwort im selben Schritt neu eingeben.                                                                                                                                                                      |
| WLAN-Werte fehlen bei Geräten am Repeater            | Repeater als „Weiteren TR-064-Endpunkt“ eintragen.                                                                                                                                                                                                      |
| Alles hängt direkt am Router                         | Kein Mesh (Schalter, Rechte) oder unverwaltete Switche – SNMP einrichten oder manuell zuordnen.                                                                                                                                                         |
| `SNMP übersprungen: keine Community gesetzt`         | Community in Einstellungen → SNMP setzen.                                                                                                                                                                                                               |
| Proxmox `HTTP 401` / `403` / 0 Knoten                | siehe [Abschnitt 7](#7-proxmox-ve-anbinden), Gegenprobe mit curl.                                                                                                                                                                                       |
| Portfreigaben (experimentell) fehlen, WARN je Scan   | Recht „FRITZ!Box Einstellungen“ fehlt, Box gesperrt oder FRITZ!OS-Format geändert; WARN-Text nennt die Stelle.                                                                                                                                          |
| Geräte im VPN-/Fernnetz fehlen                       | Netz in `NETZ_SUBNETS` aufnehmen; Ping blockiert → TCP-Probe greift automatisch, muss aber geroutet sein.                                                                                                                                               |
| `ip route nicht ausführbar` (FileNotFoundError)      | PATH ohne `sbin` (z. B. aus Runtipi übernommen); seit v1.9.2 behoben. Mit älterem Image: Update.                                                                                                                                                        |
| `database is locked` / „Schreibprobe uebersprungen“  | Bis 2.8.0 hielt der Scanner die Datenbank zu lange gesperrt (Start brach ab, Speichern scheiterte) – ab 2.8.1 behoben. Die WARN beim Start ist harmlos. Tritt der Fehler weiter auf: anderer Prozess auf `netmap.db` (Backup-Werkzeug, zweite Instanz)? |
| `disk I/O error`                                     | Netz-/Desktop-Bind-Mount; Journal fällt automatisch auf `delete` zurück, sonst `NETZ_SQLITE_JOURNAL=delete`.                                                                                                                                            |
| Container `unhealthy`                                | 3 Scanfehler in Folge – `GET /api/scan/status` zeigt `last_error`.                                                                                                                                                                                      |
| Embed-iframe bleibt leer                             | einbettende Seite fehlt in `NETZ_EMBED_ANCESTORS`; danach `docker compose up -d`.                                                                                                                                                                       |
| Doppelte Geräte                                      | private WLAN-Adressen der Clients; alte Einträge löschen oder Retention nutzen.                                                                                                                                                                         |

Kommen Sie nicht weiter, Log mit **Log-Datei** herunterladen, auf echte Adressen und Namen prüfen und mit
Version (`GET /api/meta` bzw. Kopfzeile) als [Issue](https://github.com/KaiDeWitzka/fox_netmap/issues) melden.
Sicherheitslücken bitte nicht öffentlich, sondern wie in [SECURITY.md](../SECURITY.md) beschrieben.

---

## 16. REST-API

Alle Pfade außer `/api/health`, `/api/categories` und `/api/login` brauchen eine Sitzung (Cookie nach
`POST /api/login`). Die mit „Token“ markierten gehen auch mit Embed-Token (`?token=`). Eine OpenAPI-Oberfläche
gibt es bewusst nicht.

| Endpunkt                                                                              | Zweck                                                        |
| ------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| `GET /api/health`                                                                     | `{"status":"ok"}`, öffentlich                                |
| `POST /api/login` · `POST /api/logout` · `GET /api/me`                                | Sitzung                                                      |
| `GET /api/devices?q=&category=&status=&subnet=&site=`                                 | Geräteliste (Token)                                          |
| `GET /api/device/{mac}` · `PATCH` · `DELETE`                                          | Detail (Token) / Kategorie, Notiz, Raum, Zuordnung / löschen |
| `POST /api/devices/connect`                                                           | Mehrfachzuordnung `{"macs":[…],"connected_to":"<mac>"}`      |
| `POST /api/scan` · `POST /api/scan/cancel` · `GET /api/scan/status`                   | Scan starten / abbrechen / Status (Token)                    |
| `GET /api/settings` · `PATCH /api/settings`                                           | Einstellungen (ohne Geheimnisse) / ändern                    |
| `GET /api/tokens` · `POST /api/tokens` · `DELETE /api/tokens/{id}`                    | Embed-Tokens                                                 |
| `GET /api/export/json` · `GET /api/export/csv?sep=semicolon` · `POST /api/export/pdf` | Exporte (Token)                                              |
| `GET /api/logs?lines=200&level=WARNING` · `GET /api/logs/download`                    | Log                                                          |
| `GET /api/meta` · `GET /api/sites` · `GET /api/rooms`                                 | Version, Gateway, WAN, Router-Details / Standorte / Räume    |
| `GET /api/categories` · `POST /api/layout/reset`                                      | Kategorien / gespeicherte Kartenpositionen löschen           |

Der manuelle JSON-Download setzt `Content-Disposition` auf `attachment; filename="YYYY-MM-DD_HH-MM-SS_netmap.json"`
mit dem aktuellen UTC-Zeitstempel. Das JSON-Payload bleibt unverändert.

---

## 17. Sicherheit und Datenschutz im Betrieb

Kurzliste für den Betrieb; Begründungen im [Sicherheitskonzept](03-sicherheit.md) und im
[Datenschutzhinweis](04-datenschutz.md):

- Login eingeschaltet lassen, starkes `NETZ_AUTH_PASS`, Zugriff von außen nur über HTTPS-Proxy oder VPN.
- `NETZ_EMBED_ANCESTORS` auf die eigenen Domains beschränken; Embed-Tokens mit Ablauf und Filter anlegen.
- Für jede Anbindung eigene Zugangsdaten mit minimalen Rechten (FRITZ!Box-Benutzer, PVE-Token mit
  Privilege Separation, SNMP nur lesend, Docker-API nicht offen).
- TLS-Prüfung nur abschalten, wo es selbstsignierte Zertifikate erzwingen, und nur im eigenen LAN.
- Online-Herstellersuche und externe Alarm-Dienste nur bewusst einschalten – beides übermittelt Gerätedaten an
  Dritte.
- Geheimnisse liegen im Klartext in `netmap.db`, geschützt durch Dateirechte `0600`: `./data` und Backups
  entsprechend schützen.
- fox_netmap verarbeitet personenbeziehbare Daten (wer wann im Netz ist). Mitbewohner bzw. Nutzer informieren,
  Aufbewahrungsfristen knapp halten; einzelne Geräte lassen sich samt Verlauf löschen.
- Images regelmäßig aktualisieren; Trivy-Bericht und SBOM liegen jedem Release bei.

## 18. Kubernetes-Cluster anbinden (W40)

fox_netmap kann einen Kubernetes-Cluster **read-only** abfragen (Backlog #112 #15). Pods erscheinen als
Geräte (Kategorie „Container“, synthetische MAC `k8s:<namespace>/<pod>`) und werden als Unterzeilen unter
ihrem Knoten einsortiert (W41). In der Oberfläche sind Pods nur lesend (W42), lösen keine Neugerät-Alarme
aus (W43), beendete Pods (`Succeeded`/`Failed`) werden übersprungen (W44).

- **kubeconfig mounten:** die Datei per Volume in den Container legen (z. B. `./k8s:/config:ro`) und
  `NETZ_K8S_KUBECONFIG=/config/config` setzen; `NETZ_K8S_ENABLED=1` aktiviert die Stufe. Wird ein
  Verzeichnis angegeben, wird automatisch `config`/`kubeconfig`/`*.yaml` darin gesucht.
  `NETZ_K8S_CONTEXT` wählt optional einen anderen Context der kubeconfig.
- **ServiceAccount mit Leserechten:** ServiceAccount plus ClusterRole und Binding mit `get`, `list`,
  `watch` ausschließlich auf `nodes`, `pods`, `services` (core apiGroup); das Token aus dem zugehörigen
  Secret in die kubeconfig eintragen. Abgefragt werden ausschließlich `GET /api/v1/nodes`,
  `GET /api/v1/pods` und `GET /api/v1/services` – kein Schreibzugriff, keine anderen Ressourcen.
- **Authentifizierung:** nur Bearer-Token; Client-Zertifikate werden nicht unterstützt (W45). Fehlt ein
  Token, warnt der Scan einmal deutlich, statt später „Token ungültig“ zu melden. HTTP 401 bedeutet
  Token ungültig/abgelaufen, HTTP 403 fehlende Rechte (ClusterRole/Binding).
- **TLS:** standardmäßig wird das Cluster-Zertifikat gegen die CA aus der kubeconfig geprüft
  (`certificate-authority-data` oder `certificate-authority`; relative Pfade relativ zur kubeconfig,
  W44). `NETZ_K8S_INSECURE_TLS=1` schaltet die Prüfung ab (WARN beim Scan, nur eigenes LAN –
  MITM-Risiko). Die CA-Datei des Betreibers wird nur gelesen, nie verändert oder gelöscht (W44).
- **Robustheit (W44):** eine fehlerhafte kubeconfig (fehlende CA-Datei, ungültiges Base64, CA-Daten ohne
  PEM, Datei ohne UTF-8) bricht den Netzscan nicht ab – die Stufe meldet das Problem per WARN und
  liefert leer.
- **Privacy (W43/W44):** für Pod-Namen wird kein DNS-AAAA-Record abgefragt; Pods lösen keine
  Push-Benachrichtigungen aus, damit Pod-Namen nicht an Webhook/Gotify/ntfy gehen.
