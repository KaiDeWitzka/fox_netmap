# fox_netmap – Manuale utente

> Sprachen / Languages : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

Questo manuale spiega l'**uso** di fox_netmap. Installazione, collegamento a FRITZ!Box, Proxmox e altri sistemi,
aggiornamenti e risoluzione dei problemi per gli amministratori sono descritti nel
[manuale tecnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md)
(in inglese e tedesco). Il manuale è disponibile anche nell'app: pulsante **Aiuto** (icona del libro) in alto a
destra.

Tutte le immagini mostrano una rete di esempio inventata.

**Indice**

1. [Cosa mostra fox_netmap](#1-cosa-mostra-fox_netmap)
2. [Accesso e prima panoramica](#2-accesso-e-prima-panoramica)
3. [Leggere la mappa](#3-leggere-la-mappa)
4. [Usare la mappa](#4-usare-la-mappa)
5. [Visualizzare e modificare un dispositivo](#5-visualizzare-e-modificare-un-dispositivo)
6. [La tabella](#6-la-tabella)
7. [Cercare e filtrare](#7-cercare-e-filtrare)
8. [Connessione Internet e inoltri di porta](#8-connessione-internet-e-inoltri-di-porta)
9. [Scansione](#9-scansione)
10. [Esportare e stampare](#10-esportare-e-stampare)
11. [Il registro](#11-il-registro)
12. [Impostazioni e vista personale](#12-impostazioni-e-vista-personale)
13. [Domande frequenti](#13-domande-frequenti)
14. [Uso da tastiera e accessibilità](#14-uso-da-tastiera-e-accessibilità)
15. [Glossario](#15-glossario)

---

## 1. Cosa mostra fox_netmap

fox_netmap è una mappa della vostra rete domestica. L'app cerca regolarmente i dispositivi – router, ripetitori,
switch, computer, telefoni, televisori, stampanti, dispositivi smart home, macchine virtuali e container – e
mostra **cosa c'è nella rete, come è collegato e se è raggiungibile in questo momento**.

![Mappa della rete di esempio: Internet in alto, sotto il router, due ripetitori e uno switch con i dispositivi collegati; la legenda in basso a sinistra](img/karte.webp)

Potete per esempio:

- vedere a colpo d'occhio quali dispositivi sono online e quale è nuovo,
- capire a quale ripetitore o switch è collegato un dispositivo,
- scoprire quali servizi (porte aperte) offre un dispositivo e cosa il router apre verso Internet,
- assegnare stanza e nota ai dispositivi e condividere l'elenco come file o PDF.

fox_netmap **legge soltanto**. Non modifica nulla sui vostri dispositivi né sul router.

---

## 2. Accesso e prima panoramica

Aprite l'indirizzo che vi ha fornito l'amministratore (per esempio `http://<server>:8399`) e accedete con utente
e password. Dopo cinque tentativi errati fox_netmap blocca l'accesso per 15 minuti.

Per ogni utente vale un solo accesso: se accedete con lo stesso utente da un altro dispositivo o da un altro
browser, la sessione precedente termina e al clic successivo ricompare la pagina di accesso. Una sessione scade
comunque dopo 12 ore.

L'**intestazione** contiene, da sinistra a destra:

| Elemento                       | A cosa serve                                                             |
| ------------------------------ | ------------------------------------------------------------------------ |
| Logo e numero di versione      | mostra quale versione è in esecuzione                                    |
| **Mappa · Tabella · Registro** | cambia vista                                                             |
| Campo di ricerca               | cerca per nome, IP, MAC, produttore o nota                               |
| Riga della scansione           | ora dell'ultima e della prossima scansione                               |
| **Scansiona ora**              | avvia subito una scansione (durante la scansione: **Annulla scansione**) |
| **Esporta**                    | JSON, CSV, PDF (verticale o orizzontale) e stampa                        |
| Ingranaggio                    | apre le impostazioni                                                     |
| Icona del libro                | apre questo manuale                                                      |
| **Account**                    | chiaro/scuro, lingua, disconnessione                                     |

Sotto si trova la **barra dei filtri** (categoria, stato, sede, **Solo online**). Accanto è indicato quanti
dispositivi comprende la selezione attuale, per esempio «19 dispositivi · 18 online · 1 offline».

Un clic su un dispositivo apre a destra il **pannello laterale** con le schede **Dettagli** e **Impostazioni**.
**Esc** o la × lo chiudono.

---

## 3. Leggere la mappa

La mappa mostra ogni dispositivo come un cerchio con un'**icona della categoria** e due righe di testo: in alto
il nome, sotto `IP · categoria`. I nomi lunghi vengono abbreviati con «…»; il nome completo compare passando con
il mouse. La **legenda** in basso a sinistra spiega tutte le icone e le linee – un clic su «Legenda» la apre o
la chiude.

| Vedete                                             | Significato                                                                                      |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Cerchio con globo in cima                          | **Internet**, con il vostro indirizzo pubblico sotto (`WAN …`)                                   |
| Cerchio con anello marcato nel colore d'accento    | **Gateway** – il router che vi collega a Internet                                                |
| Cerchio con bordo chiaro                           | ripetitore o access point                                                                        |
| Cerchio sbiadito con bordo tratteggiato, «offline» | il dispositivo non è raggiungibile in questo momento                                             |
| Linea continua                                     | collegamento via cavo (LAN)                                                                      |
| Linea tratteggiata                                 | collegamento Wi-Fi                                                                               |
| Linea punteggiata                                  | collegamento powerline (tramite la rete elettrica)                                               |
| Linea molto tenue                                  | collegamento tra due sedi (per esempio via VPN)                                                  |
| `(+5)` accanto al nome                             | a questo dispositivo sono collegati 5 dispositivi nascosti (vedi [sezione 4](#4-usare-la-mappa)) |
| Badge «VPN»                                        | il dispositivo è collegato via VPN                                                               |

Le linee mostrano **a cosa è collegato un dispositivo**: al router, a un ripetitore, a uno switch oppure – per
macchine virtuali e container – al server su cui girano. Da dove fox_netmap ricava questa informazione è
indicato nei dettagli alla voce «Connesso a» (vedi [sezione 5](#5-visualizzare-e-modificare-un-dispositivo)).

Con la mappa molto rimpicciolita compaiono solo i nomi dei nodi importanti (router, switch, gateway, Internet).
Ingrandendo appaiono tutte le etichette.

![La stessa mappa con il tema scuro](img/karte-dunkel.webp)

---

## 4. Usare la mappa

- **Spostare e ingrandire:** trascinate lo sfondo con il mouse; rotellina o gesto a due dita per lo zoom.
- **Cliccare un dispositivo:** il dispositivo e i suoi collegamenti diretti vengono evidenziati, il resto si
  attenua e a destra si aprono i dettagli. Un clic sullo sfondo o **Esc** annulla l'evidenziazione.
- **Spostare un dispositivo:** trascinate un nodo in un altro punto. La posizione viene salvata.
- **Scegliere un layout** (barra degli strumenti in basso a sinistra):
  - **auto** (predefinito) dispone ad albero: Internet in alto, poi router, ripetitori e switch, poi i
    dispositivi finali. Se avete spostato dispositivi a mano, «auto» usa le vostre posizioni.
  - **Gerarchico** dispone sempre ad albero.
  - **Force**, **Cerchi**, **Cerchio**, **Griglia** dispongono liberamente, ad anelli, in cerchio o a griglia.
  - In «auto» e «Gerarchico» le linee sono a gradini con angoli arrotondati, negli altri layout dritte.
  - Il pulsante **Layout** (con icona a freccia) cancella tutte le posizioni manuali e riordina.
- **Raggruppa per sottorete:** racchiude i dispositivi di ogni intervallo di rete in una cornice con rete, sede
  e numero. Con più di 25 dispositivi è attivo automaticamente all'inizio.
- **Nascondi senza IP** (attivo per impostazione predefinita): i dispositivi di cui si conosce solo un nome ma
  nessun indirizzo IP non compaiono sulla mappa. La tabella li mostra sempre.
- **Nascondere i dispositivi collegati:** per router, switch o ripetitore i dettagli offrono il pulsante
  **Nascondi figli**. La mappa diventa più leggibile; il nodo mostra allora `(+N)`. **Mostra figli** li
  ripristina.

Il vostro browser ricorda tutte queste impostazioni.

---

## 5. Visualizzare e modificare un dispositivo

![Dettagli del server «pve»: stato, rete, dispositivo, tempo, porte aperte, inoltri nel router e modifica](img/geraet.webp)

Un clic su un dispositivo – sulla mappa o nella tabella – apre i **dettagli**:

- **Intestazione:** nome, stato (online/offline) e categoria. Sotto, **Rilevato tramite** spiega perché
  fox_netmap ha assegnato questa categoria (per esempio «porta aperta 8006»).
- **Rete:** indirizzo IP e IPv6, indirizzo MAC, intervallo di rete, tipo di collegamento (per esempio
  `LAN · LAN 2` o `WLAN · 5 GHz`), **Connesso a** e se il dispositivo è collegato via VPN.
- **Nessun IP?** Se una macchina virtuale o un container è in funzione su Proxmox ma fox_netmap non riesce a
  conoscerne l'indirizzo IP, il campo **IP** ne indica il motivo, per esempio «l'agente guest QEMU non risponde».
  Si risolve in Proxmox o nella macchina virtuale stessa.
- **IPv6:** gli indirizzi IPv6 stabili del dispositivo, ciascuno con il suo tipo: **globale** (raggiungibile da
  Internet) o **locale (ULA)** (solo rete domestica). Molti dispositivi cambiano inoltre ogni giorno **indirizzi
  temporanei**; vengono solo contati («+2 indirizzo/i temporaneo/i») e non salvati.
- **Wi-Fi:** per i dispositivi Wi-Fi anche banda, qualità del segnale in percentuale, velocità e se si trova
  nella rete ospiti – se il router fornisce questi valori.
- **Dettagli mesh:** se forniti dalla FRITZ!Box, il pannello mostra l'ultima velocità RX/TX e la velocità massima, i segnali
  in dBm, la banda e lo standard Wi-Fi supportato, oltre a modello, produttore e firmware dei nodi mesh. Per i
  ripetitori, le connessioni al nodo padre attuale sono ordinate per stato attivo, LAN e velocità massima. Lo standard derivato
  da `phymodes` indica le capacità supportate, non necessariamente la connessione negoziata. Indipendentemente dallo stato del dispositivo, la velocità RX/TX è etichettata come «Ultima velocità mesh» (anche nell'elenco degli uplink);
  la velocità massima e il timestamp dei dati mesh restano visibili.
- **Dispositivo:** nome, produttore, sede, stanza, origine (da dove fox_netmap conosce il dispositivo) e nota.
- **Tempo:** quando il dispositivo è stato visto la prima e l'ultima volta.
- **Porte aperte (locali):** servizi che il dispositivo offre nella rete domestica, per esempio `22 ssh`. Se un
  dispositivo offre un'interfaccia web, il suo nome in tabella e nei dettagli è un link (`http`/`https`).
- **Porte aperte (IPv6 globale):** servizi che il dispositivo offre sul suo indirizzo IPv6 globale, controllati
  dalla rete domestica. Se una porta è inoltrata via IPv6 nel router, accanto compare «inoltrata nel router»;
  questi servizi sono raggiungibili da Internet. Se per il dispositivo il firewall IPv6 è aperto (host esposto o
  prefisso), una nota in rosso avverte che **tutte** le porte IPv6 mostrate sono raggiungibili. In **Inoltri nel
  router** ogni inoltro IPv6 indica se il servizio risponde via IPv6. Per impostazione predefinita il controllo avviene ogni 6 ore e subito quando il dispositivo riceve un nuovo
  indirizzo o cambia un inoltro IPv6; «ultimo controllo» indica il momento.
- **Inoltri nel router:** servizi di questo dispositivo che il router inoltra verso Internet (vedi
  [sezione 8](#8-connessione-internet-e-inoltri-di-porta)).
- **Dispositivi collegati:** per router, switch, ripetitore o server, i dispositivi collegati – come link.
- **Cronologia** ed **Eventi:** quando il dispositivo è andato online/offline, era nuovo o ha cambiato porte.

**Modifica** (in fondo ai dettagli):

- Impostare la **categoria** a mano. Una categoria impostata da voi ha la precedenza sul riconoscimento
  automatico.
- Inserire una **nota** e una **stanza** (per esempio «Piano terra soggiorno», al massimo 64 caratteri) e
  **Salva**. La stanza compare nella tabella e nell'esportazione, non sulla mappa. Una scansione non la
  sovrascrive.
- **Connesso a:** se l'assegnazione è sbagliata, scegliete il dispositivo giusto e premete **Imposta**. **auto**
  restituisce l'assegnazione a fox_netmap. La vostra scelta ha la precedenza su tutto ciò che fox_netmap
  determina da sé.
- **Elimina** rimuove il dispositivo con cronologia, porte ed eventi (dopo conferma). Se è ancora in rete,
  ricompare alla scansione successiva – utile per vecchi dispositivi rimossi da tempo.

---

## 6. La tabella

![Vista tabella con hostname, IP, MAC, categoria, stato, connesso a, origine e ultimo avvistamento](img/tabelle.webp)

La **tabella** elenca tutti i dispositivi, anche quelli senza indirizzo IP. Un clic su una riga apre i dettagli.

- **Colonne:** visibili per impostazione predefinita: hostname (con icona e produttore sotto), IP, MAC,
  categoria, stato, connesso a, origine e ultimo avvistamento. Il menu **Colonne** mostra o nasconde IPv6,
  produttore, sottorete, sede, stanza, porte e nota; **Ripristina predefinite** reimposta la selezione.
- **Ordinare:** clic sull'intestazione della colonna (un altro clic inverte l'ordine).
- **Ordine e larghezza:** trascinare un'intestazione sposta la colonna; trascinare il separatore tra due
  intestazioni cambia la larghezza. Il browser ricorda entrambe le cose.
- **Modalità modifica:** pulsante **Modifica** in alto a sinistra. Potete quindi cambiare **categoria**, **nota**
  e **stanza** direttamente nella tabella; ogni modifica viene salvata subito. Nota e stanza sono sempre
  visibili in questa modalità.
- **Assegnare più dispositivi:** spuntate le righe (la casella nell'intestazione seleziona tutto), scegliete in
  alto in **Connesso a** il router, lo switch o il ripetitore e premete **Imposta**. La modifica vale per tutti i
  dispositivi spuntati oppure – se creerebbe un ciclo – per nessuno.
- **Container e macchine virtuali** sono rientrati (↳) direttamente sotto il server su cui girano, anche su più
  livelli.
- I dispositivi con indirizzo MAC sconosciuto (per esempio via VPN) mostrano «–» come MAC.

---

## 7. Cercare e filtrare

- **Ricerca:** scrivete nel campo di ricerca; mappa e tabella mostrano subito solo i dispositivi corrispondenti.
  La ricerca riguarda nome, IP, MAC, produttore e nota.
- **Categoria, stato, sede:** elenchi a discesa nella barra dei filtri; si possono combinare.
- **Solo online:** nasconde tutti i dispositivi non raggiungibili in questo momento. Il browser ricorda la
  scelta.

Filtri e ricerca valgono allo stesso modo per mappa, tabella ed esportazione.

---

## 8. Connessione Internet e inoltri di porta

![Dettagli del nodo Internet: dati del router, stato WAN, velocità di sincronizzazione, porte aperte e inoltri per dispositivo](img/internet.webp)

Un clic sul nodo **Internet** mostra cosa riporta il router sulla connessione: produttore, modello, firmware,
indirizzo pubblico, stato della connessione e velocità. Se la connessione è interrotta, il nodo Internet appare
offline.

**IPv6 (WAN)** mostra l'indirizzo IPv6 del router e lo stato IPv6 della connessione, **Prefisso IPv6 (LAN)** la
rete IPv6 della rete domestica. fox_netmap aggiunge automaticamente questo prefisso alla scansione, anche se il
fornitore lo cambia.

Sotto vedete **cosa è raggiungibile da Internet**:

- **Porte aperte (Internet):** inoltri che i dispositivi hanno richiesto da sé al router (UPnP) – con porta
  esterna, protocollo e destinazione nella rete domestica.
- **Inoltri di porta (interfaccia FRITZ!Box, sperimentale):** inoltri configurati a mano nel FRITZ!Box,
  raggruppati per dispositivo, per esempio `8006/tcp · IPv4 + IPv6 · Proxmox`. Se le porte differiscono compare
  `esterna → interna`. Questo elenco appare solo se l'amministratore ha attivato la relativa opzione
  sperimentale.
- **Servizi FRITZ!Box:** per esempio MyFRITZ! o l'accesso remoto al FRITZ!Box stesso.

Gli stessi inoltri sono elencati per ogni dispositivo in **Inoltri nel router**. Se un dispositivo è impostato
come «host esposto» o il suo firewall IPv6 è completamente aperto, fox_netmap lo segnala chiaramente – in quel
caso da Internet è raggiungibile molto più di un singolo servizio.

> Suggerimento: controllate questo elenco di tanto in tanto. Ogni inoltro è una porta aperta; quelli non più
> necessari andrebbero rimossi nel router.

---

## 9. Scansione

fox_netmap esegue una scansione a intervalli fissi (ogni 15 minuti per impostazione predefinita). L'intestazione
indica quando c'è stata l'ultima scansione e quando ci sarà la prossima.

- **Scansiona ora** avvia subito una scansione. A seconda della rete dura da pochi secondi a pochi minuti.
- **Annulla scansione** interrompe una scansione in corso; si ferma dopo il passaggio attuale.
- Nuovi dispositivi, dispositivi che vanno offline e porte modificate vengono registrati come **eventi**. A
  seconda della configurazione, fox_netmap invia anche una notifica push per i nuovi dispositivi.
- I dispositivi offline da molto tempo (30 giorni per impostazione predefinita) vengono rimossi
  automaticamente.

- **Cluster Kubernetes (opzionale):** se l'analisi del cluster è attivata nelle impostazioni, i pod del
  cluster compaiono come dispositivi (categoria «Container») e vengono ordinati sotto il loro nodo. I pod
  sono solo in lettura e non generano allarmi. La configurazione è descritta nel
  [manuale tecnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md#18-connect-a-kubernetes-cluster-w40).

---

## 10. Esportare e stampare

Il menu **Esporta** nell'intestazione offre:

- **JSON** – tutti i dispositivi con tutti i dati, per l'elaborazione successiva. Il download è denominato
  `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC).
- **CSV** – tabella per Excel o LibreOffice (separatore punto e virgola).
- **PDF** – immagine della mappa e tabella dei dispositivi in un file PDF; accanto si sceglie **verticale** o
  **orizzontale**.
- **Stampa** – vista ottimizzata per la stampa tramite la finestra di stampa del browser (lì anche «Salva come
  PDF»).

Vengono esportati i dispositivi mostrati dalla ricerca e dai filtri attuali.

---

## 11. Il registro

![Vista registro con barra degli strumenti e messaggi di una scansione](img/log.webp)

La vista **Registro** mostra cosa ha fatto fox_netmap a ogni scansione – utile se manca un dispositivo o un
router non risponde. I messaggi sono colorati per livello (INFO, WARN, ERROR) e filtrabili per livello. Con
**auto-refresh** la vista si aggiorna ogni cinque secondi; **File di registro** scarica il file completo, per
esempio per inviarlo all'amministratore.

---

## 12. Impostazioni e vista personale

**Menu Account:**

- **Chiaro/scuro** cambia il tema. Al successivo caricamento della pagina torna a valere il tema predefinito di
  Impostazioni → Generale.
- **Lingua:** Deutsch, English, Français, Español, Italiano, Português. La scelta viene salvata anche come lingua
  predefinita per tutti gli utenti.

Il browser ricorda filtri, layout, scelta delle colonne e legenda – su un altro dispositivo vedete la vista
predefinita.

**Per tutti gli utenti** (ingranaggio → scheda **Impostazioni**):

![Impostazioni con navigazione a sinistra e i gruppi Generale e Scansione](img/einstellungen.webp)

A sinistra scegliete il gruppo, a destra ci sono i campi. Le modifiche valgono dalla scansione successiva, senza
riavvio. I valori vengono controllati subito; quelli non validi (per esempio una rete scritta male) vengono
segnalati e non salvati.

| Gruppo                   | Cosa si imposta                                                                                                                   |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| Generale                 | tema e lingua predefiniti, livello di dettaglio del registro                                                                      |
| Scansione                | intervalli di rete, frequenza, porte controllate, tempi di conservazione, nomi via mDNS, porte via IPv6, prefisso IPv6 automatico |
| TR-064 (FRITZ!Box)       | accesso al FRITZ!Box e ai ripetitori                                                                                              |
| SNMP                     | interrogazione degli switch gestiti                                                                                               |
| Proxmox VE               | macchine virtuali e container di Proxmox                                                                                          |
| Allarmi                  | notifiche push per nuovi dispositivi, elenco delle eccezioni                                                                      |
| Esportazioni, siti e VPN | esportazione automatica, nomi degli intervalli di rete, indirizzi VPN                                                             |
| OUI (produttore)         | ricerca online dei produttori sconosciuti (disattivata per impostazione predefinita)                                              |
| Sperimentale             | leggere gli inoltri dall'interfaccia FRITZ!Box (disattivato per impostazione predefinita)                                         |
| Token di incorporamento  | abilita una vista in sola lettura da incorporare in altre pagine                                                                  |

Le integrazioni (FRITZ!Box, Proxmox, SNMP, allarmi, incorporamento) di solito le configura l'amministratore; le
istruzioni passo passo sono nel
[manuale tecnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md).
Password e chiavi non vengono più mostrate dopo il salvataggio; un campo vuoto le lascia invariate.

---

## 13. Domande frequenti

**Manca un dispositivo.**
È acceso e nella stessa rete? Molti dispositivi vanno in standby e rispondono solo dopo un po'. Avviate
**Scansiona ora** e controllate ricerca e filtri (è attivo **Solo online**?). Se il dispositivo si trova in un
altro intervallo di rete, questo va inserito nelle impostazioni in **Scansione**.

**Un dispositivo non mostra alcun indirizzo IPv6, solo «indirizzi temporanei».**
Il dispositivo usa indirizzi casuali. fox_netmap mostra un indirizzo del genere come stabile solo quando esiste da
più di una settimana: gli indirizzi temporanei valgono al massimo sette giorni. Gli indirizzi ricavati
dall'indirizzo hardware o presenti nel servizio dei nomi compaiono subito.

**Un dispositivo si chiama `PC-192-168-178-23` o `PC-AA-00-00-00-00-47`.**
È un nome provvisorio del FRITZ!Box: il dispositivo non ha inviato alcun nome durante la connessione. fox_netmap
lo sostituisce automaticamente appena trova un nome vero. Il modo più semplice è assegnare un nome al
dispositivo nel FRITZ!Box in **Rete domestica → Rete**; comparirà qui dopo la scansione successiva.

**Un dispositivo risulta offline anche se è acceso.**
Alcuni dispositivi non rispondono alla ricerca (per esempio in modalità risparmio energetico). Se il router lo
indica come attivo o risponde su uno dei servizi controllati, conta come online. Se resta offline, guardate il
**Registro**.

**Un dispositivo compare due volte.**
Di solito il suo indirizzo MAC è cambiato, per esempio a causa dell'«indirizzo Wi-Fi privato» dei telefoni.
Eliminate la voce obsoleta nei dettagli (**Elimina**). Sul telefono aiuta un indirizzo fisso per la rete Wi-Fi
di casa.

**Un dispositivo è collegato al nodo sbagliato.**
Nei dettagli scegliete il dispositivo giusto in **Connesso a** e premete **Imposta**. Per più dispositivi si fa
in un solo passaggio nella tabella.

**La mappa è confusa.**
Attivate **Raggruppa per sottorete**, nascondete i **figli** degli switch grandi o scegliete il layout
**Gerarchico** o **Griglia**.

**«Troppi tentativi» all'accesso.**
Attendete 15 minuti e riprovate.

**L'aiuto non si apre / manca un'immagine.**
Ricaricate la pagina. Se il problema persiste, rivolgetevi all'amministratore.

---

## 14. Uso da tastiera e accessibilità

- **Tab** e **Maiusc+Tab** spostano il focus tra intestazione, filtri, mappa e tabella; il focus è ben visibile.
- **Invio** apre menu e pulsanti; **Esc** chiude i menu, il pannello laterale e l'aiuto e annulla
  l'evidenziazione sulla mappa.
- Nella tabella **Invio** o **Spazio** su una riga apre i dettagli. Su un'intestazione di colonna **Invio**
  ordina; **Alt+freccia sinistra/destra** sposta la colonna.
- Tutto ciò che mostra la mappa è disponibile anche nella tabella e nei dettagli – lì interamente come testo.
- Stato e categoria non sono mai indicati solo dal colore, ma anche da icona e testo («offline»). Entrambi i temi
  rispettano i requisiti di contrasto di WCAG 2.1 AA.
- Se nel sistema operativo è attivo «riduci movimento», fox_netmap rinuncia alle animazioni.
- Gli screen reader annunciano le variazioni dello stato della scansione e le conferme (per esempio dopo
  l'assegnazione di più dispositivi).

Se manca qualcosa o qualcosa è difficile da usare, segnalatelo all'amministratore o come
[issue nel progetto](https://github.com/KaiDeWitzka/fox_netmap/issues).

---

## 15. Glossario

| Termine              | Spiegazione                                                                                          |
| -------------------- | ---------------------------------------------------------------------------------------------------- |
| Gateway              | il router che collega la vostra rete a Internet                                                      |
| Indirizzo IP         | indirizzo di un dispositivo nella rete, per esempio `10.0.0.30`                                      |
| Indirizzo MAC        | identificativo fisso dell'interfaccia di rete di un dispositivo, per esempio `aa:00:00:00:00:07`     |
| Sottorete            | un intervallo di rete, per esempio `10.0.0.0/24` (tutti gli indirizzi da `10.0.0.0` a `10.0.0.255`)  |
| Sede                 | nome di un intervallo di rete, per esempio «Casa» o «Casa vacanze»                                   |
| Porta                | numero di un servizio su un dispositivo, per esempio 443 per un'interfaccia web cifrata              |
| Inoltro di porta     | regola del router che rende raggiungibile un servizio da Internet                                    |
| Host esposto         | impostazione del router che apre **tutte** le porte di un dispositivo verso Internet                 |
| Ripetitore / mesh    | dispositivi che estendono il Wi-Fi; in una rete mesh router e ripetitori lavorano come un'unica rete |
| ULA                  | indirizzo IPv6 locale (inizia con `fd`), valido solo nella rete domestica                            |
| Indirizzo temporaneo | indirizzo IPv6 che un dispositivo cambia regolarmente per tutelare la privacy (al massimo 7 giorni)  |
| VPN                  | tunnel cifrato tramite cui un dispositivo accede alla rete domestica dall'esterno                    |
| Container / VM       | programmi o interi computer eseguiti in modo virtuale su un server                                   |
| Produttore (OUI)     | produttore ricavato dalle prime cifre dell'indirizzo MAC                                             |
| Incorporamento       | vista in sola lettura della mappa inseribile in altre pagine (per esempio un wiki)                   |
