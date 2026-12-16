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

- `The Lord of the Rings.nds`: la ROM modificada (126 542 024 bytes, porque ndspy recorta el relleno final).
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
| **pret/pokeheartgold** | no comprobada (no clonado) | No usado | Según su documentación, descompila las versiones estadounidenses; no se ha verificado con la ROM española. |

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

## Pruebas

### Prueba 1: ROM modificada mínima · **superada**

El banner dice «The Lord of the Rings / Tierra Media» y la cabecera `LOTR TIERRA`, con los CRC correctos.
Comprobado en DeSmuME: arranca y llega a la pantalla de título.

### Prueba 2: Frodo protagonista · **superada (pendiente de tu aprobación visual)**

Archivo `a/0/8/1`, entradas 69 (`hero`) y 70 (`heroine`). Tienen 32 texturas de 32×32 a 16 colores; por
número de nombre, `hero.1-4` son el norte, `5-8` el sur, `9-12` el oeste y `13-16` el este, y `17-32` repiten
ese orden para correr.

- **Escala del motor:** Frodo mide 23 px, como Eco, con los pies en la fila 29. La cámara y el zoom no se tocan.
- **Este:** es el oeste reflejado, con los pasos cruzados. Así está hecho Eco en el original: `hero.13 = espejo(hero.9)`.
- **Pasos:** siguen el patrón de Eco: el tronco sube 1 px y las piernas se alternan. Las poses de paso del arte
  fuente apenas separan las piernas y a 23 px se perdían (Frodo «patinaba»).
- **Paleta:** 15 colores y el transparente, calculados en Lab para que el rojo del chaleco, el verde de la capa
  y el broche dorado no desaparezcan entre los marrones.
- **Verificación en el emulador** con la misma partida y el mismo fotograma en la ROM base y en la modificada
  (`intro.py`, después `emu.py`): las cuatro direcciones y la animación al andar hacia el oeste y hacia el sur.
  Se guardan en `rom/capturas/prueba2-frodo-vs-eco.png` y `prueba2-frodo-andando.gif`.
- **Aún es Eco** en otros estados: bici (71/72), surf y buceo (73-78), pesca (79/80), escalera (81/82) y otros.
  Se cambiarán con la misma herramienta cuando apruebes el aspecto.

### Prueba 3: Hobbiton · en curso

### Prueba 4: comparación visual con HGSS · pendiente

## Límites reales conocidos

- **Geometría 3D de mapas (NSBMD):** no existe un conversor libre que genere NSBMD (el de Nintendo es
  propietario). Para casas, terreno y vegetación de Hobbiton hay dos vías: retexturizar los modelos que ya
  existen en HGSS, o escribir un generador de NSBMD propio (Python, a partir del formato documentado).
- **Toques en DeSmuME 0.9.12:** `desmume_input_set_touch_pos` espera coordenadas con 4 bits de subpíxel
  (x<<4, y<<4). `emu.py` ya lo hace. En los menús del tutorial se usa la cruceta, que es más fiable.
