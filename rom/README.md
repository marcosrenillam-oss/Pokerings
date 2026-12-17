# The Lord of the Rings · conversión total de Pokémon Oro HeartGold (NDS)

Esta carpeta contiene la vía ROM del proyecto: scripts que toman **tu** ROM de HeartGold, que nunca se
modifica, y generan `The Lord of the Rings.nds` junto con un parche xdelta. El motor web anterior está
archivado en la rama `archivo/motor-web`.

> **Nada de ROMs en el repositorio.** `.gitignore` excluye `*.nds`, `*.sav`, `rom/base/`, `rom/build/`
> y `rom/capturas/`. No se descarga ninguna ROM de Internet.

## ROM base identificada

| Campo | Valor |
|---|---|
| Juego | Pokémon Oro HeartGold, España (español), revisión 0 |
| Código | `IPKS`, fabricante `01`, título interno `POKEMON HG` |
| Tamaño | 134 217 728 bytes (128 MiB, sin recortar) |
| SHA-1 | `29f9682b7f08f9ee94fe9fa74f2a6cb7c64b0505` |
| MD5 | `f247e7aa0757828f55fda49eef5c65e9` |
| CRC32 | `84e882ff` |
| Integridad | CRC de cabecera `0x68BA` correcto; CRC del logo `0xCF56` correcto |
| Contenido | ARM9 de 0xBA2D0 bytes, 129 overlays ARM9, 513 archivos |

Para regenerar todo, la copia de trabajo debe estar en `rom/base/heartgold-ipks.nds`. `build.py` avisa
si el SHA-1 no coincide. Esta copia está en solo lectura (`chmod 444`).

## Cómo construir

```bash
pip install ndspy py-desmume numpy pillow
apt-get install xdelta3
cd rom/tools
python3 build.py
```

Salida en `rom/build/`:

- `The Lord of the Rings.nds`: la ROM modificada (127 252 168 bytes, porque ndspy recorta el relleno final).
- `The Lord of the Rings.xdelta`: el parche. Al generarlo, `build.py` lo aplica sobre la base y comprueba
  que reproduce la ROM byte a byte.

### Cómo jugarla

| Plataforma | Cómo |
|---|---|
| Chromebook / PC / navegador | Abre `rompatcher.js` (Rom Patcher JS, offline), aplica el `.xdelta` a tu ROM y carga el `.nds` resultante en melonDS, DeSmuME o desmume-wasm. |
| PC | melonDS o DeSmuME: Archivo → Abrir ROM. |
| Android | Aplica el parche con UniPatcher y abre el `.nds` con melonDS Android o DraStic. |

El parche solo vale para la ROM con el SHA-1 de arriba (sin recortar). Si tu copia está recortada (*trimmed*),
el parcheador avisará de que no coincide.

## Herramientas (evaluadas en este entorno: Ubuntu 24.04 x86-64, Python 3.13, Node 22, sin Wine/.NET)

| Herramienta | Licencia | Estado real aquí | Uso |
|---|---|---|---|
| **ndspy** 4.2 (RoadrunnerWMC) | GPL-3.0 | Funciona | Lee y escribe la ROM, el sistema de archivos y los NARC. |
| **py-desmume** 0.0.9 (DeSmuME 0.9.12) | GPL (DeSmuME) | Funciona sin pantalla | Arranca la ROM, la maneja con guiones y hace capturas. Es la verificación automática. |
| **xdelta3** 3.0.11 | Apache-2.0 | Funciona | Genera el parche. |
| **DSPRE** | AGPL-3.0 | No ejecutable (WinForms, Windows) | Su código C# se usa como especificación de formatos y desplazamientos de HGSS en español. |
| **dspre-mcp** (webadeva) | AGPL-3.0 | No integrado aún | Cubre textos, scripts, eventos, cabeceras, matrices, encuentros y entrenadores. No crea modelos 3D de mapas. Solo está validado con HG en inglés; necesita el binario `dsrom`. Candidato para eventos y textos. |
| **Pokémon DS Map Studio** | sin archivo LICENSE en el repositorio | No usable de forma automática | GUI en Java; para exportar NSBMD requiere `g3dcvtr`, que es propietario de Nintendo y no se puede descargar ni distribuir. |
| **pret/pokeheartgold** | sin licencia declarada | Usado como referencia (clon local) | Descompilación de la versión estadounidense: formatos de cabeceras, eventos, guiones y textos. Las direcciones del overlay 1 español son las de EE. UU. + 0x20. `tools/datos/charmap.txt` es su tabla de caracteres. |

