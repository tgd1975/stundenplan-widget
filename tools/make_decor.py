#!/usr/bin/env python3
"""Erzeugt die Schmuckbilder für das Jahreszeiten-/Feste-Design (assets/decor/*.png).

Entwickler-Werkzeug (braucht Pillow); die erzeugten PNGs liegen im Repo.
Start: python3 tools/make_decor.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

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


if __name__ == "__main__":
    for fn in (winter, fruehling, sommer, herbst, weihnachten, ramadan, zuckerfest, geburtstag, neujahr, krippe, engel, stern):
        fn()
    for n in range(1, 9):
        chanukka(n)
    for n in range(1, 5):
        advent(n)
    print("Gespeichert in", OUT)
