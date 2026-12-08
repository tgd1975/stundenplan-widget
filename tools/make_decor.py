#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow==11.3.0"]
# ///
"""Erzeugt die Schmuckbilder für das Jahreszeiten-/Feste-Design (assets/decor/*.png).

Entwickler-Werkzeug (braucht Pillow); die erzeugten PNGs liegen im Repo. Pillow ist festgelegt: Eine
andere Version rundet anders und änderte alle PNGs (mit 11.3.0 und 12.0.0 kommen dieselben Bilder heraus).
Start: uv run tools/make_decor.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "assets" / "decor"
S = 512          # Zeichenfläche (wird auf 128 px verkleinert → weiche Kanten)
FINAL = 128


def canvas():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def save(im, name):
    OUT.mkdir(parents=True, exist_ok=True)
    im.resize((FINAL, FINAL), Image.LANCZOS).save(OUT / f"{name}.png")


def star(d, cx, cy, r_out, r_in, color, points=5, rot=-90):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180 / points)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=color)


def winter():
    im, d = canvas()
    c, col = S / 2, (110, 170, 230, 255)
    for k in range(6):
        a = math.radians(k * 60 - 90)
        x2, y2 = c + 200 * math.cos(a), c + 200 * math.sin(a)
        d.line([(c, c), (x2, y2)], fill=col, width=26)
        for t, ln in ((0.45, 70), (0.72, 55)):
            bx, by = c + 200 * t * math.cos(a), c + 200 * t * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.radians(45)
                d.line([(bx, by), (bx + ln * math.cos(b), by + ln * math.sin(b))], fill=col, width=20)
    d.ellipse([c - 30, c - 30, c + 30, c + 30], fill=col)
    save(im, "winter")


def fruehling():
    im, d = canvas()
    d.line([(256, 300), (256, 480)], fill=(70, 150, 90, 255), width=22)
    d.ellipse([256, 360, 380, 420], fill=(90, 175, 105, 255))
    cx, cy = 256, 200
    for k in range(5):
        a = math.radians(k * 72 - 90)
        px, py = cx + 95 * math.cos(a), cy + 95 * math.sin(a)
        d.ellipse([px - 80, py - 80, px + 80, py + 80], fill=(240, 150, 185, 255))
    d.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=(246, 201, 69, 255))
    save(im, "fruehling")


def sommer():
    im, d = canvas()
    c = S / 2
    for k in range(12):
        a = math.radians(k * 30)
        p1 = (c + 150 * math.cos(a), c + 150 * math.sin(a))
        p2 = (c + 235 * math.cos(a - 0.12), c + 235 * math.sin(a - 0.12))
        p3 = (c + 235 * math.cos(a + 0.12), c + 235 * math.sin(a + 0.12))
        d.polygon([p1, p2, p3], fill=(246, 170, 50, 255))
    d.ellipse([c - 130, c - 130, c + 130, c + 130], fill=(250, 200, 60, 255))
    save(im, "sommer")


def leaf(d, cx, cy, length, width, angle, color, vein):
    pts = []
    for i in range(0, 361, 6):
        t = math.radians(i)
        x = length / 2 * math.cos(t)
        y = width / 2 * math.sin(t) * (1 - 0.35 * math.cos(t))
        a = math.radians(angle)
        pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    d.polygon(pts, fill=color)
    a = math.radians(angle)
    tip = (cx + length / 2 * math.cos(a), cy + length / 2 * math.sin(a))
    base = (cx - length / 2 * math.cos(a), cy - length / 2 * math.sin(a))
    stem = (cx - (length / 2 + 60) * math.cos(a), cy - (length / 2 + 60) * math.sin(a))
    d.line([stem, tip], fill=vein, width=12)
    for f in (-0.25, 0.05, 0.3):
        mx, my = cx + f * length * math.cos(a), cy + f * length * math.sin(a)
        for s in (-1, 1):
            b = a + s * math.radians(50)
            d.line([(mx, my), (mx + 70 * math.cos(b), my + 70 * math.sin(b))], fill=vein, width=8)
    _ = base


def herbst():
    im, d = canvas()
    leaf(d, 230, 290, 330, 190, -50, (200, 85, 61, 255), (140, 55, 40, 255))
    leaf(d, 320, 200, 260, 150, -20, (230, 140, 60, 255), (170, 90, 35, 255))
    save(im, "herbst")


def weihnachten():
    im, d = canvas()
    green = (47, 125, 79, 255)
    d.rectangle([226, 420, 286, 480], fill=(120, 80, 50, 255))
    for top, bottom, half in ((120, 250, 110), (190, 340, 155), (270, 430, 200)):
        d.polygon([(256, top), (256 - half, bottom), (256 + half, bottom)], fill=green)
    for x, y, col in ((210, 230, (214, 69, 69, 255)), (300, 300, (242, 201, 76, 255)), (190, 380, (92, 160, 255, 255)),
                      (320, 400, (214, 69, 69, 255)), (260, 330, (214, 69, 69, 255))):
        d.ellipse([x - 18, y - 18, x + 18, y + 18], fill=col)
    star(d, 256, 105, 62, 26, (242, 201, 76, 255))
    save(im, "weihnachten")


def advent(lit: int):
    """Adventkranz mit vier roten Kerzen; am n-ten Advent brennen die n linken."""
    im, d = canvas()
    green, dark, red, flame, glow = (47, 125, 79, 255), (36, 98, 62, 255), (200, 52, 60, 255), (250, 190, 60, 255), (255, 230, 150, 255)
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([36, 290, 476, 480], fill=green)
    rd.ellipse([150, 345, 362, 415], fill=(0, 0, 0, 0))
    for k in range(14):                                     # Zweige angedeutet
        a = math.radians(k * 360 / 14 + 8)
        x, y = 256 + 170 * math.cos(a), 385 + 66 * math.sin(a)
        rd.ellipse([x - 24, y - 13, x + 24, y + 13], fill=dark)
    im.alpha_composite(ring)
    d = ImageDraw.Draw(im)
    for i, (x, base) in enumerate(((100, 392), (205, 350), (307, 350), (412, 392))):
        top = base - 170
        d.rectangle([x - 24, top, x + 24, base], fill=red)
        d.ellipse([x - 24, base - 10, x + 24, base + 10], fill=red)
        d.line([(x, top), (x, top - 14)], fill=(70, 60, 60, 255), width=6)
        if i < lit:
            d.ellipse([x - 22, top - 80, x + 22, top - 8], fill=glow)
            d.polygon([(x, top - 88), (x - 14, top - 36), (x, top - 12), (x + 14, top - 36)], fill=flame)
    for x, y in ((256, 452), (60, 400), (452, 400)):        # rote Beeren
        d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(214, 69, 69, 255))
    save(im, f"advent{lit}")


def krippe():
    """Stall mit Futterkrippe, Kind im Stroh und Stern über dem Dach."""
    im, d = canvas()
    wood, dark, straw, cloth, skin, gold = (150, 100, 60, 255), (110, 72, 44, 255), (236, 196, 84, 255), (240, 240, 245, 255), (245, 205, 170, 255), (242, 201, 76, 255)
    d.polygon([(256, 120), (40, 270), (86, 270), (256, 168), (426, 270), (472, 270)], fill=wood)      # Dach
    d.rectangle([92, 262, 122, 470], fill=dark)
    d.rectangle([390, 262, 420, 470], fill=dark)
    d.line([(170, 470), (240, 360)], fill=wood, width=22)                                              # gekreuzte Beine
    d.line([(342, 470), (272, 360)], fill=wood, width=22)
    d.polygon([(150, 340), (362, 340), (330, 410), (182, 410)], fill=wood)                             # Trog
    d.ellipse([160, 300, 352, 360], fill=straw)
    d.ellipse([200, 288, 330, 346], fill=cloth)                                                        # Kind, gewickelt
    d.ellipse([178, 286, 228, 336], fill=skin)
    star(d, 256, 70, 58, 24, gold)
    save(im, "krippe")


def engel():
    """Engel mit goldenen Flügeln, Kleid und Reif – wie die Figur am Christbaum."""
    im, d = canvas()
    gold, dress, skin, hair = (242, 201, 76, 255), (176, 208, 244, 255), (245, 205, 170, 255), (214, 160, 70, 255)
    for s in (-1, 1):                                                                                  # Flügel
        d.ellipse([256 + s * 40 - 95 + s * 75, 170, 256 + s * 40 + 95 + s * 75, 300], fill=gold)
        d.ellipse([256 + s * 70 - 70 + s * 50, 250, 256 + s * 70 + 70 + s * 50, 370], fill=gold)
    d.polygon([(256, 190), (130, 470), (382, 470)], fill=dress)                                        # Kleid
    d.ellipse([130, 440, 382, 492], fill=dress)
    d.line([(206, 280), (256, 330), (306, 280)], fill=dress, width=30)                                 # Arme
    d.ellipse([236, 310, 276, 350], fill=skin)
    d.ellipse([196, 96, 316, 216], fill=hair)
    d.ellipse([206, 112, 306, 212], fill=skin)                                                         # Kopf
    d.ellipse([196, 40, 316, 84], outline=gold, width=14)                                              # Reif
    save(im, "engel")


def stern():
    """Stern mit Schweif – der Stern der Sternsinger zu Dreikönig."""
    im, d = canvas()
    gold, pale = (242, 201, 76, 255), (236, 176, 72, 255)
    d.polygon([(300, 190), (40, 400), (70, 440), (330, 250)], fill=pale)                               # Schweif
    d.polygon([(310, 215), (110, 470), (150, 480), (345, 255)], fill=pale)
    star(d, 330, 180, 150, 62, gold)
    for x, y, r in ((110, 130, 22), (440, 400, 18)):
        star(d, x, y, r, r * 0.35, gold, points=4, rot=0)
    save(im, "stern")


def chanukka(lit: int):
    """Chanukkia: acht Lichter + Schamasch (Diener, Mitte, höher). Lichter werden von rechts
    nach links aufgestellt; an Abend n brennen die n rechten Lichter."""
    im, d = canvas()
    gold, candle, flame, glow = (212, 165, 55, 255), (158, 197, 248, 255), (250, 190, 60, 255), (255, 230, 150, 255)
    d.rectangle([150, 455, 362, 478], fill=gold)            # Fuß
    d.rectangle([243, 330, 269, 460], fill=gold)            # Schaft
    d.rectangle([40, 300, 472, 322], fill=gold)             # Arm
    xs = [56 + i * 50 for i in range(4)] + [306 + i * 50 for i in range(4)]
    for i, x in enumerate(xs):                              # i = 0 … 7 von links
        d.rectangle([x - 18, 282, x + 18, 300], fill=gold)  # Halter
        if i < 8 - lit:
            continue                                        # an Abend n stecken nur n Kerzen
        d.rectangle([x - 13, 228, x + 13, 284], fill=candle)
        if True:
            d.ellipse([x - 16, 175, x + 16, 228], fill=glow)
            d.polygon([(x, 168), (x - 11, 210), (x, 226), (x + 11, 210)], fill=flame)
    d.rectangle([238, 282, 274, 300], fill=gold)
    d.rectangle([243, 175, 269, 284], fill=candle)          # Schamasch
    d.ellipse([240, 118, 272, 175], fill=glow)
    d.polygon([(256, 110), (245, 152), (256, 172), (267, 152)], fill=flame)
    save(im, f"chanukka{lit}")


def crescent(d, cx, cy, r, color, cut_dx, cut_dy, bg=(0, 0, 0, 0)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    d.ellipse([cx - r + cut_dx, cy - r + cut_dy, cx + r + cut_dx, cy + r + cut_dy], fill=bg)


def geburtstag():
    im, d = canvas()
    for x, y, col in ((170, 190, (255, 107, 139, 255)), (330, 160, (92, 160, 255, 255)), (255, 260, (246, 201, 69, 255))):
        d.line([(x, y + 105), (256 + (x - 256) * 0.2, 490)], fill=(150, 150, 160, 255), width=6)
        d.ellipse([x - 85, y - 105, x + 85, y + 105], fill=col)
        d.polygon([(x, y + 100), (x - 16, y + 125), (x + 16, y + 125)], fill=col)
        d.ellipse([x - 45, y - 70, x - 15, y - 25], fill=(255, 255, 255, 110))
    save(im, "geburtstag")


def neujahr():
    """Feuerwerk: drei Sträuße aus Strahlen mit Funken an den Enden."""
    im, d = canvas()
    for cx, cy, r, n, col in ((190, 190, 150, 12, (242, 190, 70, 255)), (370, 300, 105, 10, (240, 110, 150, 255)),
                              (170, 400, 80, 8, (70, 190, 180, 255))):
        for k in range(n):
            a = math.radians(k * 360 / n - 90)
            inner, outer = r * (0.30 if k % 2 == 0 else 0.42), r * (1.0 if k % 2 == 0 else 0.78)
            p1 = (cx + inner * math.cos(a), cy + inner * math.sin(a))
            p2 = (cx + outer * math.cos(a), cy + outer * math.sin(a))
            d.line([p1, p2], fill=col, width=max(10, round(r * 0.09)))
            dot = r * 0.085
            d.ellipse([p2[0] - dot, p2[1] - dot, p2[0] + dot, p2[1] + dot], fill=col)
        core = r * 0.11
        d.ellipse([cx - core, cy - core, cx + core, cy + core], fill=col)
    for x, y, r in ((400, 110, 24), (330, 440, 18)):
        star(d, x, y, r, r * 0.35, (242, 190, 70, 255), points=4, rot=0)
    save(im, "neujahr")


# --------------------------------------------------------------------------- Weihnachtsmotive (täglich im Advent)
SNOW, SNOW_EDGE = (222, 234, 248, 255), (120, 150, 190, 255)    # Schnee: leicht bläulich mit dunklerem Rand
RED, DKRED = (206, 54, 62, 255), (150, 34, 44, 255)
GREEN, DKGREEN = (47, 125, 79, 255), (30, 88, 56, 255)
GOLD, DKGOLD = (242, 201, 76, 255), (196, 144, 40, 255)
BROWN, DKBROWN = (150, 100, 60, 255), (104, 66, 38, 255)


def tanne():
    """Ungeschmückte Tanne mit Schnee auf den Zweigen."""
    im, d = canvas()
    d.rectangle([226, 424, 286, 486], fill=DKBROWN)
    tiers = ((70, 220, 105), (150, 310, 150), (230, 410, 200))
    for top, bottom, half in tiers:
        d.polygon([(256, top), (256 - half, bottom), (256 + half, bottom)], fill=DKGREEN)
    for top, bottom, half in tiers:                         # Schnee: Kappe und Saum je Stufe
        cap = 0.45
        yc = top + (bottom - top) * cap
        hx = half * cap
        d.polygon([(256, top), (256 - hx, yc), (256 - hx * 0.45, yc + 16), (256, yc - 4), (256 + hx * 0.45, yc + 16),
                   (256 + hx, yc)], fill=SNOW, outline=SNOW_EDGE, width=5)
        for dx in (-0.8, -0.35, 0.35, 0.8):
            x = 256 + half * dx
            d.ellipse([x - 22, bottom - 20, x + 22, bottom + 8], fill=SNOW, outline=SNOW_EDGE, width=4)
    d.ellipse([200, 462, 312, 494], fill=SNOW, outline=SNOW_EDGE, width=4)
    save(im, "tanne")


def schneemann():
    """Schneemann: drei Kugeln, Zylinder, Karottennase, Schal."""
    im, d = canvas()
    for cx, cy, r in ((256, 400, 100), (256, 280, 76), (256, 178, 56)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SNOW, outline=SNOW_EDGE, width=7)
    d.rectangle([190, 96, 322, 114], fill=(40, 40, 52, 255))                    # Hut
    d.rectangle([212, 30, 300, 100], fill=(40, 40, 52, 255))
    d.rectangle([212, 74, 300, 90], fill=RED)
    d.rectangle([196, 228, 316, 262], fill=RED)                                 # Schal
    d.rectangle([292, 240, 326, 330], fill=RED)
    for x in (292, 306, 320):
        d.line([(x, 318), (x, 346)], fill=RED, width=6)
    for x in (232, 280):                                                        # Augen
        d.ellipse([x - 8, 160, x + 8, 176], fill=(40, 40, 52, 255))
    d.polygon([(256, 184), (256, 206), (326, 198)], fill=(240, 130, 40, 255))   # Karottennase
    for y in (300, 346, 392):                                                   # Knöpfe
        d.ellipse([246, y - 9, 266, y + 11], fill=(40, 40, 52, 255))
    d.line([(172, 300), (96, 250)], fill=DKBROWN, width=12)                     # Arme
    d.line([(340, 300), (416, 250)], fill=DKBROWN, width=12)
    save(im, "schneemann")


def geschenk():
    """Päckchen mit Schleife."""
    im, d = canvas()
    d.rectangle([90, 230, 422, 470], fill=RED, outline=DKRED, width=8)
    d.rectangle([70, 180, 442, 250], fill=(224, 78, 86, 255), outline=DKRED, width=8)     # Deckel
    d.rectangle([226, 180, 286, 470], fill=GOLD)                                          # Band
    d.rectangle([70, 190, 442, 240], fill=None)
    d.rectangle([226, 180, 286, 250], fill=DKGOLD)
    for s in (-1, 1):                                                                     # Schleife
        d.ellipse([256 + s * 90 - 80, 70, 256 + s * 90 + 80, 190], outline=GOLD, width=26)
    d.ellipse([220, 130, 292, 202], fill=GOLD, outline=DKGOLD, width=6)
    save(im, "geschenk")


def glocke():
    """Goldene Glocke mit roter Schleife."""
    im, d = canvas()
    d.polygon([(256, 80), (150, 130), (128, 310), (60, 400), (60, 420), (452, 420), (452, 400), (384, 310), (362, 130)],
              fill=GOLD, outline=DKGOLD, width=8)
    d.ellipse([140, 60, 372, 190], fill=GOLD, outline=DKGOLD, width=8)
    d.rectangle([60, 396, 452, 432], fill=DKGOLD)
    d.ellipse([228, 420, 284, 476], fill=DKGOLD)                                    # Klöppel
    d.ellipse([186, 150, 216, 330], fill=(255, 234, 150, 255))                      # Glanz
    d.polygon([(256, 80), (180, 24), (180, 120)], fill=RED)                         # Schleife
    d.polygon([(256, 80), (332, 24), (332, 120)], fill=RED)
    d.ellipse([234, 58, 278, 102], fill=DKRED)
    save(im, "glocke")


def kerze():
    """Rote Kerze mit Flamme und Tannenzweig."""
    im, d = canvas()
    d.rectangle([200, 220, 312, 440], fill=RED, outline=DKRED, width=8)
    d.ellipse([200, 206, 312, 240], fill=(224, 78, 86, 255), outline=DKRED, width=6)
    d.line([(256, 222), (256, 196)], fill=(60, 50, 50, 255), width=8)
    d.ellipse([220, 100, 292, 200], fill=(255, 230, 150, 255))
    d.polygon([(256, 40), (222, 130), (256, 196), (290, 130)], fill=(250, 170, 50, 255))
    d.polygon([(256, 100), (240, 150), (256, 180), (272, 150)], fill=(255, 236, 160, 255))
    for s in (-1, 1):                                                                # Tannenzweig am Fuß
        for k in range(4):
            x = 256 + s * (50 + k * 52)
            d.polygon([(256 + s * k * 40, 440), (x + s * 40, 392 - k * 8), (x + s * 20, 468)], fill=GREEN)
    d.ellipse([226, 420, 286, 470], fill=DKGREEN)
    for x, y in ((190, 452), (322, 452)):
        d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=RED)
    save(im, "kerze")


def vanillekipferl():
    """Vanillekipferl: hellgoldenes, stark gebogenes Hörnchen, dick in der Mitte, spitz an den Enden, mit Staubzucker."""
    im, d = canvas()
    cx, cy, r = 256, 230, 150                                                        # Bogen wie ein U, die Hörner zeigen nach oben und innen
    pts = []
    for k in range(0, 241):
        a = -25 + k * 0.9167                                                         # -25° … 195°
        t = math.sin(math.pi * k / 240)
        w = 14 + 118 * t ** 0.9                                                      # Dicke: Enden spitz, Mitte kräftig
        pts.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), w))
    baked, dough = (178, 120, 56, 255), (232, 190, 108, 255)
    for x, y, w in pts:                                                              # leicht gebackener Rand
        d.ellipse([x - w / 2 - 10, y - w / 2 - 10, x + w / 2 + 10, y + w / 2 + 10], fill=baked)
    for x, y, w in pts:                                                              # Teig
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=dough)
    sugar = (255, 253, 248, 255)
    rim = Image.new("L", (S, S), 0)                                                  # Staubzucker als weicher Schleier auf der Außenseite
    rd = ImageDraw.Draw(rim)
    for x, y, w in pts[12:-12]:
        ox, oy = (x - cx) / r, (y - cy) / r                                          # nach außen zeigende Richtung
        rd.ellipse([x + ox * w * 0.22 - w * 0.30, y + oy * w * 0.22 - w * 0.30, x + ox * w * 0.22 + w * 0.30, y + oy * w * 0.22 + w * 0.30], fill=255)
    rim = rim.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.55))
    im.paste(Image.new("RGBA", (S, S), sugar), (0, 0), rim)
    for i, (x, y, w) in enumerate(pts[14:-14:10]):                                   # einzelne Zuckerkörner auf dem Teig
        ox, oy = (x - cx) / r, (y - cy) / r
        sgn = 1 if i % 2 else -1
        px, py = x - ox * w * 0.18 * sgn, y - oy * w * 0.18 * sgn
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=sugar)
    for x, y, rr in ((52, 40, 11), (460, 52, 9), (256, 482, 11), (110, 464, 8), (402, 464, 9), (24, 220, 8), (490, 232, 8), (256, 40, 9)):
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=SNOW, outline=SNOW_EDGE, width=3)   # verstreuter Zucker
    save(im, "vanillekipferl")


def strohstern():
    """Strohstern: acht Strohhalme als Stern, in der Mitte gebunden, an einem Bindfaden mit roter Masche."""
    im, d = canvas()
    cx, cy = 256, 300
    straw, edge, groove = (240, 204, 100, 255), (190, 140, 44, 255), (208, 162, 62, 255)
    dark = (226, 184, 80, 255)

    def strip(angle, length, width, fill):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        shape = [(0, -width / 2), (length - width * 0.95, -width / 2), (length, 0), (length - width * 0.95, width / 2), (0, width / 2)]
        pts = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in shape]
        d.polygon(pts, fill=fill, outline=edge, width=6)
        d.line([(cx + 30 * c, cy + 30 * s), (cx + (length - width * 1.3) * c, cy + (length - width * 1.3) * s)], fill=groove, width=6)

    for a in (45, 135, 225, 315):                                                    # Halme schräg: dunkler, unten
        strip(a, 196, 54, dark)
    for a in (0, 90, 180, 270):                                                      # Halme gerade: heller, oben
        strip(a, 196, 58, straw)
    d.line([(cx, cy - 190), (cx - 56, 78), (cx, 44), (cx + 56, 78), (cx, cy - 190)], fill=(150, 110, 70, 255), width=9)   # Bindfaden
    d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=edge)                       # Bindung in der Mitte
    d.ellipse([cx - 31, cy - 31, cx + 31, cy + 31], fill=straw)
    for s in (-1, 1):                                                                # rote Masche auf der Bindung
        d.polygon([(cx, cy), (cx + s * 74, cy - 40), (cx + s * 74, cy + 40)], fill=RED, outline=DKRED, width=5)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=DKRED)
    save(im, "strohstern")


def kugel():
    """Christbaumkugel mit Aufhänger."""
    im, d = canvas()
    blue, dk = (70, 120, 210, 255), (40, 76, 150, 255)
    d.arc([226, 14, 286, 70], 0, 360, fill=DKGOLD, width=8)
    d.rectangle([220, 64, 292, 128], fill=GOLD, outline=DKGOLD, width=6)           # Kappe
    d.ellipse([86, 120, 426, 460], fill=dk)
    d.ellipse([92, 126, 420, 454], fill=blue)
    band = Image.new("L", (S, S), 0)                                               # goldenes Band, an die Kugel geschnitten
    bd = ImageDraw.Draw(band)
    bd.ellipse([92, 126, 420, 454], fill=255)
    bd.rectangle([0, 0, S, 270], fill=0)
    bd.rectangle([0, 330, S, S], fill=0)
    im.paste(Image.new("RGBA", (S, S), GOLD), (0, 0), band)
    for x in range(120, 410, 48):                                                  # Punkte auf dem Band
        d.ellipse([x - 9, 291, x + 9, 309], fill=RED)
    d.ellipse([140, 170, 200, 250], fill=(170, 200, 250, 255))                     # Glanz
    save(im, "kugel")


def schlitten():
    """Holzschlitten (Rodel) mit Kufen."""
    im, d = canvas()
    d.rounded_rectangle([90, 250, 440, 310], radius=14, fill=RED, outline=DKRED, width=8)          # Sitzfläche
    for x in (150, 360):                                                                        # Stützen
        d.rectangle([x - 14, 300, x + 14, 400], fill=BROWN)
    steel = (90, 100, 120, 255)
    d.line([(60, 330), (60, 400), (110, 440), (420, 440), (452, 410)], fill=steel, width=18)     # Kufe
    d.arc([40, 280, 120, 360], 180, 300, fill=steel, width=18)
    d.line([(60, 330), (80, 300)], fill=steel, width=18)
    d.line([(100, 250), (100, 170)], fill=BROWN, width=18)                                       # Lehne
    d.line([(440, 270), (470, 200), (420, 160)], fill=BROWN, width=14)                           # Zugseil
    d.rounded_rectangle([86, 160, 126, 250], radius=10, fill=BROWN, outline=DKBROWN, width=6)
    d.rectangle([150, 230, 380, 250], fill=GOLD)
    d.ellipse([440, 440, 470, 470], fill=SNOW, outline=SNOW_EDGE, width=4)
    save(im, "schlitten")


def bratapfel():
    """Bratapfel: glänzender roter Apfel mit braunem Stiel und Blatt, Zimtstange im Apfel, Dampfkringel."""
    im, d = canvas()
    apple, edge = (210, 52, 58, 255), (146, 30, 40, 255)
    d.ellipse([90, 170, 300, 460], fill=apple, outline=edge, width=8)                   # zwei Hälften geben die Apfelform mit Einkerbung oben
    d.ellipse([212, 170, 422, 460], fill=apple, outline=edge, width=8)
    d.ellipse([98, 178, 414, 452], fill=apple)                                          # Naht der Hälften verdecken
    d.ellipse([160, 356, 352, 470], fill=apple)                                         # rundere Unterseite
    shade = Image.new("L", (S, S), 0)                                                   # dunkler Schatten unten rechts
    sd = ImageDraw.Draw(shade)
    sd.ellipse([210, 290, 440, 500], fill=255)
    shade = shade.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.35))
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([90, 170, 300, 460], fill=255)
    md.ellipse([212, 170, 422, 460], fill=255)
    md.ellipse([160, 356, 352, 470], fill=255)
    shade = Image.composite(shade, Image.new("L", (S, S), 0), mask)
    im.paste(Image.new("RGBA", (S, S), (110, 20, 34, 255)), (0, 0), shade)
    d = ImageDraw.Draw(im)
    d.ellipse([112, 218, 176, 322], fill=(240, 120, 110, 255))                          # Glanzlicht
    d.ellipse([124, 232, 150, 280], fill=(255, 205, 195, 255))
    d.ellipse([226, 148, 286, 196], fill=(150, 34, 44, 255))                            # Stielgrube
    d.line([(256, 190), (262, 112)], fill=BROWN, width=18)                              # Stiel
    d.line([(256, 190), (262, 112)], fill=DKBROWN, width=4)
    d.polygon([(268, 132), (330, 96), (386, 112), (356, 160), (300, 164)], fill=GREEN, outline=DKGREEN)   # Blatt
    d.line([(272, 138), (372, 118)], fill=DKGREEN, width=5)
    d.rounded_rectangle([318, 154, 350, 330], radius=14, fill=BROWN, outline=DKBROWN, width=6)    # Zimtstange steckt oben im Apfel
    d.ellipse([318, 146, 350, 170], fill=(178, 124, 78, 255), outline=DKBROWN, width=5)
    d.line([(330, 190), (330, 300)], fill=(190, 138, 92, 255), width=5)
    for x0 in (120, 196):                                                               # zwei Dampfkringel (S-Linien)
        pts = [(x0 + 22 * math.sin(t / 10 * 2 * math.pi), 150 - t * 11) for t in range(0, 11)]
        d.line(pts, fill=(176, 180, 200, 255), width=16, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(176, 180, 200, 255))
    save(im, "bratapfel")


def faeustlinge():
    """Ein Paar Fäustlinge an einer Schnur."""
    im, d = canvas()
    cord = (120, 120, 140, 255)
    blue, dk = (70, 120, 210, 255), (40, 76, 150, 255)

    def hand(cx, color, edge):
        d.rounded_rectangle([cx - 66, 190, cx + 66, 400], radius=50, fill=color, outline=edge, width=8)    # Hand
        d.ellipse([cx + 24, 230, cx + 112, 330], fill=color, outline=edge, width=8)                         # Daumen
        d.rounded_rectangle([cx - 66, 190, cx + 66, 400], radius=50, fill=color)
        d.rounded_rectangle([cx - 80, 380, cx + 80, 460], radius=18, fill=SNOW, outline=SNOW_EDGE, width=7)  # Bündchen
        for x in (cx - 40, cx, cx + 40):
            d.line([(x, 390), (x, 450)], fill=SNOW_EDGE, width=5)
        star(d, cx - 6, 288, 30, 13, SNOW, points=6)

    d.line([(120, 30), (120, 200)], fill=cord, width=10)
    d.line([(392, 30), (392, 200)], fill=cord, width=10)
    d.line([(120, 30), (256, 120), (392, 30)], fill=cord, width=10)
    hand(120, RED, DKRED)
    hand(392, blue, dk)
    d.ellipse([240, 108, 272, 140], fill=GOLD, outline=DKGOLD, width=4)
    save(im, "faeustlinge")


def stiefel():
    """Roter Nikolausstiefel mit weißem Rand, gefüllt mit Süßem."""
    im, d = canvas()
    d.polygon([(170, 90), (330, 90), (330, 330), (450, 370), (462, 470), (150, 470), (170, 360)], fill=RED, outline=DKRED)
    d.line([(170, 90), (330, 90), (330, 330), (450, 370), (462, 470), (150, 470), (170, 360), (170, 90)], fill=DKRED, width=8)
    d.rounded_rectangle([140, 60, 360, 150], radius=30, fill=SNOW, outline=SNOW_EDGE, width=8)              # Fellrand
    d.rectangle([140, 440, 470, 486], fill=(60, 50, 56, 255))                                                # Sohle
    d.rounded_rectangle([200, 190, 300, 260], radius=14, fill=GOLD, outline=DKGOLD, width=5)                 # Schnalle
    d.ellipse([172, 24, 236, 88], fill=(240, 130, 40, 255), outline=(190, 90, 20, 255), width=5)             # Mandarine
    star(d, 290, 52, 44, 18, GOLD)                                                                           # Stern
    save(im, "stiefel")


# --------------------------------------------------------------------------- Ramadan und Zuckerfest (täglich wechselnde Motive)
RGOLD, RWARM = (226, 186, 90, 255), (250, 214, 120, 255)
OCHRE, DKOCHRE = (176, 128, 46, 255), (120, 82, 24, 255)
PETROL, DKPETROL = (38, 140, 150, 255), (20, 92, 104, 255)
MAROON, DKMAROON = (156, 42, 54, 255), (104, 26, 38, 255)
CREAM = (252, 240, 205, 255)
VIOLET, DKVIOLET = (140, 90, 214, 255), (88, 52, 150, 255)
LILAC = (190, 150, 240, 255)


def mask_layer():
    m = Image.new("L", (S, S), 0)
    return m, ImageDraw.Draw(m)


def grow(mask, w):
    """Maske um w Pixel runder machen/vergrößern (für die Kontur)."""
    return mask.filter(ImageFilter.GaussianBlur(w * 0.7)).point(lambda v: 255 if v > 40 else 0)


def shrink(mask, w):
    return mask.filter(ImageFilter.GaussianBlur(w * 0.7)).point(lambda v: 255 if v > 215 else 0)


def paint(im, mask, fill, edge=None, w=0):
    """Eine Maske mit Kontur und Füllung auf das Bild legen."""
    if edge is not None and w:
        im.paste(Image.new("RGBA", (S, S), edge), (0, 0), grow(mask, w))
    im.paste(Image.new("RGBA", (S, S), fill), (0, 0), mask)


def glow(im, box, alpha=80, blur=20, color=(255, 226, 130)):
    """Weicher warmer Lichtschein (Ellipse in box) – richtig überblendet, damit er auf hellem Grund nicht grau wird."""
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse(box, fill=alpha)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", (S, S), color + (0,))
    layer.putalpha(m)
    im.alpha_composite(layer)


def glow_mask(im, mask, alpha=70, blur=18, color=(255, 226, 130)):
    """Lichtschein, der der Form einer Maske folgt (zum Beispiel einer Mondsichel)."""
    m = mask.point(lambda v: alpha if v else 0).filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", (S, S), color + (0,))
    layer.putalpha(m)
    im.alpha_composite(layer)


def oval(d, cx, cy, rx, ry, ang, fill, edge=None, w=0):
    pts = []
    a = math.radians(ang)
    for i in range(0, 360, 6):
        t = math.radians(i)
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    d.polygon(pts, fill=fill, outline=edge, width=w) if edge else d.polygon(pts, fill=fill)


def crescent_mask(cx, cy, r, cut_dx, cut_dy, cut_r=None):
    m, md = mask_layer()
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    c = cut_r or r * 0.82
    md.ellipse([cx + cut_dx - c, cy + cut_dy - c, cx + cut_dx + c, cy + cut_dy + c], fill=0)
    return m


def star_mask(cx, cy, r_out, r_in, points=5, rot=-90):
    m, md = mask_layer()
    star(md, cx, cy, r_out, r_in, 255, points, rot)
    return m


def fanous(im, cx, y0, s):
    """Fanous-Laterne: Ring, Spitzdach, Petrolband, Glasfelder mit Licht, Sockel (Koordinaten 0 … 506 hoch, Maßstab s)."""
    d = ImageDraw.Draw(im)

    def P(x, y):
        return (cx + (x - 256) * s, y0 + y * s)

    def poly(pts, fill, edge=DKOCHRE, w=7):
        d.polygon([P(*p) for p in pts], fill=fill, outline=edge, width=max(2, round(w * s)))

    d.ellipse([*P(240, 4), *P(272, 44)], outline=DKOCHRE, width=max(3, round(11 * s)))                     # Ring
    roof = [(256 - 104 * (t / 24) ** 0.62, 44 + 148 * t / 24) for t in range(0, 25)]
    roof = roof + [(512 - x, y) for x, y in reversed(roof)]
    poly(roof, RGOLD)                                                                                       # Spitzdach
    poly([(138, 190), (374, 190), (374, 214), (138, 214)], PETROL, DKPETROL)                                # Dachrand
    poly([(160, 214), (352, 214), (380, 304), (352, 400), (160, 400), (132, 304)], OCHRE)                  # Gehäuse
    glass, glass2 = (255, 228, 140, 255), (246, 186, 84, 255)
    poly([(206, 384), (206, 268), (256, 226), (306, 268), (306, 384)], glass, DKOCHRE, 5)                    # Mitte: Spitzbogen
    poly([(170, 232), (196, 244), (196, 384), (170, 392), (150, 306)], glass2, DKOCHRE, 5)                  # links
    poly([(342, 232), (316, 244), (316, 384), (342, 392), (362, 306)], glass2, DKOCHRE, 5)                  # rechts
    poly([(256, 296), (240, 336), (256, 372), (272, 336)], (238, 112, 40, 255), None, 1)                    # Flamme
    poly([(256, 322), (248, 346), (256, 366), (264, 346)], (255, 240, 170, 255), None, 1)
    poly([(150, 394), (362, 394), (362, 416), (150, 416)], PETROL, DKPETROL)                                # Band
    poly([(166, 416), (346, 416), (326, 452), (186, 452)], RGOLD)                                           # Sockel
    poly([(196, 452), (316, 452), (336, 478), (176, 478)], OCHRE)
    d.ellipse([*P(244, 478), *P(268, 506)], fill=RGOLD, outline=DKOCHRE, width=max(2, round(6 * s)))       # Troddel


def ramadan():
    """Mondsichel mit kleinem Stern und hängender Fanous-Laterne mit warmem Licht (Bild am 1. Ramadan)."""
    im, d = canvas()
    mond = crescent_mask(172, 196, 142, 66, -34, 118)
    glow_mask(im, mond, 90, 16)
    paint(im, mond, RGOLD, DKOCHRE, 7)
    paint(im, star_mask(250, 112, 38, 16), RWARM, DKOCHRE, 6)
    d = ImageDraw.Draw(im)
    d.line([(384, 8), (384, 120)], fill=DKOCHRE, width=9)                                                    # Kette
    glow(im, [296, 120, 472, 430], 95, 20)
    fanous(im, 384, 108, 0.62)
    save(im, "ramadan")


def zuckerfest():
    """Große festliche Mondsichel mit Stern und violetten Funkelsternen (Bild am 1. Schawwal)."""
    im, d = canvas()
    gold, dkgold = (242, 201, 76, 255), (196, 144, 40, 255)
    mond = crescent_mask(228, 280, 190, 92, -56, 156)
    glow_mask(im, mond, 90, 18)
    paint(im, mond, gold, dkgold, 8)
    paint(im, star_mask(338, 190, 52, 22), (255, 228, 130, 255), dkgold, 7)
    for x, y, r in ((428, 108, 30), (106, 92, 24), (436, 396, 26), (386, 306, 17), (176, 40, 14)):
        paint(im, star_mask(x, y, r, r * 0.36, 4, 0), VIOLET, DKVIOLET, 4)
    save(im, "zuckerfest")


def ramadan_laterne():
    """Große Fanous-Laterne allein: Spitzdach mit Ring, Glasfelder mit warmem Licht, Sockel."""
    im, d = canvas()
    glow(im, [80, 120, 432, 470], 85, 26)
    fanous(im, 256, 4, 0.99)
    save(im, "ramadan_laterne")


def ramadan_datteln():
    """Schale mit gehäuften Datteln, dahinter ein Palmwedel."""
    im, d = canvas()
    green, dkgreen = (74, 156, 96, 255), (40, 100, 62, 255)
    # Palmwedel: gebogener Stiel mit Fiedern
    stem = [(300 + 190 * t - 130 * t * t, 320 - 290 * t) for t in [i / 20 for i in range(21)]]
    d.line(stem, fill=dkgreen, width=14, joint="curve")
    for i in range(2, 21, 2):
        x, y = stem[i]
        nx, ny = stem[i - 1]
        a = math.atan2(y - ny, x - nx)
        ln = 105 * (1 - i / 36)
        for sd in (-1, 1):
            b = a + sd * math.radians(62)
            ex, ey = x + ln * math.cos(b), y + ln * math.sin(b)
            mx, my = x + ln * 0.5 * math.cos(b), y + ln * 0.5 * math.sin(b)
            px, py = -math.sin(b) * 13, math.cos(b) * 13
            d.polygon([(x, y), (mx + px, my + py), (ex, ey), (mx - px, my - py)], fill=green, outline=dkgreen, width=4)
    # Datteln, gehäuft (hinten zuerst)
    brown, dkbrown, shine = (150, 84, 38, 255), (84, 44, 20, 255), (214, 150, 86, 255)
    rows = ((258, ((200, -20), (260, 10), (320, -8))),
            (296, ((160, 8), (222, -22), (286, 20), (350, -4))),
            (334, ((124, -12), (190, 14), (256, -16), (322, 18), (388, -10))))
    for y, items in rows:
        for x, a in items:
            oval(d, x, y, 58, 36, a, brown, dkbrown, 7)
            oval(d, x - 14, y - 10, 24, 8, a, shine)
    # Schale
    bowl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bowl)
    bd.pieslice([62, 262, 450, 500], 0, 180, fill=PETROL, outline=DKPETROL, width=8)
    bd.rounded_rectangle([46, 330, 466, 372], radius=20, fill=RGOLD, outline=DKOCHRE, width=8)
    for x in range(96, 440, 56):
        bd.polygon([(x, 351 - 12), (x + 12, 351), (x, 351 + 12), (x - 12, 351)], fill=PETROL)
    bd.rounded_rectangle([200, 480, 312, 498], radius=8, fill=RGOLD, outline=DKOCHRE, width=6)
    im.alpha_composite(bowl)
    save(im, "ramadan_datteln")


def ramadan_kalender():
    """Ramadankalender: Häuschen mit Türchen im Raster (ohne Ziffern), ein Türchen offen mit Stern."""
    im, d = canvas()
    d.polygon([(60, 190), (256, 56), (452, 190)], fill=PETROL, outline=DKPETROL, width=9)                      # Dach
    d.rectangle([84, 178, 428, 196], fill=DKPETROL)
    d.rectangle([84, 190, 428, 488], fill=MAROON, outline=DKMAROON, width=9)                                  # Wand
    star(d, 256, 36, 40, 17, RGOLD)
    cols = (100, 208, 316)
    rows = (206, 280, 354, 428)
    fills = (RGOLD, CREAM, (232, 150, 70, 255))
    k = 0
    for ri, y in enumerate(rows):
        for ci, x in enumerate(cols):
            w, h = 96, 58
            if (ri, ci) == (1, 1):
                d.rectangle([x, y, x + w, y + h], fill=(255, 226, 132, 255), outline=DKOCHRE, width=6)       # offen: warmes Licht
                star(d, x + w / 2 + 4, y + h / 2 + 2, 26, 11, (238, 130, 40, 255))
                d.polygon([(x, y), (x - 40, y + 10), (x - 40, y + h + 8), (x, y + h)], fill=OCHRE, outline=DKOCHRE, width=5)  # aufgeklappte Tür
            else:
                d.rectangle([x, y, x + w, y + h], fill=fills[k % 3], outline=DKOCHRE, width=6)
                d.ellipse([x + w - 24, y + h / 2 - 7, x + w - 10, y + h / 2 + 7], fill=DKOCHRE)
                k += 1
    save(im, "ramadan_kalender")


def ramadan_girlande():
    """Lichterkette im Bogen mit fünf großen Anhängern, abwechselnd Stern und Mondsichel, einige leuchten."""
    im, d = canvas()

    def cord_y(x):
        return 132 + 190 * (1 - ((x - 256) / 244) ** 2)

    d.line([(x, cord_y(x)) for x in range(12, 501, 8)], fill=DKOCHRE, width=10, joint="curve")
    d.ellipse([0, 118, 32, 150], fill=OCHRE)
    d.ellipse([480, 118, 512, 150], fill=OCHRE)
    xs = (66, 161, 256, 351, 446)
    kinds = ("star", "moon", "star", "moon", "star")
    lit = (True, False, True, True, False)
    for i in range(1, len(xs)):                                  # kleine Glühbirnen zwischen den Anhängern
        mx = (xs[i - 1] + xs[i]) / 2
        d.ellipse([mx - 10, cord_y(mx) - 3, mx + 10, cord_y(mx) + 18], fill=(255, 226, 130, 255), outline=DKOCHRE, width=4)
    for x, kind, on in zip(xs, kinds, lit):
        y0 = cord_y(x)
        cy = y0 + 100
        d.line([(x, y0), (x, cy - 40)], fill=DKOCHRE, width=7)
        if on:
            glow(im, [x - 68, cy - 68, x + 68, cy + 68], 95, 10, (255, 214, 110))
            fill, edge = RGOLD, DKOCHRE
        else:
            fill, edge = (PETROL, DKPETROL) if kind == "star" else (MAROON, DKMAROON)
        m = star_mask(x, cy, 56, 25, rot=-90) if kind == "star" else crescent_mask(x - 8, cy, 54, 32, -8, 45)
        paint(im, m, fill, edge, 6)
        d = ImageDraw.Draw(im)
    save(im, "ramadan_girlande")


def ramadan_kekse():
    """Kekse in Mond- und Sternform mit Zuckerguss und Streuseln auf einem Teller."""
    im, d = canvas()
    d.ellipse([20, 190, 492, 496], fill=PETROL, outline=DKPETROL, width=9)                                       # Teller
    d.ellipse([60, 222, 452, 462], fill=(64, 168, 176, 255), outline=DKPETROL, width=6)
    dough, edge, icing = (222, 150, 70, 255), (140, 84, 34, 255), (255, 248, 232, 255)

    def keks(m, sprinkle):
        paint(im, m, dough, edge, 6)
        paint(im, shrink(m, 30), icing)
        dd = ImageDraw.Draw(im)
        for (x, y), c in zip(sprinkle, ((214, 60, 72, 255), (38, 140, 150, 255), (236, 160, 40, 255), (140, 90, 214, 255), (214, 60, 72, 255))):
            dd.ellipse([x - 8, y - 8, x + 8, y + 8], fill=c)

    keks(crescent_mask(144, 300, 98, 54, -26, 84), ((112, 292), (132, 344), (160, 250)))
    keks(star_mask(366, 290, 100, 48, rot=-90), ((366, 286), (330, 330), (402, 330), (366, 240)))
    keks(star_mask(238, 410, 60, 29, rot=-72), ((238, 408), (216, 424)))
    keks(crescent_mask(390, 410, 56, 31, -14, 47), ((384, 414), (404, 394)))
    save(im, "ramadan_kekse")


def ramadan_fenster():
    """Bogenfenster mit Nachthimmel, Mondsichel und Sternen, auf dem Fensterbrett eine kleine Laterne."""
    im, d = canvas()
    stone, sky = (212, 164, 78, 255), (42, 52, 122, 255)
    arch = Image.new("L", (S, S), 0)
    ad = ImageDraw.Draw(arch)
    ad.pieslice([100, 28, 412, 340], 180, 360, fill=255)
    ad.rectangle([100, 184, 412, 420], fill=255)
    paint(im, arch, stone, DKOCHRE, 7)
    inner = Image.new("L", (S, S), 0)
    idr = ImageDraw.Draw(inner)
    idr.pieslice([128, 56, 384, 312], 180, 360, fill=255)
    idr.rectangle([128, 184, 384, 420], fill=255)
    paint(im, inner, sky, DKOCHRE, 5)
    d = ImageDraw.Draw(im)
    paint(im, crescent_mask(206, 168, 64, 38, -16, 54), RWARM)
    for x, y, r in ((296, 112, 26), (172, 286, 20), (300, 232, 17), (252, 70 + 12, 0)):
        if r:
            star(d, x, y, r, r * 0.42, RWARM)
    d.rounded_rectangle([66, 396, 446, 444], radius=12, fill=stone, outline=DKOCHRE, width=8)               # Fensterbrett
    d.rectangle([92, 444, 420, 478], fill=OCHRE, outline=DKOCHRE, width=7)
    glow(im, [262, 250, 420, 420], 100, 14)
    fanous(im, 338, 214, 0.38)
    save(im, "ramadan_fenster")


def bonbon(d, cx, cy, ln, h, ang, color, stripe):
    """Eingewickeltes Bonbon: Körper und an beiden Enden verdrehtes Papier."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def P(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    for sd in (-1, 1):
        d.polygon([P(sd * ln * 0.4, 0), P(sd * ln * 0.78, -h * 0.62), P(sd * ln * 0.78, h * 0.62)], fill=color, outline=DKVIOLET, width=5)
    oval(d, cx, cy, ln * 0.46, h * 0.5, ang, color, DKVIOLET, 5)
    oval(d, cx - 6 * ca, cy - 6 * sa - h * 0.1, ln * 0.30, h * 0.12, ang, stripe)


