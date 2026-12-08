import sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, __import__('os').path.dirname(__file__))
from classify import exterior_grid, smooth
def overlay(img, g, out, scale=2, labels=True):
    im = img.convert('RGBA'); H, W = g.shape
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    col = {'#': (255, 0, 0, 90), '~': (0, 80, 255, 90), '!': (255, 140, 0, 120), '%': (255, 0, 255, 90), 'D': (0, 255, 0, 160), 'X': (255, 255, 0, 160)}
    for y in range(H):
        for x in range(W):
            c = col.get(g[y, x])
            if c: d.rectangle([x*16, y*16, x*16+15, y*16+15], fill=c)
    im = Image.alpha_composite(im, ov).resize((im.width*scale, im.height*scale), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 5): d.line([x*16*scale, 0, x*16*scale, im.height], fill=(255, 255, 255, 120))
    for y in range(0, H, 5): d.line([0, y*16*scale, im.width, y*16*scale], fill=(255, 255, 255, 120))
    if labels:
        for x in range(0, W, 5):
            for y in range(0, H, 5): d.text((x*16*scale+2, y*16*scale+1), f'{x},{y}', fill=(255, 255, 255, 255))
    im.save(out)
if __name__ == '__main__':
    img = Image.open(sys.argv[1]).convert('RGB')
    g, st = exterior_grid(np.array(img), {})
    g = smooth(g)
    overlay(img, g, sys.argv[2], 1)
