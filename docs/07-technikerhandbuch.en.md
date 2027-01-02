# fox_netmap – Technician manual

> Sprachen / Languages : [Deutsch](07-technikerhandbuch.md) · [English](07-technikerhandbuch.en.md)

This manual is for the person who **installs, connects and looks after** fox_netmap. Using the interface is
covered in the [user manual](02-benutzerhandbuch.en.md). For details this manual points to the reference
documents (in German):

| Document                              | Content                                                                  |
| ------------------------------------- | ------------------------------------------------------------------------ |
| [Operations (runbook)](05-betrieb.md) | backup, upgrade, rollback, monitoring, **all environment variables**     |
| [Security concept](03-sicherheit.md)  | threat model, measures per integration, IT-Grundschutz, residual risks   |
| [Privacy notice](04-datenschutz.md)   | data collected, retention, data leaving the network, data-minimal config |
| [Architecture](06-architektur.md)     | components, data flow per scan, modules, database                        |
| [Decisions](entscheidungen.md)        | reasoned architecture and security decisions                             |

All addresses in examples are placeholders (`<server>`, `<fritzbox>`, `<pve-ip>`) or documentation networks
(`192.0.2.0/24`, `198.51.100.0/24`, `2001:db8::/32`).

**Contents**

1. [Overview](#1-overview)
2. [Installation](#2-installation)
3. [First sign-in and access](#3-first-sign-in-and-access)
4. [Configuration: interface or environment variable](#4-configuration-interface-or-environment-variable)
5. [Network ranges, sites and VPN](#5-network-ranges-sites-and-vpn)
6. [Connecting the FRITZ!Box (TR-064)](#6-connecting-the-fritzbox-tr-064)
7. [Connecting Proxmox VE](#7-connecting-proxmox-ve)
8. [Connecting Docker hosts](#8-connecting-docker-hosts)
9. [Switches via SNMP](#9-switches-via-snmp)
10. [Names, vendors and categories](#10-names-vendors-and-categories)
11. [Topology: how "Connected to" is determined](#11-topology-how-connected-to-is-determined)
12. [Alarms and automatic export](#12-alarms-and-automatic-export)
13. [Embedding](#13-embedding)
14. [Operations: update, backup, monitoring](#14-operations-update-backup-monitoring)
15. [Troubleshooting](#15-troubleshooting)
16. [REST API](#16-rest-api)
17. [Security and privacy in operation](#17-security-and-privacy-in-operation)

---

## 1. Overview

fox_netmap consists of **one image** and **two services** that share the data directory `./data`:

| Service          | Task                             | Network              | Privileges                                    |
| ---------------- | -------------------------------- | -------------------- | --------------------------------------------- |
| `netmap`         | web interface and API, port 8399 | bridge               | UID 10001, no capabilities, read-only root FS |
| `netmap-scanner` | scan loop (ping, ARP, TR-064, …) | `network_mode: host` | UID 10001, only `NET_RAW` (for ping/arping)   |

The scanner needs the host network so that ARP and ping see the real LAN. The data directory holds `netmap.db`
(SQLite), `netmap.log` (rotating, 1 MB × 3), `exports/` and, on first start, `initial-admin-password.txt`.

A scan runs in stages: ping/ARP/TCP probe → TR-064 (hosts, WAN, mesh) → merge → port scan → mDNS/DNS names →
SNMP → Docker → Proxmox VE → categories and topology → database → events and alarms → auto export. Details:
[Architecture §2](06-architektur.md#2-datenfluss-pro-scan).

fox_netmap **only reads** – FRITZ!Box, Proxmox and Docker only receive read requests. The app code sends no
requests to third parties, except to targets you explicitly enable (online vendor lookup, alarm services).

---

## 2. Installation

**Requirements:** Linux host (amd64 or arm64) with Docker and Docker Compose inside the network to be mapped.
Docker Desktop on macOS/Windows is not suitable for the scanner, because `network_mode: host` does not reach the
real LAN there.

### Option A: Docker Compose with the published image (recommended)

```bash
git clone https://github.com/KaiDeWitzka/fox_netmap.git
cd fox_netmap
# in docker-compose.yml replace "build: ." for both services with:
#   image: ghcr.io/kaidewitzka/fox_netmap:<X.Y.Z>
cat > .env <<'EOF'
NETZ_SUBNETS=192.0.2.0/24
EOF
docker compose pull && docker compose up -d
```

The image is public (no login needed), signed with provenance and SBOM attestation and checked by Trivy; SBOM
and scan report are attached to every [GitHub release](https://github.com/KaiDeWitzka/fox_netmap/releases). Use
fixed versions (`X.Y.Z`) instead of `latest` so that updates happen deliberately.

### Option B: build yourself

`docker compose up -d --build` in the cloned repository. Run it again after every `git pull`.

### Option C: Runtipi

fox_netmap is part of the Runtipi app store [foxhole](https://github.com/KaiDeWitzka/foxhole). Add the store in
Runtipi and install the app. The install form contains the most important variables (network ranges, TR-064,
SNMP, Docker, Proxmox, login, alarms); all fields are optional and can also be set later in the interface. New
versions appear after **Update App Stores** in Runtipi.

### Check

```bash
docker compose ps                         # both services "healthy"
curl -s http://localhost:8399/api/health  # {"status":"ok"}
docker compose logs netmap-scanner | tail # "Scan gestartet (Subnetze: …)"
```

> **Caution:** `docker compose down -v` deletes `./data` and with it all devices, settings and logs.

---

## 3. First sign-in and access

- The default user is `admin`. If `NETZ_AUTH_PASS` is empty, fox_netmap creates a random password on first start
  and stores it in `./data/initial-admin-password.txt` (readable only by UID 10001, not in the log):
  ```bash
  sudo cat data/initial-admin-password.txt
  ```
- Then set `NETZ_AUTH_PASS` in `.env` and run `docker compose up -d` – the file is deleted.
- User, password and disabling the login (`NETZ_AUTH_ENABLED=false`, only in isolated networks) can be set **only
  via environment variable**, not in the interface.
- Login lockout: 5 failed attempts per IP and user, or 20 per IP, within 15 minutes block for 15 minutes
  (HTTP 429). Restarting `netmap` lifts the lockout.
- One user name = one active session (E-11): every successful sign-in ends the previous sessions of the same
  user name; the old interface lands on `/login` on its next request. Sessions live in RAM (12 h lifetime,
  restarting `netmap` signs everyone out); embed tokens are not affected
  ([security §2.4](03-sicherheit.md)).
- **Forgotten password:** set a new `NETZ_AUTH_PASS` and run `docker compose up -d`.
- **HTTPS:** fox_netmap itself speaks HTTP. For access beyond the LAN put a reverse proxy with TLS (Caddy, nginx,
  Traefik) in front. Only with a trusted proxy set `NETZ_FORWARDED_ALLOW_IPS=<proxy-ip>`, otherwise the login
  lockout effectively applies to everyone together ([Operations §6](05-betrieb.md#6-netzwerk-und-ports)).
  `NETZ_COOKIE_SECURE=auto` sets the `Secure` flag as soon as HTTPS is detected.

---

## 4. Configuration: interface or environment variable

Almost every setting exists in two ways:

1. **Environment variable** `NETZ_*` in `.env` or the compose file – starting value for a fresh installation.
2. **Interface** (gear → Settings) – stored in the database, then **takes precedence** over the environment
   variable and applies from the next scan without a restart.

An empty field in the interface means "value from the environment". Secrets (FRITZ!Box password, SNMP community,
Proxmox secret, alarm tokens) are **write-only**: the API never returns them, the interface only shows "set".
Leave empty = unchanged, **Clear** button = remove.

**Environment variable only** (deliberately neither in the interface nor via the API): login (`NETZ_AUTH_*`),
`NETZ_EMBED_ANCESTORS`, `NETZ_COOKIE_SECURE`, `NETZ_FORWARDED_ALLOW_IPS`, `NETZ_SQLITE_JOURNAL`,
`NETZ_DATA_DIR`, `NETZ_HOST`, `NETZ_PORT`. **No field in the interface**, but changeable via
`PATCH /api/settings`: Docker integration (`NETZ_DOCKER_*`) and `NETZ_FRITZ_MESH`.

The **complete list of all variables** with defaults is generated from the code and is in
[Operations §7](05-betrieb.md#7-umgebungsvariablen). After changing `.env` or the compose file always run
`docker compose up -d` (a `restart` does not pick up new variables).

Input is checked twice (browser and server, HTTP 422 with a German error message). URLs containing credentials
(`http://user:pass@host`) are rejected.

---

## 5. Network ranges, sites and VPN

- **`NETZ_SUBNETS`** (Settings → Scan): comma-separated IPv4 and IPv6 networks, e.g.
  `192.0.2.0/24, 2001:db8::/64`. Only these networks are scanned. Large IPv6 networks are not probed address by
  address but discovered via NDP, multicast ping to `ff02::1`, SLAAC/EUI-64 candidates of known MACs and DNS AAAA.
- **Scan interval** (`NETZ_SCAN_INTERVAL`, default 900 s, 30–86400), **ping timeout** (`NETZ_SCAN_TIMEOUT`,
  1.0 s), **ports** (`NETZ_PORT_TOP` = the N most common ports, default 1000, 0 = all; or your own list
  `NETZ_PORTS`). Hosts that block ping are found by a TCP probe on 22/80/443/445/8080.
- **Retention:** history `NETZ_HISTORY_HOURS` (720 h), delete offline devices after
  `NETZ_DEVICE_RETENTION_DAYS` (30 days, 0 = never), events after `NETZ_EVENT_RETENTION_DAYS` (90 days).
- **Sites** (`NETZ_SITES`): `Home:192.0.2.0/24; Holiday:198.51.100.0/24`. Provides site filter, column and group
  labels. A remote network (e.g. via site-to-site VPN) is found by TCP probe even without ping, as long as it is
  routed.
- **VPN clients** (`NETZ_VPN_POOL`): FRITZ!Box VPN (IPsec) is reported as VPN by TR-064 itself. WireGuard peers are
  not – for these specify the address pool: `auto` (FRITZ! convention: last octet ≥ 201 in the gateway /24), a CIDR
  such as `10.8.0.0/24` or a range `192.0.2.201-192.0.2.254`. If TR-064 is configured and the pool is `off`, `auto`
  applies automatically. VPN devices do not trigger a "new device" alarm.

- **IPv6 addresses per device (W29):** fox_netmap collects all global addresses (2000::/3) and ULAs (fc00::/7)
  of a MAC from the NDP table, the SLAAC/EUI-64 probe and DNS AAAA. **Only stable addresses are stored**,
  temporary ones (privacy extensions, RFC 8981) are only counted. An address is stable if its interface ID is
  derived from the MAC (EUI-64), is small (upper 32 bits zero: manual or DHCPv6), the host name points to it via
  DNS, or it has been observed for more than 7 days and still answers ping6 (temporary addresses are valid for at
  most 7 days). Random stable addresses (RFC 7217: Windows, macOS, Android) therefore appear only after a bit more
  than a week. For this age check fox_netmap only keeps an HMAC of MAC and address (key per installation, table
  `ip6_seen`), never the address itself; entries expire after 9 days. A stored address stays for 48 hours if it
  briefly drops out of the NDP table, and unchanged while the device is silent. When updating to this version the
  previous single address is cleared because it may have been temporary; the next scan sets it again. Search,
  JSON/CSV export (`ip6_addrs`, `ip6_temp`, `ports6`) and device details show all stable addresses.
- **Automatic IPv6 prefix** (`NETZ_IPV6_AUTO_PREFIX`, Settings → Scan, default on, W30): the prefixes of the
  scanner host's global IPv6 addresses (`ip -o -6 addr show scope global`) are scanned in addition to
  `NETZ_SUBNETS`; container and bridge interfaces (`docker*`, `br-*`, `veth*`, `virbr*`, `cni*`, `podman*`) are
  skipped, a `/128` from DHCPv6 is shortened to `/64`. Networks already covered are not added twice. The changing
  provider prefix does not have to be maintained this way. The prefix is shown in the internet panel ("IPv6 prefix
  (LAN)", session only, not via embed tokens). Devices that only speak IPv6 get their stable main address as IP,
  never a temporary one; devices with only temporary addresses appear without an IP in the table.
- **IPv6 port scan** (`NETZ_IPV6_PORTSCAN`, Settings → Scan, default on): the same ports as for IPv4 on the first
  stable global address of every online device, from the LAN. ULAs and temporary addresses are never scanned. This
  shows what a device offers via IPv6 – whether it is reachable from outside is decided by the router's IPv6
  firewall. With the experimental port forwardings ([section 6](#6-connecting-the-fritzbox-tr-064)) the device
  details compare both: forwarded open ports are marked, IPv6 forwardings without an answer as well, and with an
  exposed host or open prefix firewall every open IPv6 port counts as reachable. IPv6 port changes do not create events (yet). **Own interval** `NETZ_IPV6_PORTSCAN_HOURS` (default 6, 0 = every scan, at most 168): in between the last IPv6 ports found stay, the details show "last checked". A check runs immediately when a device's stable global address changes or its IPv6 forwardings or the exposed host IPv6 / prefix open flags change (signature per device). Offline devices keep their last result; without a global address or with the scan switched off the IPv6 ports are cleared. IPv4 and IPv6 port scans check up to 4 devices in parallel.

---

## 6. Connecting the FRITZ!Box (TR-064)

TR-064 provides device names, active/inactive, Wi-Fi data, the mesh topology and internet data. Without TR-064
the map stays flat (all devices on the gateway).

### On the FRITZ!Box

1. **Home Network → Network → Network Settings:** enable "Allow access for applications" and "Transmit status
   information over UPnP".
2. **System → FRITZ!Box Users:** create a dedicated user for fox_netmap (not the admin with two-factor
   authentication). Rights according to AVM at least "App" or "Phone"; for the experimental port forwardings
   (below) additionally "FRITZ!Box Settings".

### In fox_netmap (Settings → TR-064)

| Field                    | Example                    | Note                                                          |
| ------------------------ | -------------------------- | ------------------------------------------------------------- |
| Main device              | `https://<fritzbox>:49443` | the internet router; without HTTPS `http://<fritzbox>:49000`  |
| Further TR-064 endpoints | `http://<repeater>:49000`  | repeaters: provide the Wi-Fi data of their clients            |
| User / password          | `fox_netmap` / …           | password write-only                                           |
| Disable TLS verification | on for `https://…:49443`   | self-signed certificate; only in your own LAN (WARN per scan) |

- **The HTTPS port is 49443**, not 49000. `https://…:49000` fails with `SSL: WRONG_VERSION_NUMBER`; fox_netmap then
  falls back to HTTP for hosts, WAN and mesh and writes a WARN with a port hint per scan.
- **Changed endpoint or user?** Then the password must be entered again in the same step – a stored password is
  never sent to a changed host. A password entered in the interface takes precedence over `NETZ_FRITZ_PASS`; if
  you change it in the FRITZ!Box, change it here too.
- **Mesh** (`NETZ_FRITZ_MESH`, default on): the box reports which device is attached to which repeater or LAN
  port. Log: `Mesh: X Knoten, Y Repeater, Z Zuordnungen`. Device details also show last/maximum RX/TX rates
  (kbit/s in JSON), RX/TX dBm, band and supported Wi-Fi standard, plus model, manufacturer and firmware of mesh
  nodes. RX/TX and RCPI values are normalized from the child device's perspective, independent of node order. A
  successful fetch replaces old mesh values even with `{}`; a failed or disabled fetch retains the last values.
  `current_channel_info.primary_freq` (kHz) takes precedence over the interface name; `phymodes` describe
  supported capabilities, not necessarily the negotiated connection. Uplink candidates to the current parent node are ranked by active state,
  LAN and the lower maximum RX/TX rate, capped at 32. `GET /api/device/{mac}` returns them as the object `mesh`
  plus the fetch time as `mesh_updated_at`; the `/api/devices` list omits both fields to keep responses small. Only a
  successful fetch updates `mesh_updated_at`; a failed or disabled fetch retains values and timestamp. During upgrade,
  existing values are dated once from `last_seen` (fallback `first_seen`). Regardless of device status, the RX/TX field
  says “Last mesh rate” (including the uplink list); “Maximum mesh rate” and “Mesh data timestamp” remain.
- **Placeholder names:** the box calls nameless devices `PC-<IP>` or `PC-<MAC>`. fox_netmap then prefers the DNS
  or mDNS name; a placeholder never replaces another one. A name set in the box (Home Network → Network) is the
  lasting fix. Rules: [Operations §8](05-betrieb.md#8-status--und-namensregeln-beim-scan-w19).

### IPv6 on the connection (W30)

- **IPv6 WAN address:** `X_AVM-DE_AppSetup` → `GetAppRemoteInfo` (`/upnp/control/x_appsetup`, right "App"). Only
  `NewExternalIPv6Address` is used; DynDNS domain and MyFRITZ name from the same response (and from the
  FRITZ!Box services, Kai 2026-12-12) are discarded.
- **IPv6 status:** `GetInfo` of the same WAN service that provides the IPv4 connection (with DSL/PPPoE
  `WANPPPConnection`; `WANIPConnection` is often the IPTV connection there), fields `X_AVM-DE_IPv6ConnectionStatus`
  and `X_AVM-DE_IPv6Uptime`. AVM added them in December 2025; older FRITZ!OS versions do not provide them, then the
  row stays empty. `GetInfo` also contains the **PPPoE user name** (access ID) and DNS servers – none of this is
  used, stored or logged (test `tests/test_w30_ipv6_wan.py`).
- Both appear in the internet panel as "IPv6 (WAN)". The delegated prefix and the IPv6 firewall status are only
  available from AVM via the UPnP IGD service (HTTP 49000, without sign-in); fox_netmap deliberately does not use it.

### Experimental: port forwardings from the web interface

TR-064 only knows UPnP forwardings. With **Settings → Experimental** (`NETZ_FRITZ_WEB_PORTFORWARDS`, default off)
fox_netmap signs in to the web interface of the internet router once per scan (PBKDF2 method,
`login_sid.lua?version=2`), reads _Internet → Permit Access → Port Sharing_ and signs out immediately.

- Not an official AVM interface – may stop working after a FRITZ!OS update (then one WARN per scan, the rest of
  the scan continues).
- Encrypted only with `https://…:49443` as main device; with `http://` a WARN per scan.
- If the box is locked after failed attempts, fox_netmap does not attempt to sign in (that would extend the lock).
- Only device, forwarding name, protocol, ports and the warning flags _exposed host_ and _IPv6 prefix open_ are
  stored. Details: [Security concept §2.20](03-sicherheit.md#220-fritzbox-weboberfläche-portfreigaben-lesen-experimentell-default-aus).

---

## 7. Connecting Proxmox VE

fox_netmap reads nodes, VMs and containers (MAC, IP, status) and attaches them to the Proxmox host. Containers
appear in the category `Container`, VMs as `Server/NAS`. SDN networks are used as additional scan networks.

**Create a read-only token:**

1. **Datacenter → Permissions → Roles → Create:** role `fox_netmap` with `VM.Audit` and `Sys.Audit`. With SDN
   additionally `SDN.Audit`. For IPs from the QEMU guest agent `VM.GuestAgent.Audit` (PVE 9); on PVE 8 the
   privilege is called `VM.Monitor` and is not purely read-only – without it the other sources remain (see below).
2. **Datacenter → Permissions → API Tokens → Add:** user `root@pam`, token ID `fox_netmap`, **keep privilege
   separation enabled**. The secret is shown only once.
3. **Datacenter → Permissions → Add → API Token Permission:** path `/`, token `root@pam!fox_netmap`, role
   `fox_netmap`.
4. In fox_netmap (Settings → Proxmox VE): URL `https://<pve-ip>:8006`, user `root@pam`, token ID
   `root@pam!fox_netmap`, paste the secret, enable. With a self-signed certificate "disable TLS verification"
   (only in your own LAN).

Instead of `root@pam` you can use a dedicated user (e.g. `monitor@pve`). With privilege separation the token may
only do what user **and** token may do together – then also assign the role to the user as **User Permission**
on `/`.

**Cross-check** from the Docker host (single quotes because of `!`):

```bash
curl -sk -o /dev/null -w '%{http_code}\n' \
  -H 'Authorization: PVEAPIToken=root@pam!fox_netmap=<secret>' \
  https://<pve-ip>:8006/api2/json/nodes      # 200 = token OK
```

HTTP 401 = wrong token ID or secret, or token deleted. HTTP 403 or "0 nodes" = signed in, but the role is
missing (step 3 as _API Token Permission_). In the log: `Proxmox VE: <url> erreichbar, N Knoten` and
`Proxmox VE: N VMs/CTs erkannt`.

**Where a guest's IP comes from** (first hit wins, IPv4 only):

| Source                                  | applies to                    | Requirement                                                                                                |
| --------------------------------------- | ----------------------------- | ---------------------------------------------------------------------------------------------------------- |
| static IP in the network card (`net0`)  | containers                    | `VM.Audit`                                                                                                 |
| QEMU guest agent                        | running VMs                   | agent installed in the guest, VM option "QEMU Guest Agent" on, `VM.GuestAgent.Audit` (PVE 8: `VM.Monitor`) |
| interfaces of the container             | running containers, e.g. DHCP | `VM.Audit`, recent PVE 8 or PVE 9                                                                          |
| static IP from cloud-init (`ipconfigN`) | VMs                           | `VM.Audit`                                                                                                 |
| PVE IPAM                                | SDN networks with DHCP        | `SDN.Audit`, PVE 8.1 or later                                                                              |
| ARP table of the fox_netmap server      | all                           | guest in the same network as the server                                                                    |

From the agent, the address of the card whose MAC is in the VM configuration comes first, not that of a Docker
bridge inside the guest. If a running guest has no IP, the device details state the reason (option off, agent does
not respond, right missing, no IPv4 address). Check on the node: `qm config <vmid> | grep agent` and
`qm agent <vmid> ping`. Guests in networks the server cannot reach get an IP but no port scan.

---

## 8. Connecting Docker hosts

Containers on Docker hosts are read via the Docker Engine API (`/version`, `/containers/json`, `/networks`) and
shown indented below their host. The integration has **no field in the interface** (environment variable, Runtipi
install form or API) and is **off** by default, because the Engine API is root-equivalent.

| Variable                   | Default | Meaning                                                                   |
| -------------------------- | ------- | ------------------------------------------------------------------------- |
| `NETZ_DOCKER_ENABLED`      | off     | enable the Docker scan                                                    |
| `NETZ_DOCKER_HOSTS`        | empty   | hosts, e.g. `192.0.2.10,192.0.2.11` (first 2376/TLS, then 2375/HTTP)      |
| `NETZ_DOCKER_TOKEN`        | empty   | bearer token if a proxy sits in front (secret)                            |
| `NETZ_DOCKER_INSECURE_TLS` | off     | accept self-signed certificates (only in your own LAN)                    |
| `NETZ_DOCKER_BRIDGE_SCAN`  | off     | without API: scan existing local bridges (`docker0`, `br-…`) via ARP/ping |

The Docker socket is **never** mounted. Recommendation: do not expose the Engine API openly on the LAN, only via
TLS with client certificate or through a socket proxy that allows read-only endpoints only.

---

## 9. Switches via SNMP

Managed switches provide their MAC table (CAM) and LLDP neighbours via SNMP v2c – this shows which device is
attached to which switch.

- Settings → SNMP: enable, enter switch addresses, set the **community**. There is no default; without a
  community fox_netmap queries nothing (log: `SNMP übersprungen: keine Community gesetzt`).
- Port 161/udp must be reachable from the scanner host; grant read-only access on the switch.
- Simple "easy smart" switches without SNMP stay invisible; manual assignment in the device details helps. If
  several devices are on one FRITZ!Box port and exactly one of them is a switch, fox_netmap assigns the others to
  that switch.

---

## 10. Names, vendors and categories

**Names:** TR-064 name, otherwise DNS PTR, otherwise mDNS (`NETZ_MDNS_ENABLED`, default on; a single query on the
local segment, also DNS-SD services). Placeholders: see [section 6](#6-connecting-the-fritzbox-tr-064).

**Vendors:** from the built-in OUI list. Optionally `NETZ_OUI_ONLINE_ENABLED` (default off) – then MAC prefixes of
unknown devices are sent to `NETZ_OUI_ONLINE_URL` (default `https://api.macvendors.com`), at most
`NETZ_OUI_ONLINE_MAX` (10) per scan; results are cached. **This transfers data to a third party**
([Privacy §5](04-datenschutz.md#5-wann-verlassen-daten-das-lokale-netz)).

**Categories** are determined from scored signals; the highest total wins:

| Signal                          | Points |
| ------------------------------- | ------ |
| default gateway                 | 100    |
| role in the FRITZ!Box mesh      | 50     |
| mDNS model (e.g. `iPhone14,2`)  | 8      |
| host name (only at word start)  | 6      |
| mDNS service (e.g. `_ipp._tcp`) | 4      |
| vendor according to OUI         | 3      |
| open ports                      | 1–5    |
| private Wi-Fi address           | 1      |

Ambiguous vendors (Apple, Samsung, TP-Link …) do not count. In addition the scanner checks a few unambiguous high
ports (e.g. 62078 iOS, 8009 Google Cast, 1400 Sonos, 8006 Proxmox), except with a custom port list. The device
details show the deciding signal under **Detected via**. A category set by hand always takes precedence.

**Online/offline:** a device is online if it answers ping or a TCP port in the current scan **or** the FRITZ!Box
reports it as active.

**MAC conflicts** (same IP, ARP and TR-064 report different MACs): an inactive box entry loses; otherwise the
scanner asks via `arping` who currently holds the IP. If both answer, the log reports a real IP conflict. Two real
MACs are never merged.

---

## 11. Topology: how "Connected to" is determined

Priority, from high to low:

1. **manual** (device details or multi-assignment in the table)
2. **SNMP** (CAM table and LLDP)
3. **FRITZ!Box mesh**
4. **TR-064** (repeater and hotspot devices)
5. **Wi-Fi** (TR-064 reports the host as a Wi-Fi device)
6. **gateway**

VMs and containers are attached to their Proxmox or Docker host. Connection type (`lan`/`wlan`/`plc`) and port
(e.g. `LAN:2`, `AP:5G:0`) are stored as well. fox_netmap rejects assignments that would create a loop.

---

## 12. Alarms and automatic export

**Alarms** for new devices (Settings → Alarms): webhook (`NETZ_NOTIFY_WEBHOOK`), Gotify (`NETZ_NOTIFY_GOTIFY` +
token) and ntfy (`NETZ_NOTIFY_NTFY` + optional token). Only `http(s)://` targets; tokens are write-only. Devices
in `NETZ_ALARM_WHITELIST` (MACs or IPs) and VPN devices trigger no alarm. Alarm services outside your own network
mean a data transfer (device name, IP, MAC).

**Auto export** (Settings → Exports, sites & VPN): `NETZ_AUTO_EXPORT` writes JSON and CSV to
`./data/<NETZ_AUTO_EXPORT_DIR>` (default `exports`) every `NETZ_AUTO_EXPORT_INTERVAL_HOURS` hours (24; 0 = after
every scan). fox_netmap does not clean up older files.

---

## 13. Embedding

For a read-only map in a wiki or dashboard:

1. Settings → **Embed token** → create a token, optionally with expiry (hours) and a filter by subnets or
   categories. The token is shown **only once**; only a hash is stored.
2. Embed:
   ```html
   <iframe
     src="https://<server>/embed?token=<token>&lang=en&theme=light"
     width="100%"
     height="600"
     style="border:0"
   ></iframe>
   ```
3. Set `NETZ_EMBED_ANCESTORS` to the embedding site, e.g. `https://wiki.example.org` (default `*` allows any
   site). Otherwise the browser blocks the iframe via CSP.

With a token only device list, device details, exports, meta (without router details), sites and scan status
are readable – no settings, no changes.

---

## 14. Operations: update, backup, monitoring

| Task       | In short                                                                                 | Details                                                     |
| ---------- | ---------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| Update     | raise the image tag, `docker compose pull && docker compose up -d`                       | [Operations §3](05-betrieb.md#3-upgrade)                    |
| Backup     | stop the scanner and copy `./data`, or online backup via the SQLite API                  | [Operations §2](05-betrieb.md#2-backup-wal-sicher)          |
| Rollback   | pin the old tag; after a schema change restore the backup                                | [Operations §4](05-betrieb.md#4-rollback)                   |
| Monitoring | `docker compose ps` (healthy), `/api/health`; `unhealthy` after 3 scan failures in a row | [Operations §5](05-betrieb.md#5-monitoring-und-healthcheck) |

- Database migrations run automatically on start.
- **File permissions:** everything in `./data` belongs to UID 10001 with mode `0600`. Read it on the host with
  `sudo` or add your user to a group with GID 10001.
- **SQLite journal:** WAL; on `disk I/O error` (bind mount via NAS or Docker Desktop) automatic fallback to
  `delete`. Force it with `NETZ_SQLITE_JOURNAL=wal|delete|auto`. The scanner only starts once the web
  interface is healthy (`depends_on`, since 2.8.1).
- **Log level:** Settings → General (`info` or `debug`). `debug` shows more scanner details, e.g. TR-064
  fallbacks.
- Backups contain personal data (MACs, names, presence times) – protect them like the original.

---

## 15. Troubleshooting

The log is the first place to look: **Log** in the interface (filter WARN/ERROR) or
`docker compose logs -f netmap-scanner`. Log messages are in German. Every scan starts with
`Scan gestartet (Subnetze: …)` and ends with `Scan fertig in N s: X Geraete gesehen, Y neu`.

| Symptom / log line                                     | Cause and fix                                                                                                                                                                                                                |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Map empty, scan finds nothing                          | check `NETZ_SUBNETS`; does `netmap-scanner` run with `network_mode: host`? Under Docker Desktop the scanner does not see the LAN.                                                                                            |
| TR-064 `HTTP 401` despite correct password             | the box locks the user after failed attempts: sign in once as that user in the web interface or wait a few minutes (System → Events).                                                                                        |
| TR-064 `HTTP 401` permanently                          | right "App"/"Phone" missing or the switches "Allow access for applications" / "status information over UPnP" off ([section 6](#6-connecting-the-fritzbox-tr-064)).                                                           |
| `SSL: WRONG_VERSION_NUMBER`                            | HTTPS on port 49000 – correct is `https://…:49443`.                                                                                                                                                                          |
| `TR-064: NETZ_TR064_INSECURE_TLS=1 …` per scan         | notice, not an error: certificate check deliberately off.                                                                                                                                                                    |
| Settings do not save, password field marked            | TR-064 endpoint or user changed – enter the password again in the same step.                                                                                                                                                 |
| Wi-Fi values missing for devices on a repeater         | add the repeater as a "further TR-064 endpoint".                                                                                                                                                                             |
| Everything hangs directly off the router               | no mesh (switches, rights) or unmanaged switches – set up SNMP or assign manually.                                                                                                                                           |
| `SNMP übersprungen: keine Community gesetzt`           | set the community in Settings → SNMP.                                                                                                                                                                                        |
| Proxmox `HTTP 401` / `403` / 0 nodes                   | see [section 7](#7-connecting-proxmox-ve), cross-check with curl.                                                                                                                                                            |
| Port forwardings (experimental) missing, WARN per scan | right "FRITZ!Box Settings" missing, box locked or FRITZ!OS format changed; the WARN text names the cause.                                                                                                                    |
| Devices in the VPN/remote network missing              | add the network to `NETZ_SUBNETS`; ping blocked → TCP probe applies automatically, but it must be routed.                                                                                                                    |
| `ip route nicht ausführbar` (FileNotFoundError)        | PATH without `sbin` (e.g. inherited from Runtipi); fixed since v1.9.2. With an older image: update.                                                                                                                          |
| `database is locked` / "Schreibprobe uebersprungen"    | Up to 2.8.0 the scanner kept the database locked too long (start aborted, saving failed) – fixed in 2.8.1. The WARN at start is harmless. If it still occurs: another process on `netmap.db` (backup tool, second instance)? |
| `disk I/O error`                                       | network/desktop bind mount; the journal falls back to `delete` automatically, otherwise `NETZ_SQLITE_JOURNAL=delete`.                                                                                                        |
| Container `unhealthy`                                  | 3 scan failures in a row – `GET /api/scan/status` shows `last_error`.                                                                                                                                                        |
| Embed iframe stays empty                               | embedding site missing in `NETZ_EMBED_ANCESTORS`; then `docker compose up -d`.                                                                                                                                               |
| Duplicate devices                                      | private Wi-Fi addresses of clients; delete old entries or rely on retention.                                                                                                                                                 |

If you get stuck, download the log with **Log file**, check it for real addresses and names and report it with
the version (`GET /api/meta` or the header) as an [issue](https://github.com/KaiDeWitzka/fox_netmap/issues).
Please do not report security vulnerabilities publicly, but as described in [SECURITY.md](../SECURITY.md).

---

## 16. REST API

All paths except `/api/health`, `/api/categories` and `/api/login` need a session (cookie after
`POST /api/login`). Those marked "token" also work with an embed token (`?token=`). There is deliberately no
OpenAPI interface.

| Endpoint                                                                              | Purpose                                                     |
| ------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| `GET /api/health`                                                                     | `{"status":"ok"}`, public                                   |
| `POST /api/login` · `POST /api/logout` · `GET /api/me`                                | session                                                     |
| `GET /api/devices?q=&category=&status=&subnet=&site=`                                 | device list (token)                                         |
| `GET /api/device/{mac}` · `PATCH` · `DELETE`                                          | details (token) / category, note, room, assignment / delete |
| `POST /api/devices/connect`                                                           | multi-assignment `{"macs":[…],"connected_to":"<mac>"}`      |
| `POST /api/scan` · `POST /api/scan/cancel` · `GET /api/scan/status`                   | start / cancel scan / status (token)                        |
| `GET /api/settings` · `PATCH /api/settings`                                           | settings (without secrets) / change                         |
| `GET /api/tokens` · `POST /api/tokens` · `DELETE /api/tokens/{id}`                    | embed tokens                                                |
| `GET /api/export/json` · `GET /api/export/csv?sep=semicolon` · `POST /api/export/pdf` | exports (token)                                             |
| `GET /api/logs?lines=200&level=WARNING` · `GET /api/logs/download`                    | log                                                         |
| `GET /api/meta` · `GET /api/sites` · `GET /api/rooms`                                 | version, gateway, WAN, router details / sites / rooms       |
| `GET /api/categories` · `POST /api/layout/reset`                                      | categories / clear stored map positions                     |

The manual JSON download sets `Content-Disposition` to `attachment; filename="YYYY-MM-DD_HH-MM-SS_netmap.json"`
with the current UTC timestamp. The JSON payload is unchanged.

---

## 17. Security and privacy in operation

Short list for operation; reasoning in the [security concept](03-sicherheit.md) and the
[privacy notice](04-datenschutz.md):

- Keep the login enabled, use a strong `NETZ_AUTH_PASS`, access from outside only via HTTPS proxy or VPN.
- Restrict `NETZ_EMBED_ANCESTORS` to your own domains; create embed tokens with expiry and filters.
- Use dedicated credentials with minimal rights for every integration (FRITZ!Box user, PVE token with privilege
  separation, SNMP read-only, Docker API not exposed).
- Disable TLS verification only where self-signed certificates force it, and only in your own LAN.
- Enable online vendor lookup and external alarm services only deliberately – both transfer device data to third
  parties.
- Secrets are stored in plain text in `netmap.db`, protected by file mode `0600`: protect `./data` and backups
  accordingly.
- fox_netmap processes personal data (who is on the network when). Inform housemates or users, keep retention
  short; individual devices can be deleted with their history.
- Update images regularly; Trivy report and SBOM are attached to every release.

## 18. Connect a Kubernetes cluster (W40)

fox_netmap can query a Kubernetes cluster **read-only** (backlog #112 #15). Pods appear as devices
(category "Container", synthetic MAC `k8s:<namespace>/<pod>`) and are sorted as sub-rows under their
node (W41). In the UI pods are read-only (W42), do not trigger new-device alerts (W43), and finished
pods (`Succeeded`/`Failed`) are skipped (W44).

- **Mount the kubeconfig:** place the file into the container via a volume (e.g. `./k8s:/config:ro`) and
  set `NETZ_K8S_KUBECONFIG=/config/config`; `NETZ_K8S_ENABLED=1` enables the stage. If a directory is
  given, `config`/`kubeconfig`/`*.yaml` inside it are tried automatically. `NETZ_K8S_CONTEXT` optionally
  selects a different context of the kubeconfig.
- **ServiceAccount with read rights:** ServiceAccount plus ClusterRole and binding with `get`, `list`,
  `watch` exclusively on `nodes`, `pods`, `services` (core apiGroup); put the token from the matching
  secret into the kubeconfig. Only `GET /api/v1/nodes`, `GET /api/v1/pods` and `GET /api/v1/services`
  are queried – no write access, no other resources.
- **Authentication:** bearer token only; client certificates are not supported (W45). If a token is
  missing, the scan warns once clearly instead of later reporting "token invalid". HTTP 401 means the
  token is invalid/expired, HTTP 403 means missing rights (ClusterRole/binding).
- **TLS:** by default the cluster certificate is verified against the CA from the kubeconfig
  (`certificate-authority-data` or `certificate-authority`; relative paths resolve against the
  kubeconfig directory, W44). `NETZ_K8S_INSECURE_TLS=1` disables verification (WARN during the scan,
  only in your own LAN – MITM risk). The operator's CA file is only read, never modified or deleted (W44).
- **Robustness (W44):** a broken kubeconfig (missing CA file, invalid base64, CA data without PEM, file
  without UTF-8) does not abort the network scan – the stage reports the problem via WARN and returns
  empty.
- **Privacy (W43/W44):** no DNS AAAA record is queried for pod names; pods do not trigger push
  notifications, so pod names do not go to webhook/Gotify/ntfy.