def baklava(d, cx, cy, w, h, th):
    """Baklava-Raute: goldene Schichten, oben mit grünen Pistaziensplittern."""
    gold, honey, dk = (240, 176, 56, 255), (255, 214, 120, 255), (168, 108, 22, 255)
    d.polygon([(cx - w, cy), (cx, cy + h), (cx, cy + h + th), (cx - w, cy + th)], fill=(214, 140, 36, 255), outline=dk, width=5)
    d.polygon([(cx + w, cy), (cx, cy + h), (cx, cy + h + th), (cx + w, cy + th)], fill=(194, 122, 28, 255), outline=dk, width=5)
    for k in (1, 2):
        yy = th * k / 3
        d.line([(cx - w, cy + yy), (cx, cy + h + yy)], fill=honey, width=5)
        d.line([(cx + w, cy + yy), (cx, cy + h + yy)], fill=honey, width=5)
    d.polygon([(cx, cy - h), (cx + w, cy), (cx, cy + h), (cx - w, cy)], fill=gold, outline=dk, width=5)
    d.polygon([(cx, cy - h * 0.62), (cx + w * 0.62, cy), (cx, cy + h * 0.62), (cx - w * 0.62, cy)], fill=honey)
    for dx, dy, a in ((0, -2, 20), (-w * 0.28, 4, -30), (w * 0.28, 4, 40), (0, h * 0.30, -10), (0, -h * 0.34, 60)):
        oval(d, cx + dx, cy + dy, 13, 7, a, (112, 176, 70, 255), (66, 120, 40, 255), 3)


