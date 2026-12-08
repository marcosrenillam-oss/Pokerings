# Prompt maestro para Claude Code · Crónicas de la Tierra Media

Actúa como desarrollador principal de un RPG web original de exploración y criaturas ambientado en nuestra adaptación de la Tierra Media. Construye el juego en el repositorio. Usa las imágenes, los sprites y la distribución de los lugares incluidos en el ZIP como dirección artística del proyecto. La referencia de jugabilidad es un RPG portátil de vista superior: escala compacta, cámara cercana, exploración por casillas y cuatro direcciones. Crea una interfaz, un sistema de criaturas, un icono y una portada propios de este juego.

## Formato de este paquete compacto

Las láminas de referencia de 01-mapas se incluyen en WebP optimizado. Identifícalas por su carpeta y nombre base. Conservan la composición y las vistas de cada lugar, con resolución reducida. Los atlas, sprites, archivos de datos, mapas generales y la demo conservan su formato.

## Archivos y prioridades

1. Lee `INDICE.md`, `03-kit-jugable/LEEME.md` y los manifiestos antes de editar. Inventaría los exteriores, zooms, interiores, puertas, rutas y sprites. Conserva los originales. Deriva únicamente los ficheros que vaya a cargar el juego.
2. Usa `01-mapas/` como fuente visual. Las láminas regionales WebP fijan la planta, edificios, colores y elementos reconocibles. Los zooms fijan escala, altura de cámara y perspectiva en juego. Usa los interiores originales para cada puerta. Usa el mapa general para el orden de las regiones y su conectividad.
3. Usa `03-kit-jugable/mundo.json` como punto de partida para identificadores, enlaces y formato de capas, con las composiciones definitivas ajustadas al arte aprobado. La demo existente sirve para comparar controles y transiciones. Si su geometría difiere de una lámina, reconstruye la geometría del lugar en el nivel y verifica el recorrido. Revisa las agrupaciones de Mordor y separa por planta o habitación cuando el plano lo represente.
4. Usa `02-personajes/` para los 96 diseños, sus cuatro orientaciones y el reparto por lugar. Usa la hoja original de marcha del hobbit para el protagonista. Conserva su peinado, capa y proporciones. Frodo es un personaje diferenciado si el diseño original del protagonista lo permite. Usa los ciclos básicos del atlas de marcha para los demás y refina el movimiento según la silueta de cada criatura.
5. Usa los atlas de tiles e iconos incluidos como biblioteca de piezas. Cuando la imagen final marque una fachada, escalera u objeto característico, crea un sprite derivado por capas y conserva su aspecto. Mantén versiones completas de referencia fuera del paquete que se descarga al arrancar la app.

## Reconstrucción de mapas y cámara

- Cuadrícula base de 16 px y cámara lógica de 256 × 192 como punto de partida. Ajusta la escala de cada asset con el zoom aprobado. Renderiza con muestreo de vecino más cercano y escalado entero cuando el visor lo permita. Mantén el campo visual y las proporciones al cambiar de pantalla.
- Implementa capas de suelo, obstáculos, elementos por delante del jugador y eventos. Ordena jugador, NPC y props por el punto de apoyo. Separa troncos y copas. Usa colisión por casilla, puentes y escaleras alineados, y transiciones que aparezcan ante el portal de destino.
- Los caminos admiten solo tramos cardinales, cruces y giros de 90 grados. Un talud o río puede tener borde natural. Cada puerta visible que se pueda usar debe enlazar a su estancia. Conserva la Puerta Negra, las rutas de Mordor y el itinerario Minas Morgul – escaleras – Cirith Ungol.
- Crea una vista general del viaje, una vista de zona y la cámara de juego. El mapa general abre las fichas de zonas, sus conexiones y el estado de exploración. El movimiento en el mundo se hace por sus salidas y pasos.

## Juego y controles

- WASD y flechas. En móvil, cruceta y botones de acción que respeten ambas orientaciones y áreas seguras. E o acción contextual para puerta, diálogo, cofre y recogida. Implementa repetición al mantener pulsado, prioridad de una dirección a la vez y avance interpolado entre casillas. Añade opciones de audio y de reducir movimiento.
- Protagonista con cuatro ciclos de marcha, paso sincronizado, pies anclados y animación de reposo sutil. Anima PNJ que patrullen y criaturas con movimiento propio. Añade agua, lava, antorchas, hojas, humo, puertas, cofres, fundidos de región y transiciones de encuentro. Sincroniza las animaciones de apertura con el evento y respeta el estado guardado.
- Organiza una aventura con objetivos por regiones, diálogos, objetos útiles, inventario, diario de misiones y encuentros con criaturas. Diseña exploración, afinidad, compañeros y encuentros por turnos con reglas y términos originales. Habita cada lugar con el reparto correspondiente, incluida vida cotidiana, criaturas y personajes destacados.
- Conserva inventario, zona y casilla, misiones, compañeros y ajustes en partidas locales con versión de esquema. Añade exportación, importación y reinicio confirmado. Comprueba que cerrar o recargar conserva el progreso.