**Ruta elegida:** modificación directa de la ROM española con scripts Python propios (`ndspy` y lectores y
escritores de formatos Nitro escritos aquí), verificada en DeSmuME sin intervención. No hace falta abrir
ninguna aplicación gráfica.

## Scripts (`rom/tools/`)

| Script | Qué hace |
|---|---|
| `romfs.py` | Resumen y árbol del sistema de archivos de la ROM. |
| `banner.py` | Títulos del banner en los 6 idiomas, con su CRC-16. |
| `btx.py` | Lector y escritor de texturas Nitro (BTX0/TEX0, también dentro de BMD0): diccionarios, formatos 4 y 16 colores, paletas BGR555. |
| `pixelart.py` | Paleta DS (k-means en Lab), reducción por color dominante y contorno de 1 px. |
| `frodo.py` | Prueba 2: convierte el Frodo del kit (`referencias/03-kit-jugable/arte/marcha.png`) al sprite de mundo del protagonista. |
| `build.py` | Construye la ROM y el parche. |
| `emu.py` | Emulador con guiones: `w N` (espera), `p A` (pulsa), `h left 16` (mantiene), `t X Y` (toque), `s nombre` (captura), `save` y `load`. |
| `intro.py` | Recorre sola la introducción (tutorial, discurso, nombre) hasta el cuarto del jugador. Funciona con la ROM base y con la modificada. |
| `nitro.py`, `nsbmd.py`, `bdhc.py` | Lectura y escritura de NARC, modelos NSBMD y alturas BDHC. |
| `terreno.py` | Generador propio de NSBMD (quads texturizados con display lists de la GPU), mapas (permisos + modelo + BDHC). |
| `hobbiton.py` | Prueba 3: Hobbiton (cabecera 60) y Bolsón Cerrado (cabecera 63): cabeceras, puertas, eventos, 18 interiores y el cuarto de Frodo. |
| `interiores.py` | Kit de interiores 3D: suelo, paredes por módulos y muebles como objetos; disposición de los 26 interiores y su colisión. |
| `bree.py` | Bree y Amon Sûl: pueblo de entramado, Poney Pisador, seto, torres, farolas, colina con terrazas y escaleras (modelo + BDHC propio), túmulo, 8 interiores y salidas a Hobbiton. |
| `comarca.py` | Exterior de Hobbiton al estilo de HGSS: suelo, caminos con borde ondulado, agua, puentes, árboles, setos, jardines con valla, smials 3D y edificios propios (molino, posada, almacén). |
| `frodo_eco.py` | Frodo dibujado sobre los fotogramas de Eco (todos los estados del protagonista). |
| `musica.py` | Músicas propias de Hobbiton (vals) y Bree (giga), como SSEQ nuevas en el archivo de sonido. |
| `pnj.py` | Personajes de la demo: sprites del kit, guiones y textos propios, escena de bienvenida. |
| `msgtext.py` | Archivos de texto de la 4.ª generación (cifrado, órdenes, tabla de caracteres). |
| `owtable.py` | Tabla de gráficos de personajes del overlay 1 (cartel, archivo de cada sprite). |

## Pruebas

### Prueba 1: ROM modificada mínima · **superada**

El banner dice «The Lord of the Rings / Tierra Media» y la cabecera `LOTR TIERRA`, con los CRC correctos.
Comprobado en DeSmuME: arranca y llega a la pantalla de título.

### Prueba 2: Frodo protagonista · **aprobada**

Versión aprobada (`FRODO_MODO=hgss`, por defecto): Frodo redibujado a la altura de Eco (23 px, pies en la
fila 29). Tiene paleta Lab de 15 colores, pasos al estilo de HGSS (el tronco sube 1 px y las piernas se
alternan) y el este es el oeste reflejado, como en el original. La cámara y el zoom no se tocan. Está
verificado en el emulador: 4 direcciones y animación al andar (`rom/capturas/prueba2-frodo-vs-eco.png`,
`prueba2-frodo-andando.gif`).

Alternativa probada y descartada (`FRODO_MODO=original`): tu sprite a escala 1:1 en 64x64 (38 px de alto).
Funciona en el juego (`btx.redimensionar`, y `owtable.poner_cartel` cambia el byte 2 de la clase 7 a `0x0A`),
pero no respeta las proporciones de HGSS.

La pose de guardar (`savehero`/`saveheroine`) también es Frodo.

