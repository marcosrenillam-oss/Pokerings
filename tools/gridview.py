"""Genera vistas con rejilla para trazar colisiones a mano: gridview.py img out [scale] [overlay.json]"""
import sys, json
from PIL import Image, ImageDraw
img = Image.open(sys.argv[1]).convert('RGBA'); out = sys.argv[2]
sc = int(sys.argv[3]) if len(sys.argv) > 3 else 2
im = img.resize((img.width*sc, img.height*sc), Image.NEAREST)
ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
W, H = img.width//16 + 1, img.height//16 + 1
if len(sys.argv) > 4:
    g = json.load(open(sys.argv[4]))
    rows = g['col']; w = g['w']
    for y, row in enumerate([rows[i:i+w] for i in range(0, len(rows), w)]):
        for x, ch in enumerate(row):
            c = {'#': (255, 0, 0, 70), '~': (0, 90, 255, 80), '!': (255, 120, 0, 90)}.get(ch)
            if c: d.rectangle([x*16*sc, y*16*sc, (x+1)*16*sc-1, (y+1)*16*sc-1], fill=c)
    for e in g.get('events', g.get('eventos', [])):
        d.rectangle([e['x']*16*sc, e['y']*16*sc, (e['x']+1)*16*sc-1, (e['y']+1)*16*sc-1], outline=(0, 255, 0, 255), width=3)
for x in range(W):
    d.line([x*16*sc, 0, x*16*sc, im.height], fill=(255, 255, 255, 150 if x % 5 == 0 else 45), width=1)
for y in range(H):
    d.line([0, y*16*sc, im.width, y*16*sc], fill=(255, 255, 255, 150 if y % 5 == 0 else 45), width=1)
for x in range(0, W, 5):
    for y in range(0, H, 5):
        d.rectangle([x*16*sc+1, y*16*sc+1, x*16*sc+34, y*16*sc+11], fill=(0, 0, 0, 160))
        d.text((x*16*sc+2, y*16*sc+1), f'{x},{y}', fill=(255, 255, 0, 255))
Image.alpha_composite(im, ov).convert('RGB').save(out)
