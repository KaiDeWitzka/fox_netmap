# fox_netmap – User manual

> Sprachen / Languages : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

This manual explains how to **use** fox_netmap. Installation, connecting the FRITZ!Box, Proxmox and others,
updates and troubleshooting for administrators are covered in the
[technician manual](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md).
You can also open this manual inside the app: **Help** button (book icon) at the top right.

All images show an invented example network.

**Contents**

1. [What fox_netmap shows](#1-what-fox_netmap-shows)
2. [Signing in and first overview](#2-signing-in-and-first-overview)
3. [Reading the map](#3-reading-the-map)
4. [Working with the map](#4-working-with-the-map)
5. [Viewing and editing a device](#5-viewing-and-editing-a-device)
6. [The table](#6-the-table)
7. [Search and filters](#7-search-and-filters)
8. [Internet connection and port forwards](#8-internet-connection-and-port-forwards)
9. [Scanning](#9-scanning)
10. [Export and print](#10-export-and-print)
11. [The log](#11-the-log)
12. [Settings and personal view](#12-settings-and-personal-view)
13. [Frequently asked questions](#13-frequently-asked-questions)
14. [Keyboard use and accessibility](#14-keyboard-use-and-accessibility)
15. [Glossary](#15-glossary)

---

## 1. What fox_netmap shows

fox_netmap is a map of your home network. The app regularly looks for devices – router, repeaters, switches,
computers, phones, TVs, printers, smart-home devices, virtual machines and containers – and shows **what is
on the network, how it is connected and whether it is reachable right now**.

![Map of the example network: internet at the top, below it the router, two repeaters and a switch with the connected devices; legend at the bottom left](img/karte.webp)

For example, you can:

- see at a glance which devices are online and which one is new,
- find out which repeater or switch a device is attached to,
- see which services (open ports) a device offers and what the router exposes to the internet,
- add a room and a note to devices and share the list as a file or PDF.

fox_netmap **only reads**. It changes nothing on your devices and nothing on your router.

---

## 2. Signing in and first overview

Open the address your administrator gave you (for example `http://<server>:8399`) and sign in with user name
and password. After five wrong attempts fox_netmap blocks sign-in for 15 minutes.

Only one sign-in per user name is active: if you sign in with the same user name on another device or in another
browser, the older session ends and shows the sign-in page again on the next click. A session also expires after 12
hours.

The **header** contains, from left to right:

| Element                 | Purpose                                                     |
| ----------------------- | ----------------------------------------------------------- |
| Logo and version number | shows which version is running                              |
| **Map · Table · Log**   | switches the view                                           |
| Search field            | searches name, IP, MAC, vendor or note                      |
| Scan line               | time of the last and the next scan                          |
| **Scan now**            | starts a scan immediately (while scanning: **Cancel scan**) |
| **Export**              | JSON, CSV, PDF (portrait or landscape) and print            |
| Gear                    | opens the settings                                          |
| Book icon               | opens this manual                                           |
| **Account**             | light/dark, language, sign out                              |

Below it is the **filter bar** (category, status, site, **Online only**). Next to it you see how many devices
the current selection contains, for example "19 devices · 18 online · 1 offline".

Click a device to open the **side panel** on the right with the tabs **Details** and **Settings**. **Esc** or
the × closes it again.

---

## 3. Reading the map

The map shows every device as a circle with a **category icon** and two lines of text: the name on top,
`IP · category` below. Long names are shortened with "…"; the full name appears when you hover over it. The
**legend** at the bottom left explains all icons and lines – click "Legend" to open or close it.

| You see                                        | Meaning                                                                                 |
| ---------------------------------------------- | --------------------------------------------------------------------------------------- |
| Circle with globe at the very top              | **Internet**, with your public address below it (`WAN …`)                               |
| Circle with a strong ring in the accent colour | **Gateway** – the router that connects you to the internet                              |
| Circle with a light border                     | repeater or access point                                                                |
| Faded circle with dashed border, "offline"     | device is not reachable right now                                                       |
| Solid line                                     | cable connection (LAN)                                                                  |
| Dashed line                                    | Wi-Fi connection                                                                        |
| Dotted line                                    | powerline connection (over the mains wiring)                                            |
| Very faint line                                | connection between two sites (for example via VPN)                                      |
| `(+5)` next to the name                        | 5 hidden devices are attached to this device (see [section 4](#4-working-with-the-map)) |
| "VPN" badge                                    | the device is connected via VPN                                                         |

The lines show **what a device is attached to**: the router, a repeater, a switch or – for virtual machines
and containers – the server they run on. Where fox_netmap got this from is shown in the device details under
"Connected to" (see [section 5](#5-viewing-and-editing-a-device)).

When you are zoomed far out, the map only labels the important nodes (router, switches, gateway, internet).
Zoom in to see all labels.

![The same map in the dark theme](img/karte-dunkel.webp)

---

## 4. Working with the map

- **Pan and zoom:** drag the background with the mouse; mouse wheel or two-finger gesture to zoom.
- **Click a device:** the device and its direct connections are highlighted, everything else fades, and the
  details open on the right. A click on the background or **Esc** undoes this.
- **Move a device:** drag a node to another place. The position is saved.
- **Choose a layout** (toolbar at the bottom left):
  - **auto** (default) arranges a tree: internet on top, then router, repeaters and switches, then the end
    devices. If you moved devices by hand, "auto" uses your positions.
  - **Hierarchical** always arranges a tree.
  - **Force**, **Concentric**, **Circle**, **Grid** arrange freely, in rings, in a circle or in a grid.
  - In "auto" and "Hierarchical" the lines run in steps with rounded corners, in the other layouts straight.
  - The **Layout** button (with arrow icon) clears all manual positions and arranges again.
- **Group by subnet:** draws a frame around the devices of each network range, labelled with network, site and
  count. With more than 25 devices this is switched on automatically at first.
- **Hide no-IP** (on by default): devices for which only a name but no IP address is known do
  not appear on the map. The table always shows them.
- **Hide attached devices:** for a router, switch or repeater the details offer the button **Hide children**.
  This makes the map tidier; the node then shows `(+N)`. **Show children** brings them back.

Your browser remembers all of these settings.

---

## 5. Viewing and editing a device

![Device details of the server "pve": status, network, device, time, open ports, forwardings in the router and edit](img/geraet.webp)

A click on a device – on the map or in the table – opens the **details**:

- **Header:** name, status (online/offline) and category. Below it, **Detected via** explains why fox_netmap
  assigned this category (for example "open port 8006").
- **Network:** IP and IPv6 address, MAC address, network range, connection type (for example `LAN · LAN 2` or
  `WLAN · 5 GHz`), **Connected to** and whether the device is connected via VPN.
- **No IP?** If a virtual machine or container is running on Proxmox but fox_netmap cannot learn its IP address,
  the **IP** field states the reason, for example "the QEMU guest agent does not respond". This is fixed in Proxmox
  or inside the virtual machine itself.
- **IPv6:** the device's stable IPv6 addresses, each with its kind: **global** (addressable from the internet)
  or **local (ULA)** (home network only). Many devices also change **temporary addresses** daily; these are
  only counted ("+2 temporary address(es)") and not stored.
- **Wi-Fi:** for Wi-Fi devices also band, signal quality in percent, speed and whether it is in the guest
  network – if the router provides these values.
- **Mesh details:** when provided by the FRITZ!Box, the panel shows last and maximum RX/TX rates, signal
  values in dBm, Wi-Fi band and supported standard, plus model, manufacturer and firmware of mesh nodes. For
  repeaters, connections to the current parent node are listed by active state, LAN and maximum rate. The standard derived from
  `phymodes` describes supported capability, not necessarily the negotiated connection. Regardless of device status, the RX/TX rate is labeled “Last mesh rate” (including the uplink list);
  “Maximum mesh rate” and the stored mesh data timestamp remain visible.
- **Device:** name, vendor, site, room, source (where fox_netmap knows the device from) and note.
- **Time:** when the device was seen first and last.
- **Open ports (local):** services the device offers on the home network, for example `22 ssh`. If a device
  offers a web interface, its name in the table and in the details is a link (`http`/`https`).
- **Open ports (IPv6 global):** services the device offers on its global IPv6 address – checked from the home
  network. If a port is forwarded in the router via IPv6, "forwarded in the router" is shown next to it; these
  services are reachable from the internet. If the IPv6 firewall is open for the device (exposed host or
  prefix), a red note says that **all** IPv6 ports shown are reachable. Under **Forwardings in the router** each
  IPv6 forwarding shows whether the service answers via IPv6. By default the check runs every 6 hours and immediately when the device gets a new address or an IPv6
  forwarding changes; "last checked" shows when.
- **Forwardings in the router:** services of this device that the router forwards to the internet (see
  [section 8](#8-internet-connection-and-port-forwards)).
- **Connected devices:** for a router, switch, repeater or server the devices attached to it – as links.
- **History** and **Events:** when the device went online/offline, was new or its ports changed.

**Edit** (at the bottom of the details):

- Set the **category** by hand. A category you set takes precedence over automatic detection.
- Enter a **note** and a **room** (for example "Ground floor living room", at most 64 characters) and **Save**.
  The room appears in the table and in the export, not on the map. A scan does not overwrite it.
- **Connected to:** if the assignment is wrong, choose the correct device and press **Set**. **auto** hands
  the assignment back to fox_netmap. Your choice takes precedence over everything fox_netmap finds itself.
- **Delete** removes the device with its history, ports and events (after confirmation). If it is still
  on the network, it reappears with the next scan – useful for old devices that are long gone.

---

## 6. The table

![Table view with host name, IP, MAC, category, status, connected to, source and last seen](img/tabelle.webp)

The **table** lists all devices, including those without an IP address. A click on a row opens the details.

- **Columns:** visible by default are host name (with icon and vendor below), IP, MAC, category, status,
  connected to, source and last seen. The **Columns** menu shows or hides IPv6, vendor, subnet, site, room,
  ports and note; **Restore default** resets the selection.
- **Sort:** click the column header (click again to reverse).
- **Order and width:** drag a column header to move the column; drag the divider between two headers to change
  the width. Your browser remembers both.
- **Edit mode:** **Edit** button at the top left. You can then change **category**, **note** and **room**
  directly in the table; every change is saved immediately. Note and room are always shown in this mode.
- **Assign several devices:** tick the rows (the tick box in the header selects all), choose the router,
  switch or repeater under **Connected to** at the top and press **Set**. The change applies to all ticked
  devices or – if it would create a loop – to none.
- **Containers and virtual machines** are indented (↳) directly below the server they run on, across several
  levels.
- Devices whose MAC address is unknown (for example via VPN) show "–" as MAC.

---

## 7. Search and filters

- **Search:** type into the search field; map and table immediately show only matching devices. The search
  covers name, IP, MAC, vendor and note.
- **Category, status, site:** drop-down lists in the filter bar; they can be combined.
- **Online only:** hides all devices that are not reachable right now. Your browser remembers the choice.

Filters and search apply equally to the map, the table and the export.

---

## 8. Internet connection and port forwards

![Details of the internet node: router data, WAN status, sync rates, open ports and port forwards per device](img/internet.webp)

A click on the **Internet** node shows what the router reports about the connection: vendor, model, firmware,
public address, connection status and speed. If the connection is down, the internet node appears offline.

**IPv6 (WAN)** shows the router's own IPv6 address and the IPv6 status of the connection, **IPv6 prefix (LAN)** the
IPv6 network of the home network. fox_netmap adds this prefix to the scan automatically, even if the provider
changes it.

Below you see **what can be reached from the internet**:

- **Open ports (internet):** forwards that devices registered with the router themselves (UPnP) – with external
  port, protocol and target on the home network.
- **Port forwardings (FRITZ!Box web interface, experimental):** forwards set up by hand in the FRITZ!Box, grouped per device, for
  example `8006/tcp · IPv4 + IPv6 · Proxmox`. Different ports are shown as `external → internal`. This list
  only appears if your administrator switched on the experimental option for it.
- **FRITZ!Box services:** for example MyFRITZ! or remote access to the FRITZ!Box itself.

The same forwards are listed for each device under **Forwardings in the router**. If a device is set as "exposed host"
or its IPv6 firewall is fully open, fox_netmap marks this clearly – then far more than a single service is
reachable from the internet.

> Tip: go through this list now and then. Every forward is an open door; forwards that are no longer needed
> should be removed in the router.

---

## 9. Scanning

fox_netmap scans at a fixed interval (every 15 minutes by default). The header shows when the last scan ran
and when the next one is due.

- **Scan now** starts a scan immediately. Depending on the network a scan takes a few seconds to a few minutes.
- **Cancel scan** stops a running scan; it stops after the current step.
- New devices, devices going offline and changed ports are recorded as **events**. Depending on the setup,
  fox_netmap also sends a push message for new devices.
- Devices that have been offline for a long time (30 days by default) are removed automatically.

- **Kubernetes cluster (optional):** if the cluster scan is enabled in the settings, the cluster's pods
  appear as devices (category "Container") and are sorted under their node. Pods are read-only and do not
  trigger alerts. Setup is described in the
  [technician manual](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md#18-connect-a-kubernetes-cluster-w40).

---

## 10. Export and print

The **Export** menu in the header offers:

- **JSON** – all devices with all details, for further processing. The download is named
  `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC).
- **CSV** – table for Excel or LibreOffice (semicolon separated).
- **PDF** – map image plus device table as a PDF file; next to it you choose **portrait** or **landscape**.
- **Print** – print-optimised view via the browser's print dialog (also "Save as PDF" there).

The export contains the devices that your current search and filters show.

---

## 11. The log

![Log view with toolbar and the messages of a scan](img/log.webp)

The **Log** view shows what fox_netmap did during each scan – useful if a device is missing or a router does
not respond. Messages are coloured by level (INFO, WARN, ERROR) and can be filtered by it. With
**auto-refresh** the view updates every five seconds; **Log file** downloads the complete file, for example to
send it to your administrator.

---

## 12. Settings and personal view

**Account menu:**

- **Light/dark** switches the theme. When the page is loaded again, the default theme from Settings → General
  applies again.
- **Language:** Deutsch, English, Français, Español, Italiano, Português. The choice is also saved as the default
  language for all users.

Your browser remembers filters, layout, column selection and the legend – on another device you see the
default view.

**For all users** (gear → **Settings** tab):

![Settings with navigation on the left and the groups General and Scan](img/einstellungen.webp)

Choose the group on the left; the fields are on the right. Changes apply from the next scan, without a restart.
Input is checked immediately; invalid values (for example a mistyped network) are marked and not saved.

| Group                | What you set there                                                                                             |
| -------------------- | -------------------------------------------------------------------------------------------------------------- |
| General              | default theme and language, log verbosity                                                                      |
| Scan                 | network ranges, scan interval, checked ports, retention, names via mDNS, ports via IPv6, automatic IPv6 prefix |
| TR-064 (FRITZ!Box)   | access to the FRITZ!Box and repeaters                                                                          |
| SNMP                 | querying managed switches                                                                                      |
| Proxmox VE           | virtual machines and containers from Proxmox                                                                   |
| Alarms               | push messages for new devices, exception list                                                                  |
| Exports, sites & VPN | automatic export, names for network ranges, VPN addresses                                                      |
| OUI (vendor)         | online lookup of unknown vendors (off by default)                                                              |
| Experimental         | read port forwards from the FRITZ!Box interface (off by default)                                               |
| Embed token          | enables a read-only view for embedding in other pages                                                          |

The integrations (FRITZ!Box, Proxmox, SNMP, alarms, embedding) are usually set up by your administrator;
step-by-step instructions are in the
[technician manual](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md).
Passwords and keys are never shown again after saving; an empty field leaves them unchanged.

---

## 13. Frequently asked questions

**A device is missing.**
Is it switched on and on the same network? Many devices sleep and only answer after a while. Start **Scan
now** and check search and filters (is **Online only** on?). If the device is in another network range, that
range must be entered in the settings under **Scan**.

**A device shows no IPv6 address, only "temporary addresses".**
The device uses random addresses. fox_netmap only shows such an address as stable once it has existed for more
than a week – temporary addresses are valid for at most seven days. Addresses derived from the hardware address
or listed in the name service appear immediately.

**A device is called `PC-192-168-178-23` or `PC-AA-00-00-00-00-47`.**
That is a FRITZ!Box placeholder: the device did not send a name when it connected. fox_netmap replaces it
automatically as soon as it finds a real name. The easiest way is to give the device a name in the FRITZ!Box
under **Home Network → Network**; it appears here after the next scan.

**A device is offline although it is running.**
Some devices do not answer the search (for example in power-saving mode). If the router reports it as active
or it answers on one of the checked services, it counts as online. If it stays offline, look at the **Log**.

**A device appears twice.**
Usually its MAC address changed, for example through the "private Wi-Fi address" of phones. Delete the outdated
entry in the details (**Delete**). On the phone, a fixed address for your home Wi-Fi helps.

**A device is attached to the wrong node.**
In the details choose the correct device under **Connected to** and press **Set**. For several devices you can
do this in one step in the table.

**The map is cluttered.**
Switch on **Group by subnet**, hide the **children** of large switches or choose the **Hierarchical** or **Grid**
layout.

**"Too many failed attempts" when signing in.**
Wait 15 minutes and try again.

**The help does not open / an image is missing.**
Reload the page. If that does not help, contact your administrator.

---

## 14. Keyboard use and accessibility

- **Tab** and **Shift+Tab** move the focus through header, filters, map and table; the focus is clearly
  visible.
- **Enter** opens menus and buttons; **Esc** closes menus, the side panel and the help and clears the
  highlight on the map.
- In the table, **Enter** or **Space** on a row opens the details. On a column header **Enter** sorts;
  **Alt+Left/Right arrow** moves the column.
- Everything the map shows is also available in the table and the details – there completely as text.
- Status and category are never shown by colour alone but also by icon and text ("offline"). Both themes meet
  the contrast requirements of WCAG 2.1 AA.
- If "reduce motion" is set in the operating system, fox_netmap does without animations.
- Screen readers announce changes of the scan status and confirmations (for example after assigning several
  devices).

If something is missing or hard to use, please report it to your administrator or as an
[issue in the project](https://github.com/KaiDeWitzka/fox_netmap/issues).

---

## 15. Glossary

| Term              | Explanation                                                                                            |
| ----------------- | ------------------------------------------------------------------------------------------------------ |
| Gateway           | the router that connects your network to the internet                                                  |
| IP address        | address of a device on the network, for example `10.0.0.30`                                            |
| MAC address       | fixed identifier of a device's network interface, for example `aa:00:00:00:00:07`                      |
| Subnet            | a network range, for example `10.0.0.0/24` (all addresses from `10.0.0.0` to `10.0.0.255`)             |
| Site              | name for a network range, for example "Home" or "Holiday flat"                                         |
| Port              | number of a service on a device, for example 443 for an encrypted web interface                        |
| Port forward      | rule in the router that makes a service reachable from the internet                                    |
| Exposed host      | router setting that opens **all** ports of a device to the internet                                    |
| Repeater / mesh   | devices that extend Wi-Fi; in a mesh, router and repeaters work together as one network                |
| ULA               | local IPv6 address (starts with `fd`), valid only in the home network, not reachable from the internet |
| Temporary address | IPv6 address a device changes regularly to protect privacy (valid for at most 7 days)                  |
| VPN               | encrypted tunnel through which a device reaches the home network from outside                          |
| Container / VM    | programs or whole computers running virtually on a server                                              |
| Vendor (OUI)      | device manufacturer derived from the first digits of the MAC address                                   |
| Embed             | read-only view of the map that can be included in other pages (for example a wiki)                     |
