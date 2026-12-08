# Cobertura y recursos pendientes

## Resumen de cobertura

| Área | Estado |
|---|---|
| Regiones (zonas de `mundo.json`) | **27/27** con exterior jugable: 20 con fondo cosido de los encuadres aprobados, Hobbiton y 6 de Mordor reconstruidos por casillas |
| Interiores | **115**, uno por cada puerta visible y utilizable. Mordor separado por planta o sala: Barad-dûr 4 plantas + Sammath Naur, Minas Morgul 4 salas, Cirith Ungol guarida + 3 salas |
| Conectividad | `tools/check_world.py`: **0 fallos**. Todos los portales tienen ida y vuelta, la llegada queda delante del portal de destino, no hay zonas encerradas y cada vecino declarado tiene salida en ambos lados |
| Movimiento | Sólo cardinal. Las sendas se validan por tramos rectos (el constructor rechaza diagonales) |
| Personajes | 96 diseños + protagonista (hoja de paseo original del hobbit) + oveja original, en 4 direcciones con paso, reposo y respiración. Reparto por zona |
| Ruta de Mordor | Dagorlad → Puerta Negra (Morannon) → Gorgoroth y campamento → Barad-dûr / Monte del Destino. Ithilien → Minas Morgul → escaleras → Cirith Ungol → Barad-dûr |
| Aventura | 28 encargos (uno por región), 22 objetos, 28 criaturas (4 jefes), 10 compañeros, afinidad y vínculo, diario, mochila, vida diaria por zona |
| Partidas | 3 ranuras con versión de esquema, exportar/importar, borrado con doble confirmación y persistencia al recargar o cerrar |
| PWA y sin conexión | Manifiesto, iconos 192/512/maskable, apple-touch, favicon, imagen para compartir, service worker con caché versionada. Descarga completa verificada (11,5 MB, 446 archivos) |
| Pruebas | Recorrido de producción en `/cronicas/` sin errores de consola: descarga, modo avión, reapertura, continuar, interior a pie, 4 regiones no visitadas, guardar y reabrir offline. Cruceta táctil probada en vertical y en horizontal |

Capturas comparativas: `docs/capturas/comparativa-hobbiton.png`, `comparativa-rivendel.png`, `comparativa-mordor.png`
y `comparativa-minas-morgul-cirith-ungol.png`.

## Escenas verificadas y provisionales

Detalle en `docs/MANIFIESTO-ESCENAS.md`: 17 verificadas y 125 provisionales. Las provisionales funcionan y están
conectadas; su colisión es automática (interiores) o su trazado o su arte es aproximado.

## Recursos que necesitan más trabajo

Ordenados por impacto.

| # | Recurso (ruta) | Problema | Impacto |
|---|---|---|---|
| 1 | `referencias/01-mapas/mordor/cuadricula/mapas/*.webp` y `laminas/*.webp` | El paquete trae Mordor sólo a resolución reducida (350 px por lámina). Los interiores se amplían ×3 por vecino más próximo y los exteriores se repintan por casillas con piezas sencillas | Mordor se ve más tosco que el resto. Con las láminas a tamaño completo se podrían usar como fondo, igual que en las demás regiones |
| 2 | `referencias/01-mapas/hobbiton/interiores/*` → `public/assets/escenas/hobbiton/hobbiton-interior-*.webp` | Las láminas llevan personajes pintados (en Bolsón Cerrado, uno parecido al protagonista) | Figuras quietas duplicadas en el suelo. Hacen falta láminas limpias |
| 3 | Interiores de regiones (`public/assets/escenas/*/*-interior-*.json`) | Colisión automática por color de suelo. En 22 salas el suelo no se distinguía y se usa un respaldo por color del suelo junto a la entrada | Se puede pisar algún mueble bajo o quedar alguna esquina sin acceso. Conviene revisarlas a mano con `tools/gridview.py` |
| 4 | Exteriores cosidos (`tools/regiones_spec.py`) | Casi no tienen piezas de capa frontal (copas, arcos, tejados): sólo Isengard, Rohan, Minas Tirith y Cirith Ungol | El jugador se dibuja por encima de tejados o copas al pasar detrás. Hace falta marcar `frente` en cada región |
| 5 | `rohan`, `minas-tirith`, `rhun`, `harad-umbar` | Trazado aproximado: adarve del Abismo de Helm, una calle por terraza, acceso al palacio por jardines, callejas del oasis | Se camina algún tramo sobre muro o vegetación |
| 6 | `referencias/01-mapas/regiones-wasd/03-rohan-y-gondor/gondor-sur/zoom-exterior` | Los encuadres no encajan bien en vertical (error de cosido alto) | Posible costura visible a media altura del fondo |
| 7 | `referencias/01-mapas/mordor/cuadricula/mapas/mordor-interiores.webp` | Agrupa una armería duplicada y una cámara de fuego ya cubiertas por las plantas de Barad-dûr y el Monte del Destino | Sin usar. Si son salas distintas, falta crearlas |
| 8 | Música y efectos (`public/assets/audio/*.json`) | Temas originales sintetizados, sencillos | Correctos como ambiente; mejorables con instrumentación propia |