## Portada, icono y web instalable

- Nombre de trabajo: **Crónicas de la Tierra Media**. Crea una portada original en el mismo pixel art, con un hobbit de capa verde ante un camino que conduce de la Comarca a montañas y torres lejanas. Prepara composición para escritorio y recorte móvil, con espacio para el título y los botones Nueva partida, Continuar y Ajustes. Usa un ciclo ambiental ligero, con versión estática para movimiento reducido.
- Diseña un icono original que se lea en pequeño. Usa una puerta redonda verde enmarcada por hojas y un camino claro. Exporta PNG 192 × 192 y 512 × 512, variante maskable con zona segura, icono táctil y favicon. Mantén título como texto accesible y prepara imagen para compartir.
- Si el proyecto empieza vacío, usa TypeScript, Vite y Canvas 2D o Phaser según lo que simplifique las capas y el control. Si hay una base aprovechable, reutiliza lo que ya funciona. Prepara manifiesto web, service worker con caché por versión y juego offline para las zonas descargadas. Carga mapas y audio por región. Facilita despliegue estático, también bajo subruta.
- La portada, el icono, los menús, los encuentros, las criaturas y los sonidos deben tener identidad propia. Usa los recursos aportados del proyecto y arte o audio original para cubrir faltantes.

## Publicación y juego completo sin conexión

- Cuando termines y pase el build de producción, publica la app en un alojamiento estático con HTTPS usando un destino autorizado. Entrega la URL pública final, comprobada desde una sesión sin iniciar sesión. Mantén todo el juego en el navegador, sin backend propio, cuentas, bases de datos remotas ni APIs obligatorias durante la partida.
- En la primera visita con internet, ofrece «Descargar juego completo para jugar sin conexión». Muestra progreso y permite reintentar si la descarga se interrumpe. Incluye todas las zonas e interiores, sprites, audio, fuentes y datos necesarios, incluso los lugares aún no visitados. Muestra «Listo para jugar sin conexión» solo cuando el service worker esté activo y haya verificado todos los archivos del manifiesto. Si falta espacio, explica cuánto se necesita y conserva la partida.
- Guarda las partidas en el dispositivo y conserva las partidas existentes al actualizar la app. Prepara la nueva caché antes de sustituir la anterior completa. El acceso desde el navegador y desde el icono instalado debe funcionar tras la descarga inicial.
- Prueba la URL de producción. Completa la descarga, activa el modo avión, cierra y vuelve a abrir la app. Comprueba que se puede iniciar y continuar una partida, entrar en un interior y viajar a una región que aún no se haya visitado. Guarda y vuelve a abrir en modo avión para comprobar que el progreso persiste. Entrega la URL pública junto con el resultado de estas pruebas. Si falta acceso para publicar, pide únicamente el permiso necesario e indica el estado real del despliegue.

## Ejecución y aceptación

Entrega código funcional y una guía breve de desarrollo, build y despliegue. Empieza por una prueba fiel de Hobbiton: exterior, paseo hacia una puerta, interior y vuelta al exterior, con protagonista correcto y cámara como en el zoom. Extiende la integración al resto de mapas y habitaciones. Usa un manifiesto que relacione cada imagen aprobada con su escena, zoom, capas, colisiones y transiciones. Indica qué escenas están verificadas y cuáles aún usan trazados provisionales.

Antes de cerrar, comprueba: todas las conexiones llegan a una casilla transitable y permiten el retorno cuando procede, no hay movimientos diagonales ni atajos por colisión, los eventos persisten tras recargar, las capas respetan la profundidad, los PNG mantienen el pixelado, los controles se pueden usar en móvil, la instalación y el arranque offline funcionan, y el build de producción pasa. Adjunta capturas comparables con los zooms originales de Hobbiton, Rivendel y Mordor, y un resumen de cobertura de exteriores, interiores, zonas y sprites. Si algún activo requiere trabajo adicional, enumera su ruta y el impacto concreto.
