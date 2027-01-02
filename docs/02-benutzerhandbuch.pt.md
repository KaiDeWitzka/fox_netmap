# fox_netmap – Manual do utilizador

> Sprachen / Languages : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

Este manual explica a **utilização** do fox_netmap. A instalação, a ligação à FRITZ!Box, ao Proxmox e a outros
sistemas, as atualizações e a resolução de problemas para administradores estão descritas no
[manual técnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md)
(em inglês e alemão). Também pode abrir este manual na aplicação: botão **Ajuda** (ícone de livro) no canto
superior direito.

Todas as imagens mostram uma rede de exemplo inventada.

**Conteúdo**

1. [O que o fox_netmap mostra](#1-o-que-o-fox_netmap-mostra)
2. [Iniciar sessão e primeira visão geral](#2-iniciar-sessão-e-primeira-visão-geral)
3. [Ler o mapa](#3-ler-o-mapa)
4. [Usar o mapa](#4-usar-o-mapa)
5. [Ver e editar um dispositivo](#5-ver-e-editar-um-dispositivo)
6. [A tabela](#6-a-tabela)
7. [Pesquisar e filtrar](#7-pesquisar-e-filtrar)
8. [Ligação à Internet e reencaminhamentos de portas](#8-ligação-à-internet-e-reencaminhamentos-de-portas)
9. [Varredura](#9-varredura)
10. [Exportar e imprimir](#10-exportar-e-imprimir)
11. [O log](#11-o-log)
12. [Configurações e vista pessoal](#12-configurações-e-vista-pessoal)
13. [Perguntas frequentes](#13-perguntas-frequentes)
14. [Utilização com teclado e acessibilidade](#14-utilização-com-teclado-e-acessibilidade)
15. [Glossário](#15-glossário)

---

## 1. O que o fox_netmap mostra

O fox_netmap é um mapa da sua rede doméstica. A aplicação procura regularmente dispositivos – router,
repetidores, switches, computadores, telemóveis, televisores, impressoras, dispositivos de casa inteligente,
máquinas virtuais e contentores – e mostra **o que está na rede, como está ligado e se está acessível neste
momento**.

![Mapa da rede de exemplo: Internet no topo, por baixo o router, dois repetidores e um switch com os dispositivos ligados; a legenda no canto inferior esquerdo](img/karte.webp)

Pode, por exemplo:

- ver de relance que dispositivos estão online e qual é novo,
- descobrir a que repetidor ou switch um dispositivo está ligado,
- saber que serviços (portas abertas) um dispositivo oferece e o que o router abre para a Internet,
- atribuir divisão e nota aos dispositivos e partilhar a lista como ficheiro ou PDF.

O fox_netmap **apenas lê**. Não altera nada nos seus dispositivos nem no router.

---

## 2. Iniciar sessão e primeira visão geral

Abra o endereço que o administrador lhe indicou (por exemplo `http://<server>:8399`) e inicie sessão com
utilizador e palavra-passe. Após cinco tentativas erradas, o fox_netmap bloqueia o início de sessão durante
15 minutos.

Cada utilizador só pode ter uma sessão ativa: se iniciar sessão com o mesmo utilizador noutro dispositivo ou noutro
navegador, a sessão anterior termina e aí volta a aparecer a página de início de sessão no clique seguinte. Uma
sessão também expira após 12 horas.

O **cabeçalho** contém, da esquerda para a direita:

| Elemento                    | Para que serve                                                                 |
| --------------------------- | ------------------------------------------------------------------------------ |
| Logótipo e número da versão | mostra que versão está em execução                                             |
| **Mapa · Tabela · Log**     | muda a vista                                                                   |
| Campo de pesquisa           | pesquisa por nome, IP, MAC, fabricante ou nota                                 |
| Linha da varredura          | hora da última e da próxima varredura                                          |
| **Escanear agora**          | inicia uma varredura de imediato (durante a varredura: **Cancelar varredura**) |
| **Exportar**                | JSON, CSV, PDF (retrato ou paisagem) e impressão                               |
| Roda dentada                | abre as configurações                                                          |
| Ícone de livro              | abre este manual                                                               |
| **Conta**                   | claro/escuro, idioma, terminar sessão                                          |

Por baixo está a **barra de filtros** (categoria, estado, local, **Apenas online**). Ao lado indica-se quantos
dispositivos a seleção atual contém, por exemplo «19 dispositivos · 18 online · 1 offline».

Um clique num dispositivo abre à direita o **painel lateral** com os separadores **Detalhes** e
**Configurações**. **Esc** ou o × fecham-no.

---

## 3. Ler o mapa

O mapa mostra cada dispositivo como um círculo com um **ícone da categoria** e duas linhas de texto: em cima o
nome, por baixo `IP · categoria`. Nomes longos são encurtados com «…»; o nome completo aparece ao passar o rato
por cima. A **legenda** no canto inferior esquerdo explica todos os ícones e linhas – um clique em «Legenda»
abre-a ou fecha-a.

| Vê                                                 | Significado                                                               |
| -------------------------------------------------- | ------------------------------------------------------------------------- |
| Círculo com globo no topo                          | **Internet**, com o seu endereço público por baixo (`WAN …`)              |
| Círculo com anel forte na cor de destaque          | **Gateway** – o router que o liga à Internet                              |
| Círculo com contorno claro                         | repetidor ou ponto de acesso                                              |
| Círculo esbatido com contorno tracejado, «offline» | o dispositivo não está acessível neste momento                            |
| Linha contínua                                     | ligação por cabo (LAN)                                                    |
| Linha tracejada                                    | ligação Wi-Fi                                                             |
| Linha pontilhada                                   | ligação PLC (pela instalação elétrica)                                    |
| Linha muito ténue                                  | ligação entre dois locais (por exemplo por VPN)                           |
| `(+5)` junto ao nome                               | há 5 dispositivos ocultos ligados a este (ver [secção 4](#4-usar-o-mapa)) |
| Distintivo «VPN»                                   | o dispositivo está ligado por VPN                                         |

As linhas mostram **a que está ligado um dispositivo**: ao router, a um repetidor, a um switch ou – no caso de
máquinas virtuais e contentores – ao servidor onde correm. A origem desta informação aparece nos detalhes em
«Conectado a» (ver [secção 5](#5-ver-e-editar-um-dispositivo)).

Com o mapa muito afastado, só aparecem os nomes dos nós importantes (router, switches, gateway, Internet). Ao
aproximar, surgem todas as etiquetas.

![O mesmo mapa com o tema escuro](img/karte-dunkel.webp)

---

## 4. Usar o mapa

- **Deslocar e ampliar:** arraste o fundo com o rato; roda do rato ou gesto com dois dedos para ampliar.
- **Clicar num dispositivo:** o dispositivo e as suas ligações diretas ficam realçados, o resto esbate-se e os
  detalhes abrem-se à direita. Um clique no fundo ou **Esc** anula o realce.
- **Mover um dispositivo:** arraste um nó para outro sítio. A posição fica guardada.
- **Escolher uma disposição** (barra de ferramentas no canto inferior esquerdo):
  - **auto** (predefinição) organiza em árvore: Internet no topo, depois router, repetidores e switches, depois
    os dispositivos finais. Se moveu dispositivos à mão, «auto» usa as suas posições.
  - **Hierárquico** organiza sempre em árvore.
  - **Force**, **Círculos**, **Círculo**, **Grade** organizam livremente, em anéis, em círculo ou em grelha.
  - Em «auto» e «Hierárquico» as linhas seguem em degraus com cantos arredondados; nas outras, a direito.
  - O botão **Layout** (com ícone de seta) apaga todas as posições manuais e reorganiza.
- **Agrupar por sub-rede:** enquadra os dispositivos de cada intervalo de rede, com rede, local e número. Com
  mais de 25 dispositivos fica ativo automaticamente no início.
- **Ocultar sem IP** (ativo por predefinição): os dispositivos dos quais só se conhece um nome, sem endereço IP,
  não aparecem no mapa. A tabela mostra-os sempre.
- **Ocultar dispositivos ligados:** num router, switch ou repetidor, os detalhes oferecem o botão **Ocultar
  filhos**. O mapa fica mais claro; o nó mostra então `(+N)`. **Mostrar filhos** volta a mostrá-los.

O seu browser memoriza todas estas definições.

---

## 5. Ver e editar um dispositivo

![Detalhes do servidor «pve»: estado, rede, dispositivo, tempo, portas abertas, reencaminhamentos no router e edição](img/geraet.webp)

Um clique num dispositivo – no mapa ou na tabela – abre os **detalhes**:

- **Cabeçalho:** nome, estado (online/offline) e categoria. Por baixo, **Detetado por** explica por que motivo o
  fox_netmap atribuiu esta categoria (por exemplo «porta aberta 8006»).
- **Rede:** endereço IP e IPv6, endereço MAC, intervalo de rede, tipo de ligação (por exemplo `LAN · LAN 2` ou
  `WLAN · 5 GHz`), **Conectado a** e se o dispositivo está ligado por VPN.
- **Sem IP?** Se uma máquina virtual ou um contentor estiver em execução no Proxmox, mas o fox_netmap não conseguir
  saber o seu endereço IP, o campo **IP** indica o motivo, por exemplo «o agente convidado QEMU não responde». Isto
  resolve-se no Proxmox ou na própria máquina virtual.
- **IPv6:** os endereços IPv6 estáveis do dispositivo, cada um com o seu tipo: **global** (acessível a partir da
  Internet) ou **local (ULA)** (só rede doméstica). Muitos dispositivos mudam também diariamente de **endereços
  temporários**; são apenas contados («+2 endereço(s) temporário(s)») e não são guardados.
- **Wi-Fi:** em dispositivos Wi-Fi também banda, qualidade do sinal em percentagem, velocidade e se está na rede
  de convidados – se o router fornecer estes valores.
- **Detalhes mesh:** quando fornecidos pela FRITZ!Box, o painel mostra a última taxa RX/TX e a taxa máxima, os sinais
  em dBm, a banda e o padrão Wi-Fi suportado, além do modelo, fabricante e firmware dos nós mesh. Nos repetidores,
  as ligações ao nó pai atual são ordenadas por estado ativo, LAN e taxa máxima. O padrão derivado de `phymodes`
  indica capacidades suportadas, não necessariamente a ligação negociada. Independentemente do estado do dispositivo, a taxa RX/TX é identificada como «Última taxa mesh» (também na lista de uplinks);
  a taxa máxima e a data e hora dos dados mesh continuam visíveis.
- **Dispositivo:** nome, fabricante, local, divisão, origem (de onde o fox_netmap conhece o dispositivo) e nota.
- **Tempo:** quando o dispositivo foi visto pela primeira e pela última vez.
- **Portas abertas (locais):** serviços que o dispositivo oferece na rede doméstica, por exemplo `22 ssh`. Se um
  dispositivo oferecer uma interface web, o seu nome na tabela e nos detalhes é uma ligação (`http`/`https`).
- **Portas abertas (IPv6 global):** serviços que o dispositivo oferece no seu endereço IPv6 global – verificados
  a partir da rede doméstica. Se uma porta estiver reencaminhada por IPv6 no router, aparece «reencaminhada no
  router» ao lado; esses serviços estão acessíveis a partir da Internet. Se a firewall IPv6 estiver aberta para o
  dispositivo (anfitrião exposto ou prefixo), uma nota a vermelho indica que **todas** as portas IPv6 mostradas
  estão acessíveis. Em **Reencaminhamentos no router**, cada reencaminhamento IPv6 indica se o serviço responde por
  IPv6. Por predefinição, a verificação é feita a cada 6 horas e de imediato quando o dispositivo recebe um novo
  endereço ou muda um reencaminhamento IPv6; «última verificação» indica o momento.
- **Reencaminhamentos no router:** serviços deste dispositivo que o router reencaminha para a Internet (ver
  [secção 8](#8-ligação-à-internet-e-reencaminhamentos-de-portas)).
- **Dispositivos conectados:** num router, switch, repetidor ou servidor, os dispositivos ligados a ele – como
  ligações.
- **Histórico** e **Eventos:** quando o dispositivo ficou online/offline, era novo ou mudou de portas.

**Editar** (no fim dos detalhes):

- Definir a **categoria** à mão. Uma categoria definida por si tem prioridade sobre a deteção automática.
- Introduzir uma **nota** e uma **divisão** (por exemplo «R/C sala», no máximo 64 caracteres) e **Salvar**. A
  divisão aparece na tabela e na exportação, não no mapa. Uma varredura não a substitui.
- **Conectado a:** se a atribuição estiver errada, escolha o dispositivo certo e prima **Definir**. **auto**
  devolve a atribuição ao fox_netmap. A sua escolha tem prioridade sobre tudo o que o fox_netmap determina.
- **Excluir** remove o dispositivo com histórico, portas e eventos (após confirmação). Se ainda estiver na rede,
  reaparece na próxima varredura – útil para dispositivos antigos que já não existem.

---

## 6. A tabela

![Vista de tabela com hostname, IP, MAC, categoria, estado, conectado a, origem e visto pela última vez](img/tabelle.webp)

A **tabela** lista todos os dispositivos, também os que não têm endereço IP. Um clique numa linha abre os
detalhes.

- **Colunas:** visíveis por predefinição: hostname (com ícone e fabricante por baixo), IP, MAC, categoria,
  estado, conectado a, origem e visto pela última vez. O menu **Colunas** mostra ou oculta IPv6, fabricante,
  sub-rede, local, divisão, portas e nota; **Repor predefinição** repõe a seleção.
- **Ordenar:** clique no cabeçalho da coluna (novo clique inverte a ordem).
- **Ordem e largura:** arrastar um cabeçalho move a coluna; arrastar o separador entre dois cabeçalhos altera a
  largura. O browser memoriza ambas.
- **Modo de edição:** botão **Editar** no canto superior esquerdo. Pode então alterar **categoria**, **nota** e
  **divisão** diretamente na tabela; cada alteração é guardada de imediato. Nota e divisão estão sempre visíveis
  neste modo.
- **Atribuir vários dispositivos:** marque as linhas (a caixa do cabeçalho seleciona todas), escolha em cima em
  **Conectado a** o router, switch ou repetidor e prima **Definir**. A alteração aplica-se a todos os
  dispositivos marcados ou – se criasse um ciclo – a nenhum.
- **Contentores e máquinas virtuais** aparecem recuados (↳) logo abaixo do servidor onde correm, em vários
  níveis.
- Dispositivos com endereço MAC desconhecido (por exemplo por VPN) mostram «–» como MAC.

---

## 7. Pesquisar e filtrar

- **Pesquisa:** escreva no campo de pesquisa; o mapa e a tabela mostram de imediato só os dispositivos
  correspondentes. A pesquisa abrange nome, IP, MAC, fabricante e nota.
- **Categoria, estado, local:** listas pendentes na barra de filtros; podem ser combinadas.
- **Apenas online:** oculta todos os dispositivos que não estão acessíveis neste momento. O browser memoriza a
  escolha.

Filtros e pesquisa aplicam-se da mesma forma ao mapa, à tabela e à exportação.

---

## 8. Ligação à Internet e reencaminhamentos de portas

![Detalhes do nó Internet: dados do router, estado WAN, velocidades de sincronização, portas abertas e reencaminhamentos por dispositivo](img/internet.webp)

Um clique no nó **Internet** mostra o que o router indica sobre a ligação: fabricante, modelo, firmware,
endereço público, estado da ligação e velocidade. Se a ligação estiver em baixo, o nó Internet aparece offline.

**IPv6 (WAN)** mostra o endereço IPv6 próprio do router e o estado IPv6 da ligação, **Prefixo IPv6 (LAN)** a rede
IPv6 da rede doméstica. O fox_netmap acrescenta este prefixo à varredura automaticamente, mesmo que o operador o
mude.

Por baixo vê **o que é acessível a partir da Internet**:

- **Portas abertas (Internet):** reencaminhamentos que os próprios dispositivos pediram ao router (UPnP) – com
  porta externa, protocolo e destino na rede doméstica.
- **Reencaminhamentos de portas (interface FRITZ!Box, experimental):** reencaminhamentos configurados à mão na
  FRITZ!Box, agrupados por dispositivo, por exemplo `8006/tcp · IPv4 + IPv6 · Proxmox`. Se as portas forem
  diferentes, aparece `externa → interna`. Esta lista só aparece se o administrador tiver ativado a respetiva
  opção experimental.
- **Serviços FRITZ!Box:** por exemplo MyFRITZ! ou o acesso remoto à própria FRITZ!Box.

Os mesmos reencaminhamentos constam de cada dispositivo em **Reencaminhamentos no router**. Se um dispositivo
estiver definido como «anfitrião exposto» ou a sua firewall IPv6 estiver totalmente aberta, o fox_netmap
assinala-o claramente – nesse caso, muito mais do que um só serviço é acessível a partir da Internet.

> Dica: reveja esta lista de vez em quando. Cada reencaminhamento é uma porta aberta; os que já não são
> necessários devem ser removidos no router.

---

## 9. Varredura

O fox_netmap faz varreduras a intervalos fixos (a cada 15 minutos por predefinição). O cabeçalho indica quando
foi a última varredura e quando será a próxima.

- **Escanear agora** inicia uma varredura de imediato. Consoante a rede, demora de alguns segundos a alguns
  minutos.
- **Cancelar varredura** interrompe uma varredura em curso; para após o passo atual.
- Dispositivos novos, dispositivos que ficam offline e portas alteradas são registados como **eventos**.
  Consoante a configuração, o fox_netmap envia também uma notificação push para dispositivos novos.
- Dispositivos offline há muito tempo (30 dias por predefinição) são removidos automaticamente.

- **Cluster Kubernetes (opcional):** se a varredura do cluster estiver ativada nas configurações, os pods
  do cluster aparecem como dispositivos (categoria «Container») e são ordenados sob o seu nó. Os pods são
  apenas de leitura e não geram alertas. A configuração está descrita no
  [manual técnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md#18-connect-a-kubernetes-cluster-w40).

---

## 10. Exportar e imprimir

O menu **Exportar** no cabeçalho oferece:

- **JSON** – todos os dispositivos com todos os dados, para processamento posterior. A transferência é denominada
  `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC).
- **CSV** – tabela para Excel ou LibreOffice (separada por ponto e vírgula).
- **PDF** – imagem do mapa e tabela de dispositivos num ficheiro PDF; ao lado escolhe **retrato** ou
  **paisagem**.
- **Imprimir** – vista otimizada para impressão através da caixa de diálogo do browser (aí também «Guardar como
  PDF»).

São exportados os dispositivos que a pesquisa e os filtros atuais mostram.

---

## 11. O log

![Vista de log com barra de ferramentas e mensagens de uma varredura](img/log.webp)

A vista **Log** mostra o que o fox_netmap fez em cada varredura – útil se faltar um dispositivo ou um router não
responder. As mensagens são coloridas por nível (INFO, WARN, ERROR) e podem ser filtradas por nível. Com
**auto-refresh** a vista atualiza-se a cada cinco segundos; **Arquivo de log** descarrega o ficheiro completo,
por exemplo para o enviar ao administrador.

---

## 12. Configurações e vista pessoal

**Menu Conta:**

- **Claro/escuro** muda o tema. Ao voltar a carregar a página, aplica-se de novo o tema predefinido de
  Configurações → Geral.
- **Idioma:** Deutsch, English, Français, Español, Italiano, Português. A escolha é também guardada como idioma
  predefinido para todos os utilizadores.

O browser memoriza filtros, disposição, seleção de colunas e legenda – noutro dispositivo vê a vista
predefinida.

**Para todos os utilizadores** (roda dentada → separador **Configurações**):

![Configurações com navegação à esquerda e os grupos Geral e Varredura](img/einstellungen.webp)

À esquerda escolhe o grupo; à direita estão os campos. As alterações aplicam-se a partir da próxima varredura,
sem reiniciar. Os valores são verificados de imediato; valores inválidos (por exemplo uma rede mal escrita) são
assinalados e não são guardados.

| Grupo                     | O que se define                                                                                                                     |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Geral                     | tema e idioma predefinidos, nível de detalhe do log                                                                                 |
| Varredura                 | intervalos de rede, frequência, portas verificadas, prazos de conservação, nomes via mDNS, portas via IPv6, prefixo IPv6 automático |
| TR-064 (FRITZ!Box)        | acesso à FRITZ!Box e aos repetidores                                                                                                |
| SNMP                      | consulta de switches geridos                                                                                                        |
| Proxmox VE                | máquinas virtuais e contentores do Proxmox                                                                                          |
| Alarmes                   | notificações push para dispositivos novos, lista de exceções                                                                        |
| Exportações, locais e VPN | exportação automática, nomes dos intervalos de rede, endereços VPN                                                                  |
| OUI (fabricante)          | consulta online de fabricantes desconhecidos (desligada por predefinição)                                                           |
| Experimental              | ler reencaminhamentos da interface FRITZ!Box (desligado por predefinição)                                                           |
| Token de incorporação     | permite uma vista só de leitura para incorporar noutras páginas                                                                     |

As integrações (FRITZ!Box, Proxmox, SNMP, alarmes, incorporação) são normalmente configuradas pelo
administrador; as instruções passo a passo estão no
[manual técnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md).
Palavras-passe e chaves nunca voltam a ser mostradas depois de guardadas; um campo vazio deixa-as inalteradas.

---

## 13. Perguntas frequentes

**Falta um dispositivo.**
Está ligado e na mesma rede? Muitos dispositivos entram em repouso e só respondem passado algum tempo. Use
**Escanear agora** e verifique a pesquisa e os filtros (**Apenas online** está ativo?). Se o dispositivo estiver
noutro intervalo de rede, esse intervalo tem de ser introduzido nas configurações em **Varredura**.

**Um dispositivo não mostra nenhum endereço IPv6, só «endereços temporários».**
O dispositivo usa endereços aleatórios. O fox_netmap só mostra um endereço destes como estável quando existe há
mais de uma semana – os endereços temporários são válidos no máximo sete dias. Os endereços derivados do endereço
de hardware ou registados no serviço de nomes aparecem de imediato.

**Um dispositivo chama-se `PC-192-168-178-23` ou `PC-AA-00-00-00-00-47`.**
É um nome provisório da FRITZ!Box: o dispositivo não enviou nenhum nome ao ligar-se. O fox_netmap substitui-o
automaticamente assim que encontra um nome real. O mais simples é dar um nome ao dispositivo na FRITZ!Box em
**Rede doméstica → Rede**; o nome aparece aqui após a próxima varredura.

**Um dispositivo aparece offline embora esteja a funcionar.**
Alguns dispositivos não respondem à pesquisa (por exemplo em modo de poupança de energia). Se o router o indicar
como ativo ou se responder num dos serviços verificados, conta como online. Se continuar offline, consulte o
**Log**.

**Um dispositivo aparece duas vezes.**
Normalmente o endereço MAC mudou, por exemplo devido ao «endereço Wi-Fi privado» dos telemóveis. Apague a
entrada desatualizada nos detalhes (**Excluir**). No telemóvel ajuda usar um endereço fixo para o Wi-Fi de casa.

**Um dispositivo está ligado ao nó errado.**
Nos detalhes escolha o dispositivo certo em **Conectado a** e prima **Definir**. Para vários dispositivos isto
faz-se de uma só vez na tabela.

**O mapa está confuso.**
Ative **Agrupar por sub-rede**, oculte os **filhos** dos switches grandes ou escolha a disposição **Hierárquico**
ou **Grade**.

**«Demasiadas tentativas» ao iniciar sessão.**
Aguarde 15 minutos e tente novamente.

**A ajuda não abre / falta uma imagem.**
Recarregue a página. Se persistir, contacte o administrador.

---

## 14. Utilização com teclado e acessibilidade

- **Tab** e **Shift+Tab** movem o foco pelo cabeçalho, filtros, mapa e tabela; o foco é bem visível.
- **Enter** abre menus e botões; **Esc** fecha os menus, o painel lateral e a ajuda e anula o realce no mapa.
- Na tabela, **Enter** ou **Espaço** numa linha abre os detalhes. Num cabeçalho de coluna, **Enter** ordena;
  **Alt+seta esquerda/direita** move a coluna.
- Tudo o que o mapa mostra está também na tabela e nos detalhes – aí completo como texto.
- Estado e categoria nunca são indicados só pela cor, mas também por ícone e texto («offline»). Ambos os temas
  cumprem os requisitos de contraste da WCAG 2.1 AA.
- Se no sistema operativo estiver ativo «reduzir movimento», o fox_netmap dispensa as animações.
- Os leitores de ecrã anunciam as alterações do estado da varredura e as confirmações (por exemplo após atribuir
  vários dispositivos).

Se faltar algo ou algo for difícil de usar, comunique-o ao administrador ou como
[issue no projeto](https://github.com/KaiDeWitzka/fox_netmap/issues).

---

## 15. Glossário

| Termo               | Explicação                                                                                        |
| ------------------- | ------------------------------------------------------------------------------------------------- |
| Gateway             | o router que liga a sua rede à Internet                                                           |
| Endereço IP         | endereço de um dispositivo na rede, por exemplo `10.0.0.30`                                       |
| Endereço MAC        | identificador fixo da interface de rede de um dispositivo, por exemplo `aa:00:00:00:00:07`        |
| Sub-rede            | um intervalo de rede, por exemplo `10.0.0.0/24` (todos os endereços de `10.0.0.0` a `10.0.0.255`) |
| Local               | nome de um intervalo de rede, por exemplo «Casa» ou «Casa de férias»                              |
| Porta               | número de um serviço num dispositivo, por exemplo 443 para uma interface web encriptada           |
| Reencaminhamento    | regra do router que torna um serviço acessível a partir da Internet                               |
| Anfitrião exposto   | definição do router que abre **todas** as portas de um dispositivo para a Internet                |
| Repetidor / mesh    | dispositivos que ampliam o Wi-Fi; em mesh, router e repetidores funcionam como uma só rede        |
| ULA                 | endereço IPv6 local (começa por `fd`), válido só na rede doméstica                                |
| Endereço temporário | endereço IPv6 que um dispositivo muda regularmente para proteger a privacidade (no máximo 7 dias) |
| VPN                 | túnel encriptado através do qual um dispositivo acede à rede doméstica a partir do exterior       |
| Contentor / VM      | programas ou computadores inteiros que correm virtualmente num servidor                           |
| Fabricante (OUI)    | fabricante deduzido dos primeiros dígitos do endereço MAC                                         |
| Incorporação        | vista só de leitura do mapa que pode ser inserida noutras páginas (por exemplo uma wiki)          |
