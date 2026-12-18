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

## Exteriores pintados (Hobbiton)
- Hobbiton se ve en el juego exactamente como el arte: cada casilla de 16x16 es la del dibujo, sin
  aproximar baldosas. Va a escala 1:1 (el hobbit del arte mide unos 27 px y Brendan 21, así que ya
  está a escala de Esmeralda).
- Cómo funciona: un mapa así tiene unas 10.000 baldosas distintas y en la VRAM caben 1.024, así que
  `tools/gba/motor/pintado.c` sustituye a DrawMetatileAt y copia a la VRAM las baldosas de cada casilla
  en el momento de dibujarla (cada posición del búfer circular de 16x16 casillas tiene 4 baldosas fijas).
  BG2 lleva la casilla, BG1 las partes 'alto' (copas, tejados) que tapan al personaje.
- Fuera del mapa se repite un bosque sin costuras hecho con copas de árbol recortadas del propio arte.
- Colisión: la de `hobbiton.json`. Las casillas transitables tapadas por 'alto' se bloquean si no
  cortan el paso; si no, se les quita el 'alto' para que Frodo no desaparezca.
- Por ahora solo está abierta la puerta de Bolsón; las demás puertas y las salidas a Bree y al Oeste
  de la Comarca están bloqueadas hasta que se hagan sus mapas.
- Comprobado en el emulador, píxel a píxel contra el arte: recorrido por todo el mapa, correr, menú,
  guardar y CONTINUAR la partida, y entrar y salir de Bolsón.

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
