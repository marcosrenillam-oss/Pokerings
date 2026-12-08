# Manifiesto de escenas

Generado por `tools/manifiesto.py` a partir de `public/assets/escenas/*/*.json`.

- Escenas: **142** (27 exteriores, 115 interiores)
- Verificadas: **17** · Provisionales: **125**
- **Verificada**: colisión, puertas y salidas trazadas a mano y comprobadas contra el zoom de referencia.
- **Provisional**: jugable y conectada (lo comprueba `tools/check_world.py`), pero la colisión es automática o el arte es una reconstrucción simplificada.

| Zona | Escena | Tipo | Estado | Casillas | Libres | Portales | Fuente |
|---|---|---|---|---|---|---|---|
| Puertos Grises | `lindon` Puertos Grises | exterior | ✅ verificada | 51×35 | 412 | 8 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/zoom-exterior (encuadres cosidos) |
| Puertos Grises | `lindon-interior-1` Camara de cirdan | interior | 🟡 provisional | 17×18 | 96 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/interiores/01-camara-de-cirdan.webp |
| Puertos Grises | `lindon-interior-2` Santuario del puerto blanco | interior | 🟡 provisional | 17×18 | 76 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/interiores/02-santuario-del-puerto-blanco.webp |
| Puertos Grises | `lindon-interior-3` Taller naval | interior | 🟡 provisional | 17×18 | 79 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/interiores/03-taller-naval.webp |
| Puertos Grises | `lindon-interior-4` Aduana de forlond | interior | 🟡 provisional | 20×16 | 68 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/interiores/04-aduana-de-forlond.webp |
| Puertos Grises | `lindon-interior-5` Almacen de harlond | interior | 🟡 provisional | 21×17 | 92 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/interiores/05-almacen-de-harlond.webp |
| Puertos Grises | `lindon-interior-6` Faro de mithlond | interior | 🟡 provisional | 22×18 | 93 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/interiores/06-faro-de-mithlond.webp |
| Puertos Grises | `lindon-interior-7` Camarote del navio cisne | interior | 🟡 provisional | 22×17 | 210 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/lindon/interiores/07-camarote-del-navio-cisne.webp |
| Oeste de la Comarca | `oeste-comarca` Oeste de la Comarca | exterior | ✅ verificada | 51×34 | 232 | 6 | 01-mapas/regiones-wasd/01-occidente-y-norte/oeste-comarca/zoom-exterior (encuadres cosidos) |
| Oeste de la Comarca | `oeste-comarca-interior-1` Casa de tom bombadil | interior | 🟡 provisional | 17×18 | 92 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/oeste-comarca/interiores/01-casa-de-tom-bombadil.webp |
| Oeste de la Comarca | `oeste-comarca-interior-2` Camara del tumulo | interior | 🟡 provisional | 17×18 | 122 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/oeste-comarca/interiores/02-camara-del-tumulo.webp |
| Oeste de la Comarca | `oeste-comarca-interior-3` Refugio del barquero | interior | 🟡 provisional | 17×18 | 87 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/oeste-comarca/interiores/03-refugio-del-barquero.webp |
| Hobbiton | `hobbiton` Hobbiton | exterior | ✅ verificada | 36×72 |  | 21 | 01-mapas/hobbiton/mapa.webp + puertas.csv (reconstrucción por casillas) |
| Hobbiton | `hobbiton-interior-1` Bolsón Cerrado | interior | 🟡 provisional | 15×14 | 87 | 1 | 01-mapas/hobbiton/interiores/01-bolson-cerrado.webp |
| Hobbiton | `hobbiton-interior-10` Casa del jardín | interior | 🟡 provisional | 15×16 | 68 | 1 | 01-mapas/hobbiton/interiores/10-casa-del-jardin.webp |
| Hobbiton | `hobbiton-interior-11` Casa crema del puente | interior | 🟡 provisional | 15×16 | 67 | 1 | 01-mapas/hobbiton/interiores/11-casa-crema-del-puente.webp |
| Hobbiton | `hobbiton-interior-12` Casa azul del canal | interior | 🟡 provisional | 15×16 | 63 | 1 | 01-mapas/hobbiton/interiores/12-casa-azul-del-canal.webp |
| Hobbiton | `hobbiton-interior-13` Casa del huerto | interior | 🟡 provisional | 15×16 | 65 | 1 | 01-mapas/hobbiton/interiores/13-casa-del-huerto.webp |
| Hobbiton | `hobbiton-interior-14` Casa dorada de la ribera | interior | 🟡 provisional | 15×16 | 52 | 1 | 01-mapas/hobbiton/interiores/14-casa-dorada-de-la-ribera.webp |
| Hobbiton | `hobbiton-interior-15` Casa ámbar del vado | interior | 🟡 provisional | 15×16 | 90 | 1 | 01-mapas/hobbiton/interiores/15-casa-ambar-del-vado.webp |
| Hobbiton | `hobbiton-interior-16` Almacén de la ribera | interior | 🟡 provisional | 15×16 | 77 | 1 | 01-mapas/hobbiton/interiores/16-almacen.webp |
| Hobbiton | `hobbiton-interior-17` Molino de agua | interior | 🟡 provisional | 15×14 | 56 | 1 | 01-mapas/hobbiton/interiores/17-molino.webp |
| Hobbiton | `hobbiton-interior-18` Taberna del Dragón Verde | interior | 🟡 provisional | 15×14 | 78 | 1 | 01-mapas/hobbiton/interiores/18-dragon-verde.webp |
| Hobbiton | `hobbiton-interior-2` Casa verde del noroeste | interior | 🟡 provisional | 15×14 | 83 | 1 | 01-mapas/hobbiton/interiores/02-casa-verde-noroeste.webp |
| Hobbiton | `hobbiton-interior-3` Casa turquesa del norte | interior | 🟡 provisional | 15×16 | 67 | 1 | 01-mapas/hobbiton/interiores/03-casa-turquesa-norte.webp |
| Hobbiton | `hobbiton-interior-4` Casa dorada del norte | interior | 🟡 provisional | 15×15 | 76 | 1 | 01-mapas/hobbiton/interiores/04-casa-dorada-norte.webp |
| Hobbiton | `hobbiton-interior-5` Casa ocre del norte | interior | 🟡 provisional | 15×15 | 84 | 1 | 01-mapas/hobbiton/interiores/05-casa-ocre-norte.webp |
| Hobbiton | `hobbiton-interior-6` Casa azul del noreste | interior | 🟡 provisional | 14×16 | 75 | 1 | 01-mapas/hobbiton/interiores/06-casa-azul-noreste.webp |
| Hobbiton | `hobbiton-interior-7` Casa roja del noreste | interior | 🟡 provisional | 15×15 | 84 | 1 | 01-mapas/hobbiton/interiores/07-casa-roja-noreste.webp |
| Hobbiton | `hobbiton-interior-8` Casa roja del Árbol | interior | 🟡 provisional | 15×16 | 74 | 1 | 01-mapas/hobbiton/interiores/08-casa-roja-del-arbol.webp |
| Hobbiton | `hobbiton-interior-9` Casa azul del Árbol | interior | 🟡 provisional | 15×16 | 78 | 1 | 01-mapas/hobbiton/interiores/09-casa-azul-del-arbol.webp |
| Arnor | `arnor` Arnor | exterior | ✅ verificada | 51×32 | 184 | 6 | 01-mapas/regiones-wasd/01-occidente-y-norte/arnor/zoom-exterior (encuadres cosidos) |
| Arnor | `arnor-interior-1` Galeria de annuminas | interior | 🟡 provisional | 15×18 | 93 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/arnor/interiores/01-galeria-de-annuminas.webp |
| Arnor | `arnor-interior-2` Torre de fornost | interior | 🟡 provisional | 15×18 | 67 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/arnor/interiores/02-torre-de-fornost.webp |
| Arnor | `arnor-interior-3` Refugio de montaraces | interior | 🟡 provisional | 16×19 | 54 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/arnor/interiores/03-refugio-de-montaraces.webp |
| Angmar y Forodwaith | `angmar-forodwaith` Angmar y Forodwaith | exterior | ✅ verificada | 51×36 | 318 | 5 | 01-mapas/regiones-wasd/01-occidente-y-norte/angmar-forodwaith/zoom-exterior (encuadres cosidos) |
| Angmar y Forodwaith | `angmar-forodwaith-interior-1` Trono de carn dum | interior | 🟡 provisional | 17×17 | 95 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/angmar-forodwaith/interiores/01-trono-de-carn-dum.webp |
| Angmar y Forodwaith | `angmar-forodwaith-interior-2` Vivienda de los lossoth | interior | 🟡 provisional | 17×17 | 109 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/angmar-forodwaith/interiores/02-vivienda-de-los-lossoth.webp |
| Angmar y Forodwaith | `angmar-forodwaith-interior-3` Refugio de hielo | interior | 🟡 provisional | 17×17 | 47 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/angmar-forodwaith/interiores/03-refugio-de-hielo.webp |
| Bree y Amon Sûl | `bree-amon-sul` Bree y Amon Sûl | exterior | ✅ verificada | 51×35 | 361 | 11 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/zoom-exterior (encuadres cosidos) |
| Bree y Amon Sûl | `bree-amon-sul-interior-1` Sala del poney pisador | interior | 🟡 provisional | 17×17 | 113 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/01-sala-del-poney-pisador.webp |
| Bree y Amon Sûl | `bree-amon-sul-interior-2` Habitaciones de la posada | interior | 🟡 provisional | 17×17 | 72 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/02-habitaciones-de-la-posada.webp |
| Bree y Amon Sûl | `bree-amon-sul-interior-3` Vivienda de bree | interior | 🟡 provisional | 17×17 | 81 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/03-vivienda-de-bree.webp |
| Bree y Amon Sûl | `bree-amon-sul-interior-4` Refugio de amon sul | interior | 🟡 provisional | 22×17 | 60 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/04-refugio-de-amon-sul.webp |
| Bree y Amon Sûl | `bree-amon-sul-interior-5` Casa del porton oeste | interior | 🟡 provisional | 21×17 | 142 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/05-casa-del-porton-oeste.webp |
| Bree y Amon Sûl | `bree-amon-sul-interior-6` Casa del camino del norte | interior | 🟡 provisional | 20×16 | 90 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/06-casa-del-camino-del-norte.webp |
| Bree y Amon Sûl | `bree-amon-sul-interior-7` Casa junto a la plaza | interior | 🟡 provisional | 22×18 | 106 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/07-casa-junto-a-la-plaza.webp |
| Bree y Amon Sûl | `bree-amon-sul-interior-8` Casa junto al puente | interior | 🟡 provisional | 21×17 | 71 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/bree-amon-sul/interiores/08-casa-junto-al-puente.webp |
| Camino del Este | `eriador-este` Camino del Este | exterior | ✅ verificada | 51×33 | 172 | 6 | 01-mapas/regiones-wasd/01-occidente-y-norte/eriador-este/zoom-exterior (encuadres cosidos) |
| Camino del Este | `eriador-este-interior-1` Refugio de montaraces | interior | 🟡 provisional | 16×18 | 70 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/eriador-este/interiores/01-refugio-de-montaraces.webp |
| Camino del Este | `eriador-este-interior-2` Forja de eregion | interior | 🟡 provisional | 16×18 | 62 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/eriador-este/interiores/02-forja-de-eregion.webp |
| Camino del Este | `eriador-este-interior-3` Puesto del camino | interior | 🟡 provisional | 16×19 | 63 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/eriador-este/interiores/03-puesto-del-camino.webp |
| Camino del Este | `eriador-este-interior-4` Puesto del ultimo puente | interior | 🟡 provisional | 22×17 | 179 | 1 | 01-mapas/regiones-wasd/01-occidente-y-norte/eriador-este/interiores/04-puesto-del-ultimo-puente.webp |
| Rivendel | `rivendel-bruinen` Rivendel | exterior | ✅ verificada | 51×36 | 244 | 6 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/rivendel-bruinen/zoom-exterior (encuadres cosidos) |
| Rivendel | `rivendel-bruinen-interior-1` Biblioteca de elrond | interior | 🟡 provisional | 17×17 | 128 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/rivendel-bruinen/interiores/01-biblioteca-de-elrond.webp |
| Rivendel | `rivendel-bruinen-interior-2` Salon del fuego | interior | 🟡 provisional | 17×17 | 49 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/rivendel-bruinen/interiores/02-salon-del-fuego.webp |
| Rivendel | `rivendel-bruinen-interior-3` Aposentos elficos | interior | 🟡 provisional | 18×18 | 55 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/rivendel-bruinen/interiores/03-aposentos-elficos.webp |
| Moria y Caradhras | `moria-caradhras` Moria y Caradhras | exterior | ✅ verificada | 62×27 | 271 | 8 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/moria-caradhras/zoom-exterior (encuadres cosidos) |
| Moria y Caradhras | `moria-caradhras-interior-1` Camara de mazarbul | interior | 🟡 provisional | 21×16 | 116 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/moria-caradhras/interiores/01-camara-de-mazarbul.webp |
| Moria y Caradhras | `moria-caradhras-interior-2` Gran forja | interior | 🟡 provisional | 21×16 | 137 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/moria-caradhras/interiores/02-gran-forja.webp |
| Moria y Caradhras | `moria-caradhras-interior-3` Guardia de la puerta este | interior | 🟡 provisional | 21×16 | 72 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/moria-caradhras/interiores/03-guardia-de-la-puerta-este.webp |
| Moria y Caradhras | `moria-caradhras-interior-4` Refugio de caradhras | interior | 🟡 provisional | 20×16 | 83 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/moria-caradhras/interiores/04-refugio-de-caradhras.webp |
| Moria y Caradhras | `moria-caradhras-interior-5` Entrada oeste de moria | interior | 🟡 provisional | 20×16 | 149 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/moria-caradhras/interiores/05-entrada-oeste-de-moria.webp |
| Alto Anduin | `valle-anduin-norte` Alto Anduin | exterior | ✅ verificada | 62×26 | 165 | 6 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/valle-anduin-norte/zoom-exterior (encuadres cosidos) |
| Alto Anduin | `valle-anduin-norte-interior-1` Salon de beorn | interior | 🟡 provisional | 21×17 | 104 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/valle-anduin-norte/interiores/01-salon-de-beorn.webp |
| Alto Anduin | `valle-anduin-norte-interior-2` Refugio del vado | interior | 🟡 provisional | 22×18 | 104 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/valle-anduin-norte/interiores/02-refugio-del-vado.webp |
| Alto Anduin | `valle-anduin-norte-interior-3` Puesto de dol guldur | interior | 🟡 provisional | 21×17 | 45 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/valle-anduin-norte/interiores/03-puesto-de-dol-guldur.webp |
| Bosque Negro | `bosque-negro` Bosque Negro | exterior | ✅ verificada | 62×26 | 236 | 7 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/bosque-negro/zoom-exterior (encuadres cosidos) |
| Bosque Negro | `bosque-negro-interior-1` Salon de thranduil | interior | 🟡 provisional | 21×17 | 155 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/bosque-negro/interiores/01-salon-de-thranduil.webp |
| Bosque Negro | `bosque-negro-interior-2` Bodega de los barriles | interior | 🟡 provisional | 21×17 | 164 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/bosque-negro/interiores/02-bodega-de-los-barriles.webp |
| Bosque Negro | `bosque-negro-interior-3` Guarida del bosque | interior | 🟡 provisional | 21×17 | 48 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/bosque-negro/interiores/03-guarida-del-bosque.webp |
| Bosque Negro | `bosque-negro-interior-4` Cuerpo de guardia del reino del bosque | interior | 🟡 provisional | 21×17 | 61 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/bosque-negro/interiores/04-cuerpo-de-guardia-del-reino-del-bosque.webp |
| Erebor y Esgaroth | `erebor-esgaroth` Erebor y Esgaroth | exterior | ✅ verificada | 51×35 | 265 | 8 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/erebor-esgaroth/zoom-exterior (encuadres cosidos) |
| Erebor y Esgaroth | `erebor-esgaroth-interior-1` Tesoro de erebor | interior | 🟡 provisional | 17×17 | 50 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/erebor-esgaroth/interiores/01-tesoro-de-erebor.webp |
| Erebor y Esgaroth | `erebor-esgaroth-interior-2` Casa del gobernador de esgaroth | interior | 🟡 provisional | 17×17 | 78 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/erebor-esgaroth/interiores/02-casa-del-gobernador-de-esgaroth.webp |
| Erebor y Esgaroth | `erebor-esgaroth-interior-3` Casa gremial de valle | interior | 🟡 provisional | 17×17 | 49 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/erebor-esgaroth/interiores/03-casa-gremial-de-valle.webp |
| Erebor y Esgaroth | `erebor-esgaroth-interior-4` Forja de erebor | interior | 🟡 provisional | 22×18 | 111 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/erebor-esgaroth/interiores/04-forja-de-erebor.webp |
| Erebor y Esgaroth | `erebor-esgaroth-interior-5` Casa de valle | interior | 🟡 provisional | 22×18 | 118 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/erebor-esgaroth/interiores/05-casa-de-valle.webp |
| Erebor y Esgaroth | `erebor-esgaroth-interior-6` Almacen de esgaroth | interior | 🟡 provisional | 21×17 | 50 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/erebor-esgaroth/interiores/06-almacen-de-esgaroth.webp |
| Lothlórien | `lothlorien` Lothlórien | exterior | ✅ verificada | 51×36 | 199 | 7 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/lothlorien/zoom-exterior (encuadres cosidos) |
| Lothlórien | `lothlorien-interior-1` Corte de galadriel y celeborn | interior | 🟡 provisional | 17×16 | 64 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/lothlorien/interiores/01-corte-de-galadriel-y-celeborn.webp |
| Lothlórien | `lothlorien-interior-2` Aposentos en el mallorn | interior | 🟡 provisional | 17×16 | 119 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/lothlorien/interiores/02-aposentos-en-el-mallorn.webp |
| Lothlórien | `lothlorien-interior-3` Embarcadero galadhrim | interior | 🟡 provisional | 17×16 | 119 | 1 | 01-mapas/regiones-wasd/02-montanas-y-rhovanion/lothlorien/interiores/03-embarcadero-galadhrim.webp |
| Argonath y Emyn Muil | `anduin` Argonath y Emyn Muil | exterior | ✅ verificada | 62×26 | 129 | 8 | 01-mapas/regiones-wasd/03-rohan-y-gondor/anduin/zoom-exterior (encuadres cosidos) |
| Argonath y Emyn Muil | `anduin-interior-1` Refugio del sitial de la vista | interior | 🟡 provisional | 21×17 | 80 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/anduin/interiores/01-refugio-del-sitial-de-la-vista.webp |
| Argonath y Emyn Muil | `anduin-interior-2` Puesto fluvial | interior | 🟡 provisional | 21×17 | 88 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/anduin/interiores/02-puesto-fluvial.webp |
| Argonath y Emyn Muil | `anduin-interior-3` Cueva de emyn muil | interior | 🟡 provisional | 21×17 | 117 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/anduin/interiores/03-cueva-de-emyn-muil.webp |
| Isengard y Fangorn | `isengard-fangorn` Isengard y Fangorn | exterior | ✅ verificada | 51×36 | 268 | 5 | 01-mapas/regiones-wasd/03-rohan-y-gondor/isengard-fangorn/zoom-exterior (encuadres cosidos) |
| Isengard y Fangorn | `isengard-fangorn-interior-1` Camara de saruman | interior | 🟡 provisional | 17×16 | 87 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/isengard-fangorn/interiores/01-camara-de-saruman.webp |
| Isengard y Fangorn | `isengard-fangorn-interior-2` Forja de isengard | interior | 🟡 provisional | 17×16 | 96 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/isengard-fangorn/interiores/02-forja-de-isengard.webp |
| Isengard y Fangorn | `isengard-fangorn-interior-3` Claro de las raices | interior | 🟡 provisional | 17×16 | 128 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/isengard-fangorn/interiores/03-claro-de-las-raices.webp |
| Edoras y Abismo de Helm | `rohan` Edoras y Abismo de Helm | exterior | 🟡 provisional | 51×32 | 155 | 11 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/zoom-exterior (encuadres cosidos) |
| Edoras y Abismo de Helm | `rohan-interior-1` Meduseld | interior | 🟡 provisional | 16×19 | 96 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/interiores/01-meduseld.webp |
| Edoras y Abismo de Helm | `rohan-interior-2` Guarnicion de cuernavilla | interior | 🟡 provisional | 16×18 | 79 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/interiores/02-guarnicion-de-cuernavilla.webp |
| Edoras y Abismo de Helm | `rohan-interior-3` Cavernas de aglarond | interior | 🟡 provisional | 16×19 | 145 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/interiores/03-cavernas-de-aglarond.webp |
| Edoras y Abismo de Helm | `rohan-interior-4` Establos de edoras | interior | 🟡 provisional | 21×17 | 116 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/interiores/04-establos-de-edoras.webp |
| Edoras y Abismo de Helm | `rohan-interior-5` Cuerpo de guardia de edoras | interior | 🟡 provisional | 20×16 | 76 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/interiores/05-cuerpo-de-guardia-de-edoras.webp |
| Edoras y Abismo de Helm | `rohan-interior-6` Despensa del abismo de helm | interior | 🟡 provisional | 20×16 | 124 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/interiores/06-despensa-del-abismo-de-helm.webp |
| Edoras y Abismo de Helm | `rohan-interior-7` Refugio de aglarond | interior | 🟡 provisional | 21×17 | 101 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/rohan/interiores/07-refugio-de-aglarond.webp |
| Senderos de los Muertos | `sendero-muertos` Senderos de los Muertos | exterior | ✅ verificada | 51×32 | 301 | 5 | 01-mapas/regiones-wasd/03-rohan-y-gondor/sendero-muertos/zoom-exterior (encuadres cosidos) |
| Senderos de los Muertos | `sendero-muertos-interior-1` Refugio del sagrario | interior | 🟡 provisional | 16×18 | 82 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/sendero-muertos/interiores/01-refugio-del-sagrario.webp |
| Senderos de los Muertos | `sendero-muertos-interior-2` Umbral de los muertos | interior | 🟡 provisional | 16×19 | 103 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/sendero-muertos/interiores/02-umbral-de-los-muertos.webp |
| Senderos de los Muertos | `sendero-muertos-interior-3` Caverna de los muertos | interior | 🟡 provisional | 16×19 | 143 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/sendero-muertos/interiores/03-caverna-de-los-muertos.webp |
| Pelargir y Gondor del Sur | `gondor-sur` Pelargir y Gondor del Sur | exterior | ✅ verificada | 51×33 | 148 | 6 | 01-mapas/regiones-wasd/03-rohan-y-gondor/gondor-sur/zoom-exterior (encuadres cosidos) |
| Pelargir y Gondor del Sur | `gondor-sur-interior-1` Guarnicion de osgiliath | interior | 🟡 provisional | 17×19 | 94 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/gondor-sur/interiores/01-guarnicion-de-osgiliath.webp |
| Pelargir y Gondor del Sur | `gondor-sur-interior-2` Capitania de pelargir | interior | 🟡 provisional | 17×19 | 142 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/gondor-sur/interiores/02-capitania-de-pelargir.webp |
| Pelargir y Gondor del Sur | `gondor-sur-interior-3` Cripta de erech | interior | 🟡 provisional | 17×19 | 128 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/gondor-sur/interiores/03-cripta-de-erech.webp |
| Minas Tirith | `minas-tirith` Minas Tirith | exterior | 🟡 provisional | 51×35 | 248 | 10 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/zoom-exterior (encuadres cosidos) |
| Minas Tirith | `minas-tirith-interior-1` Salon del trono | interior | 🟡 provisional | 17×17 | 48 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/interiores/01-salon-del-trono.webp |
| Minas Tirith | `minas-tirith-interior-2` Casas de curacion | interior | 🟡 provisional | 17×17 | 57 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/interiores/02-casas-de-curacion.webp |
| Minas Tirith | `minas-tirith-interior-3` Archivo real | interior | 🟡 provisional | 17×17 | 79 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/interiores/03-archivo-real.webp |
| Minas Tirith | `minas-tirith-interior-4` Cuerpo de guardia de la gran puerta | interior | 🟡 provisional | 22×18 | 122 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/interiores/04-cuerpo-de-guardia-de-la-gran-puerta.webp |
| Minas Tirith | `minas-tirith-interior-5` Vivienda de minas tirith | interior | 🟡 provisional | 22×18 | 127 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/interiores/05-vivienda-de-minas-tirith.webp |
| Minas Tirith | `minas-tirith-interior-6` Torre del senescal | interior | 🟡 provisional | 22×18 | 92 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/interiores/06-torre-del-senescal.webp |
| Minas Tirith | `minas-tirith-interior-7` Sala de rath dinen | interior | 🟡 provisional | 22×17 | 166 | 1 | 01-mapas/regiones-wasd/03-rohan-y-gondor/minas-tirith/interiores/07-sala-de-rath-dinen.webp |
| Ithilien | `ithilien` Ithilien | exterior | 🟡 provisional | 30×60 | 819 | 3 | 01-mapas/mordor (reconstrucción por casillas) |
| Dagorlad y Ciénagas | `dagorlad` Dagorlad y Ciénagas | exterior | 🟡 provisional | 30×58 | 1377 | 3 | 01-mapas/mordor (reconstrucción por casillas) |
| Morannon y Gorgoroth | `morannon` Morannon y Gorgoroth | exterior | 🟡 provisional | 30×46 | 986 | 2 | 01-mapas/mordor (reconstrucción por casillas) |
| Barad-dûr y Monte del Destino | `barad-dur` Barad-dûr y Monte del Destino | exterior | 🟡 provisional | 36×46 | 1167 | 4 | 01-mapas/mordor (reconstrucción por casillas) |
| Barad-dûr y Monte del Destino | `barad-dur-interior-1` Armería de Barad-dûr | interior | 🟡 provisional | 33×34 | 531 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Barad-dûr y Monte del Destino | `barad-dur-interior-2` Cuarteles de la torre | interior | 🟡 provisional | 33×34 | 207 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Barad-dûr y Monte del Destino | `barad-dur-interior-3` Salón del abismo | interior | 🟡 provisional | 33×34 | 246 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Barad-dûr y Monte del Destino | `barad-dur-interior-4` Cumbre del Ojo | interior | 🟡 provisional | 33×34 | 580 | 1 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Barad-dûr y Monte del Destino | `barad-dur-interior-monte` Sammath Naur | interior | 🟡 provisional | 44×67 | 828 | 1 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Minas Morgul | `minas-morgul` Minas Morgul | exterior | 🟡 provisional | 28×42 | 451 | 3 | 01-mapas/mordor (reconstrucción por casillas) |
| Minas Morgul | `minas-morgul-interior-1` Salón de la puerta pálida | interior | 🟡 provisional | 33×18 | 285 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Minas Morgul | `minas-morgul-interior-2` Sala de la media luna | interior | 🟡 provisional | 33×18 | 175 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Minas Morgul | `minas-morgul-interior-3` Nave de los espectros | interior | 🟡 provisional | 33×18 | 274 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Minas Morgul | `minas-morgul-interior-4` Cripta del lago verde | interior | 🟡 provisional | 33×18 | 150 | 1 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Cirith Ungol | `cirith-ungol` Cirith Ungol | exterior | 🟡 provisional | 30×44 | 82 | 4 | 01-mapas/mordor (reconstrucción por casillas) |
| Cirith Ungol | `cirith-ungol-interior-1` Guarida de la araña | interior | 🟡 provisional | 33×18 | 183 | 1 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Cirith Ungol | `cirith-ungol-interior-2` Almacén de la torre | interior | 🟡 provisional | 33×18 | 166 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Cirith Ungol | `cirith-ungol-interior-3` Celdas de la torre | interior | 🟡 provisional | 33×18 | 147 | 2 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Cirith Ungol | `cirith-ungol-interior-4` Sala alta de Cirith Ungol | interior | 🟡 provisional | 33×18 | 137 | 1 | 01-mapas/mordor/cuadricula/mapas (sala separada, ampliación x3) |
| Rhûn | `rhun` Rhûn | exterior | 🟡 provisional | 51×34 | 234 | 5 | 01-mapas/regiones-wasd/04-oriente-y-sur/rhun/zoom-exterior (encuadres cosidos) |
| Rhûn | `rhun-interior-1` Salon del jefe de rhun | interior | 🟡 provisional | 17×18 | 57 | 1 | 01-mapas/regiones-wasd/04-oriente-y-sur/rhun/interiores/01-salon-del-jefe-de-rhun.webp |
| Rhûn | `rhun-interior-2` Caravasar y bazar | interior | 🟡 provisional | 17×18 | 52 | 1 | 01-mapas/regiones-wasd/04-oriente-y-sur/rhun/interiores/02-caravasar-y-bazar.webp |
| Rhûn | `rhun-interior-3` Almacen del muelle | interior | 🟡 provisional | 17×18 | 128 | 1 | 01-mapas/regiones-wasd/04-oriente-y-sur/rhun/interiores/03-almacen-del-muelle.webp |
| Harad y Umbar | `harad-umbar` Harad y Umbar | exterior | 🟡 provisional | 51×34 | 252 | 4 | 01-mapas/regiones-wasd/04-oriente-y-sur/harad-umbar/zoom-exterior (encuadres cosidos) |
| Harad y Umbar | `harad-umbar-interior-1` Corte del harad | interior | 🟡 provisional | 17×18 | 69 | 1 | 01-mapas/regiones-wasd/04-oriente-y-sur/harad-umbar/interiores/01-corte-del-harad.webp |
| Harad y Umbar | `harad-umbar-interior-2` Establo de mumakil | interior | 🟡 provisional | 17×18 | 60 | 1 | 01-mapas/regiones-wasd/04-oriente-y-sur/harad-umbar/interiores/02-establo-de-mumakil.webp |
| Harad y Umbar | `harad-umbar-interior-3` Camara de cartas de umbar | interior | 🟡 provisional | 17×18 | 95 | 1 | 01-mapas/regiones-wasd/04-oriente-y-sur/harad-umbar/interiores/03-camara-de-cartas-de-umbar.webp |
