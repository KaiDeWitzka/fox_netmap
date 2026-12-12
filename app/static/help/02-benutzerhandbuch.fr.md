# fox_netmap — Manuel utilisateur

novembre 2026 · version de l'app : `app/__init__.py` ou `/api/meta`

> Langues : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

fox_netmap est une carte réseau interactive et consultable pour votre réseau domestique :
jusqu'à ~200 appareils sur plusieurs sous-réseaux/VLAN, avec la topologie (« connecté à »),
les ports ouverts, l'historique, des alarmes et des exports (JSON/CSV/impression PDF).
Les données sont persistantes en SQLite ; les scans sont cycliques ou manuels.

> Les images de carte `docs/screenshots/01-karte.svg` et `01-karte-dunkel.png` sont de vraies captures
> de la v1.6.1 avec des données de test. Les autres images (`*.svg`) sont des illustrations schématiques de
> l'interface (thème sombre) ; la structure et les éléments correspondent à l'application.

**Sommaire**

1. [Démarrage rapide](#1-démarrage-rapide)
2. [L'interface](#2-linterface)
3. [Utiliser la carte](#3-utiliser-la-carte)
4. [Tableau](#4-tableau)
5. [Vue Journal](#5-vue-journal)
6. [Détails d'un appareil](#6-détails-dun-appareil)
7. [Recherche & filtres](#7-recherche--filtres)
8. [Paramètres](#8-paramètres)
9. [Intégration (embed, lecture seule)](#9-intégration-embed-lecture-seule)
10. [Exports](#10-exports)
11. [Scanner & modèle de données](#11-scanner--modèle-de-données)
12. [Topologie (« connecté à »)](#12-topologie-connecté-à)
13. [Plusieurs sites & IPv6](#13-plusieurs-sites--ipv6)
14. [Sécurité](#14-sécurité)
15. [Exploitation & déploiement](#15-exploitation--déploiement)
16. [API REST (aperçu)](#16-api-rest-aperçu)
17. [Dépannage](#17-dépannage)
18. [Accessibilité](#18-accessibilité)
19. [Glossaire](#19-glossaire)

---

## 1. Démarrage rapide

**Prérequis :** Docker + Docker Compose sur l'hôte (le scanner a besoin de `network_mode: host`
pour que ARP/ping fonctionnent sur le vrai réseau).

```bash
git clone https://github.com/KaiDeWitzka/fox_netmap.git
cd fox_netmap
# optionnel : créer un .env, p. ex.
#   NETZ_SUBNETS=192.0.2.0/24,198.51.100.0/24
#   NETZ_FRITZ_URL=http://192.0.2.1:49000
#   NETZ_FRITZ_USER=…   NETZ_FRITZ_PASS=…
docker compose up -d --build
```

- Interface web : **http://localhost:8399**
- Au premier démarrage avec `NETZ_AUTH_PASS` vide, un mot de passe aléatoire est généré une fois et enregistré dans
  `./data/initial-admin-password.txt` (lisible par le propriétaire uniquement, pas dans les logs). Login par défaut : `admin`.
  Définir ensuite `NETZ_AUTH_PASS` – le fichier est alors supprimé automatiquement.
- Le premier scan démarre automatiquement après `NETZ_SCAN_INTERVAL` (900 s par défaut) ou
  immédiatement via **Scanner maintenant** dans l'en-tête.
- Les données sont dans le volume `./data` (SQLite `netmap.db`, log `netmap.log`, exports) et
  survivent à `docker compose up -d --build` (recréation). **`down -v` supprime les données !**

> Après chaque mise à jour du code, toujours exécuter `docker compose up -d --build`.

---

## 2. L'interface

![Carte v1.6.1, thème clair : groupes de sous-réseaux Maison et Distant, passerelle avec anneau, légende ouverte](screenshots/01-karte.svg)

![Carte v1.6.1, thème sombre : arbre avec répéteur, switch et terminaux, légende repliée](screenshots/01-karte.svg)

Vue schématique avec panneau de détails : [01-karte.svg](screenshots/01-karte.svg)

L'**en-tête** tient sur une seule ligne (depuis la refonte de 2026-12) : logo avec **numéro de version** (depuis
`/api/meta`, change à chaque version), sélecteur **Carte / Tableau / Journal**, recherche, état du scan, **Scanner
maintenant** (orange, l'action principale), le menu **Exporter** (JSON, CSV, PDF avec orientation, imprimer),
**⚙ Paramètres** et le menu **Compte** (thème 🌗, langue, déconnexion). Les menus s'ouvrent par clic ou Entrée ;
**Échap** les ferme et ramène le focus sur le bouton du menu. Dessous se trouve la **barre de filtres** (catégorie,
statut, site, **En ligne uniquement**) avec un compteur d’appareils à droite (p. ex. « 15 appareils · 14 en ligne · 1 hors ligne », pour la liste filtrée). Les **outils de la carte** (**Grouper par sous-réseau**, **Masquer sans
IP**, choix de la disposition, ↺ Agencement) flottent en bas à gauche de la carte, la légende au-dessus.

Un clic sur un appareil (ou ⚙) ouvre le panneau latéral à droite avec les onglets
**Détails** et **Paramètres**. Dans l'onglet **Paramètres**, le panneau s'élargit et affiche à gauche une navigation vers les groupes (Général, Scan, TR-064, SNMP, Proxmox VE, Alarmes, Exports, OUI, jeton d'intégration) ; un clic mène au groupe et place le curseur dans son premier champ.

---

## 3. Utiliser la carte

- **Zoom/pan :** la molette zoome, tirer le fond déplace la vue. Les positions des appareils sont
  enregistrées (glisser un nœud est persisté via l'API).
- **Clic sur un appareil :** projecteur — l'appareil et ses connexions directes sont mis en
  évidence, le reste est atténué ; les détails s'ouvrent à droite. Nouveau clic sur le fond pour effacer.
- **« En ligne uniquement » :** masque les appareils hors ligne (persisté en localStorage).
- **« Grouper les sous-réseaux » :** les appareils sont regroupés par sous-réseau dans un cadre
  (étiquette `sous-réseau · site (nombre)`). Les arêtes restent entre les appareils,
  même entre sous-réseaux.
  Les cadres commencent sur une grille (position propre par sous-réseau, enfants en anneau autour du centre du groupe) — plus de chevauchement au même point.
- **« Masquer sans IP » (activé par défaut) :** les appareils sans adresse IP (p. ex. connus seulement par leur nom via TR-064, comme `PC-76-84-…`) n’apparaissent sur la carte que si vous décochez ; ils restent toujours visibles dans le tableau.
- **Replier/déplier les enfants :** dans le panneau de détails d'un routeur/switch, un bouton
  masque tous les appareils directement connectés ; le nœud affiche alors `(+N)`.
- **Disposition :** `auto` (défaut) dispose la carte en arbre selon la topologie : Internet en haut, puis
  le routeur, les switchs/répéteurs et les terminaux. Les nombreux terminaux d'un même nœud sont placés en
  grille compacte en dessous ; les appareils sans parent sont sous l'arbre. Si des positions sont enregistrées
  pour tous les appareils (glisser), `auto` les utilise. Autres : `tree` (toujours arbre), `force` (physique),
  `concentric`, `circle`, `grid`. **Réinitialiser** efface les positions enregistrées.
- **Nœuds (depuis la v1.6.1) :** cercle neutre avec un symbole de catégorie (symboles Lucide, voir
  `THIRD_PARTY.md`) au lieu de couleurs et d'emoji. Routeur, switch, répéteur/AP, serveur/NAS et Internet font
  40 px, les terminaux 34 px. Pour les clients, la carte distingue portable, tablette et console de jeu
  d'après le nom et le motif de détection.
- **Libellé sur deux lignes :** ligne 1 le nom (abrégé par « … » à partir de 20 caractères, le nom complet
  apparaît en infobulle au survol), ligne 2 `IP · catégorie`, avec `(+N)` pour les enfants repliés et
  `· offline` pour les appareils hors ligne. Le nœud Internet affiche `Internet` et `WAN <IP>` (« ? » sans
  TR-064). Les deux lignes ont la même couleur, car la bibliothèque Cytoscape ne gère pas une couleur par ligne.
- **Passerelle comme racine :** seul l'appareil ayant l'IP de la passerelle (TR-064 ou routage) reçoit un
  anneau marqué de couleur d'accent avec un anneau extérieur en pointillé. Les répéteurs/AP ont une bordure claire.
- **Hors ligne :** corps et symbole atténués, bordure en pointillé ; le libellé reste lisible et indique
  « offline », l'information ne dépend donc pas de la couleur.
- **Arêtes :** lignes droites, LAN continu, WLAN en tirets, CPL en pointillé. Les liaisons entre sites
  différents sont plus pâles. L'accès Internet est un peu plus marqué.
- **Légende :** en bas à gauche, repliable (état enregistré dans le navigateur, repliée par défaut). Elle
  montre tous les symboles avec le nom de catégorie, l'anneau de passerelle, hors ligne et les types de lignes.
- **Allègement automatique :** libellés complets à partir d'un zoom ≥ 0,85 (en dessous seulement les hubs :
  routeur/switch/passerelle/Internet), un texte très petit n'est pas dessiné ; les groupes de sous-réseaux
  s'activent automatiquement au-delà de 25 appareils ; « En ligne uniquement » est actif par défaut.
- Nœuds virtuels : **Internet** (avec IP WAN), **Passerelle** (si la passerelle n'est pas dans la liste) et
  **wlan:…** pour les appareils WLAN sans nœud propre.
- **Internet ↔ routeur :** si TR-064 lit l'état WAN (p. ex. de la FRITZ!Box), la carte relie le nœud Internet au routeur — via l'IP de la passerelle ou le point de terminaison TR-064 (nom d'hôte/IP comme « fritz.box »), même si la passerelle n'est pas dans la liste (`wan_endpoint` dans `/api/meta`). État WAN ≠ « Connected » → nœud Internet hors ligne.
- **Détails du routeur :** un clic sur le nœud Internet affiche les détails TR-064 du routeur : fabricant/modèle/numéro de série/firmware (DeviceInfo), état WAN, débits de synchro descendant/montant, **ports ouverts (Internet)** (redirections de ports) et **services FRITZ!Box** (partage MyFRITZ! avec port externe, accès à distance HTTPS) (`router_detail` dans `/api/meta`, uniquement une fois connecté, pas dans les vues intégrées). L'appareil routeur dans le panneau de détails montre en plus ses **ports ouverts (local)** scannés et les redirections en **ports ouverts (Internet)**. Les partages de ports IPv6 ne sont pas lus (pas de service TR-064 pour cela).
- **Redirections de ports de l'interface FRITZ!Box (expérimental) :** TR-064 ne signale que les redirections _créées automatiquement_ (par les appareils via UPnP), ni celles créées dans l'interface, ni les redirections IPv6. Pour les voir malgré tout, activez « Lire les redirections de ports depuis l'interface web de la FRITZ!Box » sous **Paramètres → Expérimental** (`NETZ_FRITZ_WEB_PORTFORWARDS`, désactivé par défaut). À chaque scan, netmap se connecte alors à l'interface du routeur Internet avec l'utilisateur TR-064 (procédure AVM `login_sid.lua` avec PBKDF2), lit _Internet → Autorisations → Redirections de ports_ (IPv4 et IPv6) puis se déconnecte aussitôt. Résultat : une liste par appareil sur le nœud Internet (p. ex. `8006/tcp · IPv4 + IPv6 · Proxmox`, externe → interne si les ports diffèrent), sur l'appareil routeur sous **ports ouverts (Internet)** et sur chaque appareil concerné sous **redirections dans le routeur** (association par MAC). Un hôte exposé et un pare-feu ouvert pour tout le préfixe IPv6 sont clairement signalés. Conditions et limites : l'utilisateur a besoin du droit « Paramètres de la FRITZ!Box » ; la session n'est chiffrée que si l'URL TR-064 est `https://…:49443` ; interface non officielle d'AVM (testée avec FRITZ!OS 8.51), qui peut cesser de fonctionner après une mise à jour de FRITZ!OS – un avertissement est alors journalisé et le scan continue normalement. Les adresses externes (IP WAN, adresses IPv6 globales) ne sont pas enregistrées.
- **WLAN par appareil :** TR-064 fournit les détails WLAN par appareil — bande (2,4/5/6 GHz, par module radio selon la FRITZ!Box), standard, canal et largeur de canal, qualité du signal en % (AVM fournit 0–100, pas des dBm), vitesse en Mbit/s et si l'appareil est sur le WLAN invité — visibles dans le détail de l'appareil (`wlan` dans `/api/device/{mac}`). Chaque FRITZ!Box et chaque répéteur ne connaît que les appareils de ses propres modules radio : pour les appareils sur un répéteur, ajoutez le répéteur sous **Autres points TR-064** (p. ex. `https://192.0.2.14:49443` ; dans un Mesh, le même compte TR-064 s'applique en général).
- **Tableau et impression :** la cellule de catégorie montre le même symbole que la carte, plus le texte.
  Les filtres et la liste de catégories sont des listes natives et n'affichent que du texte.

---

## 4. Tableau

![Tableau](screenshots/02-tabelle.svg)

- **Afficher et masquer des colonnes :** menu **Colonnes** au-dessus du tableau. Visibles par défaut : nom d'hôte (avec icône et fabricant en dessous), IP, MAC, catégorie, état, connecté à (nom de l'appareil parent, MAC en info-bulle), source et vu pour la dernière fois. IPv6, fabricant, sous-réseau, site, pièce, ports et note peuvent être activés ; le choix est enregistré (localStorage), **Rétablir par défaut** le réinitialise. En **mode édition**, note et pièce sont toujours affichées.
- **Réordonner les colonnes :** glisser une cellule d'en-tête — l'ordre est enregistré (localStorage).
- **Largeur des colonnes :** glisser le séparateur dans l'en-tête — la largeur est enregistrée.
- **Tri :** clic sur un en-tête de colonne.
- **Modifier la catégorie en ligne :** liste déroulante dans la colonne catégorie.
- Hôte/IP avec des ports d'interface web (80/8080/443/8443) rendus comme liens cliquables
  (http + https, IPv6 entre `[…]`).
- **Colonne IPv6 :** adresse v6 trouvée (correspondance MAC NDP, colonne « IPv6 ») directement dans le tableau, « – » si inconnue.
- Les appareils sans MAC (p. ex. IP seules du sous-réseau VPN) affichent « – » comme MAC.
- **Conteneurs en sous-lignes :** les appareils de la catégorie `Container` (conteneurs Docker, CT PVE) avec un hôte « connecté à » apparaissent indentés (↳) directement sous leur hôte. Cela fonctionne aussi sur plusieurs niveaux (p. ex. conteneurs Docker dans un CT LXC sur l'hôte PVE, chaque niveau plus indenté). Si l'hôte est absent du résultat filtré, la ligne reste plate.

---

## 5. Vue Journal

![Journal](screenshots/04-log.svg)

La vue **Journal** afficheLes niveaux sont colorés (INFO bleu, WARN ambre, ERROR rouge). `netmap.log` (rotation, 1 Mo × 3) avec rafraîchissement auto toutes
les 5 s, filtre par niveau, et téléchargement du fichier complet. Idem via `/api/logs` et
`/api/logs/download`.

---

## 6. Détails d'un appareil

### Pièces/Niveaux

Chaque appareil peut recevoir une **pièce** (p. ex. « salon RDC », 64 caractères max) — dans le panneau de détails ou directement dans le tableau via le **mode édition** (API : `PATCH /api/device/{mac}` avec `room`, liste : `GET /api/rooms`). La pièce est une information supplémentaire pour le **tableau uniquement** : colonne « Pièce », export JSON/CSV (champ `room`) et filtrable côté serveur (paramètre `room` dans `/api/devices` et les exports). **La carte n'est pas concernée.** Le scanner n'écrase pas la pièce lors des scans.

**Mode édition du tableau :** bouton « Modifier » en haut de la vue tableau (l'état est enregistré dans le navigateur). Ensuite, les cellules **catégorie** (liste déroulante), **note** et **pièce** sont modifiables directement ; chaque modification est enregistrée immédiatement via `PATCH` et la vue est actualisée. Sans le mode édition, le tableau est en lecture seule (sauf la case à cocher pour « Connecté à »).

## 7. Recherche & filtres

- **Recherche :** cherche dans nom d'hôte, IP, MAC, fabricant, note (filtre en direct).
- **Filtres :** catégorie, état (en ligne/hors ligne), site — combinables, s'appliquent à la carte
  et au tableau.
- **En ligne uniquement :** bascule rapide dans l'en-tête.

---

## 8. Paramètres

![Paramètres](screenshots/03-einstellungen.svg)

Le formulaire est **organisé par thème** (Général · Scan · TR-064 · SNMP · Alarmes · Exports/Sites/VPN · OUI)· Proxmox VE).

Tout ce qui est modifié ici prend effet **au prochain scan sans redémarrer le conteneur**
(les valeurs env de la compose restent les défauts pour une installation neuve ; vide = défaut env).

| Champ                                                                             | Équivalent env                                                                           | Signification                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Sous-réseaux                                                                      | `NETZ_SUBNETS`                                                                           | séparés par des virgules, CIDR IPv4 et IPv6 (p. ex. `192.0.2.0/24, 2003:db8::/64`)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Intervalle / timeout de scan                                                      | `NETZ_SCAN_INTERVAL` / `NETZ_SCAN_TIMEOUT`                                               | secondes ; intervalle 30–86400                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Portée des ports / ports perso                                                    | `NETZ_PORT_TOP` / `NETZ_PORTS`                                                           | top N (0 = tous) ou liste perso `80,443,…`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| SNMP activé / switches / communauté                                               | `NETZ_SNMP_ENABLED` / `_SWITCHES` / `_COMMUNITY`                                         | table CAM + LLDP des switches (161/udp). Pas de communauté par défaut (depuis v1.6.0) ; sans communauté, pas de SNMP                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Proxmox VE actif / URL / utilisateur / ID de jeton / secret de jeton / vérif. TLS | `NETZ_PVE_ENABLED` / `_URLS` / `_USER` / `_TOKEN_ID` / `_TOKEN_SECRET` / `_INSECURE_TLS` | VM/CT via l'API PVE (GET en lecture seule, port 8006) : MAC/IP depuis la config de la VM, IP aussi via l'agent invité QEMU ou ARP ; CT = catégorie `Container`, VM = `Server/NAS` ; statut (running/stopped) et « connecté à » = hôte PVE. Auth par jeton API, aucun mot de passe ; secret du jeton write-only (vide = inchangé, effacer le supprime). Par défaut **désactivé** (un jeton API PVE peut être équivalent admin); ne désactiver la vérif. TLS que dans son propre LAN (MITM) Les sous-réseaux SDN (VNet/subnets) sont aussi lus et utilisés comme sous-réseaux de scan (rôle : `SDN.Audit`). |
| TR-064 appareil principal / autres points / utilisateur / mot de passe            | `NETZ_FRITZ_URL` / `_URLS` / `_USER` / `_PASS`                                           | URL ou `hôte:port` ; répéteurs comme points supplémentaires ; le mot de passe est **write-only** (jamais renvoyé par GET, vide = inchangé) ; seul un changement de point d'accès ou d'utilisateur impose de le ressaisir, sinon il est conservé                                                                                                                                                                                                                                                                                                                                                           |
| Désactiver la vérification du certificat TLS TR-064 (case à cocher)               | `NETZ_TR064_INSECURE_TLS`                                                                | nécessaire uniquement pour `https://…:49443` (certificat auto-signé) — **réseau local uniquement** (risque MITM) ; désactivé par défaut ; WARN dans le journal                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| URL d'alarme (webhook/Gotify/Ntfy)                                                | `NETZ_NOTIFY_*`                                                                          | `http(s)://…` ; les tokens sont des champs secrets write-only dans les Paramètres (`NETZ_NOTIFY_*_TOKEN` ; GET n'affiche que `{"configured": true}`, vide = suppression)                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Liste blanche                                                                     | `NETZ_ALARM_WHITELIST`                                                                   | MAC/IP qui ne déclenchent pas d'alarme « nouvel appareil »                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Sites                                                                             | `NETZ_SITES`                                                                             | `Nom:sous-réseau; …` p. ex. `Maison:192.0.2.0/24; Remote:198.51.100.0/24`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Pool d'adresses VPN                                                               | `NETZ_VPN_POOL`                                                                          | Par défaut `off` (avec TR-064 configuré : `auto` automatique). `auto` = convention FRITZ! : dernier octet ≥ 201 dans le /24 de la passerelle ; aussi CIDR (`10.8.0.0/24`) et plages (`192.0.2.201-192.0.2.254`), séparés par des virgules                                                                                                                                                                                                                                                                                                                                                                 |
| Historique / rétention                                                            | `NETZ_HISTORY_HOURS` / `NETZ_DEVICE_RETENTION_DAYS`                                      | historique en heures ; supprimer les appareils hors ligne après N jours (0 = jamais)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Rétention des événements                                                          | `NETZ_EVENT_RETENTION_DAYS`                                                              | supprimer les événements après N jours, 90 par défaut (0 = jamais)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Auto-export / intervalle / dossier                                                | `NETZ_AUTO_EXPORT` / `_INTERVAL_HOURS` / `_DIR`                                          | JSON+CSV auto ; intervalle en h (0 = après chaque scan)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| mDNS                                                                              | `NETZ_MDNS_ENABLED`                                                                      | noms d'hôte via mDNS PTR en secours (+ DNS-SD, v1.6.0)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| Repli OUI en ligne / max de requêtes par scan / URL d'API                         | `NETZ_OUI_ONLINE_ENABLED` / `_MAX` / `_URL`                                              | fabricant des MAC inconnues recherché en ligne (défaut `https://api.macvendors.com`), **désactivé par défaut** (protection des données : les préfixes MAC sont envoyés à un tiers), mis en cache en BDD                                                                                                                                                                                                                                                                                                                                                                                                   |
| Login activé                                                                      | `NETZ_AUTH_ENABLED`                                                                      | env-only — non modifiable dans l'interface (E-2) ; user/pass env-only                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Thème / langue                                                                    | `NETZ_THEME` / `NETZ_LANG`                                                               | dark/light ; de/en/fr/es/it/pt                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Niveau de journal                                                                 | `NETZ_LOG_LEVEL`                                                                         | `info`/`debug`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | -   | -   | `debug` affiche plus de détails du scanner dans le journal (p. ex. fallbacks TR-064) |

**Référence complète de toutes les variables `NETZ_*`** (env-only, défauts, flags secret/PATCH), générée depuis `app/settings_schema.py` (`scripts/gen_env_table.py`) : [référence des variables d'environnement](05-betrieb.md#7-umgebungsvariablen).

**Validation :** les entrées invalides (p. ex. `pas-une-ip` comme sous-réseau, port `abc`,
webhook sans `https://`) sont signalées immédiatement dans le frontend et rejetées par le
backend avec HTTP 422.

#### Proxmox VE : créer un jeton API (exemple)

Pour que fox_netmap puisse lire les VM/CT sans stocker de mot de passe :

1. Dans Proxmox VE : **Datacenter → Permissions → Roles → Create** - ID de rôle `fox_netmap`, privilèges `VM.Audit` et `Sys.Audit` (lecture seule ; avec SDN, ajoutez aussi `SDN.Audit` pour les sous-réseaux). Pour les adresses IP de l'agent invité QEMU, ajoutez aussi `VM.GuestAgent.Audit` (PVE 9) ; sous PVE 8 le privilège s'appelle `VM.Monitor` et n'est pas en lecture seule - sans lui, fox_netmap détermine les IP via ARP.
2. **Datacenter → Permissions → API Tokens → Add** - utilisateur `root@pam`, ID de jeton `fox_netmap`, laisser **Privilege Separation activé** (par défaut). Le secret n'est affiché qu'une seule fois - copiez-le !
3. **Datacenter → Permissions → Add → API Token Permission** - chemin `/`, utilisateur `root@pam!fox_netmap`, rôle `fox_netmap` (le jeton n'a ainsi qu'un accès lecture, malgré `root@pam`).
4. Dans fox_netmap sous **Paramètres → Proxmox VE** : URL `https://<ip-pve>:8006`, utilisateur `root@pam`, ID de jeton `root@pam!fox_netmap`, secret = secret copié. Activer le scan.

Alternative : utiliser un utilisateur dédié (p. Avec la séparation des privilèges, le jeton ne peut faire que ce que l'utilisateur **et** le jeton ont le droit de faire : attribuez alors aussi le rôle à l'utilisateur lui-même comme **User Permission** sur `/` (`pveum acl list` affiche ensuite deux entrées) ; l'ID de jeton dans fox_netmap est `<user>!fox_netmap`. ex. `monitor@pve`) avec le même rôle au lieu de `root@pam`. N'activer `NETZ_PVE_INSECURE_TLS` que dans votre propre LAN (risque MITM).

**Dépannage :** HTTP 401 dans le journal signifie que PVE refuse la connexion (ID de jeton ou secret erroné, jeton expiré ou supprimé) - ce n'est pas un problème de droits ; recréer le jeton et saisir le nouveau secret. HTTP 403 ou aucun nœud signifie : connecté, mais le rôle manque (étape 3 en tant que **API Token Permission**, pas User Permission). fox_netmap supprime les espaces en début/fin de l'ID de jeton et du secret à l'enregistrement. Contrôle depuis l'hôte Docker (guillemets simples à cause du `!`) : `curl -sk -o /dev/null -w '%{http_code}\n' -H 'Authorization: PVEAPIToken=root@pam!fox_netmap=<secret>' https://<pve-ip>:8006/api2/json/nodes` - `200` = jeton correct.

---

## 9. Intégration (embed, lecture seule)

Dans les Paramètres (**Jetons d'intégration**) créer un jeton — avec date d'expiration et filtres
optionnels (sous-réseaux/catégories). Intégration via :

```html
<iframe
  src="https://netmap.example.com/embed?token=ABC123&lang=fr"
  width="100%"
  height="600"
></iframe>
```

Le jeton n'est affiché qu'une fois, juste après sa création ; seul un hachage est stocké (depuis v1.6.0). Copiez-le immédiatement ; la liste n'affiche ensuite que les 6 premiers caractères.

L'embed est en lecture seule (pas d'édition, pas de paramètres), respecte les filtres du jeton
et peut être ajusté avec `?theme=dark|light` et `?lang=…`.

**Exemple WikiJS :** sur la page WikiJS, insérer un bloc HTML (« embed » ; si nécessaire,
autoriser les iframes/l'intégration HTML dans l'administration WikiJS) :

```html
<iframe
  src="https://netmap.example.com/embed?token=ABC123&lang=fr"
  width="100%"
  height="600"
  style="border:0"
></iframe>
```

Pour que le navigateur ne bloque pas l'iframe via CSP, l'origine WikiJS doit figurer dans
`NETZ_EMBED_ANCESTORS` (p. ex. `NETZ_EMBED_ANCESTORS='https://wiki.example.com'` dans le `.env` —
voir `05-betrieb.md`, section environnement).

---

## 10. Exports

- **JSON / CSV** dans le menu **Exporter** : export complet de tous les appareils (ports, historique,
  connexions, sites, port sur le nœud parent (`link_port`, p. ex. `LAN:2` / `AP:5G:0` issu du mesh
  FRITZ!Box) et indicateur VPN (`vpn`)). CSV avec séparateur au choix (`/api/export/csv?sep=;`).
- **Imprimer → PDF :** vue optimisée pour l'impression (navigateur « Enregistrer en PDF »).
- **Auto-export :**
- **PDF (côté serveur) :** bouton **PDF** dans l'en-tête — capture de la carte (PNG) + tableau des appareils en vrai PDF via `POST /api/export/pdf` (aussi avec un jeton, filtres via paramètres de requête). Orientation portrait/paysage via la liste à côté du bouton (mémorisée, `orientation` dans le corps POST) ; les longues cellules sont coupées proprement au lieu de se chevaucher. à activer dans les Paramètres ; écrit JSON+CSV après chaque intervalle dans
  le dossier d'export (relatif au volume de données, défaut `exports`).

---

## 11. Scanner & modèle de données

Deux services compose partagent le volume `./data` :

- `netmap` — web/API (port 8399)
- `netmap-scanner` — `command: ["scanner"]`, `network_mode: host`, caps `NET_RAW`

**Sources par scan (priorité de fusion) :** balayage ping + ARP (`/proc/net/arp`) + sonde TCP
(80/443/22/445/8080) pour les hôtes bloqués en ICMP (p. ex. sous-réseau VPN) → TR-064 (appareil
principal + `NETZ_FRITZ_URLS`, fusion par IP, répéteurs via `tr064_parent`) → SNMP (CAM/LLDP)
→ mDNS/DNS. Conflits de MAC (même IP, ARP et TR-064 indiquent des MAC différentes) : une entrée FRITZ!Box inactive perd ; sinon le scanner demande via `arping` (broadcast ARP, `NET_RAW` uniquement, ne modifie aucun cache ARP) qui détient l'IP en ce moment. Sans réponse, l'état ARP décide : non confirmé (`STALE`/`DELAY`/`PROBE`) → TR-064 gagne, confirmé (`REACHABLE`) → ARP gagne avec un avertissement. Si les deux MAC répondent, le journal signale un vrai conflit d'IP. Doublons (même IP) : au démarrage, seul un placeholder `ip:<ip>` est fusionné dans la vraie MAC de la même IP ; deux vraies MAC ne sont jamais fusionnées (les deux sont conservées, l'IP de l'appareil hors ligne le plus ancien est vidée).

**Cycle :** toutes les 900 s par défaut + déclenchement manuel (▶ Scan). Chaque scan écrit
l'historique (`device_history`), les événements (`device_events` : en ligne/hors ligne/ports
modifiés/nouveau) et déclenche des alarmes (webhook/Gotify/Ntfy pour un nouvel appareil — sauf
liste blanche).

**Rétention :** les appareils hors ligne sont supprimés après `NETZ_DEVICE_RETENTION_DAYS`
(30 par défaut, 0 = jamais).

**Catégories d'appareils (depuis v1.6.0) :** Routeur, Répéteur/AP, Switch, Serveur/NAS, Client, Appareil mobile,
Multimédia, Imprimante, Domotique/IoT, Inconnu. Chaque signal donne des points, le total le plus élevé l'emporte :
passerelle (100) > rôle mesh FRITZ!Box (50) > modèle mDNS, p. ex. `iPhone14,2` (8) > nom d'hôte (6) >
service mDNS, p. ex. `_ipp._tcp` (4) > fabricant OUI (3) > ports ouverts (1–5) > adresse Wi-Fi privée (1).
Le port 53 seul ne fait plus d'un appareil un routeur ; SMB (445) seul compte comme client. Quelques ports élevés
sans ambiguïté sont testés en plus (62078 iOS, 8009 Google Cast, 1400 Sonos, 8006 Proxmox), sauf liste propre dans
`NETZ_PORTS`. Le panneau de détails indique sous **Détecté via** le signal décisif. Une catégorie définie
manuellement (bouton **Analyser maintenant** ; un scan en cours peut être arrêté avec **Annuler le scan**, `POST /api/scan/cancel` ; l'annulation agit entre les étapes du scan) prime toujours. La recherche de services mDNS est une seule requête locale (`NETZ_MDNS_ENABLED`).

---

## 12. Topologie (« connecté à »)

Priorité : **manuel** (panneau de détails) > **SNMP** (CAM+LLDP) > **Mesh FRITZ!Box** (TR-064) > **TR-064** (répéteurs) >
**WLAN** (`wlan:…` si TR-064 marque l'hôte comme WLAN) > **passerelle**.
Le type de connexion `lan`/`wlan`/`plc` est aussi enregistré. Les arêtes vont du parent vers l'appareil
(base de la disposition en arbre). Si « connecté à » est une IP ou un nom d'hôte, il est associé à l'appareil
correspondant ; un nœud passerelle virtuel n'est créé que si aucun n'existe.

**Affecter plusieurs appareils (depuis v1.6.0) :** dans le tableau, cochez les appareils dans la première colonne (la case d'en-tête sélectionne tout), choisissez le routeur, le switch ou le répéteur sous **Connecté à** puis cliquez sur **Définir**. **auto** supprime l'affectation manuelle. La modification s'applique à tous les appareils cochés ou à aucun. Les affectations qui créeraient une boucle sont refusées. Les cases s'utilisent avec Tab et Espace ; le résultat est annoncé aux lecteurs d'écran.

**Mesh FRITZ!Box (depuis v1.6.0) :** via TR-064 (`X_AVM-DE_GetMeshListPath`), fox_netmap lit la topologie mesh de
la box : quel appareil est relié à quel répéteur ou port LAN, en LAN ou WLAN (bande). Le panneau de détails affiche
le port, p. ex. `WLAN · 5 GHz` ou `LAN · LAN 1`. Selon AVM, l'utilisateur TR-064 a besoin du droit
« App » ou « Phone ». En cas de `HTTP 401` dans le journal, l'utilisateur TR-064 n'a pas la permission requise ou il manque les commutateurs globaux « Autoriser l'accès pour les applications » et « Transmettre les informations d'état via UPnP » (Réseau domestique → Réseau → Paramètres réseau) ; certains modèles rejettent certaines actions avec 401 même avec des identifiants corrects. Désactivation : `NETZ_FRITZ_MESH=false`. La liste n'est chargée que depuis le réseau local (chemin

**HTTP 401 malgré le bon mot de passe :** après plusieurs tentatives de connexion échouées, la FRITZ!Box verrouille brièvement l'utilisateur (protection contre la force brute) — même les appels TR-064 avec le bon mot de passe échouent alors avec 401. Solution : se connecter une fois avec succès en tant qu'utilisateur TR-064 dans l'interface web de la FRITZ!Box (lève le verrouillage), ou attendre quelques minutes ; **Système → Événements** affiche les tentatives échouées. Puis relancer un scan.

**Modifier un point d'accès TR-064 ou l'utilisateur :** quiconque modifie l'appareil principal, les autres points d'accès ou l'utilisateur TR-064 doit ressaisir le mot de passe FRITZ!Box dans la même étape. S'il manque, les Paramètres n'enregistrent pas, affichent un avertissement et marquent le champ du mot de passe. Raison : un mot de passe enregistré n'est jamais envoyé à des points d'accès modifiés (protection contre un envoi à un hôte étranger). Le mot de passe saisi est enregistré dans l'application et a ensuite priorité sur `NETZ_FRITZ_PASS` ; si le mot de passe de la FRITZ!Box change plus tard, il faut donc aussi le mettre à jour dans les Paramètres.

**TR-064 en HTTPS (port 49443) :** au lieu de `http://…:49000`, définir `NETZ_FRITZ_URL=https://192.168.178.1:49443` (ou `https://fritz.box:49443`) — les appels SOAP sont alors chiffrés. Le certificat de la FRITZ!Box est auto-signé, la vérification échoue donc ; avec **`NETZ_TR064_INSECURE_TLS=true`**, la vérification TLS est désactivée _uniquement pour les appels TR-064_ (hôtes, WAN, mesh ; défaut `false` = vérification active). **Acceptez le risque en connaissance de cause :** activer uniquement dans votre propre réseau local — la connexion peut y être écoutée ou un attaquant peut se faire passer pour la FRITZ!Box (MITM). Tant que l'option est active, un WARN est journalisé à chaque scan. Sans HTTPS, TR-064 reste sur `http://…:49000` (selon AVM, joignable uniquement depuis le LAN, auth digest — mot de passe non en clair). **Attention au port :** HTTPS tourne sur **49443**, pas 49000 — `https://…:49000` échoue avec `SSL: WRONG_VERSION_NUMBER` (port en clair) ; un repli http s'applique toujours aux hôtes, WAN et mesh - chaque scan concerné journalise un **WARN avec indication du port (49443)** (risque résiduel : [concept de sécurité §4](03-sicherheit.md#4-bekannte-restrisiken)).
relatif, sans redirection, 5 Mo max.) ; l'ID de session n'est jamais journalisé.
**Heuristique switch :** un switch non administrable est invisible pour la box. Si plusieurs appareils sont vus sur
un port LAN et qu'un seul est un switch, les autres lui sont rattachés. Avec deux switches sur le même port, tout
reste au routeur ; utilisez alors l'affectation manuelle.

---

## 13. Plusieurs sites & IPv6

Exemple (site VPN comme dans votre propre réseau) :

```env
NETZ_SUBNETS=192.0.2.0/24,198.51.100.0/24
NETZ_SITES=Maison:192.0.2.0/24; Remote:198.51.100.0/24
```

→ filtre de site dans l'en-tête, colonne « Site » dans le tableau, étiquette de site dans les
groupes de sous-réseaux, champ `site` dans les exports. Le sous-réseau distant est découvert
par sonde TCP même si ICMP est bloqué.

IPv6 : ajouter simplement un CIDR v6 aux sous-réseaux ; découverte dans les grands réseaux via
NDP + ping de la passerelle, plus un balayage pour les petits ; passerelle-v6 pour la topologie ;
liens web sous la forme `[2003:db8::10]:8080`. Dans les grands réseaux (p. ex. /64) en plus : ping multicast ff02::1, candidats SLAAC/EUI-64 par MAC connue (ping6) et DNS AAAA par nom d'hôte — les adresses v6 globales trouvées vont dans `devices.ip6` (tableau, détails, export).

**Clients VPN (p. ex. FRITZ!Box IPSec/WireGuard .201/.202) :** TR-064 signale les connexions VPN avec
le type d'interface « VPN » — ces appareils sont automatiquement marqués comme VPN (badge « VPN » dans
le tableau et la carte, ligne « Connexion VPN » dans le panneau de détails, champ `vpn` dans
JSON/CSV/API). Les pairs WireGuard n'apparaissent pas dans TR-064 ; le **pool d'adresses VPN**
configurable (p. ex. `auto`) les couvre. Les clients VPN ne déclenchent pas d'alarme « nouvel
appareil », car ils vont et viennent avec le tunnel.

**Recommandation :** sur une FRITZ!Box avec clients VPN (IPSec/WireGuard), définir `NETZ_VPN_POOL=auto` pour marquer comme VPN les adresses .201+ du /24 de la passerelle ; si le VPN a son propre sous-réseau (p. ex. `192.168.179.0/24`), saisir ce CIDR. Ainsi, les nœuds VPN n'apparaissent pas comme un « routeur » supplémentaire sur l'arête Internet, mais avec le badge VPN et la bordure en pointillés. Avec TR-064 configuré (FRITZ!Box) et `off` par défaut, `auto` est appliqué automatiquement — aucun réglage manuel nécessaire.

---

## 14. Sécurité

- **Depuis la v1.5.0 :** hachage PBKDF2-SHA256 avec 600 000 itérations (les anciens hachages sont convertis automatiquement à la prochaine connexion) ; les sessions expirées sont nettoyées ; cookie de session `Secure` en HTTPS (`NETZ_COOKIE_SECURE=auto|true|false`) ; recherche en ligne du fabricant désactivée par défaut.
- **Depuis la v1.4.1 :** toutes les données réseau et utilisateur sont encodées en HTML avant affichage (protection XSS) ; en-têtes de sécurité (CSP, `X-Frame-Options`, `Referrer-Policy: no-referrer`) sur toutes les réponses ; blocage de la connexion pendant 15 minutes après 5 échecs (IP+utilisateur) ou 20 (IP) (HTTP 429).
- `NETZ_EMBED_ANCESTORS` définit les sites autorisés à intégrer `/embed` dans une iframe (par défaut `*` ; recommandé : indiquer vos propres domaines).
- Détails (en allemand) : [concept de sécurité](03-sicherheit.md).
- Login par session (PBKDF2, cookie `fox_session`), activé par défaut ; `NETZ_AUTH_ENABLED=false` le désactive.
- `NETZ_AUTH_USER`/`NETZ_AUTH_PASS` sont env-only ; mot de passe vide → mot de passe initial aléatoire dans `./data/initial-admin-password.txt` (plus dans les logs depuis la v1.5.0).
- `GET /api/settings` ne renvoie **aucun secret en clair** (couvert par test) : `fritz_pass`, `snmp_community` et `notify_*_token` uniquement sous `{"configured": true}` ; `auth_pass` jamais visible. Une valeur vide dans PATCH supprime le secret côté serveur.
- Jetons d'embed : expirables, filtrables, lecture seule ; les chemins API protégés par jeton
  sont uniquement `/api/devices`, `/api/device/…`, `/api/export/…`, `/api/meta`, `/api/sites`, `/api/scan/status`.
- Le scanner tourne avec des caps minimales (`NET_RAW`), en lecture seule sur le réseau.
- **Protection des données :** les données collectées, stockées et envoyées à l'extérieur sont décrites dans la [notice de confidentialité](04-datenschutz.md) (en allemand). Depuis la v1.5.2, un appareil peut être supprimé dans le panneau de détails via **Supprimer l'appareil**, avec son historique, ses ports et ses événements (avec confirmation). S'il est toujours sur le réseau, il réapparaît au prochain scan.

---

## 15. Exploitation & déploiement

```bash
docker compose up -d --build          # après chaque mise à jour (recréation, données conservées)
docker compose logs -f netmap-scanner  # logs du scanner en direct
docker compose down                    # arrêt (données conservées)
docker compose down -v                 # ATTENTION : supprime ./data (BDD, log, exports) !
```

- Santé : `GET /api/health` → `{ "status": "ok" }`
- Depuis la v1.5.0, les conteneurs **ne tournent plus en root** mais avec l'UID/GID `10001`. L'interface web n'a aucune capability et un système de fichiers racine en lecture seule ; le scanner ne garde que `NET_RAW` pour ping.
- Au premier démarrage après la mise à jour, le conteneur attribue automatiquement les fichiers existants de `./data` à l'UID 10001. Sur l'hôte, utiliser `sudo` pour les lire ou ajouter votre utilisateur à un groupe de GID 10001.
- Healthcheck Docker : `docker compose ps` affiche `healthy`/`unhealthy` (web : `/api/health`, scanner : boucle de scan active).
- Volumes : `./data:/data` (SQLite WAL, `netmap.log` en rotation, `exports/`)
  Mode journal : WAL avec repli automatique sur `delete` en cas de `disk I/O error` (p. ex. montage bind via Docker Desktop/NAS) ; forcer avec `NETZ_SQLITE_JOURNAL=wal|delete|auto`.
- Ports : `NETMAP_PORT` (hôte) → 8399 (conteneur)
- Fuseau horaire : `TZ=Europe/Berlin`
- Releases : les tags SemVer `vX.Y.Z` passent par `release.yml` (ruff + pytest + tests UI) et
  créent automatiquement une release GitHub.
- Image prête à l'emploi (depuis v1.5.1) : `docker pull ghcr.io/kaidewitzka/fox_netmap:latest` (amd64/arm64). Tant que le dépôt est privé, exécuter d'abord `docker login ghcr.io` avec un jeton (`read:packages`). Dans le Compose, remplacer `build: .` par `image: ghcr.io/kaidewitzka/fox_netmap:<version>`. Chaque image est analysée avec Trivy ; le SBOM et le rapport sont joints à la release GitHub.
- Runbook (sauvegarde, mise à niveau, rollback) et référence complète des variables d'environnement : [05-betrieb.md](05-betrieb.md) (allemand) · architecture et flux de données : [06-architektur.md](06-architektur.md) (allemand).

---

## 16. API REST (aperçu)

| Point                                                              | Objectif                                                                       |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------ |
| `GET /api/health`                                                  | santé, uniquement `{"status": "ok"}` (public, sans métadonnées)                |
| `GET /api/devices?q=&category=&status=&subnet=&site=`              | liste des appareils, filtrable                                                 |
| `PATCH /api/device/{mac}`                                          | modifier catégorie/note/« connecté à »/position                                |
| `DELETE /api/device/{mac}`                                         | supprimer l'appareil avec historique, ports et événements (connexion requise)  |
| `GET /api/device/{mac}`                                            | détails (ports/historique/événements)                                          |
| `POST /api/scan` · `GET /api/scan/status`                          | déclencher un scan / état                                                      |
| `GET /api/settings` · `PATCH /api/settings`                        | lire les paramètres (sans secrets) / modifier (422 si invalide)                |
| `GET/POST /api/tokens` · `DELETE /api/tokens/{id}`                 | gérer les jetons d'embed                                                       |
| `POST /api/devices/connect`                                        | affectation multiple : `{"macs": [...], "connected_to": "<MAC>"}`, `""` = auto |
| `GET /api/export/json` · `GET /api/export/csv?sep=,`               | exports                                                                        |
| `GET /api/logs?lines=200&level=WARNING` · `GET /api/logs/download` | journal                                                                        |
| `GET /api/meta`                                                    | IP WAN, passerelle, version, sous-réseaux (connexion ou jeton requis)          |
| `GET /api/sites`                                                   | sites (connexion/jeton)                                                        |
| `GET /api/categories`                                              | catégories (public)                                                            |
| `POST /api/layout/reset`                                           | effacer les positions de nœuds enregistrées                                    |

Auth : cookie de session après `POST /api/login` (déconnexion : `POST /api/logout`) ; jeton d'embed à la place de la session pour les chemins à jeton. Pièces : `GET /api/rooms`.

---

## 17. Dépannage

| Symptôme                                       | Cause / solution                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| « Trop de tentatives échouées » à la connexion | Blocage actif (HTTP 429). Attendre 15 minutes ou redémarrer le conteneur (`docker compose restart netmap`).                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| L'intégration ne s'affiche pas dans l'iframe   | `NETZ_EMBED_ANCESTORS` ne contient pas le site intégrant. Ajouter le domaine puis `docker compose up -d`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| Appareil absent du sous-réseau VPN             | ICMP bloqué → la sonde TCP prend le relais automatiquement ; visible dans le journal (`WARN … TCP probe ok`). Ajouter le sous-réseau dans les Paramètres.                                                                                                                                                                                                                                                                                                                                                                                                                               |
| Erreurs TR-064 dans le journal                 | en cas d'erreur TLS, repli http avec WARN à chaque scan + indication du port 49443 ; vérifier URL/utilisateur/mot de passe dans les Paramètres. Les fautes SOAP sont journalisées en clair. En cas de HTTP 401 malgré le bon mot de passe : après plusieurs tentatives échouées, la FRITZ!Box verrouille brièvement l'utilisateur (protection force brute) — connectez-vous une fois avec succès en tant qu'utilisateur TR-064 dans l'interface web (lève le verrouillage) ou attendez quelques minutes ; Système → Événements affiche les tentatives échouées ; puis relancez un scan. |
| Valeurs WLAN manquantes pour un appareil       | L'appareil est sur un répéteur → ajouter le répéteur sous « Autres points TR-064 » (données WLAN par point).                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Switch sans voisins                            | TL-SG108E etc. sans SNMP → port 80 uniquement ; définir la topologie manuellement dans le panneau de détails.                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| Appareil « en double »                         | même IP avec deux MAC → arping/état ARP décide ; seuls les placeholders `ip:` sont fusionnés dans la vraie MAC, deux vraies MAC restent séparées (voir §11).                                                                                                                                                                                                                                                                                                                                                                                                                            |
| Anciens appareils qui disparaissent            | rétention active (30 jours hors ligne par défaut) — passer à `0` = jamais dans les Paramètres.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Carte illisible                                | activer « Grouper les sous-réseaux » + replier les enfants du routeur/switch + essayer `tree`/`grid`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Login oublié                                   | définir `NETZ_AUTH_PASS` dans compose/.env puis `docker compose up -d --build`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Tout recommencer                               | `docker compose down -v && docker compose up -d --build` — supprime la BDD ! Sauvegarder les exports avant.                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |

L'onglet **Journal** + `docker compose logs netmap-scanner` montrent chaque étape de scan.

---

## 18. Accessibilité

- Navigation clavier : Tab dans l'en-tête/les vues, Entrée active ; anneaux de focus visibles.
- Contrastes vérifiés en thème sombre/clair ; l'état est aussi textuel (« online/offline »), pas seulement en couleur.
- aria-labels sur les boutons icônes, région live pour les messages d'état.
- La conformité BITV 2.1 complète est l'objectif — retours bienvenus (issue dans le dépôt).
- **Réduire les animations (depuis la v1.5.2) :** si « réduire les animations » est activé dans le système (`prefers-reduced-motion`), fox_netmap n'affiche ni animation ni transition ; un scan en cours est signalé par un point fixe et un texte. Sinon, le point ne pulse que trois fois (moins de 5 secondes) puis reste fixe (WCAG 2.2.2, 2.3.3). La carte est toujours construite sans animation.
- **Carte (depuis la v1.6.1) :** les catégories sont reconnaissables par symbole et texte, pas seulement par
  la couleur (WCAG 1.4.1). Contrastes vérifiés dans les deux thèmes : libellés au moins 4,5:1 (aussi hors
  ligne), bordures et symboles au moins 3:1 contre le fond (WCAG 1.4.3, 1.4.11). La légende est un élément
  natif `<details>` utilisable au clavier ; ses symboles et ceux du tableau sont décoratifs (`alt=""`), car le
  texte de catégorie est à côté. Les noms abrégés restent lisibles en entier en infobulle, dans le tableau et
  dans le panneau de détails. Les transitions (150 ms) sont supprimées avec « réduire les animations ».
- L'état du scan n'est annoncé aux lecteurs d'écran que lorsqu'il change réellement.

---

## 19. Glossaire

- **OUI** — identification du fabricant via les 3 premiers octets de la MAC (BDD locale `app/data/oui_seed.txt` ; `data/oui.txt` est prioritaire, les résultats en ligne y sont enregistrés automatiquement).
- **TR-064** — interface SOAP AVM de la FRITZ!Box (liste des hôtes, IP WAN, clients WLAN).
- **Table CAM** — table MAC-port du switch via SNMP (Q-BRIDGE/BRIDGE-MIB).
- **LLDP** — découverte des voisins via SNMP (LLDP-MIB), p. ex. `lldpRemChassisId`.
- **Rétention** — suppression automatique des appareils hors ligne depuis longtemps.
- **Projecteur (spotlight)** — mise en évidence d'un appareil + ses connexions directes sur la carte.
- **Site** — un nom pour un sous-réseau (`NETZ_SITES`), p. ex. « Remote » pour le réseau VPN.

---

_Questions ou bugs ? Ouvrir une issue dans `KaiDeWitzka/fox_netmap` — les exigences sont dans
`docs/01-anforderungen.md`._