def zuckerfest_suesses():
    """Teller mit bunten eingewickelten Bonbons und Baklava-Rauten mit Pistazien."""
    im, d = canvas()
    d.ellipse([16, 226, 496, 496], fill=VIOLET, outline=DKVIOLET, width=9)                                      # Teller
    d.ellipse([58, 256, 454, 462], fill=LILAC, outline=DKVIOLET, width=6)
    d.ellipse([16, 226, 496, 496], outline=(242, 201, 76, 255), width=9)
    colors = ((236, 84, 130, 255), (60, 188, 176, 255), (250, 150, 50, 255), (255, 220, 70, 255), (96, 150, 240, 255), (236, 84, 130, 255))
    for (x, y, a), c in zip(((196, 286, 22), (118, 340, -22), (230, 350, -8), (136, 418, 14), (240, 430, -14)), colors):
        bonbon(d, x, y, 118, 62, a, c, (255, 255, 255, 150))
    baklava(d, 360, 330, 92, 56, 34)
    baklava(d, 396, 420, 84, 50, 30)
    star(d, 424, 84, 40, 16, (242, 201, 76, 255))
    for x, y, r in ((90, 100, 24), (240, 70, 18), (350, 140, 16)):
        star(d, x, y, r, r * 0.35, VIOLET, points=4, rot=0)
    save(im, "zuckerfest_suesses")


