# fox_netmap – Manual de usuario

> Sprachen / Languages : [Deutsch](02-benutzerhandbuch.md) · [English](02-benutzerhandbuch.en.md) · [Français](02-benutzerhandbuch.fr.md) · [Español](02-benutzerhandbuch.es.md) · [Italiano](02-benutzerhandbuch.it.md) · [Português](02-benutzerhandbuch.pt.md)

Este manual explica el **uso** de fox_netmap. La instalación, la conexión con la FRITZ!Box, Proxmox y otros
sistemas, las actualizaciones y la resolución de problemas para administradores se describen en el
[manual técnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md)
(en inglés y alemán). También puede abrir este manual dentro de la aplicación: botón **Ayuda** (icono de libro)
arriba a la derecha.

Todas las imágenes muestran una red de ejemplo inventada.

**Contenido**

1. [Qué muestra fox_netmap](#1-qué-muestra-fox_netmap)
2. [Iniciar sesión y primera vista](#2-iniciar-sesión-y-primera-vista)
3. [Leer el mapa](#3-leer-el-mapa)
4. [Usar el mapa](#4-usar-el-mapa)
5. [Ver y editar un dispositivo](#5-ver-y-editar-un-dispositivo)
6. [La tabla](#6-la-tabla)
7. [Buscar y filtrar](#7-buscar-y-filtrar)
8. [Conexión a Internet y redirecciones de puertos](#8-conexión-a-internet-y-redirecciones-de-puertos)
9. [Escanear](#9-escanear)
10. [Exportar e imprimir](#10-exportar-e-imprimir)
11. [El registro](#11-el-registro)
12. [Configuración y vista personal](#12-configuración-y-vista-personal)
13. [Preguntas frecuentes](#13-preguntas-frecuentes)
14. [Uso con teclado y accesibilidad](#14-uso-con-teclado-y-accesibilidad)
15. [Glosario](#15-glosario)

---

## 1. Qué muestra fox_netmap

fox_netmap es un mapa de su red doméstica. La aplicación busca dispositivos con regularidad – router,
repetidores, switches, ordenadores, móviles, televisores, impresoras, dispositivos domóticos, máquinas virtuales
y contenedores – y muestra **qué hay en la red, cómo está conectado y si está accesible en este momento**.

![Mapa de la red de ejemplo: Internet arriba, debajo el router, dos repetidores y un switch con los dispositivos conectados; la leyenda abajo a la izquierda](img/karte.webp)

Con él puede, por ejemplo:

- ver de un vistazo qué dispositivos están en línea y cuál es nuevo,
- averiguar a qué repetidor o switch está conectado un dispositivo,
- saber qué servicios (puertos abiertos) ofrece un dispositivo y qué abre el router hacia Internet,
- añadir una habitación y una nota a los dispositivos y compartir la lista como archivo o PDF.

fox_netmap **solo lee**. No cambia nada en sus dispositivos ni en su router.

---

## 2. Iniciar sesión y primera vista

Abra la dirección que le ha dado el administrador (por ejemplo `http://<server>:8399`) e inicie sesión con
usuario y contraseña. Tras cinco intentos fallidos, fox_netmap bloquea el inicio de sesión durante 15 minutos.

Cada usuario solo puede tener una sesión activa: si inicia sesión con el mismo usuario en otro dispositivo o en
otro navegador, la sesión anterior termina y allí vuelve a aparecer la página de inicio de sesión al siguiente
clic. Además, una sesión caduca a las 12 horas.

La **cabecera** contiene, de izquierda a derecha:

| Elemento                     | Para qué sirve                                                              |
| ---------------------------- | --------------------------------------------------------------------------- |
| Logotipo y número de versión | muestra qué versión se está ejecutando                                      |
| **Mapa · Tabla · Registro**  | cambia la vista                                                             |
| Campo de búsqueda            | busca por nombre, IP, MAC, fabricante o nota                                |
| Línea de escaneo             | hora del último y del próximo escaneo                                       |
| **Escanear ahora**           | inicia un escaneo inmediatamente (durante el escaneo: **Cancelar escaneo**) |
| **Exportar**                 | JSON, CSV, PDF (vertical u horizontal) e impresión                          |
| Engranaje                    | abre la configuración                                                       |
| Icono de libro               | abre este manual                                                            |
| **Cuenta**                   | claro/oscuro, idioma, cerrar sesión                                         |

Debajo está la **barra de filtros** (categoría, estado, sede, **Solo en línea**). Al lado se indica cuántos
dispositivos incluye la selección actual, por ejemplo «19 dispositivos · 18 en línea · 1 sin conexión».

Al hacer clic en un dispositivo se abre a la derecha el **panel lateral** con las pestañas **Detalles** y
**Configuración**. **Esc** o la × lo cierran de nuevo.

---

## 3. Leer el mapa

El mapa muestra cada dispositivo como un círculo con un **icono de categoría** y dos líneas de texto: arriba el
nombre, debajo `IP · categoría`. Los nombres largos se acortan con «…»; el nombre completo aparece al pasar el
ratón por encima. La **leyenda** abajo a la izquierda explica todos los iconos y líneas – un clic en «Leyenda»
la abre o la cierra.

| Ve                                                   | Significado                                                                       |
| ---------------------------------------------------- | --------------------------------------------------------------------------------- |
| Círculo con globo terráqueo arriba del todo          | **Internet**, con su dirección pública debajo (`WAN …`)                           |
| Círculo con anillo marcado en color de acento        | **Puerta de enlace** – el router que le conecta a Internet                        |
| Círculo con borde claro                              | repetidor o punto de acceso                                                       |
| Círculo pálido con borde discontinuo, «sin conexión» | el dispositivo no está accesible en este momento                                  |
| Línea continua                                       | conexión por cable (LAN)                                                          |
| Línea discontinua                                    | conexión Wi-Fi                                                                    |
| Línea de puntos                                      | conexión PLC (por la instalación eléctrica)                                       |
| Línea muy pálida                                     | conexión entre dos sedes (por ejemplo por VPN)                                    |
| `(+5)` junto al nombre                               | hay 5 dispositivos ocultos conectados a este (véase [sección 4](#4-usar-el-mapa)) |
| Distintivo «VPN»                                     | el dispositivo está conectado por VPN                                             |

Las líneas muestran **a qué está conectado un dispositivo**: al router, a un repetidor, a un switch o – en el
caso de máquinas virtuales y contenedores – al servidor en el que se ejecutan. De dónde sabe esto fox_netmap se
indica en los detalles en «Conectado a» (véase [sección 5](#5-ver-y-editar-un-dispositivo)).

Con el mapa muy alejado solo se muestran los nombres de los nodos importantes (router, switches, puerta de
enlace, Internet). Al acercarse aparecen todas las etiquetas.

![El mismo mapa con el tema oscuro](img/karte-dunkel.webp)

---

## 4. Usar el mapa

- **Desplazar y ampliar:** arrastre el fondo con el ratón; rueda del ratón o gesto con dos dedos para ampliar.
- **Hacer clic en un dispositivo:** el dispositivo y sus conexiones directas se resaltan, el resto se atenúa y
  los detalles se abren a la derecha. Un clic en el fondo o **Esc** lo deshace.
- **Mover un dispositivo:** arrastre un nodo a otro lugar. La posición queda guardada.
- **Elegir una distribución** (barra de herramientas abajo a la izquierda):
  - **auto** (predeterminado) ordena como árbol: Internet arriba, luego router, repetidores y switches, luego
    los dispositivos finales. Si ha movido dispositivos a mano, «auto» usa sus posiciones.
  - **Jerárquico** ordena siempre como árbol.
  - **Force**, **Círculos**, **Círculo**, **Cuadrícula** ordenan libremente, en anillos, en círculo o en
    cuadrícula.
  - En «auto» y «Jerárquico» las líneas van escalonadas con esquinas redondeadas; en las demás, rectas.
  - El botón **Layout** (con icono de flecha) borra todas las posiciones manuales y vuelve a ordenar.
- **Agrupar por subred:** enmarca los dispositivos de cada rango de red, con red, sede y cantidad. Con más de 25
  dispositivos se activa automáticamente al principio.
- **Ocultar sin IP** (activado por defecto): los dispositivos de los que solo se conoce un nombre, pero no una
  dirección IP, no aparecen en el mapa. La tabla los muestra siempre.
- **Ocultar dispositivos conectados:** en un router, switch o repetidor, los detalles ofrecen el botón
  **Ocultar hijos**. El mapa queda más claro; el nodo muestra entonces `(+N)`. **Mostrar hijos** los recupera.

Su navegador recuerda todos estos ajustes.

---

## 5. Ver y editar un dispositivo

![Detalles del servidor «pve»: estado, red, dispositivo, tiempo, puertos abiertos, redirecciones en el router y edición](img/geraet.webp)

Un clic en un dispositivo – en el mapa o en la tabla – abre los **detalles**:

- **Cabecera:** nombre, estado (en línea/sin conexión) y categoría. Debajo, **Detectado por** explica por qué
  fox_netmap asignó esta categoría (por ejemplo «puerto abierto 8006»).
- **Red:** dirección IP e IPv6, dirección MAC, rango de red, tipo de conexión (por ejemplo `LAN · LAN 2` o
  `WLAN · 5 GHz`), **Conectado a** y si el dispositivo está conectado por VPN.
- **¿Sin IP?** Si una máquina virtual o un contenedor está en marcha en Proxmox, pero fox_netmap no puede averiguar
  su dirección IP, el campo **IP** indica el motivo, por ejemplo «el agente invitado QEMU no responde». Se corrige
  en Proxmox o en la propia máquina virtual.
- **IPv6:** las direcciones IPv6 estables del dispositivo, cada una con su tipo: **global** (accesible desde
  Internet) o **local (ULA)** (solo red doméstica). Muchos dispositivos cambian además cada día de **direcciones
  temporales**; solo se cuentan («+2 dirección(es) temporal(es)») y no se guardan.
- **Wi-Fi:** en dispositivos Wi-Fi, además la banda, la calidad de señal en porcentaje, la velocidad y si está en
  la red de invitados – si el router facilita estos valores.
- **Detalles mesh:** si la FRITZ!Box los proporciona, el panel muestra la última tasa RX/TX y la tasa máxima, las
  señales en dBm, la banda y el estándar Wi-Fi compatible, además del modelo, fabricante y firmware de los nodos
  mesh. En los repetidores, las conexiones con el nodo padre actual se ordenan por estado activo, LAN y tasa máxima. El
  estándar derivado de `phymodes` indica capacidades compatibles, no necesariamente la conexión negociada. Independientemente del estado del dispositivo, la tasa RX/TX se etiqueta como «Última tasa mesh» (también en la lista de enlaces ascendentes);
  la tasa máxima y la marca temporal de los datos mesh permanecen visibles.
- **Dispositivo:** nombre, fabricante, sede, habitación, origen (de dónde conoce fox_netmap el dispositivo) y
  nota.
- **Tiempo:** cuándo se vio el dispositivo por primera y por última vez.
- **Puertos abiertos (local):** servicios que el dispositivo ofrece en la red doméstica, por ejemplo `22 ssh`.
  Si un dispositivo ofrece una interfaz web, su nombre en la tabla y en los detalles es un enlace
  (`http`/`https`).
- **Puertos abiertos (IPv6 global):** servicios que el dispositivo ofrece en su dirección IPv6 global,
  comprobados desde la red doméstica. Si un puerto está redirigido por IPv6 en el router, aparece «redirigido en
  el router» al lado; esos servicios son accesibles desde Internet. Si el cortafuegos IPv6 está abierto para el
  dispositivo (host expuesto o prefijo), una nota en rojo indica que **todos** los puertos IPv6 mostrados son
  accesibles. En **Redirecciones en el router**, cada redirección IPv6 indica si el servicio responde por IPv6. Por defecto se comprueba cada 6 horas y de inmediato cuando el dispositivo recibe una dirección nueva o cambia
  una redirección IPv6; «última comprobación» indica el momento.
- **Redirecciones en el router:** servicios de este dispositivo que el router redirige a Internet (véase
  [sección 8](#8-conexión-a-internet-y-redirecciones-de-puertos)).
- **Dispositivos conectados:** en un router, switch, repetidor o servidor, los dispositivos que cuelgan de él –
  como enlaces.
- **Historial** y **Eventos:** cuándo el dispositivo pasó a en línea/sin conexión, fue nuevo o cambiaron sus
  puertos.

**Editar** (al final de los detalles):

- Fijar la **categoría** a mano. Una categoría que usted fija tiene prioridad sobre la detección automática.
- Introducir una **nota** y una **habitación** (por ejemplo «Planta baja salón», como máximo 64 caracteres) y
  **Guardar**. La habitación aparece en la tabla y en la exportación, no en el mapa. Un escaneo no la
  sobrescribe.
- **Conectado a:** si la asignación es incorrecta, elija el dispositivo correcto y pulse **Establecer**. **auto**
  devuelve la asignación a fox_netmap. Su elección tiene prioridad sobre todo lo que fox_netmap determina por sí
  mismo.
- **Eliminar** borra el dispositivo con su historial, puertos y eventos (tras confirmación). Si sigue en la red,
  reaparece en el siguiente escaneo – útil para dispositivos antiguos que ya no existen.

---

## 6. La tabla

![Vista de tabla con nombre de host, IP, MAC, categoría, estado, conectado a, origen y visto por última vez](img/tabelle.webp)

La **tabla** lista todos los dispositivos, también los que no tienen dirección IP. Un clic en una fila abre los
detalles.

- **Columnas:** visibles por defecto: nombre de host (con icono y fabricante debajo), IP, MAC, categoría,
  estado, conectado a, origen y visto por última vez. El menú **Columnas** muestra u oculta IPv6, fabricante,
  subred, sede, habitación, puertos y nota; **Restablecer valores predeterminados** restaura la selección.
- **Ordenar:** clic en la cabecera de columna (otro clic invierte el orden).
- **Orden y anchura:** arrastrar una cabecera mueve la columna; arrastrar el separador entre dos cabeceras cambia
  la anchura. Su navegador recuerda ambas cosas.
- **Modo edición:** botón **Editar** arriba a la izquierda. Después puede cambiar **categoría**, **nota** y
  **habitación** directamente en la tabla; cada cambio se guarda al instante. Nota y habitación se muestran
  siempre en este modo.
- **Asignar varios dispositivos:** marque las filas (la casilla de la cabecera selecciona todas), elija arriba en
  **Conectado a** el router, switch o repetidor y pulse **Establecer**. El cambio se aplica a todos los
  dispositivos marcados o – si crearía un bucle – a ninguno.
- **Contenedores y máquinas virtuales** aparecen sangrados (↳) justo debajo del servidor en el que se
  ejecutan, en varios niveles.
- Los dispositivos cuya dirección MAC se desconoce (por ejemplo por VPN) muestran «–» como MAC.

---

## 7. Buscar y filtrar

- **Búsqueda:** escriba en el campo de búsqueda; el mapa y la tabla muestran al instante solo los dispositivos
  que coinciden. Se busca en nombre, IP, MAC, fabricante y nota.
- **Categoría, estado, sede:** listas desplegables de la barra de filtros; se pueden combinar.
- **Solo en línea:** oculta todos los dispositivos que no están accesibles en este momento. Su navegador recuerda
  la elección.

Los filtros y la búsqueda se aplican por igual al mapa, a la tabla y a la exportación.

---

## 8. Conexión a Internet y redirecciones de puertos

![Detalles del nodo Internet: datos del router, estado WAN, velocidades de sincronización, puertos abiertos y redirecciones por dispositivo](img/internet.webp)

Un clic en el nodo **Internet** muestra lo que el router informa sobre la conexión: fabricante, modelo,
firmware, dirección pública, estado de la conexión y velocidad. Si la conexión está caída, el nodo Internet
aparece sin conexión.

**IPv6 (WAN)** muestra la dirección IPv6 propia del router y el estado IPv6 de la conexión, **Prefijo IPv6 (LAN)**
la red IPv6 de la red doméstica. fox_netmap añade este prefijo al escaneo automáticamente, aunque el proveedor lo
cambie.

Debajo verá **qué es accesible desde Internet**:

- **Puertos abiertos (Internet):** redirecciones que los propios dispositivos han solicitado al router (UPnP) –
  con puerto externo, protocolo y destino en la red doméstica.
- **Redirecciones de puertos (interfaz FRITZ!Box, experimental):** redirecciones configuradas a mano en la
  FRITZ!Box, agrupadas por dispositivo, por ejemplo `8006/tcp · IPv4 + IPv6 · Proxmox`. Si los puertos difieren,
  se muestra `externo → interno`. Esta lista solo aparece si el administrador ha activado la opción experimental
  correspondiente.
- **Servicios FRITZ!Box:** por ejemplo MyFRITZ! o el acceso remoto a la propia FRITZ!Box.

Las mismas redirecciones aparecen en cada dispositivo en **Redirecciones en el router**. Si un dispositivo está
configurado como «host expuesto» o su cortafuegos IPv6 está completamente abierto, fox_netmap lo señala
claramente – en ese caso es accesible desde Internet mucho más que un solo servicio.

> Consejo: revise esta lista de vez en cuando. Cada redirección es una puerta abierta; las que ya no se
> necesitan deberían eliminarse en el router.

---

## 9. Escanear

fox_netmap escanea a intervalos fijos (cada 15 minutos por defecto). La cabecera indica cuándo fue el último
escaneo y cuándo será el siguiente.

- **Escanear ahora** inicia un escaneo inmediatamente. Según la red, un escaneo dura desde unos segundos hasta
  unos minutos.
- **Cancelar escaneo** detiene un escaneo en curso; se para tras el paso actual.
- Los dispositivos nuevos, los que pasan a sin conexión y los puertos modificados se registran como
  **eventos**. Según la configuración, fox_netmap envía además una notificación push por los dispositivos
  nuevos.
- Los dispositivos sin conexión durante mucho tiempo (30 días por defecto) se eliminan automáticamente.

- **Clúster de Kubernetes (opcional):** si el análisis del clúster está activado en los ajustes, los pods
  del clúster aparecen como dispositivos (categoría «Container») y se ordenan bajo su nodo. Los pods son
  de solo lectura y no generan alertas. La configuración está descrita en el
  [manual técnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md#18-connect-a-kubernetes-cluster-w40).

---

## 10. Exportar e imprimir

El menú **Exportar** de la cabecera ofrece:

- **JSON** – todos los dispositivos con todos los datos, para procesarlos después. La descarga se llama
  `YYYY-MM-DD_HH-MM-SS_netmap.json` (UTC).
- **CSV** – tabla para Excel o LibreOffice (separada por punto y coma).
- **PDF** – imagen del mapa y tabla de dispositivos en un archivo PDF; al lado elige **vertical** u
  **horizontal**.
- **Imprimir** – vista optimizada para impresión mediante el diálogo de impresión del navegador (allí también
  «Guardar como PDF»).

Se exportan los dispositivos que muestran su búsqueda y sus filtros actuales.

---

## 11. El registro

![Vista de registro con barra de herramientas y mensajes de un escaneo](img/log.webp)

La vista **Registro** muestra lo que fox_netmap hizo en cada escaneo – útil si falta un dispositivo o un router
no responde. Los mensajes se colorean por nivel (INFO, WARN, ERROR) y se pueden filtrar por él. Con
**auto-refresh** la vista se actualiza cada cinco segundos; **Archivo de registro** descarga el archivo
completo, por ejemplo para enviarlo al administrador.

---

## 12. Configuración y vista personal

**Menú Cuenta:**

- **Claro/oscuro** cambia el tema. Al volver a cargar la página se aplica de nuevo el tema predeterminado de
  Configuración → General.
- **Idioma:** Deutsch, English, Français, Español, Italiano, Português. La elección se guarda también como idioma
  predeterminado para todos los usuarios.

Su navegador recuerda los filtros, la distribución, la selección de columnas y la leyenda – en otro
dispositivo verá la vista predeterminada.

**Para todos los usuarios** (engranaje → pestaña **Configuración**):

![Configuración con navegación a la izquierda y los grupos General y Escaneo](img/einstellungen.webp)

A la izquierda elige el grupo; a la derecha están los campos. Los cambios se aplican a partir del siguiente
escaneo, sin reiniciar. Las entradas se comprueban al instante; los valores no válidos (por ejemplo una red mal
escrita) se marcan y no se guardan.

| Grupo                       | Qué se ajusta allí                                                                                                                 |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| General                     | tema e idioma predeterminados, nivel de detalle del registro                                                                       |
| Escaneo                     | rangos de red, intervalo, puertos comprobados, plazos de conservación, nombres por mDNS, puertos por IPv6, prefijo IPv6 automático |
| TR-064 (FRITZ!Box)          | acceso a la FRITZ!Box y a los repetidores                                                                                          |
| SNMP                        | consulta de switches gestionables                                                                                                  |
| Proxmox VE                  | máquinas virtuales y contenedores de Proxmox                                                                                       |
| Alarmas                     | notificaciones push por dispositivos nuevos, lista de excepciones                                                                  |
| Exportaciones, sitios y VPN | exportación automática, nombres de rangos de red, direcciones VPN                                                                  |
| OUI (fabricante)            | consulta en línea de fabricantes desconocidos (desactivada por defecto)                                                            |
| Experimental                | leer redirecciones desde la interfaz de la FRITZ!Box (desactivado por defecto)                                                     |
| Token de incrustación       | habilita una vista de solo lectura para incrustarla en otras páginas                                                               |

Las integraciones (FRITZ!Box, Proxmox, SNMP, alarmas, incrustación) suele configurarlas el administrador; las
instrucciones paso a paso están en el
[manual técnico](https://github.com/KaiDeWitzka/fox_netmap/blob/main/docs/07-technikerhandbuch.en.md).
Las contraseñas y claves no se vuelven a mostrar después de guardarlas; un campo vacío las deja sin cambios.

---

## 13. Preguntas frecuentes

**Falta un dispositivo.**
¿Está encendido y en la misma red? Muchos dispositivos entran en reposo y solo responden pasado un tiempo. Pulse
**Escanear ahora** y compruebe la búsqueda y los filtros (¿está activo **Solo en línea**?). Si el dispositivo
está en otro rango de red, ese rango debe introducirse en la configuración en **Escaneo**.

**Un dispositivo no muestra ninguna dirección IPv6, solo «direcciones temporales».**
El dispositivo usa direcciones aleatorias. fox_netmap solo muestra una de ellas como estable cuando existe desde
hace más de una semana: las direcciones temporales son válidas siete días como máximo. Las direcciones derivadas
de la dirección de hardware o registradas en el servicio de nombres aparecen de inmediato.

**Un dispositivo se llama `PC-192-168-178-23` o `PC-AA-00-00-00-00-47`.**
Es un nombre provisional de la FRITZ!Box: el dispositivo no envió ningún nombre al conectarse. fox_netmap lo
sustituye automáticamente en cuanto encuentra un nombre real. Lo más sencillo es dar un nombre al dispositivo en
la FRITZ!Box en **Red doméstica → Red**; aparecerá aquí tras el siguiente escaneo.

**Un dispositivo aparece sin conexión aunque funciona.**
Algunos dispositivos no responden a la búsqueda (por ejemplo en modo de ahorro de energía). Si el router lo
indica como activo o responde en uno de los servicios comprobados, cuenta como en línea. Si sigue sin conexión,
consulte el **Registro**.

**Un dispositivo aparece dos veces.**
Normalmente ha cambiado su dirección MAC, por ejemplo por la «dirección Wi-Fi privada» de los móviles. Elimine
la entrada obsoleta en los detalles (**Eliminar**). En el móvil ayuda usar una dirección fija para su Wi-Fi
doméstica.

**Un dispositivo cuelga del nodo equivocado.**
En los detalles elija el dispositivo correcto en **Conectado a** y pulse **Establecer**. Para varios
dispositivos se puede hacer de una vez en la tabla.

**El mapa está desordenado.**
Active **Agrupar por subred**, oculte los **hijos** de los switches grandes o elija la distribución
**Jerárquico** o **Cuadrícula**.

**«Demasiados intentos» al iniciar sesión.**
Espere 15 minutos y vuelva a intentarlo.

**La ayuda no se abre / falta una imagen.**
Recargue la página. Si persiste, contacte con el administrador.

---

## 14. Uso con teclado y accesibilidad

- **Tab** y **Mayús+Tab** mueven el foco por la cabecera, los filtros, el mapa y la tabla; el foco es
  claramente visible.
- **Intro** abre menús y botones; **Esc** cierra los menús, el panel lateral y la ayuda y quita el resaltado del
  mapa.
- En la tabla, **Intro** o **Espacio** sobre una fila abre los detalles. Sobre una cabecera de columna **Intro**
  ordena; **Alt+flecha izquierda/derecha** mueve la columna.
- Todo lo que muestra el mapa está también en la tabla y en los detalles – allí completo como texto.
- El estado y la categoría nunca se distinguen solo por el color, sino también por icono y texto («sin
  conexión»). Ambos temas cumplen los requisitos de contraste de WCAG 2.1 AA.
- Si en el sistema operativo está activado «reducir movimiento», fox_netmap prescinde de las animaciones.
- Los lectores de pantalla anuncian los cambios del estado del escaneo y las confirmaciones (por ejemplo tras
  asignar varios dispositivos).

Si echa algo en falta o algo es difícil de usar, comuníquelo al administrador o como
[issue en el proyecto](https://github.com/KaiDeWitzka/fox_netmap/issues).

---

## 15. Glosario

| Término               | Explicación                                                                                               |
| --------------------- | --------------------------------------------------------------------------------------------------------- |
| Puerta de enlace      | el router que conecta su red a Internet                                                                   |
| Dirección IP          | dirección de un dispositivo en la red, por ejemplo `10.0.0.30`                                            |
| Dirección MAC         | identificador fijo de la interfaz de red de un dispositivo, por ejemplo `aa:00:00:00:00:07`               |
| Subred                | un rango de red, por ejemplo `10.0.0.0/24` (todas las direcciones de `10.0.0.0` a `10.0.0.255`)           |
| Sede                  | nombre de un rango de red, por ejemplo «Casa» o «Apartamento de vacaciones»                               |
| Puerto                | número de un servicio en un dispositivo, por ejemplo 443 para una interfaz web cifrada                    |
| Redirección de puerto | regla del router que hace accesible un servicio desde Internet                                            |
| Host expuesto         | ajuste del router que abre **todos** los puertos de un dispositivo a Internet                             |
| Repetidor / malla     | dispositivos que amplían el Wi-Fi; en malla, router y repetidores funcionan como una sola red             |
| ULA                   | dirección IPv6 local (empieza por `fd`), válida solo en la red doméstica                                  |
| Dirección temporal    | dirección IPv6 que un dispositivo cambia con regularidad para proteger la privacidad (7 días como máximo) |
| VPN                   | túnel cifrado por el que un dispositivo accede a la red doméstica desde fuera                             |
| Contenedor / VM       | programas u ordenadores completos que se ejecutan de forma virtual en un servidor                         |
| Fabricante (OUI)      | fabricante deducido de los primeros dígitos de la dirección MAC                                           |
| Incrustación          | vista de solo lectura del mapa que se puede insertar en otras páginas (por ejemplo una wiki)              |
