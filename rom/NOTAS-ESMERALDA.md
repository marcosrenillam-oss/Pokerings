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
- Desde la segunda versión el plano no se saca del arte automáticamente: se dibuja a mano
  (`plano_hobbiton.py`, 36 x 72 casillas) para que todo quede ordenado: avenida de Bolsón, calles
  rectas, plaza circular alrededor del Árbol de la Fiesta, río que entra por el noreste, mueve el
  molino y sale por el oeste, huertos, corral con ovejas y flores. El arte solo sirve de guía.
- Cada casilla se construye con metatiles del propio Esmeralda, con sus reglas de borde:
  árboles 2x2 del tileset General (con paletas otoñales: naranja y dorado), caminos de arena,
  agua, puentes de troncos de Arborada (capa COVERED para que Frodo se vea encima), valla de
  madera de Malvalona, arbustos, flores (rojas, amarillas, azules) y carteles de madera.
- Taberna del Dragón Verde y molino: son casas de Fallarbor (Pueblo Pardal) de Esmeralda, con su
  tejado de paja y sus paredes de tablas, copiadas metatile a metatile (`casa_fallarbor` en
  `hobbiton_esm.py`). Sus dos paletas pasan a las paletas libres 9 y 10 de Hobbiton y la tierra de
  Fallarbor se cambia por el césped de Hobbiton. La taberna es ancha, con dos chimeneas, farol,
  jardineras y el cartel del dragón; el molino tiene dos plantas, sacos de harina y una rueda de
  madera de frente que se hunde en el río con espuma.
- Lo que Esmeralda no tiene se dibuja al estilo Esmeralda (`casas_hobbit.py`): agujeros hobbit con
  puerta redonda de colores (la colina con un borde de matas redondas como las copas de los árboles
  del juego, flores del color de la puerta y un parterre al pie), almacén, Árbol de la Fiesta,
  mástiles con banderas, guirnaldas, mesas, faroles, barriles, huertos y espantapájaros.
  Van en un tileset secundario propio (máximo 512 baldosas; ahora usa 434).
- `tilesets.py` lee los tilesets de la ROM; `hobbiton_esm.py` monta el mapa; `esmeralda.hobbiton`
  lo escribe en la ROM (mapa 0,9, el de Villa Raíz) con carteles y ovejas.
- Ovejas: un gráfico de personaje nuevo (`ovejas.py`, gfx 239) que pasea por el corral y bala.
- Salidas previstas: a Bree por el puente del este (35,32) y a la Cuaderna del Oeste por el
  oeste (0,52). De momento los mapas quedan cerrados; se conectarán más adelante.
- Por ahora solo está abierta la puerta de Bolsón; las demás puertas están bloqueadas hasta que
  se hagan sus interiores.

## Interiores: también con gráficos de Esmeralda
- Indicación del usuario: los interiores tienen que hacerse igual que el exterior, con gráficos de
  Esmeralda, no con su imagen.
- Indicación del usuario: "las sillas de Pokémon no son las mismas sillas que me has hecho tú. Y solo
  habría que cambiar colores". Por eso los muebles son los de Esmeralda (tileset de interiores
  GenericBuilding: la cabaña de madera, mesa, sillas, butaca, estantería, cómoda, cama, escritorio,
  planta, tinajas, alfombra y felpudo), solo recoloreados a tonos hobbit.
- `interiores_esm.py`: tileset de interiores de Esmeralda (Building) + secundario propio con esos
  muebles recoloreados y, en una paleta propia (la 12), lo que Esmeralda no tiene: puerta redonda,
  chimenea encendida, ventana redonda, despensa, mapa, servicio de té, vela y el Libro Rojo. El
  vacío de alrededor es el negro de Esmeralda.
- Bolsón: la sala (planta baja de la casa de Aura) y el dormitorio de Frodo (planta de arriba). Se
  entra por la puerta redonda, se sale por el felpudo; el arco del fondo lleva al dormitorio.

## Pruebas en el emulador
- Los estados guardados de una compilación anterior no valen: el juego guarda en la RAM direcciones
  de la ROM que cambian. Punto de partida fiable: `work/gba/intro/e10.st` (casa original de
  Esmeralda), salir por su felpudo lleva delante de la puerta de Bolsón con todo cargado de nuevo.
  La tabla vacía de guiones de mapa está siempre en el mismo sitio para que esto cambie menos.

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