def zuckerfest_geschenk():
    """Geschenkschachtel in Violett und Gold mit Masche, darüber Mondsichel und Sterne."""
    im, d = canvas()
    gold, dkgold = (242, 201, 76, 255), (196, 144, 40, 255)
    front = [(72, 262), (322, 262), (322, 476), (72, 476)]
    side = [(322, 262), (428, 216), (428, 430), (322, 476)]
    topf = [(72, 262), (322, 262), (428, 216), (178, 216)]
    d.polygon(front, fill=VIOLET, outline=DKVIOLET, width=8)
    d.polygon(side, fill=DKVIOLET, outline=(70, 40, 120, 255), width=8)
    d.polygon(topf, fill=(168, 122, 232, 255), outline=DKVIOLET, width=8)
    d.polygon([(164, 262), (224, 262), (330, 216), (270, 216)], fill=gold, outline=dkgold, width=6)               # Band oben
    d.rectangle([164, 262, 224, 476], fill=gold, outline=dkgold, width=6)                                          # Band vorn
    for x, y in ((118, 320), (270, 320), (118, 424), (270, 424)):
        star(d, x, y, 20, 8, gold, points=4, rot=0)
    bx, by = 250, 214
    d.polygon([(bx, by), (bx - 100, by - 74), (bx - 126, by - 14)], fill=gold, outline=dkgold, width=6)
    d.polygon([(bx, by), (bx + 100, by - 74), (bx + 126, by - 14)], fill=gold, outline=dkgold, width=6)
    d.polygon([(bx, by), (bx - 82, by - 56), (bx - 96, by - 20)], fill=(255, 228, 130, 255))
    d.polygon([(bx, by), (bx + 82, by - 56), (bx + 96, by - 20)], fill=(255, 228, 130, 255))
    d.ellipse([bx - 24, by - 36, bx + 24, by + 12], fill=gold, outline=dkgold, width=6)
    paint(im, crescent_mask(404, 100, 62, 34, -14, 52), gold, dkgold, 6)
    d = ImageDraw.Draw(im)
    star(d, 330, 78, 26, 10, gold)
    star(d, 120, 120, 34, 13, gold)
    for x, y, r in ((60, 52, 18), (206, 54, 14), (468, 200, 16)):
        star(d, x, y, r, r * 0.35, VIOLET, points=4, rot=0)
    save(im, "zuckerfest_geschenk")

