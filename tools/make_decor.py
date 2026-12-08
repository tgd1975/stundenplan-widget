#!/usr/bin/env python3
"""Erzeugt die Schmuckbilder für das Jahreszeiten-/Feste-Design (assets/decor/*.png).

Entwickler-Werkzeug (braucht Pillow); die erzeugten PNGs liegen im Repo.
Start: python3 tools/make_decor.py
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


def ramadan():
    im, d = canvas()
    gold, warm = (226, 186, 90, 255), (250, 214, 120, 255)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    crescent(ImageDraw.Draw(layer), 175, 175, 130, gold, 60, -35)
    im.alpha_composite(layer)
    d = ImageDraw.Draw(im)
    star(d, 225, 95, 30, 13, gold)
    d.line([(380, 40), (380, 190)], fill=gold, width=8)     # Laterne an Kette
    d.polygon([(350, 190), (410, 190), (430, 225), (330, 225)], fill=gold)
    d.rectangle([338, 225, 422, 375], fill=(170, 125, 45, 255))
    d.rectangle([352, 240, 408, 360], fill=warm)
    d.line([(380, 240), (380, 360)], fill=(170, 125, 45, 255), width=8)
    d.polygon([(330, 375), (430, 375), (405, 410), (355, 410)], fill=gold)
    d.ellipse([368, 410, 392, 440], fill=gold)
    save(im, "ramadan")


def zuckerfest():
    im, d = canvas()
    gold, purple = (242, 201, 76, 255), (155, 93, 229, 255)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    crescent(ImageDraw.Draw(layer), 235, 270, 185, gold, 85, -55)
    im.alpha_composite(layer)
    d = ImageDraw.Draw(im)
    star(d, 330, 190, 48, 20, gold)
    for x, y, r in ((420, 110, 26), (110, 90, 20), (430, 390, 22), (380, 300, 14)):
        star(d, x, y, r, r * 0.35, purple, points=4, rot=0)
    save(im, "zuckerfest")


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



if __name__ == "__main__":
    for fn in (winter, fruehling, sommer, herbst, weihnachten, ramadan, zuckerfest, geburtstag, neujahr, krippe, engel, stern,
               tanne, schneemann, geschenk, glocke, kerze, vanillekipferl, strohstern, kugel, schlitten,
               bratapfel, faeustlinge, stiefel):
        fn()
    for n in range(1, 9):
        chanukka(n)
    for n in range(1, 5):
        advent(n)
    print("Gespeichert in", OUT)
