# fox_netmap – Manuel utilisateur

> Sprachen / Languages : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

Ce manuel explique **l'utilisation** de fox_netmap. L'installation, le raccordement de la FRITZ!Box, de Proxmox
et d'autres systèmes, les mises à jour et le dépannage pour les administrateurs sont décrits dans le
[manuel technique](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md)
(en anglais et en allemand). Vous trouvez aussi ce manuel dans l'application : bouton **Aide** (icône de livre)
en haut à droite.

Toutes les images montrent un réseau d'exemple inventé.

**Sommaire**

1. [Ce que montre fox_netmap](#1-ce-que-montre-fox_netmap)
2. [Connexion et premier aperçu](#2-connexion-et-premier-aperçu)
3. [Lire la carte](#3-lire-la-carte)
4. [Utiliser la carte](#4-utiliser-la-carte)
5. [Consulter et modifier un appareil](#5-consulter-et-modifier-un-appareil)
6. [Le tableau](#6-le-tableau)
7. [Rechercher et filtrer](#7-rechercher-et-filtrer)
8. [Connexion Internet et redirections de ports](#8-connexion-internet-et-redirections-de-ports)
9. [Scanner](#9-scanner)
10. [Exporter et imprimer](#10-exporter-et-imprimer)
11. [Le journal](#11-le-journal)
12. [Paramètres et affichage personnel](#12-paramètres-et-affichage-personnel)
13. [Questions fréquentes](#13-questions-fréquentes)
14. [Utilisation au clavier et accessibilité](#14-utilisation-au-clavier-et-accessibilité)
15. [Glossaire](#15-glossaire)

---

## 1. Ce que montre fox_netmap

fox_netmap est une carte de votre réseau domestique. L'application recherche régulièrement les appareils –
routeur, répéteurs, switchs, ordinateurs, téléphones, téléviseurs, imprimantes, objets connectés, machines
virtuelles et conteneurs – et montre **ce qui se trouve sur le réseau, comment c'est relié et si c'est joignable
en ce moment**.

![Carte du réseau d'exemple : Internet en haut, en dessous le routeur, deux répéteurs et un switch avec les appareils connectés ; la légende en bas à gauche](img/karte.webp)

Vous pouvez par exemple :

- voir d'un coup d'œil quels appareils sont en ligne et lequel est nouveau,
- retrouver à quel répéteur ou switch un appareil est relié,
- savoir quels services (ports ouverts) un appareil propose et ce que le routeur ouvre vers Internet,
- ajouter une pièce et une note aux appareils et partager la liste sous forme de fichier ou de PDF.

fox_netmap **ne fait que lire**. Il ne modifie rien sur vos appareils ni sur votre routeur.

---

## 2. Connexion et premier aperçu

Ouvrez l'adresse que vous a donnée l'administrateur (par exemple `http://<server>:8399`) et connectez-vous avec
votre nom d'utilisateur et votre mot de passe. Après cinq tentatives erronées, fox_netmap bloque la connexion
pendant 15 minutes.

Un seul accès est actif par nom d'utilisateur : si vous vous connectez avec le même nom sur un autre appareil ou
dans un autre navigateur, l'ancienne session prend fin et la page de connexion réapparaît au clic suivant. Une
session expire aussi au bout de 12 heures.

L'**en-tête** contient, de gauche à droite :

| Élément                       | Rôle                                                                |
| ----------------------------- | ------------------------------------------------------------------- |
| Logo et numéro de version     | indique la version en cours                                         |
| **Carte · Tableau · Journal** | change de vue                                                       |
| Champ de recherche            | cherche par nom, IP, MAC, fabricant ou note                         |
| Ligne de scan                 | heure du dernier et du prochain scan                                |
| **Scanner maintenant**        | lance un scan immédiatement (pendant le scan : **Annuler le scan**) |
| **Exporter**                  | JSON, CSV, PDF (portrait ou paysage) et impression                  |
| Roue dentée                   | ouvre les paramètres                                                |
| Icône de livre                | ouvre ce manuel                                                     |
| **Compte**                    | clair/sombre, langue, déconnexion                                   |

En dessous se trouve la **barre de filtres** (catégorie, état, site, **En ligne uniquement**). À côté, vous voyez
combien d'appareils contient la sélection actuelle, par exemple « 19 appareils · 18 en ligne · 1 hors ligne ».

Un clic sur un appareil ouvre à droite le **panneau latéral** avec les onglets **Détails** et **Paramètres**.
**Échap** ou le × le referme.

---

## 3. Lire la carte

La carte montre chaque appareil sous forme de cercle avec une **icône de catégorie** et deux lignes de texte :
le nom en haut, `IP · catégorie` en dessous. Les noms longs sont abrégés par « … » ; le nom complet apparaît au
survol de la souris. La **légende** en bas à gauche explique toutes les icônes et lignes – un clic sur
« Légende » l'ouvre ou la ferme.

| Vous voyez                                       | Signification                                                                           |
| ------------------------------------------------ | --------------------------------------------------------------------------------------- |
| Cercle avec un globe tout en haut                | **Internet**, avec votre adresse publique en dessous (`WAN …`)                          |
| Cercle avec un anneau marqué de couleur d'accent | **Passerelle** – le routeur qui vous relie à Internet                                   |
| Cercle avec un bord clair                        | répéteur ou point d'accès                                                               |
| Cercle pâle à bord en pointillés, « hors ligne » | l'appareil n'est pas joignable en ce moment                                             |
| Ligne continue                                   | connexion par câble (LAN)                                                               |
| Ligne en tirets                                  | connexion Wi-Fi                                                                         |
| Ligne en pointillés                              | connexion CPL (par le réseau électrique)                                                |
| Ligne très pâle                                  | connexion entre deux sites (par exemple par VPN)                                        |
| `(+5)` à côté du nom                             | 5 appareils masqués sont reliés à cet appareil (voir [section 4](#4-utiliser-la-carte)) |
| Badge « VPN »                                    | l'appareil est connecté par VPN                                                         |

Les lignes montrent **à quoi un appareil est relié** : au routeur, à un répéteur, à un switch ou – pour les
machines virtuelles et conteneurs – au serveur sur lequel ils tournent. La provenance de cette information est
indiquée dans les détails sous « Connecté à » (voir [section 5](#5-consulter-et-modifier-un-appareil)).

En vue très éloignée, la carte n'affiche que les noms des nœuds importants (routeur, switchs, passerelle,
Internet). Zoomez pour voir toutes les étiquettes.

![La même carte avec le thème sombre](img/karte-dunkel.webp)

---

## 4. Utiliser la carte

- **Déplacer et zoomer :** faire glisser le fond avec la souris ; molette ou geste à deux doigts pour zoomer.
- **Cliquer sur un appareil :** l'appareil et ses connexions directes sont mis en évidence, le reste s'estompe,
  et les détails s'ouvrent à droite. Un clic sur le fond ou **Échap** annule la mise en évidence.
- **Déplacer un appareil :** faites glisser un nœud à un autre endroit. La position est enregistrée.
- **Choisir une disposition** (barre d'outils en bas à gauche) :
  - **auto** (par défaut) dispose en arbre : Internet en haut, puis routeur, répéteurs et switchs, puis les
    terminaux. Si vous avez déplacé des appareils à la main, « auto » reprend vos positions.
  - **Hiérarchique** dispose toujours en arbre.
  - **Force**, **Cercles**, **Cercle**, **Grille** disposent librement, en anneaux, en cercle ou en grille.
  - En « auto » et « Hiérarchique », les lignes sont en escalier à coins arrondis, ailleurs droites.
  - Le bouton **Layout** (avec une flèche) efface toutes les positions manuelles et réorganise.
- **Grouper par sous-réseau :** entoure les appareils de chaque plage réseau d'un cadre portant réseau, site et
  nombre. Au-delà de 25 appareils, c'est activé automatiquement au départ.
- **Masquer sans IP** (activé par défaut) : les appareils dont on ne connaît qu'un nom, sans adresse IP,
  n'apparaissent pas sur la carte. Le tableau les montre toujours.
- **Masquer les appareils reliés :** pour un routeur, un switch ou un répéteur, les détails proposent le bouton
  **Masquer les enfants**. La carte devient plus lisible ; le nœud affiche alors `(+N)`. **Afficher les
  enfants** les fait réapparaître.

Votre navigateur mémorise tous ces réglages.

---

## 5. Consulter et modifier un appareil

![Détails du serveur « pve » : état, réseau, appareil, dates, ports ouverts, redirections dans le routeur et modification](img/geraet.webp)

Un clic sur un appareil – sur la carte ou dans le tableau – ouvre les **détails** :

- **En-tête :** nom, état (en ligne/hors ligne) et catégorie. En dessous, **Détecté via** explique pourquoi
  fox_netmap a attribué cette catégorie (par exemple « port ouvert 8006 »).
- **Réseau :** adresse IP et IPv6, adresse MAC, plage réseau, type de connexion (par exemple `LAN · LAN 2` ou
  `WLAN · 5 GHz`), **Connecté à** et si l'appareil est connecté par VPN.
- **Pas d'IP ?** Si une machine virtuelle ou un conteneur fonctionne sur Proxmox sans que fox_netmap puisse
  connaître son adresse IP, le champ **IP** en indique la raison, par exemple « l'agent invité QEMU ne répond pas
  ». Cela se corrige dans Proxmox ou dans la machine virtuelle elle-même.
- **IPv6 :** les adresses IPv6 stables de l'appareil, chacune avec sa nature : **globale** (adressable depuis
  Internet) ou **locale (ULA)** (réseau domestique uniquement). Beaucoup d'appareils changent aussi chaque jour
  d'**adresses temporaires** ; elles sont seulement comptées (« +2 adresse(s) temporaire(s) ») et non enregistrées.
- **Wi-Fi :** pour les appareils Wi-Fi, en plus la bande, la qualité du signal en pour cent, le débit et s'il est
  sur le réseau invité – si le routeur fournit ces valeurs.
- **Détails mesh :** si la FRITZ!Box les fournit, le panneau affiche le dernier débit RX/TX et le débit maximal, les
  signaux en dBm, la bande et la norme Wi-Fi prise en charge, ainsi que le modèle, le fabricant et le firmware des
  nœuds mesh. Pour les répéteurs, les connexions vers le nœud parent actuel sont classées par état actif, LAN et débit maximal. La
  norme déduite de `phymodes` indique les capacités prises en charge, pas nécessairement la connexion négociée.
  Quel que soit l’état de l’appareil, le débit RX/TX est libellé « Dernier débit mesh » (y compris dans la liste des liaisons montantes) ;
  le débit maximal et l’horodatage des données mesh restent affichés.
- **Appareil :** nom, fabricant, site, pièce, source (d'où fox_netmap connaît l'appareil) et note.
- **Dates :** quand l'appareil a été vu pour la première et la dernière fois.
- **Ports ouverts (local) :** services proposés par l'appareil sur le réseau domestique, par exemple `22 ssh`.
  Si un appareil propose une interface web, son nom dans le tableau et les détails est un lien (`http`/`https`).
- **Ports ouverts (IPv6 globale) :** services proposés par l'appareil sur son adresse IPv6 globale – vérifiés
  depuis le réseau domestique. Si un port est redirigé en IPv6 dans le routeur, « redirigé dans le routeur »
  s'affiche à côté ; ces services sont accessibles depuis Internet. Si le pare-feu IPv6 est ouvert pour
  l'appareil (hôte exposé ou préfixe), une remarque en rouge indique que **tous** les ports IPv6 affichés sont
  accessibles. Sous **Redirections dans le routeur**, chaque redirection IPv6 indique si le service répond en IPv6. La vérification a lieu par défaut toutes les 6 heures et immédiatement quand l'appareil reçoit une nouvelle
  adresse ou qu'une redirection IPv6 change ; « dernière vérification » indique le moment.
- **Redirections dans le routeur :** services de cet appareil que le routeur redirige vers Internet (voir
  [section 8](#8-connexion-internet-et-redirections-de-ports)).
- **Appareils connectés :** pour un routeur, un switch, un répéteur ou un serveur, les appareils qui y sont
  reliés – sous forme de liens.
- **Historique** et **Événements :** quand l'appareil est passé en ligne/hors ligne, est apparu ou a changé de
  ports.

**Modifier** (en bas des détails) :

- Définir la **catégorie** à la main. Une catégorie que vous avez définie l'emporte sur la détection
  automatique.
- Saisir une **note** et une **pièce** (par exemple « RDC salon », 64 caractères au plus) puis **Enregistrer**.
  La pièce apparaît dans le tableau et l'export, pas sur la carte. Un scan ne l'écrase pas.
- **Connecté à :** si l'attribution est fausse, choisissez le bon appareil et appuyez sur **Définir**. **auto**
  rend l'attribution à fox_netmap. Votre choix l'emporte sur tout ce que fox_netmap détermine lui-même.
- **Supprimer** retire l'appareil avec son historique, ses ports et ses événements (après confirmation). S'il est
  toujours sur le réseau, il réapparaît au scan suivant – utile pour d'anciens appareils disparus depuis
  longtemps.

---

## 6. Le tableau

![Vue tableau avec nom d'hôte, IP, MAC, catégorie, état, connecté à, source et vu en dernier](img/tabelle.webp)

Le **tableau** liste tous les appareils, y compris ceux sans adresse IP. Un clic sur une ligne ouvre les
détails.

- **Colonnes :** visibles par défaut : nom d'hôte (avec icône et fabricant en dessous), IP, MAC, catégorie,
  état, connecté à, source et vu en dernier. Le menu **Colonnes** affiche ou masque IPv6, fabricant,
  sous-réseau, site, pièce, ports et note ; **Rétablir par défaut** réinitialise la sélection.
- **Trier :** clic sur l'en-tête de colonne (un nouveau clic inverse l'ordre).
- **Ordre et largeur :** faire glisser un en-tête déplace la colonne ; faire glisser le séparateur entre deux
  en-têtes change la largeur. Votre navigateur mémorise les deux.
- **Mode modification :** bouton **Modifier** en haut à gauche. Vous pouvez alors changer **catégorie**,
  **note** et **pièce** directement dans le tableau ; chaque modification est enregistrée aussitôt. Note et pièce
  sont toujours affichées dans ce mode.
- **Attribuer plusieurs appareils :** cochez les lignes (la case de l'en-tête sélectionne tout), choisissez en
  haut sous **Connecté à** le routeur, switch ou répéteur et appuyez sur **Définir**. La modification
  s'applique à tous les appareils cochés ou – si elle créait une boucle – à aucun.
- **Conteneurs et machines virtuelles** sont indentés (↳) directement sous le serveur qui les héberge, sur
  plusieurs niveaux.
- Les appareils dont l'adresse MAC est inconnue (par exemple via VPN) affichent « – » comme MAC.

---

## 7. Rechercher et filtrer

- **Recherche :** tapez dans le champ de recherche ; la carte et le tableau n'affichent aussitôt que les
  appareils correspondants. La recherche porte sur le nom, l'IP, la MAC, le fabricant et la note.
- **Catégorie, état, site :** listes déroulantes de la barre de filtres ; elles se combinent.
- **En ligne uniquement :** masque tous les appareils injoignables en ce moment. Votre navigateur mémorise ce
  choix.

Filtres et recherche s'appliquent de la même façon à la carte, au tableau et à l'export.

---

## 8. Connexion Internet et redirections de ports

![Détails du nœud Internet : données du routeur, état WAN, débits de synchronisation, ports ouverts et redirections par appareil](img/internet.webp)

Un clic sur le nœud **Internet** montre ce que le routeur indique sur la connexion : fabricant, modèle,
firmware, adresse publique, état de la connexion et débit. Si la connexion est coupée, le nœud Internet
apparaît hors ligne.

**IPv6 (WAN)** affiche l'adresse IPv6 propre du routeur et l'état IPv6 de la connexion, **Préfixe IPv6 (LAN)** le
réseau IPv6 du réseau domestique. fox_netmap ajoute automatiquement ce préfixe au scan, même si le fournisseur
le change.

En dessous, vous voyez **ce qui est accessible depuis Internet** :

- **Ports ouverts (Internet) :** redirections que les appareils ont eux-mêmes demandées au routeur (UPnP) – avec
  port externe, protocole et cible sur le réseau domestique.
- **Redirections de ports (interface FRITZ!Box, expérimental) :** redirections configurées à la main dans la
  FRITZ!Box, regroupées par appareil, par exemple `8006/tcp · IPv4 + IPv6 · Proxmox`. Des ports différents
  s'affichent sous la forme `externe → interne`. Cette liste n'apparaît que si l'administrateur a activé
  l'option expérimentale correspondante.
- **Services FRITZ!Box :** par exemple MyFRITZ! ou l'accès à distance à la FRITZ!Box elle-même.

Les mêmes redirections figurent pour chaque appareil sous **Redirections dans le routeur**. Si un appareil est
déclaré « hôte exposé » ou si son pare-feu IPv6 est entièrement ouvert, fox_netmap le signale clairement – bien
plus qu'un seul service est alors accessible depuis Internet.

> Conseil : parcourez cette liste de temps en temps. Chaque redirection est une porte ouverte ; celles qui ne
> servent plus devraient être supprimées dans le routeur.

---

## 9. Scanner

fox_netmap scanne à intervalle fixe (toutes les 15 minutes par défaut). L'en-tête indique quand a eu lieu le
dernier scan et quand aura lieu le prochain.

- **Scanner maintenant** lance un scan immédiatement. Selon le réseau, un scan dure de quelques secondes à
  quelques minutes.
- **Annuler le scan** arrête un scan en cours ; il s'arrête après l'étape en cours.
- Les nouveaux appareils, les appareils qui passent hors ligne et les ports modifiés sont enregistrés comme
  **événements**. Selon la configuration, fox_netmap envoie aussi une notification push pour les nouveaux
  appareils.
- Les appareils hors ligne depuis longtemps (30 jours par défaut) sont supprimés automatiquement.

- **Cluster Kubernetes (optionnel) :** si l'analyse du cluster est activée dans les paramètres, les pods
  du cluster apparaissent comme des appareils (catégorie « Container ») et sont rangés sous leur nœud.
  Les pods sont en lecture seule et ne déclenchent aucune alerte. La configuration est décrite dans le
  [manuel technique](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md#18-connect-a-kubernetes-cluster-w40).

---

## 10. Exporter et imprimer

Le menu **Exporter** de l'en-tête propose :

- **JSON** – tous les appareils avec toutes les informations, pour un traitement ultérieur. Le téléchargement est
  nommé `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC).
- **CSV** – tableau pour Excel ou LibreOffice (séparateur point-virgule).
- **PDF** – image de la carte et tableau des appareils dans un fichier PDF ; à côté, choisissez **portrait** ou
  **paysage**.
- **Imprimer** – vue optimisée pour l'impression via la boîte de dialogue du navigateur (aussi « Enregistrer en
  PDF »).

L'export contient les appareils affichés par votre recherche et vos filtres actuels.

---

## 11. Le journal

![Vue journal avec barre d'outils et messages d'un scan](img/log.webp)

La vue **Journal** montre ce que fox_netmap a fait à chaque scan – utile si un appareil manque ou si un routeur
ne répond pas. Les messages sont colorés par niveau (INFO, WARN, ERROR) et filtrables par niveau. Avec
**auto-refresh**, l'affichage se met à jour toutes les cinq secondes ; **Fichier journal** télécharge le
fichier complet, par exemple pour l'envoyer à l'administrateur.

---

## 12. Paramètres et affichage personnel

**Menu Compte :**

- **Clair/sombre** change le thème. Au prochain chargement de la page, le thème par défaut défini dans
  Paramètres → Général s'applique de nouveau.
- **Langue :** Deutsch, English, Français, Español, Italiano, Português. Ce choix est aussi enregistré comme langue
  par défaut pour tous les utilisateurs.

Votre navigateur mémorise les filtres, la disposition, le choix des colonnes et la légende – sur un autre
appareil, vous voyez l'affichage par défaut.

**Pour tous les utilisateurs** (roue dentée → onglet **Paramètres**) :

![Paramètres avec navigation à gauche et les groupes Général et Scan](img/einstellungen.webp)

Choisissez le groupe à gauche ; les champs sont à droite. Les modifications s'appliquent dès le scan suivant,
sans redémarrage. Les saisies sont vérifiées aussitôt ; les valeurs invalides (par exemple un réseau mal écrit)
sont signalées et non enregistrées.

| Groupe               | Ce que vous y réglez                                                                                                      |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Général              | thème et langue par défaut, niveau de détail du journal                                                                   |
| Scan                 | plages réseau, intervalle, ports vérifiés, durées de conservation, noms via mDNS, ports en IPv6, préfixe IPv6 automatique |
| TR-064 (FRITZ!Box)   | accès à la FRITZ!Box et aux répéteurs                                                                                     |
| SNMP                 | interrogation des switchs administrables                                                                                  |
| Proxmox VE           | machines virtuelles et conteneurs de Proxmox                                                                              |
| Alarmes              | notifications push pour les nouveaux appareils, liste d'exceptions                                                        |
| Exports, sites & VPN | export automatique, noms des plages réseau, adresses VPN                                                                  |
| OUI (fabricant)      | recherche en ligne des fabricants inconnus (désactivée par défaut)                                                        |
| Expérimental         | lire les redirections depuis l'interface FRITZ!Box (désactivé par défaut)                                                 |
| Jeton d'intégration  | autorise une vue en lecture seule à intégrer dans d'autres pages                                                          |

Les intégrations (FRITZ!Box, Proxmox, SNMP, alarmes, intégration web) sont généralement configurées par
l'administrateur ; les instructions pas à pas figurent dans le
[manuel technique](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md).
Mots de passe et clés ne sont plus jamais affichés après l'enregistrement ; un champ vide les laisse inchangés.

---

## 13. Questions fréquentes

**Un appareil manque.**
Est-il allumé et sur le même réseau ? Beaucoup d'appareils se mettent en veille et ne répondent qu'au bout d'un
moment. Lancez **Scanner maintenant** et vérifiez la recherche et les filtres (**En ligne uniquement**
est-il actif ?). Si l'appareil se trouve dans une autre plage réseau, celle-ci doit être saisie dans les
paramètres sous **Scan**.

**Un appareil n'affiche aucune adresse IPv6, seulement des « adresses temporaires ».**
L'appareil utilise des adresses aléatoires. fox_netmap n'affiche une telle adresse comme stable qu'après plus
d'une semaine d'existence – les adresses temporaires sont valables sept jours au plus. Les adresses dérivées de
l'adresse matérielle ou inscrites dans le service de noms apparaissent immédiatement.

**Un appareil s'appelle `PC-192-168-178-23` ou `PC-AA-00-00-00-00-47`.**
C'est un nom provisoire de la FRITZ!Box : l'appareil n'a pas transmis de nom lors de sa connexion. fox_netmap le
remplace automatiquement dès qu'il trouve un vrai nom. Le plus simple est de nommer l'appareil dans la
FRITZ!Box sous **Réseau domestique → Réseau** ; le nom apparaît ici après le scan suivant.

**Un appareil est hors ligne alors qu'il fonctionne.**
Certains appareils ne répondent pas à la recherche (par exemple en mode économie d'énergie). Si le routeur le
signale comme actif ou s'il répond sur l'un des services vérifiés, il compte comme en ligne. S'il reste hors
ligne, consultez le **Journal**.

**Un appareil apparaît deux fois.**
Le plus souvent, son adresse MAC a changé, par exemple à cause de « l'adresse Wi-Fi privée » des téléphones.
Supprimez l'entrée obsolète dans les détails (**Supprimer**). Sur le téléphone, une adresse fixe pour votre
Wi-Fi domestique aide.

**Un appareil est relié au mauvais nœud.**
Dans les détails, choisissez le bon appareil sous **Connecté à** et appuyez sur **Définir**. Pour plusieurs
appareils, cela se fait en une seule fois dans le tableau.

**La carte est confuse.**
Activez **Grouper par sous-réseau**, masquez les **enfants** des gros switchs ou choisissez la disposition
**Hiérarchique** ou **Grille**.

**« Trop de tentatives » à la connexion.**
Attendez 15 minutes puis réessayez.

**L'aide ne s'ouvre pas / une image manque.**
Rechargez la page. Si cela persiste, contactez l'administrateur.

---

## 14. Utilisation au clavier et accessibilité

- **Tab** et **Maj+Tab** déplacent le focus dans l'en-tête, les filtres, la carte et le tableau ; le focus est
  bien visible.
- **Entrée** ouvre menus et boutons ; **Échap** ferme les menus, le panneau latéral et l'aide et annule la mise
  en évidence sur la carte.
- Dans le tableau, **Entrée** ou **Espace** sur une ligne ouvre les détails. Sur un en-tête de colonne,
  **Entrée** trie ; **Alt+flèche gauche/droite** déplace la colonne.
- Tout ce que montre la carte est aussi disponible dans le tableau et les détails – entièrement sous forme de
  texte.
- L'état et la catégorie ne sont jamais indiqués par la seule couleur, mais aussi par une icône et un texte
  (« hors ligne »). Les deux thèmes respectent les exigences de contraste de la WCAG 2.1 AA.
- Si « réduire les animations » est activé dans le système d'exploitation, fox_netmap renonce aux animations.
- Les lecteurs d'écran annoncent les changements d'état du scan et les confirmations (par exemple après
  l'attribution de plusieurs appareils).

S'il manque quelque chose ou si une fonction est difficile à utiliser, signalez-le à l'administrateur ou via une
[issue dans le projet](https://github.com/KaiDeWitzka/fox_netmap/issues).

---

## 15. Glossaire

| Terme              | Explication                                                                                    |
| ------------------ | ---------------------------------------------------------------------------------------------- |
| Passerelle         | le routeur qui relie votre réseau à Internet                                                   |
| Adresse IP         | adresse d'un appareil sur le réseau, par exemple `10.0.0.30`                                   |
| Adresse MAC        | identifiant fixe de l'interface réseau d'un appareil, par exemple `aa:00:00:00:00:07`          |
| Sous-réseau        | une plage réseau, par exemple `10.0.0.0/24` (toutes les adresses de `10.0.0.0` à `10.0.0.255`) |
| Site               | nom d'une plage réseau, par exemple « Maison » ou « Résidence secondaire »                     |
| Port               | numéro d'un service sur un appareil, par exemple 443 pour une interface web chiffrée           |
| Redirection        | règle du routeur qui rend un service accessible depuis Internet                                |
| Hôte exposé        | réglage du routeur qui ouvre **tous** les ports d'un appareil vers Internet                    |
| Répéteur / mesh    | appareils qui étendent le Wi-Fi ; en mesh, routeur et répéteurs forment un seul réseau         |
| ULA                | adresse IPv6 locale (commence par `fd`), valable uniquement dans le réseau domestique          |
| Adresse temporaire | adresse IPv6 qu'un appareil change régulièrement pour protéger la vie privée (7 jours au plus) |
| VPN                | tunnel chiffré par lequel un appareil accède au réseau domestique depuis l'extérieur           |
| Conteneur / VM     | programmes ou ordinateurs complets qui tournent virtuellement sur un serveur                   |
| Fabricant (OUI)    | fabricant déduit des premiers chiffres de l'adresse MAC                                        |
| Intégration        | vue en lecture seule de la carte qu'on peut insérer dans d'autres pages (par exemple un wiki)  |