def wiggle(d, x, y_from, y_to, color, w=14, amp=14, periods=1.5):
    """Dampfkringel: eine Schlangenlinie von unten nach oben."""
    n = 24
    pts = [(x + amp * math.sin(i / n * periods * 2 * math.pi), y_from + (y_to - y_from) * i / n) for i in range(n + 1)]
    d.line(pts, fill=color, width=w, joint="curve")
    for px, py in (pts[0], pts[-1]):
        d.ellipse([px - w / 2, py - w / 2, px + w / 2, py + w / 2], fill=color)


STEAM = (176, 184, 212, 255)


def ramadan_vollmond():
    """Großer Vollmond mit sanften Flecken, Sternen und einer kleinen Wolke."""
    im, d = canvas()
    glow(im, [60, 90, 402, 432], 80, 22, (255, 236, 170))
    d = ImageDraw.Draw(im)
    moon, spot, edge = (250, 230, 150, 255), (232, 200, 112, 255), (200, 160, 66, 255)
    d.ellipse([46, 76, 416, 446], fill=moon, outline=edge, width=9)
    for x, y, rx, ry, a in ((190, 190, 52, 40, 20), (310, 250, 40, 30, -10), (170, 330, 36, 28, 0), (280, 360, 30, 24, 30), (238, 130, 22, 16, 0), (350, 150, 18, 14, 0)):
        oval(d, x, y, rx, ry, a, spot)
    for x, y, r in ((450, 90, 36), (80, 40, 20), (470, 270, 18)):
        star(d, x, y, r, r * 0.42, RGOLD)
    for x, y, r in ((466, 180, 16), (30, 456, 14)):
        star(d, x, y, r, r * 0.35, RGOLD, points=4, rot=0)
    cl, cl_e = (176, 190, 226, 255), (104, 118, 170, 255)                                 # Wolke vor dem Mond
    puffs = ((300, 420, 48), (366, 396, 62), (440, 424, 46), (356, 440, 56))
    for x, y, r in puffs:
        d.ellipse([x - r - 5, y - r - 5, x + r + 5, y + r + 5], fill=cl_e)
    d.rectangle([296, 414, 440, 478], fill=cl_e)
    for x, y, r in puffs:
        d.ellipse([x - r, y - r, x + r, y + r], fill=cl)
    d.rectangle([302, 420, 436, 472], fill=cl)
    save(im, "ramadan_vollmond")


