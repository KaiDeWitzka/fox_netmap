# fox_netmap – Benutzerhandbuch

> Sprachen / Languages : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

Dieses Handbuch erklärt die **Bedienung** von fox_netmap. Installation, Anbindung an FRITZ!Box, Proxmox und
Co., Updates und Fehlersuche für Betreuer stehen im
[Technikerhandbuch](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.md).
Sie finden dieses Handbuch auch direkt in der App: Knopf **Hilfe** (Buch-Symbol) oben rechts.

Alle Bilder zeigen ein erfundenes Beispielnetz.

**Inhalt**

1. [Was fox_netmap zeigt](#1-was-fox_netmap-zeigt)
2. [Anmelden und erster Überblick](#2-anmelden-und-erster-überblick)
3. [Die Karte lesen](#3-die-karte-lesen)
4. [Die Karte bedienen](#4-die-karte-bedienen)
5. [Ein Gerät ansehen und bearbeiten](#5-ein-gerät-ansehen-und-bearbeiten)
6. [Die Tabelle](#6-die-tabelle)
7. [Suchen und Filtern](#7-suchen-und-filtern)
8. [Internet-Anschluss und Portfreigaben](#8-internet-anschluss-und-portfreigaben)
9. [Scannen](#9-scannen)
10. [Exportieren und Drucken](#10-exportieren-und-drucken)
11. [Das Log](#11-das-log)
12. [Einstellungen und persönliche Ansicht](#12-einstellungen-und-persönliche-ansicht)
13. [Häufige Fragen](#13-häufige-fragen)
14. [Bedienung per Tastatur und Barrierefreiheit](#14-bedienung-per-tastatur-und-barrierefreiheit)
15. [Begriffe](#15-begriffe)

---

## 1. Was fox_netmap zeigt

fox_netmap ist eine Karte Ihres Heimnetzes. Die App sucht regelmäßig nach Geräten – Router, Repeater, Switche,
Rechner, Handys, Fernseher, Drucker, Smart-Home-Geräte, virtuelle Maschinen und Container – und zeigt,
**was im Netz ist, wie es verbunden ist und ob es gerade erreichbar ist**.

![Karte des Beispielnetzes: Internet oben, darunter Router, zwei Repeater und ein Switch mit den angeschlossenen Geräten; links unten die Legende](img/karte.webp)

Sie können damit zum Beispiel:

- auf einen Blick sehen, welche Geräte gerade online sind und welches neu dazugekommen ist,
- nachvollziehen, an welchem Repeater oder Switch ein Gerät hängt,
- herausfinden, welche Dienste (offene Ports) ein Gerät anbietet und was der Router ins Internet freigibt,
- Geräte mit Raum und Notiz versehen und die Liste als Datei oder PDF weitergeben.

fox_netmap **liest nur**. Es ändert nichts an Ihren Geräten und nichts an Ihrem Router.

---

## 2. Anmelden und erster Überblick

Öffnen Sie die Adresse, die Ihnen die betreuende Person genannt hat (zum Beispiel `http://<server>:8399`), und
melden Sie sich mit Benutzer und Passwort an. Nach fünf falschen Versuchen sperrt fox_netmap die Anmeldung für
15 Minuten.

Pro Benutzerkennung gilt nur eine Anmeldung: Melden Sie sich mit derselben Kennung auf einem anderen Gerät oder in
einem anderen Browser an, wird die ältere Sitzung beendet, und dort erscheint beim nächsten Klick wieder die
Anmeldeseite. Nach 12 Stunden läuft eine Sitzung ebenfalls ab.

Die **Kopfzeile** enthält von links nach rechts:

| Element                   | Wozu                                                              |
| ------------------------- | ----------------------------------------------------------------- |
| Logo und Versionsnummer   | zeigt, welche Version läuft                                       |
| **Karte · Tabelle · Log** | wechselt die Ansicht                                              |
| Suchfeld                  | sucht nach Name, IP, MAC, Hersteller oder Notiz                   |
| Scan-Zeile                | Zeitpunkt des letzten und des nächsten Scans                      |
| **Jetzt scannen**         | startet sofort einen Scan (während des Scans: **Scan abbrechen**) |
| **Export**                | JSON, CSV, PDF (hoch oder quer) und Drucken                       |
| Zahnrad                   | öffnet die Einstellungen                                          |
| Buch-Symbol               | öffnet dieses Handbuch                                            |
| **Konto**                 | Hell/Dunkel, Sprache, Abmelden                                    |

Darunter liegt die **Filterleiste** (Kategorie, Status, Standort, **Nur online**). Rechts daneben steht, wie
viele Geräte die aktuelle Auswahl umfasst, zum Beispiel „19 Geräte · 18 online · 1 offline“.

Klicken Sie auf ein Gerät, öffnet sich rechts die **Seitenleiste** mit den Reitern **Details** und
**Einstellungen**. **Esc** oder das × schließt sie wieder.

---

## 3. Die Karte lesen

Die Karte zeigt jedes Gerät als Kreis mit einem **Symbol für die Kategorie** und zwei Zeilen Beschriftung:
oben der Name, darunter `IP · Kategorie`. Lange Namen werden mit „…“ gekürzt; der volle Name erscheint, wenn
Sie mit der Maus darüberfahren. Die **Legende** links unten erklärt alle Symbole und Linien – ein Klick auf
„Legende“ klappt sie auf oder zu.

| Sie sehen                                       | Bedeutung                                                                                  |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------ |
| Kreis mit Globus ganz oben                      | **Internet**, darunter steht Ihre öffentliche Adresse (`WAN …`)                            |
| Kreis mit kräftigem Ring in Akzentfarbe         | **Gateway** – der Router, über den es ins Internet geht                                    |
| Kreis mit hellem Rand                           | Repeater oder Access Point                                                                 |
| Blasser Kreis mit gestricheltem Rand, „offline“ | Gerät ist gerade nicht erreichbar                                                          |
| Durchgezogene Linie                             | Verbindung per Kabel (LAN)                                                                 |
| Gestrichelte Linie                              | Verbindung per WLAN                                                                        |
| Gepunktete Linie                                | Verbindung per Powerline (über die Stromleitung)                                           |
| Sehr blasse Linie                               | Verbindung zwischen zwei Standorten (zum Beispiel über VPN)                                |
| `(+5)` am Namen                                 | an diesem Gerät hängen 5 ausgeblendete Geräte (siehe [Abschnitt 4](#4-die-karte-bedienen)) |
| Abzeichen „VPN“                                 | das Gerät ist per VPN verbunden                                                            |

Die Linien zeigen, **woran ein Gerät hängt**: am Router, an einem Repeater, an einem Switch oder – bei virtuellen
Maschinen und Containern – an dem Server, auf dem sie laufen. Woher fox_netmap das weiß, steht im Gerätedetail
unter „Verbunden mit“ (siehe [Abschnitt 5](#5-ein-gerät-ansehen-und-bearbeiten)).

Sind Sie weit herausgezoomt, zeigt die Karte nur noch die Namen der wichtigen Knoten (Router, Switche,
Gateway, Internet). Zoomen Sie hinein, erscheinen alle Beschriftungen.

![Dieselbe Karte im dunklen Design](img/karte-dunkel.webp)

---

## 4. Die Karte bedienen

- **Verschieben und zoomen:** Hintergrund mit der Maus ziehen; Mausrad oder Zwei-Finger-Geste zum Zoomen.
- **Gerät anklicken:** Das Gerät und seine direkten Verbindungen werden hervorgehoben, alles andere tritt
  zurück, und rechts öffnen sich die Details. Ein Klick auf den Hintergrund oder **Esc** hebt das wieder auf.
- **Gerät verschieben:** Ziehen Sie einen Knoten an eine andere Stelle. Die Position bleibt gespeichert.
- **Layout wählen** (Werkzeugleiste unten links):
  - **auto** (Standard) ordnet als Baum: Internet oben, darunter Router, Repeater und Switche, darunter die
    Endgeräte. Haben Sie Geräte von Hand verschoben, nutzt „auto“ Ihre Positionen.
  - **Hierarchisch** ordnet immer als Baum.
  - **Force**, **Kreise**, **Kreis**, **Raster** ordnen frei, im Kreis oder im Raster an.
  - In „auto“ und „Hierarchisch“ laufen die Linien gestuft mit runden Ecken, in den anderen Layouts gerade.
  - Der Knopf **Layout** (mit Pfeil-Symbol) löscht alle von Hand gesetzten Positionen und ordnet neu.
- **Subnetze gruppieren:** fasst die Geräte je Netzbereich in einem Rahmen zusammen, beschriftet mit Netz,
  Standort und Anzahl. Bei mehr als 25 Geräten ist das anfangs automatisch an.
- **Ohne IP ausblenden** (standardmäßig an): Geräte, von denen nur ein Name, aber keine IP-Adresse bekannt ist,
  erscheinen nicht auf der Karte. In der Tabelle sind sie immer zu sehen.
- **Angeschlossene Geräte ausblenden:** Bei Router, Switch oder Repeater gibt es im Detail den Knopf
  **Kinder ausblenden**. Die Karte wird dadurch übersichtlicher; der Knoten zeigt dann `(+N)`. Mit
  **Kinder einblenden** holen Sie sie zurück.

Alle diese Einstellungen merkt sich Ihr Browser.

---

## 5. Ein Gerät ansehen und bearbeiten

![Gerätedetail des Servers „pve“: Status, Netz, Gerät, Zeit, offene Ports, Freigaben im Router und Bearbeiten](img/geraet.webp)

Ein Klick auf ein Gerät – auf der Karte oder in der Tabelle – öffnet die **Details**:

- **Kopf:** Name, Status (online/offline) und Kategorie. Darunter steht unter **Erkannt über**, warum
  fox_netmap das Gerät dieser Kategorie zugeordnet hat (zum Beispiel „offener Port 8006“).
- **Netz:** IP- und IPv6-Adresse, MAC-Adresse, Netzbereich, Verbindungsart (zum Beispiel `LAN · LAN 2` oder
  `WLAN · 5 GHz`), **Verbunden mit** und ob das Gerät per VPN verbunden ist.
- **Keine IP?** Läuft eine virtuelle Maschine oder ein Container auf Proxmox, ohne dass fox_netmap die IP-Adresse
  erfährt, steht im Feld **IP** der Grund, zum Beispiel „Der QEMU Guest Agent antwortet nicht“. Beheben lässt sich
  das in Proxmox oder in der virtuellen Maschine selbst.
- **IPv6:** die stabilen IPv6-Adressen des Geräts, jeweils mit Art: **global** (aus dem Internet adressierbar)
  oder **lokal (ULA)** (nur im Heimnetz). Viele Geräte wechseln zusätzlich täglich **temporäre Adressen**; sie
  werden nur gezählt („+2 temporäre Adresse(n)“) und nicht gespeichert.
- **WLAN:** Bei Geräten im WLAN zusätzlich Band, Signalqualität in Prozent, Geschwindigkeit und ob es im
  Gast-WLAN ist – sofern der Router diese Werte liefert.
- **Mesh-Details:** Soweit die FRITZ!Box sie liefert, zeigt das Panel letzte und maximale RX/TX-Raten,
  Signalwerte in dBm, WLAN-Band und unterstützten Standard sowie Modell, Hersteller und Firmware der Mesh-Knoten.
  Bei Repeatern listet es die Verbindungen zum aktuellen Elternknoten nach aktiv, LAN und maximaler Rate. Der Standard aus `phymodes`
  bezeichnet die unterstützte Fähigkeit, nicht zwingend die ausgehandelte Verbindung. Unabhängig vom Gerätestatus heißt die RX/TX-Rate „Letzte Mesh-Rate“ (auch in der Uplink-Liste);
  „Mesh-Rate maximal“ und der gespeicherte Mesh-Datenstand mit Zeitstempel bleiben sichtbar.
- **Gerät:** Name, Hersteller, Standort, Raum, Quelle (woher fox_netmap das Gerät kennt) und Notiz.
- **Zeit:** wann das Gerät zum ersten und zum letzten Mal gesehen wurde.
- **Offene Ports (lokal):** Dienste, die das Gerät im Heimnetz anbietet, zum Beispiel `22 ssh`. Bietet ein Gerät
  eine Weboberfläche an, ist sein Name in Tabelle und Detail ein Link (`http`/`https`).
- **Offene Ports (IPv6 global):** Dienste, die das Gerät auf seiner globalen IPv6-Adresse anbietet – aus dem
  Heimnetz geprüft. Ist ein Port im Router per IPv6 freigegeben, steht „im Router freigegeben“ daneben; diese
  Dienste sind aus dem Internet erreichbar. Steht für das Gerät die IPv6-Firewall offen (Exposed Host oder
  Präfix), weist ein roter Hinweis darauf hin, dass **alle** gezeigten IPv6-Ports erreichbar sind. Bei den
  **Freigaben im Router** steht zu jeder IPv6-Freigabe, ob der Dienst per IPv6 antwortet. Geprüft wird standardmäßig alle 6 Stunden und sofort, wenn das Gerät eine neue Adresse bekommt oder sich eine
  IPv6-Freigabe ändert; „zuletzt geprüft“ zeigt den Zeitpunkt.
- **Freigaben im Router:** Dienste dieses Geräts, die der Router ins Internet weiterleitet (siehe
  [Abschnitt 8](#8-internet-anschluss-und-portfreigaben)).
- **Angeschlossene Geräte:** bei Router, Switch, Repeater oder Server die Geräte, die daran hängen – als Links.
- **Verlauf** und **Ereignisse:** wann das Gerät online/offline ging, neu war oder seine Ports sich geändert haben.

**Bearbeiten** (unten im Detail):

- **Kategorie** von Hand festlegen. Eine von Ihnen gesetzte Kategorie behält Vorrang vor der automatischen
  Erkennung.
- **Notiz** und **Raum** (zum Beispiel „EG Wohnzimmer“, höchstens 64 Zeichen) eintragen und **Speichern**. Der
  Raum erscheint in der Tabelle und im Export, nicht auf der Karte. Ein Scan überschreibt ihn nicht.
- **Verbunden mit:** Ist die Zuordnung falsch, wählen Sie das richtige Gerät und drücken **Setzen**. **auto**
  überlässt die Zuordnung wieder fox_netmap. Ihre Wahl hat Vorrang vor allem, was fox_netmap selbst ermittelt.
- **Löschen** entfernt das Gerät samt Verlauf, Ports und Ereignissen (mit Rückfrage). Ist es weiter im
  Netz, taucht es beim nächsten Scan wieder auf – nützlich für alte, längst entfernte Geräte.

---

## 6. Die Tabelle

![Tabellenansicht mit Hostname, IP, MAC, Kategorie, Status, Verbunden mit, Quelle und Zuletzt gesehen](img/tabelle.webp)

Die **Tabelle** listet alle Geräte, auch solche ohne IP-Adresse. Ein Klick auf eine Zeile öffnet die Details.

- **Spalten:** Standardmäßig sichtbar sind Hostname (mit Symbol und Hersteller darunter), IP, MAC, Kategorie,
  Status, Verbunden mit, Quelle und Zuletzt gesehen. Über das Menü **Spalten** blenden Sie IPv6, Hersteller,
  Subnetz, Standort, Raum, Ports und Notiz ein oder aus; **Standard wiederherstellen** setzt die Auswahl zurück.
- **Sortieren:** Klick auf die Spaltenüberschrift (noch einmal klicken kehrt die Richtung um).
- **Reihenfolge und Breite:** Spaltenüberschrift ziehen verschiebt die Spalte; die Trennlinie zwischen zwei
  Überschriften ziehen ändert die Breite. Beides merkt sich Ihr Browser.
- **Bearbeiten-Modus:** Knopf **Bearbeiten** oben links. Danach können Sie **Kategorie**, **Notiz** und
  **Raum** direkt in der Tabelle ändern; jede Änderung wird sofort gespeichert. Notiz und Raum sind in diesem
  Modus immer eingeblendet.
- **Mehrere Geräte zuordnen:** Häkchen vor den Zeilen setzen (das Häkchen in der Kopfzeile wählt alle), oben
  unter **Verbunden mit** den Router, Switch oder Repeater wählen und **Setzen** drücken. Die Änderung gilt für
  alle markierten Geräte oder – wenn sie einen Kreis ergeben würde – für keines.
- **Container und virtuelle Maschinen** stehen eingerückt (↳) direkt unter dem Server, auf dem sie laufen,
  auch über mehrere Ebenen.
- Geräte, deren MAC-Adresse unbekannt ist (zum Beispiel über VPN), zeigen als MAC „–“.

---

## 7. Suchen und Filtern

- **Suche:** Tippen Sie in das Suchfeld; Karte und Tabelle zeigen sofort nur noch passende Geräte. Gesucht wird
  in Name, IP, MAC, Hersteller und Notiz.
- **Kategorie, Status, Standort:** Auswahllisten in der Filterleiste; sie lassen sich kombinieren.
- **Nur online:** blendet alle Geräte aus, die gerade nicht erreichbar sind. Ihr Browser merkt sich die Wahl.

Filter und Suche wirken auf Karte, Tabelle und Export gleichermaßen.

---

## 8. Internet-Anschluss und Portfreigaben

![Details des Internet-Knotens: Routerdaten, WAN-Status, Sync-Raten, offene Ports und Portfreigaben je Gerät](img/internet.webp)

Ein Klick auf den Knoten **Internet** zeigt, was der Router über den Anschluss meldet: Hersteller, Modell,
Firmware, öffentliche Adresse, Verbindungsstatus und Geschwindigkeit. Ist der Anschluss getrennt, erscheint der
Internet-Knoten als offline.

**IPv6 (WAN)** zeigt die eigene IPv6-Adresse und den IPv6-Status des Anschlusses, **IPv6-Präfix (LAN)** das IPv6-Netz
des Heimnetzes. fox_netmap übernimmt dieses Präfix automatisch in den Scan, auch wenn der Anbieter es wechselt.

Darunter sehen Sie, **was aus dem Internet erreichbar ist**:

- **Offene Ports (Internet):** Weiterleitungen, die Geräte selbst beim Router angemeldet haben (UPnP) – mit
  externem Port, Protokoll und Ziel im Heimnetz.
- **Portfreigaben (FRITZ!Box-Oberfläche, experimentell):** Freigaben, die von Hand in der FRITZ!Box eingerichtet wurden, je
  Gerät gruppiert, zum Beispiel `8006/tcp · IPv4 + IPv6 · Proxmox`. Bei abweichenden Ports steht
  `extern → intern`. Diese Liste erscheint nur, wenn die betreuende Person die experimentelle Option dafür
  eingeschaltet hat.
- **FRITZ!Box-Dienste:** zum Beispiel MyFRITZ! oder der Fernzugriff auf die FRITZ!Box selbst.

Dieselben Freigaben stehen auch beim jeweiligen Gerät unter **Freigaben im Router**. Ist ein Gerät als
„Exposed Host“ eingetragen oder seine IPv6-Firewall komplett geöffnet, markiert fox_netmap das deutlich – dann
ist weit mehr als ein einzelner Dienst aus dem Internet erreichbar.

> Tipp: Gehen Sie diese Liste gelegentlich durch. Jede Freigabe ist eine offene Tür; nicht mehr benötigte
> Freigaben sollten im Router entfernt werden.

---

## 9. Scannen

fox_netmap scannt in einem festen Abstand (standardmäßig alle 15 Minuten). Wann der letzte Scan war und wann der
nächste kommt, steht in der Kopfzeile.

- **Jetzt scannen** startet sofort einen Scan. Ein Scan dauert je nach Netz einige Sekunden bis wenige Minuten.
- **Scan abbrechen** beendet einen laufenden Scan; er stoppt nach dem gerade laufenden Schritt.
- Neue Geräte, Geräte die offline gehen und geänderte Ports werden als **Ereignisse** festgehalten. Je nach
  Einrichtung meldet fox_netmap neue Geräte zusätzlich per Push-Nachricht.
- Geräte, die lange offline waren (standardmäßig 30 Tage), werden automatisch entfernt.

- **Kubernetes-Cluster (optional):** Ist in den Einstellungen der Cluster-Scan aktiviert, erscheinen die
  Pods des Clusters als Geräte (Kategorie „Container“) und werden unter ihrem Knoten einsortiert. Pods
  sind nur lesend sichtbar und lösen keinen Alarm aus. Die Einrichtung steht im
  [Technikerhandbuch](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.md#18-kubernetes-cluster-anbinden-w40).

---

## 10. Exportieren und Drucken

Das Menü **Export** in der Kopfzeile bietet:

- **JSON** – alle Geräte mit allen Angaben, zum Weiterverarbeiten. Der Download heißt
  `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC).
- **CSV** – Tabelle für Excel oder LibreOffice (Trennzeichen Semikolon).
- **PDF** – Kartenbild plus Gerätetabelle als PDF-Datei; daneben wählen Sie **hoch** oder **quer**.
- **Drucken** – druckoptimierte Ansicht über den Druckdialog des Browsers (dort auch „Als PDF speichern“).

Exportiert werden die Geräte, die Ihre aktuelle Suche und Ihre Filter zeigen.

---

## 11. Das Log

![Log-Ansicht mit Werkzeugleiste und Meldungen eines Scans](img/log.webp)

Die Ansicht **Log** zeigt, was fox_netmap bei jedem Scan getan hat – nützlich, wenn ein Gerät fehlt oder ein
Router nicht antwortet. Meldungen sind nach Stufe eingefärbt (INFO, WARN, ERROR) und lassen sich danach
filtern. Mit **auto-refresh** aktualisiert sich die Anzeige alle fünf Sekunden; **Log-Datei** lädt die
vollständige Datei herunter, etwa um sie der betreuenden Person zu schicken.

---

## 12. Einstellungen und persönliche Ansicht

**Menü Konto:**

- **Hell/Dunkel** wechselt das Design. Beim nächsten Laden der Seite gilt wieder das Standard-Design aus
  Einstellungen → Allgemein.
- **Sprache:** Deutsch, English, Français, Español, Italiano, Português. Die Wahl wird zugleich als
  Standardsprache für alle Nutzer gespeichert.

Filter, Layout, Spaltenauswahl und die Legende merkt sich Ihr Browser – auf einem anderen Gerät sehen Sie
die Standardansicht.

**Für alle Nutzer** (Zahnrad → Reiter **Einstellungen**):

![Einstellungen mit Navigation links und den Gruppen Allgemein und Scan](img/einstellungen.webp)

Links wählen Sie die Gruppe, rechts stehen die Felder. Änderungen gelten ab dem nächsten Scan, ohne Neustart.
Eingaben werden sofort geprüft; ungültige Werte (zum Beispiel ein falsch geschriebenes Netz) werden markiert
und nicht gespeichert.

| Gruppe                   | Was Sie dort einstellen                                                                                                   |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| Allgemein                | Standard-Design und -Sprache, Ausführlichkeit des Logs                                                                    |
| Scan                     | Netzbereiche, Scan-Abstand, geprüfte Ports, Aufbewahrungsfristen, Namen per mDNS, Ports per IPv6, IPv6-Präfix automatisch |
| TR-064 (FRITZ!Box)       | Zugang zur FRITZ!Box und zu Repeatern                                                                                     |
| SNMP                     | Abfrage verwalteter Switche                                                                                               |
| Proxmox VE               | virtuelle Maschinen und Container von Proxmox                                                                             |
| Alarme                   | Push-Nachrichten bei neuen Geräten, Ausnahmeliste                                                                         |
| Exporte, Standorte & VPN | automatischer Export, Namen für Netzbereiche, VPN-Adressen                                                                |
| OUI (Hersteller)         | Online-Nachschlagen unbekannter Hersteller (standardmäßig aus)                                                            |
| Experimentell            | Portfreigaben aus der FRITZ!Box-Oberfläche lesen (standardmäßig aus)                                                      |
| Embed-Token              | Freigabe einer schreibgeschützten Ansicht zum Einbetten in andere Seiten                                                  |

Die Anbindungen (FRITZ!Box, Proxmox, SNMP, Alarme, Einbettung) richtet in der Regel die betreuende Person ein;
Schritt-für-Schritt-Anleitungen dafür stehen im
[Technikerhandbuch](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.md).
Passwörter und Schlüssel werden nach dem Speichern nie wieder angezeigt; ein leeres Feld lässt sie unverändert.

---

## 13. Häufige Fragen

**Ein Gerät fehlt.**
Ist es eingeschaltet und im selben Netz? Viele Geräte schlafen und antworten erst nach einer Weile. Starten Sie
**Jetzt scannen** und prüfen Sie Suche und Filter (steht **Nur online** an?). Liegt das Gerät in einem anderen
Netzbereich, muss dieser in den Einstellungen unter **Scan** eingetragen sein.

**Ein Gerät zeigt keine IPv6-Adresse, nur „temporäre Adressen“.**
Das Gerät nutzt zufällige Adressen. fox_netmap zeigt eine solche Adresse erst als stabil an, wenn sie länger als
eine Woche besteht – temporäre Adressen gelten höchstens sieben Tage. Adressen, die aus der Hardware-Adresse
abgeleitet sind oder im Namensdienst stehen, erscheinen sofort.

**Ein Gerät heißt `PC-192-168-178-23` oder `PC-AA-00-00-00-00-47`.**
Das ist ein Platzhalter der FRITZ!Box: Das Gerät hat beim Verbinden keinen Namen mitgeschickt. fox_netmap
ersetzt ihn automatisch, sobald es einen echten Namen findet. Am einfachsten vergeben Sie in der FRITZ!Box unter
**Heimnetz → Netzwerk** einen Namen; nach dem nächsten Scan erscheint er hier.

**Ein Gerät ist offline, obwohl es läuft.**
Manche Geräte antworten nicht auf die Suche (zum Beispiel im Energiesparmodus). Gibt der Router an, dass es
aktiv ist, oder antwortet es auf einen der geprüften Dienste, gilt es als online. Bleibt es offline, hilft der
Blick ins **Log**.

**Ein Gerät taucht doppelt auf.**
Meist hat sich die MAC-Adresse geändert, etwa durch die „private WLAN-Adresse“ von Handys. Löschen Sie den
veralteten Eintrag im Detail (**Löschen**). Auf dem Handy hilft eine feste Adresse für Ihr Heim-WLAN.

**Ein Gerät hängt am falschen Knoten.**
Wählen Sie im Detail unter **Verbunden mit** das richtige Gerät und drücken Sie **Setzen**. Für mehrere Geräte
geht das in der Tabelle in einem Schritt.

**Die Karte ist unübersichtlich.**
Schalten Sie **Subnetze gruppieren** ein, blenden Sie bei großen Switchen die **Kinder** aus oder wählen Sie das
Layout **Hierarchisch** bzw. **Raster**.

**„Zu viele Fehlversuche“ beim Anmelden.**
Warten Sie 15 Minuten und versuchen Sie es dann erneut.

**Die Hilfe öffnet sich nicht / ein Bild fehlt.**
Laden Sie die Seite neu. Bleibt es so, wenden Sie sich an die betreuende Person.

---

## 14. Bedienung per Tastatur und Barrierefreiheit

- **Tab** und **Umschalt+Tab** bewegen den Fokus durch Kopfzeile, Filter, Karte und Tabelle; der Fokus ist
  deutlich sichtbar.
- **Enter** öffnet Menüs und Knöpfe; **Esc** schließt Menüs, die Seitenleiste, die Hilfe und hebt die
  Hervorhebung auf der Karte auf.
- In der Tabelle öffnet **Enter** oder **Leertaste** auf einer Zeile die Details. Auf einer Spaltenüberschrift
  sortiert **Enter**; **Alt+Pfeil links/rechts** verschiebt die Spalte.
- Alles, was die Karte zeigt, steht auch in der Tabelle und im Detail – dort vollständig als Text.
- Status und Kategorie sind nie nur an der Farbe erkennbar, sondern auch an Symbol und Text („offline“).
  Beide Designs erfüllen die Kontrastanforderungen von WCAG 2.1 AA.
- Ist im Betriebssystem „Bewegung reduzieren“ eingestellt, verzichtet fox_netmap auf Animationen.
- Bildschirmleser bekommen Änderungen am Scan-Status und Bestätigungen (zum Beispiel nach dem Zuordnen mehrerer
  Geräte) angesagt.

Fehlt Ihnen etwas oder ist etwas schwer zu bedienen, melden Sie es bitte über die betreuende Person oder als
[Issue im Projekt](https://github.com/KaiDeWitzka/fox_netmap/issues).

---

## 15. Begriffe

| Begriff           | Erklärung                                                                                              |
| ----------------- | ------------------------------------------------------------------------------------------------------ |
| Gateway           | der Router, über den Ihr Netz ins Internet geht                                                        |
| IP-Adresse        | Adresse eines Geräts im Netz, zum Beispiel `10.0.0.30`                                                 |
| MAC-Adresse       | feste Kennung der Netzwerkschnittstelle eines Geräts, zum Beispiel `aa:00:00:00:00:07`                 |
| Subnetz           | ein Netzbereich, zum Beispiel `10.0.0.0/24` (alle Adressen von `10.0.0.0` bis `10.0.0.255`)            |
| Standort          | Name für einen Netzbereich, zum Beispiel „Zuhause“ oder „Ferienwohnung“                                |
| Port              | Nummer eines Dienstes auf einem Gerät, zum Beispiel 443 für eine verschlüsselte Weboberfläche          |
| Portfreigabe      | Regel im Router, die einen Dienst aus dem Internet erreichbar macht                                    |
| Exposed Host      | Router-Einstellung, die **alle** Ports eines Geräts ins Internet öffnet                                |
| Repeater / Mesh   | Geräte, die das WLAN erweitern; im Mesh arbeiten Router und Repeater als ein Netz zusammen             |
| ULA               | lokale IPv6-Adresse (beginnt mit `fd`), nur im Heimnetz gültig, nicht aus dem Internet erreichbar      |
| Temporäre Adresse | IPv6-Adresse, die ein Gerät zum Schutz der Privatsphäre regelmäßig wechselt (höchstens 7 Tage gültig)  |
| VPN               | verschlüsselter Tunnel, über den ein Gerät von außen ins Heimnetz kommt                                |
| Container / VM    | Programme bzw. ganze Rechner, die virtuell auf einem Server laufen                                     |
| Hersteller (OUI)  | aus den ersten Stellen der MAC-Adresse abgeleiteter Gerätehersteller                                   |
| Embed             | schreibgeschützte Ansicht der Karte, die sich in andere Seiten (zum Beispiel ein Wiki) einbinden lässt |
