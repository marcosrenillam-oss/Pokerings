# Indicaciones del usuario para la versión Esmeralda (GBA)

Recogidas de sus mensajes; se aplican a todas las zonas.

## Escala
- Todo debe estar a la escala de Pokémon Esmeralda: el personaje no puede verse enano en una habitación
  enorme. O se adaptan las imágenes a la escala del juego o se adaptan casas y personajes entre sí,
  pero el resultado tiene que quedar proporcionado y bien.
- Decisión: el protagonista y los personajes mantienen el tamaño estándar de Esmeralda (16x32) y las
  escenas del arte se reducen a la escala de Esmeralda (casas, muebles, puertas), en un factor común.

## Puertas
- Dentro de las casas se conserva el hueco de la entrada del arte con su felpudo; solo se quita el
  círculo de la puerta (arco y hoja). No se tapa con muro. La salida es ese felpudo, como en Pokémon.
- La puerta se ve por fuera, y al entrar se abre (animación de puerta de Esmeralda).

## Protagonista
- Frodo tiene que parecer un sprite real de Esmeralda, como si fuera un personaje más del juego:
  proporciones, contorno y sombreado de Esmeralda. No vale reducir los sprites del kit (salían deformes).
- Se dibuja sobre la anatomía y la animación del protagonista de Esmeralda (16x32): pelo oscuro rizado,
  capa verde, chaleco rojo, cuello blanco, pantalón marrón y pies descalzos.

## Exteriores (Hobbiton): el arte es el plano, no el fondo
- Indicación del usuario: "Mis imágenes son para que tú lo hagas exactamente igual... con los gráficos,
  literalmente, de el Pokémon Esmeralda". Nunca se pone el arte como fondo sobre el que andar.
- El arte dice qué va en cada casilla de 16x16 (`hobbiton_esm.plano`): árbol, camino, agua, casa, puente.
  Cada casilla se construye con metatiles del propio Esmeralda, con sus reglas de borde:
  árboles 2x2 del tileset General, caminos de arena 3x3, estanques y ríos, puentes de troncos de
  Arborada (capa COVERED para que Frodo se vea encima), valla de madera de Malvalona y arbustos de Petalia.
- Lo que Esmeralda no tiene se dibuja al estilo Esmeralda con la paleta 2 del General
  (`casas_hobbit.py`): agujeros hobbit con puerta redonda del color del arte (verde, amarilla, azul o
  roja), el molino con su rueda, la taberna del Dragón Verde y el Árbol de la Fiesta más grande (8x7).
  Van en un tileset secundario propio (máximo 512 baldosas; ahora 490).
- `tilesets.py` lee los tilesets de la ROM; `hobbiton_esm.py` hace el mapa; `esmeralda.hobbiton`
  lo escribe en la ROM (mapa 0,9, el de Villa Raíz) y guarda la vista previa en rom/work/gba.
- El motor de mapa pintado (`pintado.py`, `motor/pintado.c`) se conserva pero ya no se instala.
- Por ahora solo está abierta la puerta de Bolsón; las demás puertas y las salidas a Bree y al Oeste
  de la Comarca están bloqueadas hasta que se hagan sus mapas.
- Comprobado en el emulador: salir y entrar en Bolsón, recorrido por caminos y puentes con la colisión
  del juego igual a la del plano. Falta: flores y huertos, ovejas (serán personajes), la plaza del
  Árbol de la Fiesta, un río más ancho y mejorar molino y taberna.

## Interacciones (más adelante)
- Cama: poder dormir como en Pokémon.
- Chimenea: encender y apagar.
- En general, los objetos de las casas deben poder usarse cuando tenga sentido.

## Orden de trabajo
1. Bolsón Cerrado, que es el comienzo del juego.
2. El protagonista (Frodo) y toda la estética.
3. El exterior de Hobbiton.
4. Los personajes de Hobbiton.
5. Los demás mapas.
Cada zona se enseña con capturas y se aprueba antes de pasar a la siguiente.