def ramadan_tee():
    """Teeglas in Tulpenform mit rotbraunem Tee auf Untertasse, dahinter eine kleine Teekanne, Dampf."""
    im, d = canvas()
    # Kanne
    d.line([(78, 330), (46, 310), (50, 262), (96, 248)], fill=DKOCHRE, width=14, joint="curve")                # Henkel
    d.polygon([(206, 300), (270, 232), (288, 248), (226, 340)], fill=PETROL, outline=DKPETROL, width=7)        # Tülle
    d.ellipse([70, 236, 230, 392], fill=PETROL, outline=DKPETROL, width=8)
    d.rectangle([86, 322, 214, 338], fill=RGOLD)
    d.rounded_rectangle([104, 214, 196, 252], radius=14, fill=RGOLD, outline=DKOCHRE, width=7)               # Deckel
    d.ellipse([136, 190, 164, 218], fill=RGOLD, outline=DKOCHRE, width=6)
    d.ellipse([96, 274, 124, 296], fill=(96, 190, 196, 255))
    # Glas
    half = ((38, 404), (48, 374), (64, 332), (70, 288), (64, 246), (58, 214))
    left = [(330 - w, y) for w, y in half]
    right = [(330 + w, y) for w, y in reversed(half)]
    glass = left + right
    gm, gd = mask_layer()
    gd.polygon(glass, fill=255)
    tea, tm = mask_layer()
    tm.rectangle([0, 250, S, S], fill=255)
    from PIL import ImageChops
    tea = ImageChops.multiply(gm, tea)
    paint(im, gm, (232, 244, 250, 255), (96, 130, 156, 255), 7)
    paint(im, shrink(tea, 3), (176, 62, 30, 255))
    d = ImageDraw.Draw(im)
    d.line([(330 - 70, 250), (330 + 70, 250)], fill=(226, 120, 60, 255), width=5)
    d.line([(296, 280), (292, 360)], fill=(240, 160, 110, 255), width=8)                                        # Glanzlicht
    d.rounded_rectangle([262, 398, 398, 410], radius=6, fill=RGOLD)
    d.ellipse([236, 396, 424, 448], fill=RGOLD, outline=DKOCHRE, width=8)                                       # Untertasse
    d.ellipse([268, 406, 392, 434], fill=(250, 232, 170, 255), outline=DKOCHRE, width=5)
    d.polygon([(298, 404), (362, 404), (356, 414), (304, 414)], fill=(250, 232, 170, 255))
    wiggle(d, 306, 190, 82, STEAM, 12, 12)
    wiggle(d, 352, 170, 56, STEAM, 12, 12)
    save(im, "ramadan_tee")


