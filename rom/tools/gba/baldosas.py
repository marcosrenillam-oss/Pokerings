"""Arte (16 px por casilla) -> datos de mapa de Esmeralda: baldosas 4bpp de 8 x 8, paletas de 15 colores,
metatiles de 16 x 16 (capa de abajo y capa de arriba) y bloques del mapa.

- Cada casilla del arte es un metatile. La capa de abajo lleva la casilla entera. La capa de arriba lleva
  solo lo que debe tapar al personaje (máscara 'alto'): así Frodo pasa por detrás de copas, tejados y
  mesas, como en el juego original.
- Los colores se reparten en NPAL paletas de 15 colores (el 0 es transparente). Cada baldosa de 8 x 8 usa
  una sola paleta.
- Las baldosas repetidas (también en espejo) se guardan una vez. Si aun así no caben, se juntan las más
  parecidas."""
import numpy as np

NPAL = 13           # paletas de fondo que usa el mapa (0-5 primario, 6-12 secundario)
MAX_TILES = 1024    # 512 del primario + 512 del secundario
MAX_METATILES = 1024


def a555(rgb):
    """RGB 0-255 -> el color de 5 bits por canal que muestra la GBA (en 0-255)."""
    q = np.clip(np.round(np.asarray(rgb, float) / 255 * 31), 0, 31)
    return (q * 255 / 31).round().astype(np.int32)


def _kmeans(X, k, iters=20, semilla=0, pesos=None):
    """k-medias sencillo (X: n x d)."""
    rng = np.random.default_rng(semilla)
    X = np.asarray(X, float)
    n = len(X)
    if n <= k:
        return X.copy(), np.arange(n)
    w = np.ones(n) if pesos is None else np.asarray(pesos, float)
    # inicio k-means++
    C = [X[rng.choice(n, p=w / w.sum())]]
    d2 = ((X - C[0]) ** 2).sum(1)
    for _ in range(1, k):
        p = d2 * w
        if p.sum() == 0:
            break
        C.append(X[rng.choice(n, p=p / p.sum())])
        d2 = np.minimum(d2, ((X - C[-1]) ** 2).sum(1))
    C = np.array(C)
    for _ in range(iters):
        D = ((X[:, None, :] - C[None]) ** 2).sum(2)
        lab = D.argmin(1)
        for j in range(len(C)):
            m = lab == j
            if m.any():
                C[j] = (X[m] * w[m, None]).sum(0) / w[m].sum()
    D = ((X[:, None, :] - C[None]) ** 2).sum(2)
    return C, D.argmin(1)


def _tiles8(img):
    """(H, W, 3) -> lista de baldosas (8, 8, 3) en orden de filas."""
    H, W = img.shape[:2]
    return [img[y:y + 8, x:x + 8] for y in range(0, H, 8) for x in range(0, W, 8)]


def paletas(tiles, npal=NPAL, ncol=15, iters=4):
    """Reparte las baldosas (lista de (8, 8, 3) opacas) en npal paletas de ncol colores.
    Devuelve (paletas: npal x ncol x 3, asignación por baldosa)."""
    T = np.array([t.reshape(-1, 3) for t in tiles], float)                 # n x 64 x 3
    # firma de color de cada baldosa: media y dispersión, para agrupar baldosas de colores parecidos
    firma = np.concatenate([T.mean(1), T.std(1)], 1)
    _, grupo = _kmeans(firma, npal, iters=25, semilla=1)
    pals = np.zeros((npal, ncol, 3))
    for _ in range(iters):
        for g in range(npal):
            px = T[grupo == g].reshape(-1, 3)
            if len(px) == 0:
                px = T.reshape(-1, 3)[:256]
            uniq, cnt = np.unique(a555(px), axis=0, return_counts=True)
            if len(uniq) <= ncol:
                P = np.zeros((ncol, 3)); P[:len(uniq)] = uniq; P[len(uniq):] = uniq[0]
            else:
                P, _ = _kmeans(uniq, ncol, iters=15, semilla=g, pesos=cnt)
            pals[g] = a555(P)
        # cada baldosa a la paleta que mejor la representa
        err = np.zeros((len(T), npal))
        for g in range(npal):
            D = ((T[:, :, None, :] - pals[g][None, None]) ** 2).sum(3).min(2)   # n x 64
            err[:, g] = D.sum(1)
        grupo = err.argmin(1)
    return pals.astype(np.int32), grupo


