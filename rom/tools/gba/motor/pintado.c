/* Mapas pintados para Pokémon Esmeralda (BPEE).
 *
 * El motor de Esmeralda dibuja el mapa con metatiles: cada casilla de 16 x 16 se arma con baldosas de 8 x 8
 * que deben estar ya en la VRAM, y en la VRAM solo caben 1024. Un mapa pintado a mano (como Hobbiton) tiene
 * casi todas sus baldosas distintas: unas 10.000. Por eso estos mapas llevan sus baldosas aparte, casilla a
 * casilla, y se copian a la VRAM en el momento en que el motor dibuja esa casilla.
 *
 * El motor dibuja el mapa en un búfer circular de 16 x 16 casillas (32 x 32 baldosas). Cada posición de ese
 * búfer tiene reservadas 4 baldosas de la VRAM (posición p -> baldosas 4p..4p+3). Una casilla solo ocupa su
 * posición mientras está en el búfer, así que la VRAM nunca se queda corta y no hace falta memoria extra.
 *
 *  - BG2 (debajo de los personajes): la casilla entera.
 *  - BG1 (encima de los personajes): las baldosas marcadas 'alto' (copas de árbol, tejados).
 *  - La baldosa 1023 se deja vacía (transparente) para BG1. La posición 255 usa 1020-1022 y su cuarta baldosa
 *    va a la zona libre del bloque 3 de la VRAM (0x0600DFE0), que BG3 lee con su base de baldosas en el bloque 2.
 *
 * Esta función sustituye a DrawMetatileAt (0x08089F10). Para los demás mapas hace lo mismo que la original. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

struct Tileset { u8 comprimido, secundario; u16 relleno; const void *tiles, *paletas; const u16 *metatiles, *atributos; void *cb; };
struct MapLayout { int w, h; const u16 *borde, *mapa; const struct Tileset *primario, *secundario; };
struct Pintado {
    const struct MapLayout *layout;      /* 0 termina la tabla */
    u16 w, h;
    const u32 *tiles;                    /* por casilla: 4 baldosas de 8 palabras (arriba izq., arriba der., abajo izq., abajo der.) */
    const u8 *info;                      /* por baldosa: paleta (bits 0-3) y 'alto' (bit 4) */
    u16 bw, bh;                          /* fuera del mapa se repite un bosque de bw x bh casillas (potencias de 2) */
    const u32 *borde_tiles;
    const u8 *borde_info;
};
extern const struct Pintado tabla_pintados[];

#define BUF_BG1 (*(u16 *volatile *)0x03005DA0)
#define BUF_BG2 (*(u16 *volatile *)0x03005D9C)
#define BUF_BG3 (*(u16 *volatile *)0x03005DA4)
#define VRAM ((volatile u32 *)0x06000000)

typedef u32 (*f_xy)(int, int);
#define MapGridGetMetatileIdAt ((f_xy)0x08088225)
#define MapGridGetMetatileLayerTypeAt ((f_xy)0x080882D5)
#define DrawMetatile ((void (*)(int, const u16 *, u16))0x08089F79)
#define ScheduleBgCopyTilemapToVram ((void (*)(u8))0x081999BD)
#define SetBgAttribute ((void (*)(u8, u8, u8))0x08001B59)
#define SetGpuReg ((void (*)(u8, u16))0x080010B5)
#define REG_BG3CNT (*(volatile u16 *)0x0400000E)

/* BG3 lee sus baldosas del bloque 'base' de la VRAM: 0 en los mapas normales, 2 en los pintados. Se cambia en la
 * configuración de la biblioteca de fondos (para que no lo deshaga) y en el registro. */
static void base_bg3(u32 base)
{
    u32 v = REG_BG3CNT;
    if (((v >> 2) & 3) != base) {
        SetBgAttribute(3, 1, base);
        SetGpuReg(0x0E, (v & ~0xC) | (base << 2));
    }
}

#define MAP_OFFSET 7
#define VACIA 1023
#define EXTRA_VRAM 0xDFE0            /* bytes desde 0x06000000 */
#define EXTRA_BG3 ((EXTRA_VRAM - 0x8000) / 32)

static void copia8(volatile u32 *d, const u32 *s)
{
    d[0] = s[0]; d[1] = s[1]; d[2] = s[2]; d[3] = s[3];
    d[4] = s[4]; d[5] = s[5]; d[6] = s[6]; d[7] = s[7];
}

void DrawMetatileAt(const struct MapLayout *layout, u16 offset, int x, int y)
{
    const struct Pintado *p = tabla_pintados;
    while (p->layout && p->layout != layout)
        p++;
    if (!p->layout) {
        /* mapa normal: lo de siempre */
        u32 id = MapGridGetMetatileIdAt(x, y);
        const u16 *metatiles;
        base_bg3(0);
        if (id > 1024)
            id = 0;
        if (id < 512) {
            metatiles = layout->primario->metatiles;
        } else {
            metatiles = layout->secundario->metatiles;
            id -= 512;
        }
        DrawMetatile(MapGridGetMetatileLayerTypeAt(x, y), metatiles + id * 8, offset);
        return;
    }

    base_bg3(2);
    {
        static const u16 pos[4] = {0, 1, 32, 33};
        u16 *b1 = BUF_BG1, *b2 = BUF_BG2, *b3 = BUF_BG3;
        u32 hueco = ((offset >> 6) << 4) | ((offset & 31) >> 1);
        int mx = x - MAP_OFFSET, my = y - MAP_OFFSET, k;
        volatile u32 *v = VRAM + VACIA * 8;
        v[0] = v[1] = v[2] = v[3] = v[4] = v[5] = v[6] = v[7] = 0;
        {
            const u32 *src;
            const u8 *info;
            if (mx < 0 || my < 0 || mx >= p->w || my >= p->h) {
                /* fuera del mapa: el bosque que lo rodea */
                u32 bx = mx & (p->bw - 1), by = my & (p->bh - 1);     /* bw y bh son potencias de 2 */
                u32 casilla = by * p->bw + bx;
                src = p->borde_tiles + casilla * 32;
                info = p->borde_info + casilla * 4;
            } else {
                u32 casilla = my * p->w + mx;
                src = p->tiles + casilla * 32;
                info = p->info + casilla * 4;
            }
            for (k = 0; k < 4; k++) {
                u32 pal = (u32)(info[k] & 15) << 12;
                u32 o = offset + pos[k];
                if (hueco == 255 && k == 3) {
                    copia8(VRAM + EXTRA_VRAM / 4, src + k * 8);
                    b3[o] = EXTRA_BG3 | pal;
                    b2[o] = VACIA;
                    b1[o] = VACIA;
                } else {
                    u32 t = hueco * 4 + k;
                    copia8(VRAM + t * 8, src + k * 8);
                    b3[o] = 0;
                    b2[o] = t | pal;
                    b1[o] = (info[k] & 16) ? (t | pal) : VACIA;
                }
            }
        }
    }
    ScheduleBgCopyTilemapToVram(1);
    ScheduleBgCopyTilemapToVram(2);
    ScheduleBgCopyTilemapToVram(3);
}
