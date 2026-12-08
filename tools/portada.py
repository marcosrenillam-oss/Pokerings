"""Portada (escritorio y móvil), nubes en capa aparte, iconos de la app e imagen para compartir.
Todo es pixel art propio dibujado por código a baja resolución y ampliado con vecino más próximo."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import OUT, ROOT, save_png

UI = os.path.join(OUT, 'ui')
PUB = os.path.join(ROOT, 'public')


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def sky(W, H, top, mid, low, horizon):
    a = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        t = y / max(1, horizon)
        for x in range(W):
            # degradado por bandas con tramado ordenado (aspecto pixel art)
            tt = min(1, t + (BAYER[y % 4, x % 4] - 0.5) * 0.08)
            c = lerp(top, mid, min(1, tt * 1.6)) if tt < 0.62 else lerp(mid, low, min(1, (tt - 0.62) / 0.38))
            a[y, x] = c
    return a


def ridge(W, base, amp, seed, freq=(0.035, 0.09, 0.21), sharp=False):
    r = random.Random(seed)
    ph = [r.random() * 6.28 for _ in freq]
    ys = []
    for x in range(W):
        v = sum(math.sin(x * f + p) / (i + 1) for i, (f, p) in enumerate(zip(freq, ph)))
        if sharp:
            v = abs(math.sin(x * freq[0] * 1.3 + ph[0])) * 1.4 + 0.3 * math.sin(x * freq[2] + ph[2])
        ys.append(base - v * amp)
    return ys


def fill_below(a, ys, color, shade=None, dither=0):
    H, W = a.shape[:2]
    for x in range(W):
        y0 = max(0, int(ys[x]))
        for y in range(y0, H):
            c = color
            if shade and y - y0 < shade[1]:
                c = shade[0]
            if dither and (x + y) % 2 == 0 and y == y0:
                continue
            a[y, x] = c


def draw_scene(W, H, horizon, hob, road_end, mobile=False):
    """Amanecer sobre la Comarca: colinas, el camino que sale hacia montañas y torres lejanas."""
    a = sky(W, H, (46, 58, 112), (232, 150, 110), (255, 214, 140), horizon)
    # sol bajo
    cx, cy = int(W * 0.62), int(horizon - H * 0.02)
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - cx, (y - cy) * 1.1)
            if d < H * 0.07:
                a[y, x] = (255, 236, 180)
            elif d < H * 0.1 and BAYER[y % 4, x % 4] > (d - H * 0.07) / (H * 0.03):
                a[y, x] = (255, 214, 150)
    # montañas lejanas (frías) y cordillera con picos
    far = ridge(W, horizon - H * 0.06, H * 0.08, 3, sharp=True)
    fill_below(a, far, (122, 112, 150), shade=((168, 150, 180), 2))
    # torres lejanas en la cordillera
    for tx, th in ((0.8, 0.16), (0.86, 0.11), (0.22, 0.09)):
        x0 = int(W * tx)
        top = int(far[min(W - 1, x0)] - H * th)
        for y in range(top, int(far[min(W - 1, x0)]) + 2):
            w = 1 if y < top + 3 else 2 if y < top + H * th * 0.6 else 3
            for x in range(x0 - w // 2, x0 + (w + 1) // 2 + (1 if w == 3 else 0)):
                if 0 <= x < W and 0 <= y < H:
                    a[y, x] = (92, 82, 116)
        if 0 <= top - 1 < H:
            a[top - 1, x0] = (255, 220, 140)
    mid = ridge(W, horizon, H * 0.035, 7)
    fill_below(a, mid, (96, 120, 120), shade=((130, 150, 130), 1))
    # colinas de la Comarca en capas
    layers = [(horizon + H * 0.06, H * 0.04, 11, (88, 140, 70), (120, 170, 80)),
              (horizon + H * 0.14, H * 0.05, 13, (70, 126, 58), (104, 158, 72)),
              (horizon + H * 0.26, H * 0.06, 17, (58, 110, 48), (90, 146, 62))]
    hills = []
    for base, amp, seed, col, hi in layers:
        ys = ridge(W, base, amp, seed, freq=(0.02, 0.05, 0.11))
        fill_below(a, ys, col, shade=(hi, 2))
        hills.append(ys)
    # árboles redondos dispersos sobre las colinas
    rnd = random.Random(5)
    for k, ys in enumerate(hills):
        for _ in range(int(W / (14 - k * 3))):
            x = rnd.randrange(W)
            y = int(ys[x]) + rnd.randrange(1, 4 + k * 3)
            r = 2 + k + rnd.randrange(2)
            if abs(x - hob[0]) < W * 0.08 and y > hob[1] - H * 0.2:
                continue
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r and 0 <= y + dy < H and 0 <= x + dx < W:
                        light = dx + dy < -r * 0.3
                        a[y + dy, x + dx] = (110, 160, 70) if light else (46, 92, 44)
            for t in range(1, 2 + k):
                if 0 <= y + r + t < H:
                    a[y + r + t, x] = (80, 56, 34)
    # agujero-hogar con puerta redonda verde en la colina cercana
    hx = int(W * (0.12 if not mobile else 0.18))
    hy = int(hills[2][hx] + H * 0.06)
    R = int(H * (0.035 if not mobile else 0.022))
    for dy in range(-R - 2, 3):
        for dx in range(-R - 2, R + 3):
            d = math.hypot(dx, dy)
            if dy <= 0 and d <= R + 2 and 0 <= hy + dy < H and 0 <= hx + dx < W:
                a[hy + dy, hx + dx] = (120, 92, 60) if d > R else (52, 120, 52) if d > R * 0.25 else (232, 196, 80)
    # camino de tierra: del primer plano a las montañas, con curvas suaves
    def road_x(y):
        t = (H - y) / (H - road_end[1])
        return hob[0] + (road_end[0] - hob[0]) * t + math.sin(t * 5.2) * W * 0.05 * (1 - t)
    for y in range(int(road_end[1]), H):
        t = (H - y) / (H - road_end[1])
        half = max(0.6, (1 - t) * W * 0.07 + 0.6)
        x0 = road_x(y)
        for x in range(int(x0 - half), int(x0 + half) + 1):
            if 0 <= x < W:
                edge = abs(x - x0) > half - 1.2
                a[y, x] = (150, 112, 70) if edge else (204, 168, 112) if (x * 3 + y) % 7 else (180, 140, 92)
    # hobbit de espaldas, capa verde, pelo castaño rizado
    s = max(1, int(H / 90)) if not mobile else max(1, int(W / 90))
    px, py = hob
    def P(x, y, c, w=1, h=1):
        for yy in range(h):
            for xx in range(w):
                X, Y = int(px + x * s + xx), int(py + y * s + yy)
                if 0 <= X < W and 0 <= Y < H:
                    a[Y, X] = c
    def B(x, y, w, h, c):
        P(x, y, c, w * s, h * s)
    # sombra
    for dx in range(-6, 7):
        B(dx, 0, 1, 1, (64, 52, 36))
    # pies descalzos
    B(-3, -2, 2, 2, (220, 170, 120)); B(1, -2, 2, 2, (220, 170, 120))
    B(-3, -2, 2, 1, (120, 76, 40)); B(1, -2, 2, 1, (120, 76, 40))
    # pantalón y piernas
    B(-3, -5, 2, 3, (110, 84, 52)); B(1, -5, 2, 3, (110, 84, 52))
    # capa verde (trapecio) con pliegues
    for i in range(12):
        w = 4 + i // 2
        y = -17 + i
        B(-w, y, w * 2, 1, (52, 112, 48))
        B(-w, y, 1, 1, (30, 70, 32))
        B(w - 1, y, 1, 1, (30, 70, 32))
        if i > 3:
            B(-1, y, 1, 1, (40, 92, 40))
            B(-w // 2 - 1, y, 1, 1, (64, 132, 56))
    B(-10, -5, 20, 1, (36, 84, 36))
    # broche y capucha
    B(-3, -18, 6, 2, (40, 96, 40))
    # cabeza: rizos castaños
    for dy in range(-6, 0):
        for dx in range(-3, 3):
            if dx * dx + (dy + 3) ** 2 <= 10:
                B(dx, -18 + dy, 1, 1, (112, 56, 28) if (dx * 7 + dy * 13) % 5 < 1 else (196, 110, 52) if (dx * 3 + dy * 5) % 4 == 0 else (150, 78, 38))
    B(-4, -21, 1, 1, (230, 180, 140)); B(3, -21, 1, 1, (230, 180, 140))  # orejas
    # bastón
    for dy in range(-16, 0):
        B(6, dy, 1, 1, (120, 84, 44))
    B(5, -10, 1, 1, (220, 170, 120))
    return a


def up(a, k):
    im = Image.fromarray(a)
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def clouds(W, H):
    a = np.zeros((H, W, 4), np.uint8)
    r = random.Random(9)
    for _ in range(9):
        cx, cy, w = r.randrange(W), r.randrange(int(H * 0.2), int(H * 0.8)), r.randrange(18, 40)
        for x in range(-w, w + 1):
            hgt = int(math.sqrt(max(0, 1 - (x / w) ** 2)) * w * 0.32) + r.randrange(0, 2)
            for y in range(-hgt, 2):
                X = (cx + x) % W
                Y = cy + y
                if 0 <= Y < H:
                    a[Y, X] = (255, 230, 214, 235) if y > -hgt + 1 else (255, 246, 232, 245)
            Y = cy + 2
            if 0 <= Y < H:
                a[Y, (cx + x) % W] = (226, 170, 160, 200)
    return a


def icon(L, maskable=False):
    """Puerta redonda verde enmarcada por hojas, con un camino de luz."""
    a = np.zeros((L, L, 4), np.uint8)
    bg_full = maskable
    c = L / 2
    R = L * (0.36 if maskable else 0.46)
    for y in range(L):
        for x in range(L):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c)
            if bg_full or d <= R + L * 0.04:
                t = y / L
                a[y, x] = (*lerp((40, 62, 36), (24, 38, 22), t), 255)
    # marco de hojas
    rnd = random.Random(2)
    for k in range(int(L * 1.4)):
        ang = rnd.random() * 6.283
        rr = R * (0.86 + rnd.random() * 0.12)
        x, y = c + math.cos(ang) * rr, c + math.sin(ang) * rr * 0.98
        col = [(98, 160, 64), (130, 184, 72), (70, 128, 52), (190, 170, 60)][rnd.randrange(4)]
        sz = max(1, int(L / 32))
        for dy in range(-sz, sz + 1):
            for dx in range(-sz, sz + 1):
                if abs(dx) + abs(dy) <= sz:
                    X, Y = int(x + dx), int(y + dy)
                    if 0 <= X < L and 0 <= Y < L:
                        a[Y, X] = (*col, 255)
    # puerta redonda
    Rd = R * 0.62
    for y in range(L):
        for x in range(L):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c * 0.96)
            if d <= Rd:
                rim = d > Rd - max(1, L / 24)
                plank = int((x - c) / max(1, L / 14)) % 2
                col = (116, 84, 46) if rim else (46, 122, 52) if plank else (38, 104, 44)
                a[y, x] = (*col, 255)
    # pomo dorado centrado
    kr = max(1, L / 22)
    for y in range(L):
        for x in range(L):
            if math.hypot(x + 0.5 - c, y + 0.5 - c * 0.96) <= kr:
                a[y, x] = (240, 204, 90, 255)
    # camino de luz que sale de la puerta
    y0 = int(c * 0.96 + Rd * 0.92)
    for y in range(y0, int(c + R * 1.02)):
        t = (y - y0) / max(1, (c + R - y0))
        half = 1 + t * L * 0.09
        for x in range(int(c - half), int(c + half) + 1):
            if 0 <= x < L and 0 <= y < L and a[y, x, 3]:
                a[y, x] = (255, 226, 140, 255) if abs(x - c) < half * 0.55 else (232, 186, 96, 255)
    return Image.fromarray(a, 'RGBA')


def big_icon(L, k, maskable=False):
    im = icon(L, maskable)
    return im.resize((L * k, L * k), Image.NEAREST)


if __name__ == '__main__':
    os.makedirs(UI, exist_ok=True)
    # escritorio 16:9 y móvil 9:16 (baja resolución x4)
    W, H = 320, 180
    desk = draw_scene(W, H, horizon=int(H * 0.5), hob=(int(W * 0.3), int(H * 0.93)), road_end=(int(W * 0.66), int(H * 0.47)))
    save_png(up(desk, 4), os.path.join(UI, 'portada.png'))
    mob = draw_scene(180, 320, horizon=int(320 * 0.42), hob=(int(180 * 0.36), int(320 * 0.66)), road_end=(int(180 * 0.62), int(320 * 0.40)), mobile=True)
    save_png(up(mob, 4), os.path.join(UI, 'portada-movil.png'))
    save_png(Image.fromarray(clouds(256, 64), 'RGBA').resize((1024, 256), Image.NEAREST), os.path.join(UI, 'nubes.png'))
    # imagen para compartir (1200x630) con el título
    share = up(draw_scene(300, 158, horizon=int(158 * 0.52), hob=(int(300 * 0.24), int(158 * 0.93)), road_end=(int(300 * 0.64), int(158 * 0.49))), 4).crop((0, 0, 1200, 630)).convert('RGB')
    dr = ImageDraw.Draw(share)
    f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 78)
    f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 30)
    for txt, f, y, col in (('CRÓNICAS DE LA', f2, 60, (232, 193, 90)), ('Tierra Media', f1, 100, (255, 243, 200))):
        w = dr.textlength(txt, font=f)
        x = (1200 - w) / 2
        for ox, oy in ((0, 5), (3, 3), (-3, 3)):
            dr.text((x + ox, y + oy), txt, font=f, fill=(58, 36, 16))
        dr.text((x, y), txt, font=f, fill=col)
    share.save(os.path.join(PUB, 'compartir.png'), optimize=True)
    # iconos
    ic = os.path.join(PUB, 'icons')
    os.makedirs(ic, exist_ok=True)
    big_icon(64, 3).save(os.path.join(ic, 'icon-192.png'), optimize=True)
    big_icon(64, 8).save(os.path.join(ic, 'icon-512.png'), optimize=True)
    big_icon(64, 8, True).save(os.path.join(ic, 'icon-maskable-512.png'), optimize=True)
    big_icon(64, 3, True).save(os.path.join(ic, 'icon-maskable-192.png'), optimize=True)
    # apple touch: sin transparencia, fondo completo
    big_icon(60, 3, True).convert('RGB').save(os.path.join(ic, 'apple-touch-icon.png'), optimize=True)
    icon(32).save(os.path.join(ic, 'favicon-32.png'), optimize=True)
    icon(32).save(os.path.join(ic, 'favicon.ico'), sizes=[(16, 16), (32, 32)])
    print('portada, nubes, compartir e iconos listos')
