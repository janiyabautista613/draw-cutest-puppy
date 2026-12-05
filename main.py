#!/usr/bin/env python3
"""Draw the Cutest Puppy — a program that draws one cute puppy image.

Draws a golden puppy portrait with PIL vector shapes (no photo, no copied
artwork): big glossy eyes, floppy ears, rosy cheeks, a tiny tongue and a
little bow, on a warm sunny background. Writes a single 1024x1024 PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png).
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

SS = 2            # supersample factor for smooth edges
S = 1024 * SS     # canvas size in drawing units
CX = S // 2


def sx(v):
    """Scale a 1024-space coordinate into drawing units."""
    return int(round(v * SS))


# ---- palette (1024-space drawing uses these directly) ----
CREAM_BG_TOP = (255, 248, 236)
CREAM_BG_BOT = (255, 226, 196)
GLOW = (255, 222, 150)
FUR = (240, 190, 114)          # golden fur
FUR_DARK = (214, 150, 66)      # ear / shading gold
FUR_DEEP = (188, 122, 48)      # ear inner
FACE_CREAM = (255, 243, 220)   # muzzle / chest cream
BROWN = (90, 58, 40)           # nose / mouth / outline
EYE_DARK = (52, 32, 22)
PINK = (255, 158, 178)         # blush / tongue
PINK_DEEP = (244, 120, 145)
BOW_RED = (232, 93, 117)
BOW_DARK = (206, 62, 88)
GRASS = (178, 214, 158)
GRASS_DARK = (140, 190, 122)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ellipse(d, box, fill=None, outline=None, width=1):
    d.ellipse([sx(box[0]), sx(box[1]), sx(box[2]), sx(box[3])],
              fill=fill, outline=outline, width=max(1, int(width * SS)))


def arc(d, box, start, end, fill, width=1):
    d.arc([sx(box[0]), sx(box[1]), sx(box[2]), sx(box[3])],
          start, end, fill=fill, width=max(1, int(width * SS)))


def line(d, pts, fill, width=1):
    d.line([(sx(x), sx(y)) for x, y in pts], fill=fill,
           width=max(1, int(width * SS)), joint="curve")


def poly(d, pts, fill=None, outline=None):
    d.polygon([(sx(x), sx(y)) for x, y in pts], fill=fill, outline=outline)


def heart(d, cx, cy, r, fill):
    """A small heart centred at (cx, cy) with radius r."""
    d.ellipse([sx(cx - r), sx(cy - r * 0.9), sx(cx - r * 0.1), sx(cy + r * 0.2)], fill=fill)
    d.ellipse([sx(cx + r * 0.1), sx(cy - r * 0.9), sx(cx + r), sx(cy + r * 0.2)], fill=fill)
    poly(d, [(cx - r, cy + r * 0.05), (cx + r, cy + r * 0.05),
             (cx, cy + r * 1.05)], fill=fill)


def paw(d, cx, cy, s, fill):
    """A little paw print: one pad + three toes."""
    ellipse(d, (cx - 0.42 * s, cy - 0.05 * s, cx + 0.42 * s, cy + 0.45 * s), fill=fill)
    for dx, dy in ((-0.42, -0.42), (0, -0.58), (0.42, -0.42)):
        ellipse(d, (cx + dx * s - 0.16 * s, cy + dy * s - 0.16 * s,
                    cx + dx * s + 0.16 * s, cy + dy * s + 0.16 * s), fill=fill)


def sparkle(d, cx, cy, r, fill):
    poly(d, [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
             (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
             (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
             (cx - r * 0.28, cy - r * 0.28)], fill=fill)


def soft_layer(img, draw_fn, blur):
    """Draw onto a transparent layer, blur it, and composite over img."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    layer = layer.filter(ImageFilter.GaussianBlur(sx(blur)))
    img.alpha_composite(layer)