**Nuevo aspecto (tras «el personaje se ve feo, el de Pokémon sí pega»):** `frodo_eco.py` dibuja a Frodo
sobre los fotogramas del propio Eco, así que tiene exactamente su contorno, proporciones, animación y
sombreado. Cambia los colores por zonas: la gorra pasa a ser pelo castaño con rizos, la chaqueta roja una
chaqueta verde, la camiseta una camisa blanca, el pantalón uno marrón y las zapatillas pies descalzos. Se
aplica a todos los estados del protagonista: andar, correr, bici, surf, pesca, escalera, guardar, lanzar,
celebrar y sacudir. Se escribe en los archivos del chico y de la chica. Comparación:
`rom/capturas/frodo_antes_despues.png`. El Frodo anterior, cuantizado desde el kit, sigue disponible con
`FRODO_MODO=hgss`.

### Prueba 3: Hobbiton · rediseño al estilo de HGSS, pendiente de tu aprobación visual

Evidencias: `rom/capturas/prueba4_rediseno.png` (sacadas del emulador con la ROM construida).

**Rediseño (tras tu revisión: «las casas son más 3D en Pokémon, los caminos no se ven igual, las cabezas
son más grandes»).** El exterior ya no pinta tu arte como textura: `comarca.py` lo reconstruye con los
elementos del propio motor y conserva el trazado aprobado (caminos, río, puertas y colisiones de la rejilla
del escenario):

- Suelo a la resolución de HGSS (16 téxeles por casilla) con la hierba y la tierra del tileset de Pueblo
  Primavera. El borde ondulado de los caminos sigue el perfil de la tira `road01_r` del juego: se calcula la
  distancia de cada téxel al camino. Hay esquinas redondeadas, diagonales suavizadas, agua con orilla y
  puentes de tablones. Las casillas de suelo iguales se comparten (790 únicas en 3 atlas de 16 colores) y las
  lisas van en tiras sin uniones en T, que en la DS dejan grietas.
- Árboles de HGSS (`tree01gs`, con la geometría medida en el mapa 0) donde tu arte tiene copas, y un
  Árbol de la Fiesta al doble de tamaño. Los huecos de una casilla llevan arbustos (`etc_a`).
- Jardines donde el arte tiene césped o huertos: flores de HGSS, surcos de huerto y valla de troncos
  (`fence_b`) en los lados que dan al camino. Así ninguna casilla bloqueada parece transitable.
- Smials en 3D: una loma de hierba con forma de semielipsoide y sombreado por vértice, y una fachada vertical
  en arco con la puerta redonda del color de tu arte y dos ventanas. Delante de cada puerta no hay árboles.
- Personajes con proporciones de HGSS: la cabeza ocupa la mitad del sprite (12-16 px de 23-27), como Eco
  (13 de 23). Afecta a Frodo, Sam, Pippin, el jardinero, la granjera y Gandalf.

Límites del motor medidos y respetados: modelo de cada bloque por debajo de 61 440 bytes (el máximo de los
mapas originales es 61 420), para lo que se usan vértices de 10 bits y tiras. Las texturas del exterior ocupan
160 KB y se ven bien en el emulador.

| Requisito | Estado (verificado en DeSmuME) |
|---|---|
| Protagonista | Frodo en 4 direcciones; cámara y zoom de HGSS sin tocar. |
| Casas, caminos, vegetación | Smials 3D, caminos y árboles de HGSS en el trazado de tu arte (Frodo pasa por detrás de árboles y lomas). |
| Colisiones | De la rejilla del escenario; las casillas sobre las puertas, bloqueadas. |
| Bolsón Cerrado | Puerta → interior 3D (suelo, paredes y muebles como objetos del juego), salida por el felpudo, puerta redonda al cuarto de Frodo. |
| Interior accesible | Sí: entrar, salir y volver a entrar. |
| PNJ | Sam, jardinero, granjera y Pippin en Hobbiton; Gandalf en Bolsón. Diálogos propios comprobados con Sam y Gandalf. |
| Transiciones | Las de HGSS (fundido y animación de puerta). |
| Guardado | Guardar en Hobbiton («Hobbiton» en la ficha) y Continuar: Frodo aparece donde guardó. |
| Partida nueva | Introducción → cuarto de Frodo → puerta → Bolsón → bienvenida de Gandalf, que activa Bolsa, Ficha, Guardar y Opciones. |

**Hobbiton completo** (evidencias: `rom/capturas/hobbiton_edificios_interiores.png` y
`rom/capturas/hobbiton_musica.wav`, todo sacado del emulador):