def ramadan_suppe():
    """Dampfende Schüssel mit Linsensuppe, Löffel und Zitronenspalte."""
    im, d = canvas()
    d.pieslice([44, 276 - 180, 396, 276 + 180], 0, 180, fill=MAROON, outline=DKMAROON, width=8)                              # Schüssel
    d.rounded_rectangle([24, 252, 416, 296], radius=22, fill=RGOLD, outline=DKOCHRE, width=8)                   # Rand
    d.ellipse([60, 246, 380, 330], fill=(244, 170, 56, 255), outline=DKOCHRE, width=7)                          # Suppe
    for x, y, a in ((120, 286, 10), (190, 304, -10), (258, 276, 20), (320, 300, 0), (160, 270, 0), (230, 316, 20), (300, 272, 0)):
        oval(d, x, y, 14, 7, a, (214, 112, 34, 255))
    for x, y in ((140, 300), (280, 292), (214, 280)):
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 224, 130, 255))
    d.rounded_rectangle([120, 404, 320, 424], radius=8, fill=RGOLD, outline=DKOCHRE, width=6)
    d.rounded_rectangle([170, 428, 270, 446], radius=8, fill=RGOLD, outline=DKOCHRE, width=6)
    # Löffel
    d.line([(322, 286), (472, 126)], fill=(110, 118, 150, 255), width=30)
    d.line([(322, 286), (472, 126)], fill=(220, 226, 240, 255), width=18)
    oval(d, 312, 296, 52, 32, -46, (220, 226, 240, 255), (110, 118, 150, 255), 7)
    # Zitronenspalte
    lem, lem_dk = (250, 226, 90, 255), (200, 160, 30, 255)
    d.pieslice([340, 360, 496, 516], 180, 360, fill=lem, outline=lem_dk, width=8)
    d.rectangle([340, 436, 496, 452], fill=lem, outline=lem_dk, width=6)
    d.pieslice([356, 376, 480, 500], 180, 360, fill=(255, 244, 170, 255))
    for a in (210, 250, 290, 330):
        cx2, cy2 = 418, 440
        d.line([(cx2, cy2), (cx2 + 60 * math.cos(math.radians(a)), cy2 + 60 * math.sin(math.radians(a)))], fill=lem, width=7)
    wiggle(d, 150, 232, 92, STEAM, 14, 14)
    wiggle(d, 240, 220, 64, STEAM, 14, 14)
    save(im, "ramadan_suppe")


def ramadan_kaffee():
    """Kupferne Džezva mit langem Stiel und ein henkelloses Tasserl mit Untertasse."""
    im, d = canvas()
    cu, cu_dk, cu_lt = (206, 116, 62, 255), (134, 66, 30, 255), (240, 168, 108, 255)
    body = [(84, 424), (282, 424), (264, 336), (254, 264), (284, 226), (100, 226), (122, 264), (110, 336)]
    d.polygon([(100, 232), (56, 196), (46, 214), (118, 268)], fill=cu, outline=cu_dk, width=7)                # Schnabel
    d.line([(258, 300), (478, 186)], fill=(96, 56, 34, 255), width=24)                                         # langer Stiel
    d.ellipse([456, 168, 496, 208], fill=(96, 56, 34, 255))
    d.rectangle([252, 284, 292, 322], fill=cu_dk)
    d.polygon(body, fill=cu, outline=cu_dk, width=8)
    d.polygon([(130, 250), (150, 250), (138, 336), (128, 408), (106, 408), (120, 336)], fill=cu_lt)            # Glanz
    d.rectangle([108, 352, 280, 370], fill=cu_dk)
    for x in range(122, 270, 30):
        d.polygon([(x, 361 - 7), (x + 7, 361), (x, 361 + 7), (x - 7, 361)], fill=RGOLD)
    d.ellipse([100, 212, 284, 244], fill=(70, 38, 24, 255), outline=cu_dk, width=7)                             # Kaffee oben
    # Tasserl
    d.ellipse([310, 424, 480, 470], fill=PETROL, outline=DKPETROL, width=7)
    d.polygon([(338, 360), (452, 360), (436, 438), (354, 438)], fill=CREAM, outline=(176, 150, 100, 255), width=7)
    d.polygon([(341, 392), (449, 392), (444, 412), (346, 412)], fill=PETROL)
    d.ellipse([336, 346, 454, 376], fill=(70, 38, 24, 255), outline=(176, 150, 100, 255), width=6)
    wiggle(d, 190, 200, 88, STEAM, 14, 14)
    wiggle(d, 396, 330, 250, STEAM, 12, 10, 1.2)
    save(im, "ramadan_kaffee")


def ramadan_laternen():
    """Drei hängende Laternen (Gold, Petrol, Dunkelrot) in verschiedenen Formen und Höhen an einer Stange."""
    im, d = canvas()
    d.line([(16, 18), (496, 18)], fill=DKOCHRE, width=14)
    d.ellipse([2, 6, 30, 34], fill=OCHRE)
    d.ellipse([482, 6, 510, 34], fill=OCHRE)
    glass = (255, 228, 140, 255)
    # links: kleine Fanous in Gold
    d.line([(102, 18), (102, 118)], fill=DKOCHRE, width=7)
    glow(im, [20, 150, 186, 330], 80, 14)
    fanous(im, 102, 112, 0.46)
    d = ImageDraw.Draw(im)
    # Mitte: runde Kugellaterne in Petrol, hängt am tiefsten
    d.line([(256, 18), (256, 210)], fill=DKOCHRE, width=7)
    glow(im, [170, 260, 342, 440], 80, 14)
    d = ImageDraw.Draw(im)
    d.polygon([(226, 252), (286, 252), (300, 282), (212, 282)], fill=RGOLD, outline=DKOCHRE, width=6)
    d.ellipse([240, 214, 272, 256], outline=DKOCHRE, width=8)
    d.ellipse([176, 274, 336, 430], fill=PETROL, outline=DKPETROL, width=8)
    for hw in (58, 20):
        d.ellipse([256 - hw, 292, 256 + hw, 414], fill=glass, outline=DKPETROL, width=5)
    d.ellipse([240, 330, 272, 380], fill=(238, 112, 40, 255))
    d.rectangle([226, 428, 286, 446], fill=RGOLD, outline=DKOCHRE, width=5)
    d.ellipse([244, 444, 268, 474], fill=RGOLD, outline=DKOCHRE, width=5)
    # rechts: eckige Laterne in Dunkelrot mit Kuppel, hängt höher
    d.line([(410, 18), (410, 74)], fill=DKOCHRE, width=7)
    glow(im, [336, 110, 486, 330], 80, 14)
    d = ImageDraw.Draw(im)
    d.ellipse([396, 62, 424, 96], outline=DKOCHRE, width=7)
    d.pieslice([354, 90, 466, 190], 180, 360, fill=RGOLD, outline=DKOCHRE, width=6)
    d.rectangle([346, 140, 474, 160], fill=RGOLD, outline=DKOCHRE, width=6)
    d.rectangle([358, 160, 462, 310], fill=MAROON, outline=DKMAROON, width=7)
    for x in (376, 424):
        d.pieslice([x - 2, 172, x + 34, 208], 180, 360, fill=glass)
        d.rectangle([x - 2, 190, x + 34, 286], fill=glass, outline=DKMAROON, width=4)
    d.rectangle([346, 306, 474, 326], fill=RGOLD, outline=DKOCHRE, width=6)
    d.polygon([(380, 326), (440, 326), (410, 366)], fill=RGOLD, outline=DKOCHRE, width=6)
    for x, y, r in ((70, 440, 22), (440, 430, 18), (360, 400, 12)):
        star(d, x, y, r, r * 0.4, RGOLD)
    save(im, "ramadan_laternen")