def draw_background(img):
    """Warm cream gradient, sun glow, grass strip, floating decorations."""
    d = ImageDraw.Draw(img)
    for y in range(S):
        t = y / S
        d.line([(0, y), (S, y)], fill=lerp(CREAM_BG_TOP, CREAM_BG_BOT, t))

    def glow(dd):
        dd.ellipse([sx(512 - 400), sx(470 - 400), sx(512 + 400), sx(470 + 400)],
                   fill=GLOW + (110,))
    soft_layer(img, glow, 60)

    d = ImageDraw.Draw(img)
    # soft grass hill at the bottom
    d.ellipse([sx(-140), sx(930), sx(1164), sx(1180)], fill=GRASS)
    d.ellipse([sx(-140), sx(952), sx(1164), sx(1200)], fill=GRASS_DARK)

    # floating hearts, paws and sparkles (soft pastel, low-key)
    deco = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)
    heart(dd, 120, 180, 26, PINK + (150,))
    heart(dd, 905, 150, 20, PINK + (130,))
    heart(dd, 880, 830, 22, PINK + (120,))
    heart(dd, 150, 700, 18, PINK + (110,))
    paw(dd, 210, 300, 26, (214, 150, 66, 90))
    paw(dd, 830, 320, 24, (214, 150, 66, 90))
    paw(dd, 120, 860, 24, (214, 150, 66, 90))
    sparkle(dd, 300, 130, 16, (255, 200, 90, 170))
    sparkle(dd, 760, 210, 12, (255, 200, 90, 150))
    sparkle(dd, 950, 560, 14, (255, 200, 90, 140))
    sparkle(dd, 80, 480, 12, (255, 200, 90, 140))
    img.alpha_composite(deco)


