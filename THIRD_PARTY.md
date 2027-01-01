# Fremdkomponenten im Frontend

fox_netmap liefert alle Frontend-Bestandteile selbst aus, ohne CDN, Schrift- oder Symboldienst; auch die Schriften
liegen im Image. Diese Datei nennt die mitgelieferten Fremdkomponenten mit Lizenz. Die Python-Abhängigkeiten stehen mit Version und Hash in
`uv.lock`; die vollständige Stückliste je Release liegt als SBOM (`sbom.cdx.json`, `sbom.spdx.json`) am
GitHub-Release.

| Komponente                                                                                 | Version                                                                        | Datei                                                 | Lizenz                                                     | Quelle                                                                                                    |
| ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------ | ----------------------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Cytoscape.js                                                                               | 3.35.1 (sha256:01f8eb13651e2ab5…)                                              | `app/static/vendor/cytoscape.min.js`                  | MIT, Copyright (c) 2016-2026 The Cytoscape Consortium      | <https://github.com/cytoscape/cytoscape.js> – Version und Hash per `npm run update:vendor` gepflegt       |
| marked                                                                                     | 18.4.2 (sha256:ea991c98719f156f…)                                              | `app/static/vendor/marked.umd.js`                     | MIT, Copyright (c) 2011-2026 Marked contributors           | <https://github.com/markedjs/marked> – Version und Hash per `npm run update:vendor` gepflegt              |
| Lucide (14 Symbole)                                                                        | Stand November 2026                                                            | `app/static/icons.js`                                 | ISC, Copyright (c) 2026 Lucide Icons and Contributors      | <https://github.com/lucide-icons/lucide>                                                                  |
| Feather (Ursprung einzelner Lucide-Symbole, z. B. monitor, server, smartphone, tablet, tv) | –                                                                              | `app/static/icons.js`                                 | MIT, Copyright (c) 2013-present Cole Bemis                 | <https://github.com/feathericons/feather>                                                                 |
| Inter (variabel, latin + latin-ext)                                                        | @fontsource-variable/inter 5.3.0 (Google Fonts v20, Stand 2025-09-10)          | `app/static/fonts/inter-*-wght-normal.woff2`          | OFL-1.1, Copyright 2016 The Inter Project Authors          | <https://github.com/rsms/inter> – Lizenztext in `app/static/fonts/LICENSE-Inter.txt`                      |
| JetBrains Mono (variabel, latin + latin-ext)                                               | @fontsource-variable/jetbrains-mono 5.3.0 (Google Fonts v24, Stand 2025-09-11) | `app/static/fonts/jetbrains-mono-*-wght-normal.woff2` | OFL-1.1, Copyright 2020 The JetBrains Mono Project Authors | <https://github.com/JetBrains/JetBrainsMono> – Lizenztext in `app/static/fonts/LICENSE-JetBrainsMono.txt` |
| IEEE-OUI-Liste (Auszug)                                                                    | –                                                                              | `app/data/oui_seed.txt`                               | öffentliche Registrierungsdaten der IEEE                   | <https://standards-oui.ieee.org>                                                                          |

Die vollständigen Lizenztexte stehen jeweils im Kopf der Datei (`cytoscape.min.js`, `icons.js`) bzw. für die Schriften
in `app/static/fonts/LICENSE-*.txt`.

## Fachliche Referenz (nicht mitgeliefert)

- [homeassistant-fritzmesh](https://github.com/werthdavid/homeassistant-fritzmesh), David Werth, Apache-2.0:
  Referenz für die AVM-Mesh-Feldsemantik und die Uplink-Bewertung. Es wurden keine Dateien oder Codeblöcke
  übernommen; Parser, Speicherung und Oberfläche sind eigenständig implementiert. Es besteht keine zusätzliche
  Laufzeitabhängigkeit.

## Verwendete Lucide-Symbole

globe (Internet), router (Router, Gateway), wifi (Repeater/AP, WLAN), network (Switch), server (Server/NAS),
monitor (Client), laptop, smartphone (Mobilgerät), tablet, tv (Multimedia), gamepad-2 (Spielkonsole),
printer (Drucker), lightbulb (Smart-Home/IoT), circle-question-mark (Unbekannt).

Die Pfade sind unverändert übernommen; Farbe und Größe setzt fox_netmap zur Laufzeit.