- **Edificios propios en 3D** (`comarca.py`, `geo_edificio`): el molino tiene muro de piedra, tejado de tejas
  y rueda junto al agua. La posada del Dragón Verde tiene entramado de madera, tejado de paja, chimenea,
  ventanas con luz y cartel. El almacén es de tablas con tejado de tablillas. Todos llevan tejado a dos aguas
  con alero, hastiales y su sombra. Cada uno ocupa su propia huella rectangular, que no pisa caminos, y
  delante no hay árboles.
- **Las 18 puertas tienen interior** (`hobbiton.py`, `PUERTAS`), construido con el kit 3D de
  `interiores.py` (ver abajo). Tu arte `hobbiton-interior-N` solo sirve de guía para colocar los muebles. Al
  salir vuelves a la puerta por la que entraste. Se
  usan las cabeceras 61-63 y 65-66 de Pueblo Primavera. Para el resto se reutilizan 13 cabeceras de casas de
  ciudades lejanas de Johto (sin centro Pokémon ni tienda), copiadas de la plantilla 65. Probado en el
  emulador en las 18: entrar, caminar hasta el fondo y salir por la misma puerta.
- **Cuarto de Frodo** (cabecera 64, donde empieza la partida nueva). Es el dormitorio-estudio del arte 15,
  con cama, librerías, ajedrez y escritorio. Se llega por la puerta redonda de la pared del fondo de Bolsón
  Cerrado (casilla 4,2). Probado: Bolsón → cuarto → vuelta a Bolsón por la misma puerta, y la bienvenida de
  Gandalf.
- **Habitantes**: en la posada, la tabernera tras la barra y Merry, con diálogos propios (probado hablando
  con Merry). Los demás interiores, salvo Bolsón (Gandalf), están vacíos de momento. En el arte de la posada
  hay parroquianos sentados pintados: son decorado.
- **Música propia** (`musica.py`): un vals pastoral original en re mayor de 16 compases que se repite. Es una
  secuencia SSEQ nueva añadida al archivo de sonido (`SEQ_LOTR_HOBBITON`) con los instrumentos del banco de
  Pueblo Primavera: voz, acompañamiento de vals, bajo y adorno. Hobbiton, sus interiores y el cuarto la usan
  de día y de noche. Verificado capturando el audio del emulador (controlador de disco de SDL): se oye la
  melodía re-mi-fa♯ / mi-re / mi-fa♯-la… La captura está en `hobbiton_musica.wav`.

**Bree y Amon Sûl** (`bree.py`; cabecera 67, antes Ciudad Cerezo, con el nombre de lugar «Bree»):

- **Conexión**: se llega por la salida este de Hobbiton, una casilla de borde que te pasa de mapa al
  empujar hacia el este (comportamiento 0x62, el de las salidas laterales de las garitas de HGSS). Apareces
  en la puerta oeste de Bree (0x63) y por ahí vuelves a Hobbiton. Probado en los dos sentidos.
- **Pueblo** con los elementos del motor, sobre el trazado de tu arte. Hay plaza de adoquines de HGSS
  (`roadkk_01`) dentro del seto, caminos de tierra fuera, y el arroyo nace al pie de la colina y pasa bajo
  el puente del camino del este.
- **Casas de entramado** montadas por módulos de una casilla: pared, ventana con postigos y jardinera,
  puerta, piso alto y cartel del Poney. Llevan zócalo de piedra, tejado de pizarra azul y chimenea.
- **El Poney Pisador** tiene tres plantas y un ala más baja, cada uno con su puerta: la sala y las
  habitaciones.
- **Alrededor del pueblo**: seto, puerta oeste entre dos torres de piedra y farolas.
- **Amon Sûl con relieve real**: cuatro terrazas con paredes de roca (`wall01_d`) y escaleras (`slope`).
  `bree.py` escribe un archivo de alturas (BDHC) por bloque con placas planas y rampas, así que Frodo sube
  de verdad por las escaleras hasta la cima, donde están la torre en ruinas (puerta del refugio) y los
  arcos caídos. Comprobado en el emulador con la posición del personaje en cada tramo.
- **Túmulo del noroeste**: una loma con fachada de piedra, como los smials.
- **8 interiores** hechos con el kit 3D (`interiores.py`), con tu arte `bree-amon-sul-interior-N` como guía:
  sala y habitaciones del Poney, casas, túmulo y refugio de Amon Sûl. Usan las cabeceras 68-72, 82, 84 y 85, copiadas de la plantilla de casa y con el
  nombre de Bree. Probado en el emulador: entrar en cada una de las 8 puertas y salir por la misma.
