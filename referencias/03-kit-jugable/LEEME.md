# Kit jugable de Tierra Media

Abre jugar.html en un navegador. Funciona sin servidor. WASD o flechas mueven al personaje una casilla por pulsación. E permite usar portales y puertas o recoger un objeto. El selector sirve para saltar a cualquier zona.

## Importación

- mundo.json contiene 27 zonas exteriores, 106 escenarios interiores y 34 conexiones exteriores bidireccionales. Cada escenario contiene inicio [x,y], ancho, alto, capas, colision y eventos. Las celdas están en orden de lectura, con índice y × ancho + x. Cada celda tiene una clave de suelo y otra de objeto opcional. Colision es true para las celdas bloqueadas. El tipo salida tiene destino. El tipo objeto tiene el nombre del artículo.
- arte/tiles.png y arte/tiles.json contienen el atlas de 16 px, coordenadas [x,y,ancho,alto] y secuencias de cuatro fotogramas. Los caminos usan una máscara cardinal con pesos N=1, E=2, S=4, O=8. La copa se dibuja después del actor y el tronco tiene colisión. Hay secuencias para agua o lava, fuego, puertas, follaje, faroles, portales, cofres y banderas. Puertas y cofres deben animarse al activarse. La prueba usa puertas estáticas con transición inmediata.
- arte/marcha.png y arte/marcha.json contienen 96 filas de sprites en celdas de 80 px. Cada dirección ocupa cuatro columnas en orden sur, oeste, este, norte. Son ciclos básicos derivados de las poses del reparto. El protagonista provisional en la prueba es Frodo. La hoja original de marcha de Hobbiton también está en arte/hobbit-sprites-original.png.
- referencias contiene vistas reducidas de los mapas e interiores aprobados. Los PNG completos de las entregas anteriores se pueden consultar para sustituir la composición modular. Los interiores de Mordor que en origen estaban juntos en una lámina aparecen agrupados en esta base.
- mapa-general-tierra-media.png muestra el orden y las conexiones de viaje de la adaptación. Cada línea representa una transición entre zonas.
- arte/lamina-conceptual.png ofrece variantes visuales de props e iconos. Las coordenadas y colisiones corresponden al atlas tiles.png.

## Alcance

La cámara de la prueba es de 256 × 192 px, con cuadrícula de 16 px y desplazamiento cardinal. Los escenarios ejecutables usan composiciones modulares provisionales con una estética propia por bioma. Las láminas aprobadas siguen siendo la referencia para reconstruir las calles, fachadas e interiores exactos. La prueba verifica navegación y recogida. No incorpora misiones, diálogos, combate ni movimiento de PNJ.
