"""
Pixel-art portrait for the About Me section.

  python tools/pixelate.py                 -> draws the default illustration
  python tools/pixelate.py my-photo.jpg    -> turns YOUR photo into the same dithered pixel style
                                              (works best with a plain background, head and shoulders)

Writes assets/about-pixel.svg. Needs:  pip install pillow
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps

GW, GH, PX = 72, 64, 5                      # grid size and size of one pixel
LEVELS = [18, 52, 92, 138, 186, 232]        # grey palette (dark -> light)
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "assets" / "about-pixel.svg"

def drawn():
    S = 4
    W, H = GW * S, GH * S
    L = Image.new("L", (W, H), 0)
    A = Image.new("L", (W, H), 0)
    d, a = ImageDraw.Draw(L), ImageDraw.Draw(A)
    def shape(fn, box, val, **kw):
        getattr(d, fn)(box, fill=val, **kw); getattr(a, fn)(box, fill=255, **kw)
    # hair (back)
    shape("ellipse", (84, 28, 204, 170), 38)
    shape("rectangle", (88, 100, 200, 210), 38)
    # shoulders / sweater
    shape("ellipse", (52, 168, 236, 330), 70)
    # neck
    shape("rectangle", (128, 140, 160, 178), 150)
    # face with soft side shading
    shape("ellipse", (106, 58, 182, 156), 196)
    d.ellipse((150, 64, 190, 156), fill=160)
    d.ellipse((106, 58, 176, 156), fill=196)
    # fringe
    shape("polygon", [(96, 80), (110, 46), (150, 34), (190, 52), (196, 92), (170, 70), (140, 66), (116, 84)], 30)
    # glasses + eyes
    for cx in (128, 162):
        d.ellipse((cx - 14, 96, cx + 14, 120), outline=14, width=5)
        d.ellipse((cx - 4, 104, cx + 4, 112), fill=40)
    d.line((142, 106, 148, 106), fill=14, width=4)
    # mouth
    d.arc((134, 126, 156, 142), 20, 160, fill=110, width=3)
    # laptop lid facing the viewer
    shape("rounded_rectangle", (62, 192, 226, 256), 214, radius=6)
    d.rounded_rectangle((62, 192, 226, 200), radius=4, fill=176)
    d.ellipse((132, 212, 156, 236), outline=120, width=4)      # logo ring
    d.ellipse((140, 220, 148, 228), fill=120)
    # small AI drone floating at the top right
    shape("ellipse", (226, 30, 270, 66), 200)
    d.ellipse((238, 40, 258, 56), fill=30)
    d.ellipse((244, 44, 252, 52), fill=232)
    shape("rectangle", (246, 18, 250, 30), 150)
    L = L.filter(ImageFilter.GaussianBlur(1.2))
    return L, A

def photo(path):
    im = Image.open(path).convert("RGB")
    im = ImageOps.fit(im, (GW * 4, GH * 4), centering=(0.5, 0.35))
    L = ImageOps.autocontrast(im.convert("L"), cutoff=2)
    A = Image.new("L", L.size, 255)
    return L, A

L, A = photo(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "-" else drawn()
small = L.resize((GW, GH), Image.LANCZOS)
alpha = A.resize((GW, GH), Image.LANCZOS)
pal = Image.new("P", (1, 1))
flat = []
for v in LEVELS:
    flat += [v, v, v]
pal.putpalette(flat + [0] * (768 - len(flat)))
q = small.convert("RGB").quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG)

rects = {i: [] for i in range(len(LEVELS))}
for y in range(GH):
    x = 0
    while x < GW:
        if alpha.getpixel((x, y)) < 110:
            x += 1; continue
        c = q.getpixel((x, y)); x0 = x
        while x < GW and q.getpixel((x, y)) == c and alpha.getpixel((x, y)) >= 110:
            x += 1
        rects[c].append(f'M{x0*PX} {y*PX}h{(x-x0)*PX}v{PX}h-{(x-x0)*PX}z')

W, H = GW * PX, GH * PX
paths = "".join(f'<path d="{"".join(r)}" fill="rgb({LEVELS[i]},{LEVELS[i]},{LEVELS[i]})"/>' for i, r in rects.items() if r)
# a few twinkling pixels for life
tw = "".join(f'<rect x="{x*PX}" y="{y*PX}" width="{PX}" height="{PX}" fill="#E6EDF3" class="tw" style="animation-delay:-{d}s"/>'
             for x, y, d in [(4, 6, 0.2), (66, 20, 1.1), (8, 40, 1.9), (60, 2, 0.7), (2, 22, 2.6)])
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" shape-rendering="crispEdges" '
       f'role="img" aria-label="Pixel-art portrait"><title>Pixel-art portrait</title>'
       f'<style>.tw{{animation:tw 2.8s steps(1) infinite}}@keyframes tw{{50%{{opacity:0}}}}'
       f'.fl{{animation:fl 3s ease-in-out infinite}}@keyframes fl{{50%{{transform:translateY(-5px)}}}}'
       f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
       f'<g>{paths}</g>{tw}</svg>')
OUT.write_text(svg)
print("Saved", OUT)