- **Habitantes** con diálogos propios. En el emulador se abre el cuadro de cada uno al hablarle:
  - en la calle, el guardia de la puerta, una viajera y un montaraz dúnadan;
  - en la sala del Poney, Cebadilla Mantecona y Trancos, sentado en un rincón.
- **Música propia**: una giga de taberna original en mi menor y 6/8 (`SEQ_LOTR_BREE`) para Bree y sus
  interiores. Verificado igual que la de Hobbiton: la transcripción del audio capturado al llegar a Bree da
  si-mi-mi-fa♯-sol / fa♯-re-la-re / mi-fa♯-sol-la-sol / fa♯-re♯-si, que es el tema escrito
  (`bree_musica.wav`).
- Capturas: `rom/capturas/bree.png` (exterior, Poney, diálogos y los 8 interiores).

**Interiores 3D** (`interiores.py`): ningún interior es ya una imagen. Cada uno es un modelo 3D del juego,
montado con piezas:

- **Suelo** de tablas o losas, como textura que se repite.
- **Paredes** por módulos de una casilla: madera, piedra, yeso, entramado y smial (friso de madera y revoco
  crema). Hay variantes con farol, ventana, cuadro y puerta redonda.
- **Muebles** como objetos con volumen: mesas, mesas redondas, sillas, sillones, taburetes, camas, arcones,
  barriles, tinas, mostradores, estanterías (botellas, libros, platos, tarros, verduras, armas), chimeneas
  con fuego y escaleras.
- **Adornos** como figuras de cara a la cámara: velas, candelabros, plantas, flores, globo terráqueo, rueca,
  muelas, cestas, sacos y jarras.

La colisión sale de la misma disposición que el modelo: se pisa el suelo libre y los muebles bloquean.
`DISPOSICION` describe cada sala con su tamaño, módulos de pared y lista de muebles; `construir` genera
texturas, paletas y modelo; `permisos` genera la rejilla. Los PNJ deben estar en casillas libres (lo
comprueba `pnj.py`). Captura de los 18 interiores de Hobbiton, el cuarto y los diálogos:
`rom/capturas/hobbiton_interiores_3d.png`.

Fuera de la demo: la introducción (el profesor Oak, la elección de Eco/Lira, el nombre) y la pantalla de
título siguen siendo las de HGSS, igual que el resto de textos y menús del juego.

### Prueba 4: comparación visual con HGSS · hecha

`rom/capturas/prueba4_rediseno.png`: Pueblo Primavera original junto al Hobbiton rediseñado, en el mismo
emulador y con la misma cámara. La comparación de la versión anterior (`prueba4_comparacion.png`) es la que
motivó el rediseño; sus conclusiones fueron:

- Iguales: cámara, ángulo, zoom, tamaño de casilla en pantalla, interfaz y transiciones. Sprites de 32x32 con
  los pies en la fila 29: Eco 23 px de alto / Frodo 23 px; la madre 25 px / Gandalf 28 px; el vecino 24 px / Sam 23 px.
- Diferentes (versión anterior, ya corregido): HGSS usa edificios 3D y casillas limpias de pocos colores; Hobbiton
  era una ilustración pintada en planta, con la profundidad simulada con planos, y los personajes del kit
  tenían la cabeza más pequeña que los de HGSS.

## Límites reales conocidos

- **Geometría 3D de mapas (NSBMD):** no existe un conversor libre que genere NSBMD (el de Nintendo es
  propietario), así que `terreno.py` escribe los NSBMD directamente. Límites del motor respetados: 256 KB de
  VRAM de texturas en el campo, 255 entradas por diccionario y 32 edificios por bloque de mapa.
- **Partidas guardadas y objetos:** al continuar, HGSS restaura los objetos del mapa en el que se guardó
  desde la partida, no desde el archivo de eventos. Una partida guardada con una versión anterior conserva los
  PNJ antiguos hasta salir y volver a entrar en ese mapa.
- **Emulador:** la primera captura tras un cambio de mapa sale negra aunque el juego funcione; hay que esperar
  300-900 fotogramas.
- **Toques en DeSmuME 0.9.12:** `desmume_input_set_touch_pos` espera coordenadas con 4 bits de subpíxel
  (x<<4, y<<4). `emu.py` ya lo hace. En los menús del tutorial se usa la cruceta, que es más fiable.