def draw_ear(img, side):
    """One long floppy ear, drawn on its own layer so it can droop outward."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # ear body: a long rounded shape hanging beside the head
    if side < 0:  # left ear
        d.ellipse([sx(168), sx(230), sx(312), sx(640)], fill=FUR_DARK)
        d.ellipse([sx(192), sx(280), sx(296), sx(600)], fill=FUR_DEEP)
        d.ellipse([sx(208), sx(330), sx(284), sx(555)], fill=(206, 140, 62))
    else:        # right ear
        d.ellipse([sx(712), sx(230), sx(856), sx(640)], fill=FUR_DARK)
        d.ellipse([sx(728), sx(280), sx(832), sx(600)], fill=FUR_DEEP)
        d.ellipse([sx(740), sx(330), sx(816), sx(555)], fill=(206, 140, 62))
    # rotate the ear slightly outward around the head-top pivot
    pivot = (sx(300 if side < 0 else 724), sx(300))
    layer = layer.rotate(18 * side, center=pivot, resample=Image.BICUBIC)
    img.alpha_composite(layer)


def draw_eye(d, cx, cy, r):
    """One big glossy cartoon eye: dark iris, shine, lashes."""
    # white of the eye
    ellipse(d, (cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255))
    # iris
    ellipse(d, (cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82),
            fill=(122, 74, 40))
    # pupil
    ellipse(d, (cx - r * 0.52, cy - r * 0.52, cx + r * 0.52, cy + r * 0.52),
            fill=EYE_DARK)
    # big shine (upper-left) + small shine (lower-right)
    ellipse(d, (cx - r * 0.55, cy - r * 0.62, cx - r * 0.05, cy - r * 0.12),
            fill=(255, 255, 255))
    ellipse(d, (cx + r * 0.18, cy + r * 0.28, cx + r * 0.48, cy + r * 0.58),
            fill=(255, 255, 255, 220))
    # upper lid line + lashes
    arc(d, (cx - r * 1.02, cy - r * 1.05, cx + r * 1.02, cy + r * 0.75),
        200, 340, BROWN, width=5)
    for ang in (215, 245, 275):
        a = math.radians(ang)
        x0 = cx + math.cos(a) * r * 1.0
        y0 = cy + math.sin(a) * r * 1.0
        x1 = cx + math.cos(a) * r * 1.28
        y1 = cy + math.sin(a) * r * 1.28
        line(d, [(x0, y0), (x1, y1)], BROWN, width=4)


def draw_bow(d, cx, cy, s):
    """A little red bow on the ear."""
    poly(d, [(cx, cy), (cx - 1.5 * s, cy - 0.85 * s), (cx - 1.5 * s, cy + 0.85 * s)],
         fill=BOW_RED)
    poly(d, [(cx, cy), (cx + 1.5 * s, cy - 0.85 * s), (cx + 1.5 * s, cy + 0.85 * s)],
         fill=BOW_RED)
    ellipse(d, (cx - 0.42 * s, cy - 0.42 * s, cx + 0.42 * s, cy + 0.42 * s),
            fill=BOW_DARK)
    ellipse(d, (cx - 0.42 * s, cy - 0.42 * s, cx + 0.05 * s, cy + 0.05 * s),
            fill=(255, 255, 255, 90))


def draw_puppy(img):
    d = ImageDraw.Draw(img)

    # soft shadow under the puppy
    def shadow(dd):
        dd.ellipse([sx(512 - 250), sx(950), sx(512 + 250), sx(1010)],
                   fill=(120, 80, 40, 70))
    soft_layer(img, shadow, 18)
    d = ImageDraw.Draw(img)

    # ---- body (sitting, tucked under the big head) ----
    ellipse(d, (512 - 270, 640, 512 + 270, 1010), fill=FUR)
    ellipse(d, (512 - 175, 700, 512 + 175, 1010), fill=FACE_CREAM)  # chest
    # fluffy chest tuft
    for dx, dy, r in ((-90, 740, 34), (0, 725, 38), (90, 740, 34),
                      (-45, 765, 30), (45, 765, 30)):
        ellipse(d, (512 + dx - r, dy - r, 512 + dx + r, dy + r), fill=FACE_CREAM)

    # ---- front paws ----
    for pcx in (400, 624):
        ellipse(d, (pcx - 78, 890, pcx + 78, 970), fill=FACE_CREAM)
        ellipse(d, (pcx - 78, 890, pcx + 78, 970), outline=FUR_DARK, width=3)
        for tdx in (-38, 0, 38):  # toe lines
            line(d, [(pcx + tdx, 925), (pcx + tdx, 957)], FUR_DARK, width=3)

    # ---- floppy ears (behind the head) ----
    draw_ear(img, -1)
    draw_ear(img, 1)
    d = ImageDraw.Draw(img)

    # ---- head ----
    ellipse(d, (512 - 292, 200, 512 + 292, 700), fill=FUR,
            outline=FUR_DARK, width=4)
    # forehead tuft
    poly(d, [(512 - 58, 218), (512 - 18, 158), (512 + 6, 214)], fill=FUR)
    poly(d, [(512 - 6, 214), (512 + 30, 152), (512 + 62, 216)], fill=FUR)
    # cheek shading (soft warm shadow low on the head)
    def cheek_shade(dd):
        dd.ellipse([sx(512 - 240), sx(560), sx(512 + 240), sx(700)],
                   fill=(214, 150, 66, 60))
    soft_layer(img, cheek_shade, 24)
    d = ImageDraw.Draw(img)

    # ---- muzzle (cream patch) ----
    ellipse(d, (512 - 185, 470, 512 + 185, 660), fill=FACE_CREAM)
    ellipse(d, (512 - 150, 500, 512 + 150, 640), fill=FACE_CREAM)

    # ---- blush ----
    def blush(dd):
        dd.ellipse([sx(512 - 218), sx(505), sx(512 - 128), sx(565)],
                   fill=(255, 140, 165, 110))
        dd.ellipse([sx(512 + 128), sx(505), sx(512 + 218), sx(565)],
                   fill=(255, 140, 165, 110))
    soft_layer(img, blush, 12)
    d = ImageDraw.Draw(img)

    # ---- eyes ----
    draw_eye(d, 392, 392, 62)
    draw_eye(d, 632, 392, 62)
    # happy eyebrow tufts
    for ex in (392, 632):
        arc(d, (ex - 42, 292, ex + 42, 348), 200, 340, FUR_DARK, width=5)

    # ---- nose ----
    poly(d, [(512 - 52, 505), (512 + 52, 505), (512, 566)], fill=BROWN)
    ellipse(d, (512 - 52, 492, 512 + 52, 528), fill=BROWN)
    ellipse(d, (512 - 30, 498, 512 - 2, 518), fill=(255, 255, 255, 110))

    # ---- mouth + tongue ----
    arc(d, (512 - 78, 545, 512 - 2, 612), 15, 165, BROWN, width=5)
    arc(d, (512 + 2, 545, 512 + 78, 612), 15, 165, BROWN, width=5)
    # little tongue peeking out
    ellipse(d, (512 - 34, 580, 512 + 34, 650), fill=PINK)
    ellipse(d, (512 - 34, 580, 512 + 34, 622), fill=PINK_DEEP)
    line(d, [(512, 596), (512, 640)], (214, 90, 115), width=3)
    # whisker dots on the muzzle
    for wx, wy in ((392, 545), (632, 545), (408, 585), (616, 585)):
        ellipse(d, (wx - 4, wy - 4, wx + 4, wy + 4), fill=(190, 140, 100))

    # ---- bow on the right ear ----
    draw_bow(d, 800, 300, 34)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw_background(img)
    draw_puppy(img)

    img = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    img.save(out_path, "PNG", optimize=True)
    print(f"wrote {out_path} ({os.path.getsize(out_path)} bytes)")


if __name__ == "__main__":
    main()
