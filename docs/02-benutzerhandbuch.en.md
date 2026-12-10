# fox_netmap — User Manual

November 2026 · app version: `app/__init__.py` or `/api/meta`

> Languages: [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

fox_netmap is an interactive, searchable network map for your home network: up to ~200 devices
across multiple subnets/VLANs, with topology ("connected to"), open ports, history, alarms and
exports (JSON/CSV/PDF print). Data persists in SQLite; scans run cyclically or manually (**Scan now** button; a running scan can be stopped with **Cancel scan**, `POST /api/scan/cancel`; the cancel takes effect between scan stages).

> The map images `docs/screenshots/01-karte.svg` and `01-karte-dunkel.png` are real captures of
> v1.6.1 with test data. The other images (`*.svg`) are schematic illustrations of the UI (dark theme);
> layout and elements match the app.

**Contents**

1. [Quick start](#1-quick-start)
2. [The interface](#2-the-interface)
3. [Using the map](#3-using-the-map)
4. [Table](#4-table)
5. [Log view](#5-log-view)
6. [Device details](#6-device-details)
7. [Search & filter](#7-search--filter)
8. [Settings](#8-settings)
9. [Embed (embeddable, read-only)](#9-embed-embeddable-read-only)
10. [Exports](#10-exports)
11. [Scanner & data model](#11-scanner--data-model)
12. [Topology ("connected to")](#12-topology-connected-to)
13. [Multiple sites & IPv6](#13-multiple-sites--ipv6)
14. [Security](#14-security)
15. [Operations & deployment](#15-operations--deployment)
16. [REST API (overview)](#16-rest-api-overview)
17. [Troubleshooting](#17-troubleshooting)
18. [Accessibility](#18-accessibility)
19. [Glossary](#19-glossary)

---

## 1. Quick start

**Requirements:** Docker + Docker Compose on the host (the scanner needs `network_mode: host`
so ARP/ping work in the real network).

```bash
git clone https://github.com/KaiDeWitzka/fox_netmap.git
cd fox_netmap
# optional: create .env, e.g.
#   NETZ_SUBNETS=192.0.2.0/24,198.51.100.0/24
#   NETZ_FRITZ_URL=http://192.0.2.1:49000
#   NETZ_FRITZ_USER=…   NETZ_FRITZ_PASS=…
docker compose up -d --build
```

- Web UI: **http://localhost:8399**
- On first start with an empty `NETZ_AUTH_PASS`, a random password is generated once and stored in
  `./data/initial-admin-password.txt` (owner-readable only, not logged). Default login: `admin`.
  Then set `NETZ_AUTH_PASS` – the file is deleted automatically.
- The first scan runs automatically after `NETZ_SCAN_INTERVAL` (default 900 s) or immediately
  via **Scan now** in the header.
- Data lives in the `./data` volume (SQLite `netmap.db`, log `netmap.log`, exports) and survives
  `docker compose up -d --build` (recreate). **`down -v` deletes the data!**

> After code updates always run `docker compose up -d --build` (new image + recreate).

---

## 2. The interface

![Map v1.6.1, light theme: subnet groups Home and Remote, gateway with ring, legend open](screenshots/01-karte.svg)

![Map v1.6.1, dark theme: tree with repeater, switch and end devices, legend collapsed](screenshots/01-karte.svg)

Schematic overview with detail panel: [01-karte.svg](screenshots/01-karte.svg)

The **header** is a single row (since the redesign of 2026-12): logo with **version number** (from `/api/meta`,
changes with every release), **Map / Table / Log** switch, search, scan status, **Scan now** (orange, the main action),
the **Export** menu (JSON, CSV, PDF with orientation, print), **⚙ Settings** and the **Account** menu (theme 🌗,
language, logout). Menus open on click or Enter; **Esc** closes them and returns focus to the menu button. Below it is
the **filter bar** (category, status, site, **Online only**) with a device counter on the right (e.g. “15 devices · 14 online · 1 offline”, for the currently filtered list). The **map tools** (**Group by subnet**, **Hide no-IP**,
layout selection, ↺ Layout) float at the bottom left of the map, with the legend above them.

Clicking a device (or ⚙) opens the right sidebar with the tabs **Details** and **Settings**. In the **Settings** tab the sidebar widens and shows a navigation to the groups on the left (General, Scan, TR-064, SNMP, Proxmox VE, Alarms, Exports, OUI, Embed token); a click jumps to the group and puts the cursor in its first field.

---

## 3. Using the map

- **Zoom/pan:** mouse wheel zooms, dragging the background pans. Device positions are saved
  (dragging a node persists via API).
- **Click a device:** spotlight — the device and its direct connections are highlighted, the rest
  is dimmed; details open on the right. Click the background again to clear.
- **"Only online":** hides offline devices (persisted in localStorage).
- **"Group subnets":** devices are grouped per subnet in a frame (label `subnet · site (count)`).
  Edges stay between devices, also across subnets.
  Frames start on a grid (own position per subnet, children in a ring around the group centre) — no more overlapping at the same point.
- **"Hide no-IP" (default on):** devices without an IP address (e.g. only known by name via TR-064, like `PC-76-84-…`) appear on the map only when you uncheck this; they always stay visible in the table.
- **Collapse/expand children:** in the detail panel of a router/switch, a button hides all
  directly attached devices; the node then shows `(+N)`.
- **Layout:** `auto` (default) arranges the map as a tree by topology: internet at the top, below it the
  router, switches/repeaters and end devices. Many end devices on one node are placed in a compact grid below
  it; devices without a parent sit below the tree. If positions are saved for all devices (dragging), `auto`
  uses them. Other layouts: `tree` (always tree), `force` (physics), `concentric`, `circle`, `grid`.
  **Reset** clears saved positions.
- **Nodes (since v1.6.1):** neutral circle with a category icon (Lucide icons, see `THIRD_PARTY.md`)
  instead of colour and emoji. Router, switch, repeater/AP, server/NAS and internet are 40 px, end devices 34 px.
  For clients the map distinguishes laptop, tablet and game console by name and detection reason.
- **Two-line label:** line 1 is the name (shortened with "…" from 20 characters, the full name appears as a
  tooltip on hover), line 2 `IP · category`, plus `(+N)` for collapsed children and `· offline` for offline
  devices. The internet node shows `Internet` and `WAN <IP>` ("?" without TR-064).
  Both lines share one colour because the map library Cytoscape has no per-line colour.
- **Gateway as root:** only the device with the gateway IP (from TR-064 or routing) gets a strong accent
  ring with a dashed outer ring. Repeaters/APs have a light border.
- **Offline:** body and icon dimmed, dashed border; the label stays readable and says "offline", so the
  information does not depend on colour.
- **Edges:** straight lines, LAN solid, WLAN dashed, powerline dotted. Links between different sites are
  fainter. The internet uplink is slightly stronger.
- **Legend:** bottom left, collapsible (state stored in the browser, collapsed by default). It lists all
  icons with category names plus gateway ring, offline and line styles.
- **Auto declutter:** labels fully visible from zoom ≥ 0.85 (below only hubs: router/switch/gateway/internet),
  very small text is not drawn; subnet groups switch on automatically above 25 devices; "Online only" is on
  by default (toggle).
- Virtual nodes: **Internet** (with WAN IP), **Gateway** (if the gateway itself is not in the device list)
  and **wlan:…** for WLAN devices without their own node.
- **Internet ↔ router:** if TR-064 reads the WAN status (e.g. from the FRITZ!Box), the map connects the internet node to the router — via the gateway IP or the TR-064 endpoint (hostname/IP such as "fritz.box"), even if the gateway is not in the device list (`wan_endpoint` in `/api/meta`). WAN status ≠ "Connected" → internet node shows offline.
- **Router details:** clicking the internet node shows TR-064 router details: manufacturer/model/serial/firmware (DeviceInfo), WAN status, downstream/upstream sync rates, **open ports (internet)** (port forwards) and **FRITZ!Box services** (MyFRITZ! share incl. external port, HTTPS remote access) (`router_detail` in `/api/meta`, only when logged in, not in embedded views). The router device in the detail panel additionally shows its scanned **open ports (local)** and the forwards as **open ports (internet)**. IPv6 port shares are not read (no TR-064 service for them).
- **Port forwardings from the FRITZ!Box web interface (experimental):** TR-064 only reports _self-created_ forwardings (set up by devices via UPnP), neither the ones created in the web interface nor IPv6 forwardings. To see them anyway, enable "Read port forwardings from the FRITZ!Box web interface" under **Settings → Experimental** (`NETZ_FRITZ_WEB_PORTFORWARDS`, default off). On every scan netmap then logs in to the web interface of the internet router with the TR-064 user (AVM's `login_sid.lua` procedure with PBKDF2), reads _Internet → Permit Access → Port Sharing_ (IPv4 and IPv6) and logs out right away. Result: a list per device on the internet node (e.g. `8006/tcp · IPv4 + IPv6 · Proxmox`, external → internal when the ports differ), on the router device under **open ports (internet)** and on every affected device as **forwardings in the router** (matched by MAC). Exposed host and a firewall opened for the whole IPv6 prefix are clearly marked. Requirements and limits: the user needs the "FRITZ!Box Settings" permission; the session is encrypted only if the TR-064 URL is `https://…:49443`; not an official AVM interface (tested with FRITZ!OS 8.51) and may stop working after a FRITZ!OS update – then a warning is logged and the scan continues normally. External addresses (WAN IP, global IPv6 addresses) are not stored.
- **WLAN per device:** TR-064 provides WLAN details per device — band (2.4/5/6 GHz, per radio as reported by the FRITZ!Box), standard, channel and channel width, signal quality in % (AVM reports 0–100, not dBm), speed in Mbit/s and whether the device is on the guest WLAN — visible in the device detail (`wlan` in `/api/device/{mac}`). Each FRITZ!Box and each repeater only knows the devices on its own radios: for devices on a repeater, add the repeater under **More TR-064 endpoints** (e.g. `https://192.0.2.14:49443`; in a mesh the same TR-064 account usually applies).
- **Table and print:** the category cell shows the same icon as the map plus text. Filters and the category
  select are native select lists and show text only.

---

## 4. Table

![Table](screenshots/02-tabelle.svg)

- **Show and hide columns:** **Columns** menu above the table. Visible by default: hostname (with icon and vendor below), IP, MAC, category, status, connected to (name of the parent device, MAC as tooltip), source and last seen. IPv6, vendor, subnet, site, room, ports and note can be switched on; the choice is saved (localStorage), **Restore default** resets it. In **edit mode** note and room are always shown.
- **Reorder columns:** drag a header cell — order is saved (localStorage).
- **Column width:** drag the divider in the header — width is saved.
- **Sort:** click a column header.
- **Change category inline:** dropdown in the category column.
- Hostname/IP with web UI ports (80/8080/443/8443) render as clickable links (http + https,
  IPv6 in `[…]`).
- **IPv6 column:** discovered v6 address (NDP MAC match, column “IPv6”) directly in the table, “–” if none known.
- Devices without a MAC (e.g. pure IP finds from the VPN subnet) show "–" as MAC.
- **Containers as sub-rows:** devices of category `Container` (Docker containers, PVE CTs) with a "Connected to" host appear indented (↳) directly under their host. This also works across several levels (e.g. Docker containers in an LXC CT on the PVE host, each level indented further). If the host is not in the filtered result, the row stays flat.

---

## 5. Log view

![Log](screenshots/04-log.svg)

The **Log** view showsLevels are color-coded (INFO blue, WARN amber, ERROR red). `netmap.log` (rotating, 1 MB × 3) with auto-refresh every 5 s, level
filter, and download of the full file. The same is provided by `/api/logs` and
`/api/logs/download`.

---

## 6. Device details

### Rooms/Floors

Each device can get a **room** (e.g. "ground floor living room", max 64 chars) — in the detail panel or directly in the table via **edit mode** (API: `PATCH /api/device/{mac}` with `room`, list: `GET /api/rooms`). The room is extra information for the **table only**: "Room" column, JSON/CSV export (`room` field), server-side filterable (`room` parameter in `/api/devices` and the exports). **The map is not affected.** The scanner does not overwrite the room during scans.

**Table edit mode:** the "Edit" button at the top of the table view (state is stored in the browser). Afterwards the **category** (select), **note** and **room** cells are editable directly; every change is saved immediately via `PATCH` and the view refreshes. Without edit mode the table is read-only (except the checkbox for "Connected to").

## 7. Search & filter

- **Search:** matches hostname, IP, MAC, vendor, note (live filter).
- **Filters:** category, status (online/offline), site — combinable, apply to map and table.
- **Only online:** quick toggle in the header.

---

## 8. Settings

![Settings](screenshots/03-einstellungen.svg)

The form is **grouped by topic** (General · Scan · TR-064 · SNMP · Alarms · Exports/Sites/VPN · OUI)· Proxmox VE).

Everything changed here takes effect **on the next scan without restarting the container**
(compose env values remain the defaults for fresh installs; empty = env default).

| Field                                                             | Env equivalent                                                                           | Meaning                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Subnets                                                           | `NETZ_SUBNETS`                                                                           | comma-separated, IPv4 and IPv6 CIDR (e.g. `192.0.2.0/24, 2003:db8::/64`)                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| Scan interval / timeout                                           | `NETZ_SCAN_INTERVAL` / `NETZ_SCAN_TIMEOUT`                                               | seconds; interval 30–86400                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Port scope / custom ports                                         | `NETZ_PORT_TOP` / `NETZ_PORTS`                                                           | top N (0 = all) or custom list `80,443,…`                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| SNMP on / switches / community                                    | `NETZ_SNMP_ENABLED` / `_SWITCHES` / `_COMMUNITY`                                         | CAM table + LLDP of switches (161/udp). Community has no default (since v1.6.0); without one SNMP is skipped                                                                                                                                                                                                                                                                                                                                                                                                           |
| Proxmox VE on / URLs / user / token ID / token secret / TLS check | `NETZ_PVE_ENABLED` / `_URLS` / `_USER` / `_TOKEN_ID` / `_TOKEN_SECRET` / `_INSECURE_TLS` | VMs/containers via PVE API (read-only GETs, port 8006): MAC/IP from the VM config, IP also via QEMU guest agent or ARP; CT = category `Container`, VM = `Server/NAS`; status (running/stopped) and "connected to" = PVE host. Auth via API token, no password; token secret write-only (empty = unchanged, clear deletes it). Default **off** (API token can be admin-equivalent); disable TLS check only in your own LAN (MITM) SDN subnets (VNet/subnets) are read too and used as scan subnets (role: `SDN.Audit`). |
| TR-064 main device / more endpoints / user / password             | `NETZ_FRITZ_URL` / `_URLS` / `_USER` / `_PASS`                                           | URL or `host:port`; repeaters as extra endpoints; password is **write-only** (never returned by GET, empty = unchanged); only a change of endpoint or user requires re-entering it, otherwise saving keeps it                                                                                                                                                                                                                                                                                                          |
| Disable TR-064 TLS certificate check (checkbox)                   | `NETZ_TR064_INSECURE_TLS`                                                                | only needed for `https://…:49443` (self-signed certificate) — **own LAN only** (MITM risk); default off; WARN in log                                                                                                                                                                                                                                                                                                                                                                                                   |
| Alarm URLs (webhook/Gotify/Ntfy)                                  | `NETZ_NOTIFY_*`                                                                          | `http(s)://…`; tokens are write-only secret fields in Settings (`NETZ_NOTIFY_*_TOKEN`; GET shows only `{"configured": true}`, empty = delete)                                                                                                                                                                                                                                                                                                                                                                          |
| Whitelist                                                         | `NETZ_ALARM_WHITELIST`                                                                   | MACs/IPs that do not trigger a "new device" alarm                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Sites                                                             | `NETZ_SITES`                                                                             | `Name:subnet; …` e.g. `Home:192.0.2.0/24; Remote:198.51.100.0/24`                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| VPN address pool                                                  | `NETZ_VPN_POOL`                                                                          | Default `off` (with TR-064 configured: automatically `auto`). `auto` = FRITZ! convention: last octet ≥ 201 in the gateway /24; also CIDRs (`10.8.0.0/24`) and ranges (`192.0.2.201-192.0.2.254`), comma-separated                                                                                                                                                                                                                                                                                                      |
| History / retention                                               | `NETZ_HISTORY_HOURS` / `NETZ_DEVICE_RETENTION_DAYS`                                      | history in hours; delete offline devices after N days (0 = never)                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Event retention                                                   | `NETZ_EVENT_RETENTION_DAYS`                                                              | delete events after N days, default 90 (0 = never)                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Auto export / interval / folder                                   | `NETZ_AUTO_EXPORT` / `_INTERVAL_HOURS` / `_DIR`                                          | JSON+CSV automatically; interval in h (0 = after every scan)                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| mDNS                                                              | `NETZ_MDNS_ENABLED`                                                                      | hostnames via mDNS PTR as fallback (+ DNS-SD, v1.6.0)                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Online OUI fallback / max lookups per scan / API URL              | `NETZ_OUI_ONLINE_ENABLED` / `_MAX` / `_URL`                                              | look up vendors of unknown MACs online (default `https://api.macvendors.com`), **off by default** (privacy: MAC prefixes are sent to a third party), cached in the DB                                                                                                                                                                                                                                                                                                                                                  |
| Login enabled                                                     | `NETZ_AUTH_ENABLED`                                                                      | env-only — not changeable in the UI (E-2); user/pass env-only                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Theme / language                                                  | `NETZ_THEME` / `NETZ_LANG`                                                               | dark/light; de/en/fr/es/it/pt                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Log level                                                         | `NETZ_LOG_LEVEL`                                                                         | `info`/`debug`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | -   | -   | `debug` shows more scanner detail in the log (e.g. TR-064 fallbacks) |

**Full reference of all `NETZ_*` variables** (incl. env-only, defaults, secret/PATCH flags), generated from `app/settings_schema.py` (`scripts/gen_env_table.py`): [environment variable reference](05-betrieb.md#7-umgebungsvariablen).

**Validation:** invalid input (e.g. `not-an-ip` as subnet, port `abc`, webhook without
`https://`) is reported in the frontend immediately and rejected by the backend with HTTP 422.

#### Proxmox VE: create an API token (example)

So that fox_netmap can read VMs/containers without storing a password:

1. In Proxmox VE: **Datacenter → Permissions → Roles → Create** - role ID `fox_netmap`, privileges `VM.Audit` and `Sys.Audit` (read-only; with SDN also add `SDN.Audit` for the subnets). For IP addresses from the QEMU guest agent also add `VM.GuestAgent.Audit` (PVE 9); on PVE 8 the privilege is called `VM.Monitor` and is not read-only - without it fox_netmap determines the IPs via ARP.
2. **Datacenter → Permissions → API Tokens → Add** - user `root@pam`, token ID `fox_netmap`, keep **Privilege Separation enabled** (default). The secret is shown only once - copy it!
3. **Datacenter → Permissions → Add → API Token Permission** - path `/`, user `root@pam!fox_netmap`, role `fox_netmap` (so the token has read-only access despite `root@pam`).
4. In fox_netmap under **Settings → Proxmox VE** enter: URL `https://<pve-ip>:8006`, user `root@pam`, token ID `root@pam!fox_netmap`, secret = the copied secret. Enable the scan.

Alternatively use a dedicated user (e.g. With privilege separation the token may only do what user **and** token are both allowed to: then also assign the role to the user itself as **User Permission** on `/` (`pveum acl list` then shows two entries); the token ID in fox_netmap is `<user>!fox_netmap`. `monitor@pve`) with the same role instead of `root@pam`. Only enable `NETZ_PVE_INSECURE_TLS` in your own LAN (MITM risk).

**Troubleshooting:** HTTP 401 in the log means PVE rejects the login (wrong token ID or secret, token expired or deleted) - it is not a permission issue; recreate the token and enter the new secret. HTTP 403 or no nodes means: logged in, but the role is missing (step 3 as **API Token Permission**, not as User Permission). fox_netmap strips leading/trailing whitespace from token ID and secret when saving. Cross-check from the Docker host (single quotes because of `!`): `curl -sk -o /dev/null -w '%{http_code}\n' -H 'Authorization: PVEAPIToken=root@pam!fox_netmap=<secret>' https://<pve-ip>:8006/api2/json/nodes` - `200` = token OK.

---

## 9. Embed (embeddable, read-only)

In Settings (**Embed tokens**) create a token — optionally with expiry and filters
(subnets/categories). Embed via:

```html
<iframe
  src="https://netmap.example.com/embed?token=ABC123&lang=en"
  width="100%"
  height="600"
></iframe>
```

The token is shown only right after creation; only a hash is stored (since v1.6.0). Copy it immediately; the list then shows only the first 6 characters.

The embed is read-only (no editing, no settings), respects the token filters and can be adjusted
with `?theme=dark|light` and `?lang=…`.

**WikiJS example:** on the WikiJS page, add an HTML block ("embed"; if needed, allow
iframes/HTML embedding in the WikiJS administration):

```html
<iframe
  src="https://netmap.example.com/embed?token=ABC123&lang=en"
  width="100%"
  height="600"
  style="border:0"
></iframe>
```

So the browser does not block the iframe via CSP, the WikiJS origin must be listed in
`NETZ_EMBED_ANCESTORS` (e.g. `NETZ_EMBED_ANCESTORS='https://wiki.example.com'` in `.env` —
see `05-betrieb.md`, environment section).

---

## 10. Exports

- **JSON / CSV** in the **Export** menu: full export of all devices incl. ports, history, connections,
  sites, port on the parent node (`link_port`, e.g. `LAN:2` / `AP:5G:0` from the FRITZ!Box mesh) and
  the VPN flag (`vpn`). CSV with selectable separator (`/api/export/csv?sep=;`).
- **Print → PDF:** print-optimized view (browser "Save as PDF").
- **Auto export:**
- **PDF (server-side):** **PDF** button in the header — map snapshot (PNG) + device table as a real PDF via `POST /api/export/pdf` (also with an embed token, filters via query params). Portrait/landscape selectable via the select next to the button (remembered, `orientation` in the POST body); long cells wrap instead of overlapping. enable in Settings; writes JSON+CSV after each interval into the export
  folder (relative to the data volume, default `exports`).

---

## 11. Scanner & data model

Two compose services share the `./data` volume:

- `netmap` — web/API (port 8399)
- `netmap-scanner` — `command: ["scanner"]`, `network_mode: host`, caps `NET_RAW`

**Sources per scan (merge priority):** ping sweep + ARP (`/proc/net/arp`) + TCP probe
(80/443/22/445/8080) for ICMP-blocked hosts (e.g. VPN subnet) → TR-064 (main device +
`NETZ_FRITZ_URLS`, merge by IP, repeaters via `tr064_parent`) → SNMP (CAM/LLDP) → mDNS/DNS.
MAC conflicts (same IP, ARP and TR-064 report different MACs): an inactive FRITZ!Box entry loses; otherwise the scanner asks via `arping` (ARP broadcast, `NET_RAW` only, changes no ARP cache) who holds the IP right now. Without a reply the ARP state decides: unconfirmed (`STALE`/`DELAY`/`PROBE`) → TR-064 wins, confirmed (`REACHABLE`) → ARP wins with a warning. If both MACs reply, the log reports a real IP conflict. Duplicates (same IP): at startup only an `ip:<ip>` placeholder is merged into the real MAC of the same IP; two real MACs are never merged (both are kept, the older offline device's IP is cleared).

**Cycle:** default every 900 s + manual trigger (▶ Scan). Each scan writes history
(`device_history`), events (`device_events`, incl. online/offline/port changes/new) and fires
alarms (webhook/Gotify/Ntfy on new device — except whitelisted).

**Retention:** offline devices are deleted after `NETZ_DEVICE_RETENTION_DAYS` (default 30,
0 = never).

**Device categories (since v1.6.0):** Router, Repeater/AP, Switch, Server/NAS, Client, Mobile device, Multimedia,
Printer, Smart home/IoT, Unknown. Every signal awards points, the highest total wins:
default gateway (100) > FRITZ!Box mesh role (50) > mDNS model, e.g. `iPhone14,2` (8) > hostname (6) >
mDNS service, e.g. `_ipp._tcp` (4) > vendor from OUI (3) > open ports (1–5) > private Wi-Fi address (1).
Hostnames only match at word start (`ring-door` yes, `string` no). Port 53 alone no longer makes a device a router,
SMB (445) alone counts as client. Ambiguous vendors such as Apple, Samsung or TP-Link are not scored. In addition to
the port list, the scanner checks a few unambiguous high ports (e.g. 62078 iOS, 8009 Google Cast, 1400 Sonos,
8006 Proxmox), unless `NETZ_PORTS` defines a custom list. The detail panel shows under **Detected via** which signal
decided. A manually set category always wins. The mDNS service query is a single request in the local network and
follows `NETZ_MDNS_ENABLED`.

---

## 12. Topology ("connected to")

Priority: **manual** (detail panel) > **SNMP** (CAM+LLDP) > **FRITZ!Box mesh** (TR-064) > **TR-064** (repeater/hotspot devices) >
**WLAN** (`wlan:…` when TR-064 marks the host as WLAN) > **gateway**.
The connection type `lan`/`wlan`/`plc` is stored as well. Edges point from the parent to the device
(basis of the tree layout). If `connected to` is an IP or hostname, it is mapped to the matching device; only
if none exists, a virtual gateway node is created.

**Assign several devices (since v1.6.0):** In the table, tick the devices in the first column (the header box selects all), choose the router, switch or repeater under **Connected to** and press **Set**. **auto** removes the manual assignment. The change applies to all ticked devices or to none. Assignments that would create a loop are rejected. The boxes work with Tab and Space, and the result is announced to screen readers.

**FRITZ!Box mesh (since v1.6.0):** Via TR-064 (`X_AVM-DE_GetMeshListPath`) fox_netmap reads the box's mesh
topology: which device hangs off which repeater or LAN port, via LAN or WLAN (band). The detail panel shows the
port, e.g. `WLAN · 5 GHz` or `LAN · LAN 1`. According to AVM, the TR-064 user needs the "App" or "Phone" right.
Disable with `NETZ_FRITZ_MESH=false`. The mesh list is loaded only from the local network (relative path only, no
redirects, max. 5 MB); the session ID in the path is never logged. The log shows `Mesh: X Knoten, Y Repeater, Z Zuordnungen`. On `HTTP 401` in the log, the TR-064 user lacks the permission (per AVM "App" or "Phone", easiest: admin rights) or the global switches "Allow access for applications" and "Transmit status information via UPnP" are missing (Home network → Network → Network settings); some models reject individual actions with 401 even with correct credentials.

**HTTP 401 despite the correct password:** After several failed login attempts the FRITZ!Box temporarily locks the user (brute-force protection) — even TR-064 calls with the correct password then fail with 401. Fix: log in once successfully as the TR-064 user in the FRITZ!Box web UI (clears the lock), or wait a few minutes; **System → Events** shows the failed attempts. Then scan again.

**Changing a TR-064 endpoint or the user:** Anyone changing the main device, the extra endpoints or the TR-064 user must enter the FRITZ!Box password again in the same step. If it is missing, Settings do not save, show a hint and mark the password field. Reason: a stored password is never sent to changed endpoints (protection against it going to a foreign host). The entered password is stored in the app and then takes precedence over `NETZ_FRITZ_PASS`; if the FRITZ!Box password changes later, it must therefore also be updated in Settings.

**TR-064 over HTTPS (port 49443):** Instead of `http://…:49000` you can set `NETZ_FRITZ_URL=https://192.168.178.1:49443` (or `https://fritz.box:49443`) — the SOAP calls then run encrypted. The FRITZ!Box certificate is self-signed, so certificate verification fails; with **`NETZ_TR064_INSECURE_TLS=true`** the TLS check is disabled _only for TR-064 calls_ (hosts, WAN, mesh; default `false` = check on). **Consciously accept the risk:** enable it only in your own LAN — there the connection can be sniffed or an attacker can impersonate the FRITZ!Box (MITM). While the option is active, a WARN is logged on every scan. Without HTTPS, TR-064 stays on `http://…:49000` (per AVM reachable only from the LAN, digest auth — password not in cleartext). **Port warning:** HTTPS runs on **49443**, not 49000 — `https://…:49000` fails with `SSL: WRONG_VERSION_NUMBER` (cleartext port); an http fallback still applies to hosts, WAN and mesh - every affected run logs a **WARN with a port hint (49443)** (residual risk: [security concept §4](03-sicherheit.md#4-bekannte-restrisiken)).

**Switch heuristic:** Unmanaged switches are invisible to the box. If it sees several devices on one LAN port and
exactly one of them is categorised as a switch, the others are assigned to that switch. With two switches on the
same port, the assignment stays with the router; use manual assignment then.

---

## 13. Multiple sites & IPv6

Example (VPN site as in your own network):

```env
NETZ_SUBNETS=192.0.2.0/24,198.51.100.0/24
NETZ_SITES=Home:192.0.2.0/24; Remote:198.51.100.0/24
```

→ site filter in the header, "Site" column in the table, site label in the subnet groups,
`site` field in exports. The remote subnet is discovered via TCP probe even when ICMP is blocked.

IPv6: just add a v6 CIDR to the subnets; discovery in large networks via NDP + gateway ping,
plus sweep for small ones; gateway-v6 for the topology; web links as `[2003:db8::10]:8080`. In large networks (e.g. /64) additionally: ff02::1 multicast ping, SLAAC/EUI-64 candidates per known MAC (ping6) and DNS AAAA per hostname — discovered global v6 addresses land in `devices.ip6` (table, detail, export).

**VPN clients (e.g. FRITZ!Box IPSec/WireGuard .201/.202):** TR-064 reports VPN connections with
interface type "VPN" — such devices are automatically flagged as VPN (a "VPN" badge in table and
map, a "VPN connection" row in the detail panel, `vpn` field in JSON/CSV/API). WireGuard peers do
not appear in TR-064; the configurable **VPN address pool** (e.g. `auto`) covers those. VPN devices
do not trigger a "new device" alarm, because they come and go with the tunnel.

**Recommendation:** on a FRITZ!Box with VPN clients (IPsec/WireGuard) set `NETZ_VPN_POOL=auto` so VPN addresses (.201+) in the gateway /24 are flagged as VPN; if the VPN lives in its own subnet (e.g. `192.168.179.0/24`), enter that CIDR. This keeps VPN nodes from showing up as an extra "router" on the internet edge - they get the VPN badge and the dashed border instead. With TR-064 configured (FRITZ!Box) and default `off`, `auto` is applied automatically — no manual setting needed.

---

## 14. Security

- **Since v1.5.0:** password hash PBKDF2-SHA256 with 600,000 iterations (old hashes are upgraded automatically on next login); expired sessions are cleaned up; session cookie gets `Secure` over HTTPS (`NETZ_COOKIE_SECURE=auto|true|false`); online vendor lookup off by default.
- **Since v1.4.1:** all network and user data is HTML-encoded before display (XSS protection); security headers (CSP, `X-Frame-Options`, `Referrer-Policy: no-referrer`) on all responses; login lockout for 15 minutes after 5 failed attempts (IP+user) or 20 (IP) (HTTP 429).
- `NETZ_EMBED_ANCESTORS` defines which sites may embed `/embed` in an iframe (default `*`; recommended: list your own domains).
- Details (German): [security concept](03-sicherheit.md).
- Session login (PBKDF2, cookie `fox_session`), on by default; `NETZ_AUTH_ENABLED=false` disables it.
- `NETZ_AUTH_USER`/`NETZ_AUTH_PASS` are env-only; empty password → random initial password in `./data/initial-admin-password.txt` (no longer logged since v1.5.0).
- `GET /api/settings` returns **no secrets in plaintext** (test-covered): `fritz_pass`, `snmp_community` and `notify_*_token` only as `{"configured": true}`; `auth_pass` not visible at all. An empty PATCH value deletes the secret server-side.
- Embed tokens: expirable, filterable, read-only; token-authenticated API paths are only
  `/api/devices`, `/api/device/…`, `/api/export/…`, `/api/meta`, `/api/sites`, `/api/scan/status`.
- The scanner runs with minimal caps (`NET_RAW`), read-only towards the network.
- **Privacy:** which data is collected, stored and sent outside is described in the [privacy notice](04-datenschutz.md) (German). Since v1.5.2 individual devices can be removed in the detail panel under **Delete device**, including history, ports and events (with confirmation). If the device is still on the network, it reappears with the next scan.

---

## 15. Operations & deployment

```bash
docker compose up -d --build          # after every update (recreate, data stays in ./data)
docker compose logs -f netmap-scanner  # scanner log live
docker compose down                    # stop (data stays)
docker compose down -v                 # WARNING: deletes ./data (DB, log, exports)!
```

- Health: `GET /api/health` → `{ "status": "ok" }`
- Since v1.5.0 containers **no longer run as root** but as UID/GID `10001`. The web UI has no capabilities and a read-only root filesystem; the scanner keeps only `NET_RAW` for ping.
- On the first start after the update, the container automatically hands over existing files in `./data` to UID 10001. On the host, use `sudo` to read them or add your user to a group with GID 10001.
- Docker healthcheck: `docker compose ps` shows `healthy`/`unhealthy` (web: `/api/health`, scanner: scan loop running).
- Volumes: `./data:/data` (SQLite WAL, rotating `netmap.log`, `exports/`)
  Journal mode: WAL with automatic fallback to `delete` on `disk I/O error` (e.g. bind mount via Docker Desktop/NAS); force with `NETZ_SQLITE_JOURNAL=wal|delete|auto`.
- Ports: `NETMAP_PORT` (host) → 8399 (container)
- Timezone: `TZ=Europe/Berlin`
- Releases: SemVer tags `vX.Y.Z` run through `release.yml` (ruff + pytest + UI tests) and
  automatically create a GitHub release.
- Prebuilt image (since v1.5.1): `docker pull ghcr.io/kaidewitzka/fox_netmap:latest` (amd64/arm64). While the repository is private, run `docker login ghcr.io` with a token (`read:packages`) first. In the Compose file replace `build: .` with `image: ghcr.io/kaidewitzka/fox_netmap:<version>`. Every image is checked with Trivy; SBOM and scan report are attached to the GitHub release.
- Runbook (backup, upgrade, rollback) and full environment variable reference: [05-betrieb.md](05-betrieb.md) (German) · architecture and data flow: [06-architektur.md](06-architektur.md) (German).

---

## 16. REST API (overview)

| Endpoint                                                           | Purpose                                                                  |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| `GET /api/health`                                                  | health, only `{"status": "ok"}` (public, no metadata)                    |
| `GET /api/devices?q=&category=&status=&subnet=&site=`              | device list, filterable                                                  |
| `PATCH /api/device/{mac}`                                          | edit category/note/"connected to"/position                               |
| `DELETE /api/device/{mac}`                                         | delete device incl. history, ports and events (login required)           |
| `GET /api/device/{mac}`                                            | details incl. ports/history/events                                       |
| `POST /api/scan` · `GET /api/scan/status`                          | trigger scan / status                                                    |
| `GET /api/settings` · `PATCH /api/settings`                        | read settings (no secrets) / change (422 if invalid)                     |
| `GET/POST /api/tokens` · `DELETE /api/tokens/{id}`                 | manage embed tokens                                                      |
| `POST /api/devices/connect`                                        | bulk assignment: `{"macs": [...], "connected_to": "<MAC>"}`, `""` = auto |
| `GET /api/export/json` · `GET /api/export/csv?sep=,`               | exports                                                                  |
| `GET /api/logs?lines=200&level=WARNING` · `GET /api/logs/download` | log                                                                      |
| `GET /api/meta`                                                    | WAN IP, gateway, version, subnets (login or embed token required)        |
| `GET /api/sites`                                                   | sites (login/token)                                                      |
| `GET /api/categories`                                              | categories (public)                                                      |
| `POST /api/layout/reset`                                           | clear saved node positions                                               |

Auth: session cookie after `POST /api/login` (logout: `POST /api/logout`); embed token instead of session for the token paths. Rooms: `GET /api/rooms`.

---

## 17. Troubleshooting

| Symptom                             | Cause / fix                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| “Too many failed attempts” at login | Login lockout active (HTTP 429). Wait 15 minutes or restart the container (`docker compose restart netmap`).                                                                                                                                                                                                                                                                                                                                                            |
| Embed not shown in iframe           | `NETZ_EMBED_ANCESTORS` does not include the embedding site. Add the domain and run `docker compose up -d`.                                                                                                                                                                                                                                                                                                                                                              |
| Device missing in the VPN subnet    | ICMP blocked → TCP probe kicks in automatically; visible in the log (`WARN … TCP probe ok`). Add the subnet in Settings.                                                                                                                                                                                                                                                                                                                                                |
| TR-064 errors in the log            | on TLS error http fallback with WARN per run + port hint 49443; check URL/user/password in Settings (password write-only). SOAP faults are logged as plain text. On HTTP 401 despite the correct password: after several failed attempts the FRITZ!Box briefly locks the user (brute-force protection) — log in once successfully as the TR-064 user in the web UI (clears the lock) or wait a few minutes; System → Events shows the failed attempts; then scan again. |
| WLAN values missing for a device    | Device is on a repeater → add the repeater under “More TR-064 endpoints” (WLAN data per endpoint).                                                                                                                                                                                                                                                                                                                                                                      |
| Switch without neighbours           | TL-SG108E etc. without SNMP → port 80 only; set topology manually in the detail panel.                                                                                                                                                                                                                                                                                                                                                                                  |
| "Duplicate" device                  | same IP with two MACs → arping/ARP state decides; only `ip:` placeholders are merged into the real MAC, two real MACs stay separate (see §11).                                                                                                                                                                                                                                                                                                                          |
| Old devices disappearing            | retention active (default 30 days offline) — set to `0` = never in Settings.                                                                                                                                                                                                                                                                                                                                                                                            |
| Map cluttered                       | enable "Group subnets" + collapse children on router/switch + try `tree`/`grid` layout.                                                                                                                                                                                                                                                                                                                                                                                 |
| Forgot login                        | set `NETZ_AUTH_PASS` in compose/.env and `docker compose up -d --build`.                                                                                                                                                                                                                                                                                                                                                                                                |
| Start from scratch                  | `docker compose down -v && docker compose up -d --build` — deletes the DB! Back up exports first.                                                                                                                                                                                                                                                                                                                                                                       |

The **Log** tab + `docker compose logs netmap-scanner` show every scan step.

---

## 18. Accessibility

- Keyboard navigation: tab through header/views, Enter activates; visible focus rings.
- Contrasts checked in dark/light theme; status also textual ("online/offline"), not color-only.
- aria-labels on icon-only buttons, live region for status messages.
- Full BITV 2.1 conformance is the goal — feedback welcome (repo issue).
- **Reduce motion (since v1.5.2):** if “reduce motion” is enabled in the operating system (`prefers-reduced-motion`), fox_netmap shows no animations or transitions; a running scan is shown as a steady dot plus text. Otherwise the dot pulses only three times (under 5 seconds) and then stays still (WCAG 2.2.2, 2.3.3). The map is always laid out without animation.
- **Map (since v1.6.1):** categories are shown as icon plus text, not by colour alone (WCAG 1.4.1).
  Checked contrast in both themes: labels at least 4.5:1 (offline too), node borders and icons at least
  3:1 against the background (WCAG 1.4.3, 1.4.11). The legend is a native `<details>` element and works
  with the keyboard; icons in it and in the table are decorative (`alt=""`) because the category text sits
  next to them. Shortened names are fully readable as tooltip, in the table and in the detail panel.
  Transitions (150 ms) are dropped with "reduce motion".
- The scan status is announced to screen readers only when it actually changes, not on every poll.

---

## 19. Glossary

- **OUI** — vendor identification via the first 3 MAC bytes (local DB `app/data/oui_seed.txt`; `data/oui.txt` takes precedence, successful online lookups are stored there automatically).
- **TR-064** — AVM SOAP interface of the FRITZ!Box (host list, WAN IP, WLAN clients).
- **CAM table** — switch MAC-port table via SNMP (Q-BRIDGE/BRIDGE-MIB).
- **LLDP** — neighbour discovery via SNMP (LLDP-MIB), e.g. `lldpRemChassisId`.
- **Retention** — automatic deletion of devices that have been offline for a long time.
- **Spotlight** — highlighting a device + its direct connections on the map.
- **Site** — a name for a subnet (`NETZ_SITES`), e.g. "Remote" for the VPN network.

---

_Questions or bugs? Open an issue in `KaiDeWitzka/fox_netmap` — requirements are in
`docs/01-anforderungen.md`._