def papierstern(im, cx, cy, R, light, dark, edge):
    """Gefalteter Papierstern: jede Zacke hat eine helle und eine dunkle Hälfte."""
    d = ImageDraw.Draw(im)
    r_in = R * 0.45
    tips = [math.radians(-90 + 72 * k) for k in range(5)]

    def pt(a, r):
        return (cx + r * math.cos(a), cy + r * math.sin(a))

    outline = []
    for a in tips:
        outline += [pt(a, R), pt(a + math.radians(36), r_in)]
    d.polygon(outline, fill=dark, outline=edge, width=6)
    for a in tips:
        d.polygon([pt(a, R), pt(a - math.radians(36), r_in), (cx, cy)], fill=light)
        d.polygon([pt(a, R), pt(a + math.radians(36), r_in), (cx, cy)], fill=dark)
        d.line([pt(a, R * 0.98), (cx, cy)], fill=edge, width=3)
    d.polygon(outline, outline=edge, width=6)


def ramadan_sterne():
    """Gebastelte Papiersterne und ein Papiermond an Fäden."""
    im, d = canvas()
    thread = (150, 130, 100, 255)
    items = ((108, 252, 96, (250, 214, 120, 255), (206, 152, 48, 255), DKOCHRE),
             (250, 156, 66, (84, 184, 194, 255), (30, 110, 124, 255), DKPETROL),
             (296, 352, 84, (226, 96, 106, 255), (148, 40, 54, 255), DKMAROON))
    d.line([(430, 0), (430, 144)], fill=thread, width=6)
    for cx, cy, R, *_ in items:
        d.line([(cx, 0), (cx, cy - R)], fill=thread, width=6)
    d.line([(430, 236), (430, 380)], fill=thread, width=6)
    for cx, cy, R, light, dark, edge in items:
        papierstern(im, cx, cy, R, light, dark, edge)
    papierstern(im, 430, 410, 46, (252, 236, 190, 255), (214, 170, 80, 255), DKOCHRE)
    # Papiermond: halb hell, halb dunkel gefaltet
    m = crescent_mask(430, 192, 70, 40, -18, 56)
    paint(im, m, (214, 170, 80, 255), DKOCHRE, 6)
    half = Image.new("L", (S, S), 0)
    ImageDraw.Draw(half).polygon([(360, 110), (430, 120), (380, 260), (350, 260)], fill=255)
    from PIL import ImageChops
    im.paste(Image.new("RGBA", (S, S), (252, 236, 190, 255)), (0, 0), ImageChops.multiply(m, half))
    save(im, "ramadan_sterne")


def lokum_wuerfel(im, cx, cy, s, top, left, right, edge):
    """Isometrischer Würfel mit Staubzucker (cx, cy = Mitte der Oberseite)."""
    d = ImageDraw.Draw(im)
    h = s * 0.55
    t = [(cx, cy - h), (cx + s, cy), (cx, cy + h), (cx - s, cy)]
    d.polygon([(cx - s, cy), (cx, cy + h), (cx, cy + h + s * 0.95), (cx - s, cy + s * 0.95)], fill=left, outline=edge, width=6)
    d.polygon([(cx + s, cy), (cx, cy + h), (cx, cy + h + s * 0.95), (cx + s, cy + s * 0.95)], fill=right, outline=edge, width=6)
    d.polygon(t, fill=top, outline=edge, width=6)
    sug = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(sug)
    sd.polygon([(cx, cy - h * 0.7), (cx + s * 0.7, cy), (cx, cy + h * 0.7), (cx - s * 0.7, cy)], fill=170)
    for dx, dy in ((-0.8, 0.5), (0.7, 0.55), (0.3, 0.8), (-0.4, 0.75)):
        r = s * 0.07
        sd.ellipse([cx + dx * s - r, cy + h + dy * s * 0.5 - r, cx + dx * s + r, cy + h + dy * s * 0.5 + r], fill=210)
    sug = sug.filter(ImageFilter.GaussianBlur(4))
    im.paste(Image.new("RGBA", (S, S), (255, 255, 255, 255)), (0, 0), sug)


def ramadan_lokum():
    """Tellerchen mit Lokum-Würfeln in Rosa, Gelb und Grün, mit Staubzucker."""
    im, d = canvas()
    d.ellipse([22, 240, 490, 490], fill=RGOLD, outline=DKOCHRE, width=9)
    d.ellipse([64, 266, 448, 462], fill=PETROL, outline=DKPETROL, width=7)
    pink = ((252, 168, 200, 255), (232, 120, 164, 255), (196, 82, 128, 255), (150, 50, 92, 255))
    yellow = ((255, 226, 100, 255), (242, 196, 56, 255), (206, 152, 32, 255), (150, 104, 16, 255))
    green = ((150, 218, 150, 255), (96, 184, 116, 255), (62, 142, 84, 255), (30, 96, 52, 255))
    for cx, cy, s, c in ((338, 262, 64, pink), (206, 250, 66, green), (112, 322, 62, yellow), (258, 336, 72, pink), (400, 360, 64, yellow)):
        lokum_wuerfel(im, cx, cy, s, c[0], c[1], c[2], c[3])
    d = ImageDraw.Draw(im)
    for x, y in ((90, 420), (180, 440), (300, 450), (430, 330), (70, 300), (420, 450), (350, 436)):
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 255, 255, 255))
    save(im, "ramadan_lokum")


def pide_fladen(im, cx, cy, r):
    """Runder Fladen von vorn: dicker Rand, Rautenmuster, Sesam."""
    from PIL import ImageChops
    d = ImageDraw.Draw(im)
    crust, crust_dk, top, lattice = (218, 150, 70, 255), (136, 82, 32, 255), (240, 196, 118, 255), (190, 120, 52, 255)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=crust, outline=crust_dk, width=8)
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78], fill=top, outline=lattice, width=5)
    lat = Image.new("L", (S, S), 0)
    ld = ImageDraw.Draw(lat)
    step = r * 0.5
    for k in range(-6, 7):
        ld.line([(cx + k * step - r, cy - r), (cx + k * step + r, cy + r)], fill=255, width=11)
        ld.line([(cx + k * step + r, cy - r), (cx + k * step - r, cy + r)], fill=255, width=11)
    clip = Image.new("L", (S, S), 0)
    ImageDraw.Draw(clip).ellipse([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72], fill=255)
    im.paste(Image.new("RGBA", (S, S), lattice), (0, 0), ImageChops.multiply(lat, clip))
    d = ImageDraw.Draw(im)
    for k in range(-2, 3):                                                 # Sesam in den Rauten
        for l in range(-2, 3):
            if (k + l) % 2 == 0:
                continue
            x, y = cx + k * step, cy + l * step
            if (x - cx) ** 2 + (y - cy) ** 2 < (r * 0.62) ** 2:
                for dx, dy, a in ((-9, -4, 20), (8, -8, 70), (4, 9, 120)):
                    oval(d, x + dx, y + dy, 7, 4, a, CREAM)
    for k in range(14):                                                    # Sesam auf dem Rand
        a = math.radians(k * 360 / 14 + 8)
        oval(d, cx + r * 0.89 * math.cos(a), cy + r * 0.89 * math.sin(a), 8, 4.5, math.degrees(a) + 90, CREAM)


def ramadan_pide():
    """Ramazan-Pide: Brotkorb mit Tuch, darin runde Fladenbrote mit Rautenmuster und Sesam."""
    im, d = canvas()
    pide_fladen(im, 142, 214, 108)
    pide_fladen(im, 372, 218, 108)
    pide_fladen(im, 256, 190, 116)
    d = ImageDraw.Draw(im)
    straw, straw_dk, straw_lt = (196, 146, 72, 255), (124, 82, 34, 255), (222, 176, 100, 255)
    d.polygon([(50, 322), (462, 322), (424, 490), (88, 490)], fill=straw, outline=straw_dk, width=8)             # Korb
    for k in range(5):                                                                                           # Flechtmuster
        y = 352 + k * 28
        d.line([(60 + k * 8, y), (452 - k * 8, y)], fill=straw_dk, width=5)
    for x in range(80, 440, 36):
        d.line([(x, 324), (x + (256 - x) * 0.12, 488)], fill=straw_dk, width=4)
    for k in range(5):
        for x in range(98, 430, 72):
            xx = x + (36 if k % 2 else 0)
            d.rounded_rectangle([xx - 18, 352 + k * 28 - 10, xx + 18, 352 + k * 28 + 10], radius=5, fill=straw_lt) if 70 < xx < 440 else None
    d.rounded_rectangle([38, 304, 474, 344], radius=20, fill=straw_lt, outline=straw_dk, width=8)               # Rand
    cloth = [(262, 330), (466, 330), (466, 436)] + [(466 - 34 * k, 436 + (14 if k % 2 else 0)) for k in range(1, 6)] + [(262, 436)]
    d.polygon(cloth, fill=MAROON, outline=DKMAROON, width=7)                                                      # Tuch über dem Korbrand
    for y in (360, 392):
        d.line([(268, y), (460, y)], fill=CREAM, width=9)
    save(im, "ramadan_pide")


if __name__ == "__main__":
    for fn in (winter, fruehling, sommer, herbst, weihnachten, ramadan, zuckerfest, geburtstag, neujahr, krippe, engel, stern,
               tanne, schneemann, geschenk, glocke, kerze, vanillekipferl, strohstern, kugel, schlitten,
               bratapfel, faeustlinge, stiefel,
               ramadan_laterne, ramadan_datteln, ramadan_kalender, ramadan_girlande, ramadan_kekse, ramadan_fenster,
               ramadan_pide, zuckerfest_suesses, zuckerfest_geschenk,
               ramadan_vollmond, ramadan_tee, ramadan_suppe, ramadan_kaffee, ramadan_laternen, ramadan_sterne, ramadan_lokum):
        fn()
    for n in range(1, 9):
        chanukka(n)
    for n in range(1, 5):
        advent(n)
    print("Gespeichert in", OUT)