def indexar(tile, pal):
    """(8, 8, 3) -> índices 1..15 en la paleta (el 0 queda para lo transparente)."""
    D = ((tile.reshape(-1, 1, 3).astype(float) - pal[None].astype(float)) ** 2).sum(2)
    return (D.argmin(1) + 1).reshape(8, 8)


def convertir(arte, alto=None, npal=NPAL):
    """arte: (H, W, 3) con H, W múltiplos de 16. alto: máscara (H, W) de lo que tapa al personaje.
    Devuelve dict con tiles (lista de 8x8 índices 0-15), pals (npal x 15 x 3), metatiles (lista de 8
    entradas de baldosa u16), bloque (h x w de nº de metatile) e info."""
    arte = np.asarray(arte)[..., :3].astype(np.int32)
    H, W = arte.shape[:2]
    alto = np.zeros((H, W), bool) if alto is None else np.asarray(alto, bool)
    abajo = _tiles8(arte)
    pals, grupo = paletas(abajo, npal)
    # baldosas: índice 0 = transparente
    tiles = [np.zeros((8, 8), np.int32)]
    clave = {tiles[0].tobytes(): (0, False, False)}

    def poner(idx, pal):
        """Baldosa de índices -> entrada de metatile (nº, volteos, paleta), con las repetidas una vez."""
        for hf in (False, True):
            for vf in (False, True):
                t = idx[:, ::-1] if hf else idx
                t = t[::-1] if vf else t
                k = t.tobytes()
                if k in clave:
                    n, h0, v0 = clave[k]
                    return n | ((hf ^ h0) << 10) | ((vf ^ v0) << 11) | (pal << 12)
        n = len(tiles)
        tiles.append(idx)
        clave[idx.tobytes()] = (n, False, False)
        return n | (pal << 12)

    tw = W // 8
    ent_abajo = []
    for i, t in enumerate(abajo):
        g = int(grupo[i])
        ent_abajo.append(poner(indexar(t, pals[g]), g))
    ent_arriba = []
    for i, t in enumerate(abajo):
        y, x = divmod(i, tw)
        m = alto[y * 8:(y + 1) * 8, x * 8:(x + 1) * 8]
        if not m.any():
            ent_arriba.append(0)
            continue
        g = int(grupo[i])
        idx = indexar(t, pals[g])
        idx[~m] = 0
        ent_arriba.append(poner(idx, g))
    metas, mclave = [], {}
    bloque = np.zeros((H // 16, W // 16), np.int32)
    for my in range(H // 16):
        for mx in range(W // 16):
            q = [(my * 2 + dy) * tw + mx * 2 + dx for dy in (0, 1) for dx in (0, 1)]
            m = tuple(ent_abajo[k] for k in q) + tuple(ent_arriba[k] for k in q)
            if m not in mclave:
                mclave[m] = len(metas)
                metas.append(m)
            bloque[my, mx] = mclave[m]
    info = dict(baldosas=len(tiles), metatiles=len(metas), paletas=npal, casillas=bloque.size)
    return dict(tiles=tiles, pals=pals, metatiles=metas, bloque=bloque, info=info)


def reconstruir(r, w, h):
    """Imagen de lo que dibujará la GBA (capa de abajo), para comprobar la conversión."""
    out = np.zeros((h * 16, w * 16, 3), np.int32)
    for my in range(h):
        for mx in range(w):
            m = r['metatiles'][r['bloque'][my, mx]]
            for k in range(4):
                e = m[k]
                t = r['tiles'][e & 0x3FF]
                if e & 0x400:
                    t = t[:, ::-1]
                if e & 0x800:
                    t = t[::-1]
                p = np.vstack([[0, 0, 0], r['pals'][e >> 12]])
                dy, dx = divmod(k, 2)
                out[my * 16 + dy * 8:my * 16 + dy * 8 + 8, mx * 16 + dx * 8:mx * 16 + dx * 8 + 8] = p[t]
    return out
