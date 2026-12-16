# Crónicas de la Tierra Media · Guía de desarrollo, construcción y despliegue

Juego de rol por casillas para navegador: TypeScript + Vite + Canvas 2D. Sin backend, cuentas ni APIs:
todo se sirve como ficheros estáticos y la partida vive en `localStorage`.

## Requisitos

- Node 20+ (para el juego) y Python 3.10+ con `numpy` y `Pillow` (sólo para regenerar recursos).

## Desarrollo

```bash
npm install
npm run dev          # http://localhost:5173 (sin service worker)
```

En desarrollo, `window.__juego.debugState()` devuelve escena y casilla del jugador.
`window.__juego.enterScene(id, portal)` permite saltar a cualquier escena para probar.

## Recursos derivados

Los originales están en `referencias/` (copia íntegra del paquete de arte, **no** se sirven).
Los ficheros que carga el juego se derivan a `public/assets/`:

```bash
npm run assets       # python3 tools/build_all.py: regenera todo y comprueba el mundo
npm run check        # python3 tools/check_world.py: enlaces de ida y vuelta, llegadas y alcanzabilidad
```

| Paso | Script | Produce |
|---|---|---|
| Datos del mundo | `tools/mundo_data.py` | `data/mundo.json` (zonas, vecinos, interiores, reparto) |
| Personajes | `tools/sprites.py`, `extra_sprites.py` | hojas 56 px en 4 direcciones, `data/sprites.json` |
| Hobbiton | `tools/hobbiton.py` + `painter.py` | reconstrucción por casillas (fondo, capa alta, colisión) |
| Interiores | `tools/interiores.py` | 1 escena por puerta, escala ajustada al zoom original |
| Regiones | `tools/stitch.py` → `regiones.py` (+ `regiones_spec.py`) | fondos cosidos de los encuadres; colisión, puertas y salidas trazadas a mano |
| Mordor | `tools/mordor.py` | 6 exteriores por casillas; plantas y salas separadas |
| Música | `tools/musica.py` | 13 temas originales (secuencias que sintetiza Web Audio) |
| Portada e iconos | `tools/portada.py` | portada escritorio/móvil, iconos 192/512/maskable, apple-touch, favicon, imagen para compartir |
| Índice y manifiesto | `escenas_index.py`, `manifiesto.py` | `data/escenas.json`, `docs/MANIFIESTO-ESCENAS.md` |

Para trazar una región nueva: añade su entrada a `SPEC` en `tools/regiones_spec.py` (sendas sólo con
tramos cardinales, áreas, bloques, puertas, salidas, barcas, frente) y ejecuta `python3 tools/regiones.py <zona>`.
El constructor rechaza tramos diagonales, puertas sin casilla libre delante y avisa de lo que quede inalcanzable.
`python3 tools/gridview.py <fondo> <salida.png> 1 <escena.json>` superpone la rejilla de colisión para revisarla.

## Construcción

```bash
npm run build        # tsc + vite build + tools/postbuild.mjs
npm run preview
```

`postbuild` escribe `dist/recursos.json` (lista de archivos con tamaño y SHA-1) y `dist/sw.js` con una versión
derivada del contenido. El service worker precarga el núcleo (Hobbiton y la interfaz). El botón
«Descargar juego completo para jugar sin conexión» descarga el resto con progreso, reintentos y comprobación
de espacio. Cuando todo queda verificado, guarda una marca en la caché. Una versión nueva prepara su caché
completa, copiando lo que no cambió, antes de sustituir a la anterior. Las partidas no se tocan.

Todas las rutas son relativas (`base: './'`), así que el juego funciona en cualquier subruta
(probado en `/cronicas/`).

## Despliegue

Cualquier alojamiento estático con HTTPS sirve. Está configurado para Vercel (`vercel.json`):
instalación `npm ci`, construcción `npm run build`, salida `dist`, y `no-cache` en `sw.js`, `recursos.json`,
`index.html` y el manifiesto web.

- Con la integración de GitHub: importar el repositorio en Vercel; cada *push* despliega.
- Con la CLI: `npx vercel deploy --prod` desde la raíz.
- En otro alojamiento: subir el contenido de `dist/` tal cual, en la raíz o en una subcarpeta.

### Estado de la publicación

- URL pública: https://cronicas-tierra-media-mrm24.vercel.app/ (proyecto Vercel `cronicas-tierra-media`,
  despliegue de producción desde la rama `claude/stoic-hopper-0fpel7`, protección de acceso desactivada).
- Comprobado sin sesión: `/`, `recursos.json`, `sw.js`, el manifiesto web y los iconos responden 200;
  `sw.js` se sirve con `no-cache`.
- Prueba automatizada contra la URL de producción (Chromium): descarga completa de 446 archivos (11,5 MB) →
  «Listo para jugar sin conexión» → sin conexión → cerrar y reabrir → continuar → interior de Hobbiton →
  Rivendel, Morannon, Barad-dûr (planta 2) y Minas Morgul sin visitar → guardar → reabrir sin conexión en
  Rivendel. Sin errores de consola.

## Pruebas manuales recomendadas

1. Portada → «Descargar juego completo…» → esperar a «Listo para jugar sin conexión».
2. Activar el modo avión, cerrar y reabrir. Continuar, entrar en un interior y viajar a una región no visitada.
3. Guardar (menú ☰ → Partida), cerrar y volver a abrir sin conexión.
4. En móvil, probar la cruceta y los botones A/B en vertical y en horizontal.

## Controles

WASD o flechas para moverse (manteniendo, se repite). **E** / Espacio / Intro / Z para la acción contextual
(hablar, abrir, entrar). **Q** / X / Retroceso para volver. **Escape** o **P** abre el menú; **M** el mapa del
viaje, **J** el diario e **I** la mochila. En móvil: cruceta,
**A** (acción), **B** (volver) y ☰. En Ajustes: volumen de música y efectos, reducir movimiento,
texto rápido y escala entera.
