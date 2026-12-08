#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools"]
# ///
"""Erzeugt Logo, Bildmarke, Wortmarke, App-Symbol und Favicon (docs/gestaltung/*.svg).

Farben aus docs/gestaltung/tokens.json, die Wortmarke in Lexend SemiBold als Pfade: Die SVGs
brauchen keine Schrift. Entwickler-Werkzeug; die SVGs liegen im Repo (Regeln: docs/gestaltung/README.md).
Start: uv run tools/make_logo.py [--schrift Lexend-SemiBold.ttf]
Ohne --schrift lädt das Skript Lexend 600 von Google Fonts – nur hier, beim Erzeugen.
"""
from __future__ import annotations

import argparse
import json
import re
import tempfile
import urllib.request
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "gestaltung"
CSS_API = "https://fonts.googleapis.com/css2?family=Lexend:wght@600"

# Bildmarke im 64er-Raster: drei Zeilen eines Stundenplans (Stundennummer und Fach), die
# mittlere mit dem Textmarker markiert – die laufende Stunde.
ZEILEN_Y = (16.5, 28.5, 40.5)
BREITEN = (23, 19, 15)                  # Fach-Balken, von oben nach unten kürzer
H = 7                                   # Zeilenhöhe = Schutzzone
MARKER = "M11.6 26.1 L53.9 24.8 L52.4 38.2 L10.1 39.5 Z"
ZUSCHNITT = (9, 15.5, 46, 33)           # viewBox der Bildmarke ohne Fläche


def farben() -> dict:
    tokens = json.loads((OUT / "tokens.json").read_text(encoding="utf-8"))["color"]["tokens"]
    return {t["name"]: t["value"] for t in tokens}


def zeile(y: float, breite: float, farbe: str) -> str:
    return (f'<rect x="15" y="{y}" width="7" height="{H}" rx="2.5" fill="{farbe}"/>'
            f'<rect x="26" y="{y}" width="{breite}" height="{H}" rx="3.5" fill="{farbe}"/>')


def zeichen(zeilen: str, markiert: str, marker: str) -> str:
    """Die drei Zeilen und der Marker – farbig."""
    return (f'<path d="{MARKER}" fill="{marker}" stroke="{marker}" stroke-width="1.2" stroke-linejoin="round"/>'
            + zeile(ZEILEN_Y[0], BREITEN[0], zeilen)
            + zeile(ZEILEN_Y[1], BREITEN[1], markiert)
            + zeile(ZEILEN_Y[2], BREITEN[2], zeilen))


def zeichen_einfarbig(farbe: str, kennung: str) -> str:
    """Einfarbig: der Marker als Fläche, die markierte Zeile aus ihm ausgespart."""
    loch = zeile(ZEILEN_Y[1], BREITEN[1], "#000")
    return (f'<defs><mask id="{kennung}"><rect width="64" height="64" fill="#fff"/>{loch}</mask></defs>'
            f'<path d="{MARKER}" fill="{farbe}" stroke="{farbe}" stroke-width="1.2" stroke-linejoin="round" '
            f'mask="url(#{kennung})"/>'
            + zeile(ZEILEN_Y[0], BREITEN[0], farbe) + zeile(ZEILEN_Y[2], BREITEN[2], farbe))


def svg(view: tuple, breite: float, hoehe: float, inhalt: str, titel: str) -> str:
    vb = " ".join(f"{v:g}" for v in view)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{breite:g}" height="{hoehe:g}" '
            f'role="img" aria-label="{titel}"><title>{titel}</title>{inhalt}</svg>\n')


def schrift_laden(pfad: str | None) -> TTFont:
    if pfad:
        return TTFont(pfad)
    anfrage = urllib.request.Request(CSS_API, headers={"User-Agent": "make_logo"})
    css = urllib.request.urlopen(anfrage, timeout=30).read().decode()
    url = re.search(r"url\((https://[^)]+\.ttf)\)", css).group(1)
    ziel = Path(tempfile.mkdtemp()) / "Lexend-600.ttf"
    ziel.write_bytes(urllib.request.urlopen(url, timeout=30).read())
    return TTFont(ziel)


def wortmarke(font: TTFont, teile: list[tuple[str, str]], groesse: float, x0: float, grundlinie: float,
              sperrung: float = -0.02) -> tuple[str, float]:
    """Text als Pfade (eine Pfadgruppe je Farbe); gibt das SVG und die Breite zurück."""
    glyphen = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    s = groesse / upm
    x = x0
    pfade = []
    for text, farbe in teile:
        stifte = SVGPathPen(glyphen)
        for zeichen_ in text:
            name = cmap[ord(zeichen_)]
            glyphen[name].draw(TransformPen(stifte, (s, 0, 0, -s, x, grundlinie)))
            x += glyphen[name].width * s + sperrung * groesse
        pfade.append(f'<path fill="{farbe}" d="{stifte.getCommands()}"/>')
    return "".join(pfade), x - x0 - sperrung * groesse


def runden(svgtext: str) -> str:
    return re.sub(r"\d+\.\d{3,}", lambda m: f"{float(m.group()):.2f}".rstrip("0").rstrip("."), svgtext)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--schrift", help="Lexend SemiBold (TTF); ohne: von Google Fonts laden")
    args = ap.parse_args()
    f = farben()
    hell = {k: (v["light"] if isinstance(v, dict) else v) for k, v in f.items()}
    dunkel = {k: (v["dark"] if isinstance(v, dict) else v) for k, v in f.items()}
    font = schrift_laden(args.schrift)

    dateien: dict[str, str] = {}
    z = ZUSCHNITT
    bild = {
        "bildmarke": zeichen(hell["accent"], hell["accent"], hell["marker"]),
        "bildmarke-dunkel": zeichen(dunkel["ink"], dunkel["bg"], dunkel["marker"]),
        "bildmarke-auf-tinte": zeichen(hell["on-tinte"], hell["tinte"], hell["marker"]),
        "bildmarke-schwarz": zeichen_einfarbig(hell["ink"], "loch-schwarz"),
        "bildmarke-weiss": zeichen_einfarbig("#ffffff", "loch-weiss"),
        # Kopf der Website: hell graphit auf gelb, dunkel gelb auf graphit; die Zeile im Marker ausgespart
        "bildmarke-auf-gelb": zeichen_einfarbig(hell["graphit"], "loch-auf-gelb"),
        "bildmarke-gelb": zeichen_einfarbig(hell["gelb"], "loch-gelb"),
    }
    for name, inhalt in bild.items():
        dateien[name] = svg(z, z[2] * 2, z[3] * 2, inhalt, "stundenplan-widget")

    flaeche = f'<rect width="64" height="64" rx="15" fill="{hell["tinte"]}"/>'
    # im App-Symbol größer: das Zeichen füllt die Fläche, bleibt aber in der runden Maske von iOS
    gross = f'<g transform="translate(32 32) scale(1.15) translate(-32 -32)">'
    dateien["app-symbol"] = svg((0, 0, 64, 64), 96, 96,
                                flaeche + gross + zeichen(hell["on-tinte"], hell["tinte"], hell["marker"]) + "</g>",
                                "stundenplan-widget")
    # Favicon (16–48 px): ohne Stundennummern, dickere Balken
    fav = (f'<rect width="64" height="64" rx="14" fill="{hell["tinte"]}"/>'
           f'<path d="M10 24.6 L55 23.2 L53.4 40.2 L8.4 41.6 Z" fill="{hell["marker"]}" stroke="{hell["marker"]}" '
           f'stroke-width="1.5" stroke-linejoin="round"/>'
           f'<rect x="13" y="10.5" width="38" height="9" rx="4.5" fill="{hell["on-tinte"]}"/>'
           f'<rect x="13" y="28" width="32" height="9" rx="4.5" fill="{hell["tinte"]}"/>'
           f'<rect x="13" y="45.5" width="25" height="9" rx="4.5" fill="{hell["on-tinte"]}"/>')
    dateien["favicon"] = svg((0, 0, 64, 64), 32, 32, fav, "stundenplan-widget")

    # Wortmarke: „stundenplan“ in ink, „-widget“ in accent; Grundlinie bei 60 von 80
    groesse = 64
    for name, (a, b) in {"wortmarke": (hell["ink"], hell["accent"]),
                         "wortmarke-dunkel": (dunkel["ink"], dunkel["accent"]),
                         "wortmarke-weiss": ("#ffffff", "#ffffff")}.items():
        pfade, breite = wortmarke(font, [("stundenplan", a), ("-widget", b)], groesse, 0, 60)
        dateien[name] = svg((0, 0, round(breite + 2), 80), round(breite + 2) / 2, 40, pfade, "stundenplan-widget")

    # Logo: Bildmarke links, Wortmarke rechts, beide auf die Mitte der Zeilen ausgerichtet
    skala = 2.0                              # Bildmarke 33 → 66 Einheiten hoch
    mitte = 32 * skala - z[1] * skala        # Mitte der Zeilen (y = 32) im Logo
    lockups = {
        "logo": (bild["bildmarke"], hell["ink"], hell["accent"]),
        "logo-dunkel": (bild["bildmarke-dunkel"], dunkel["ink"], dunkel["accent"]),
        "logo-schwarz": (zeichen_einfarbig(hell["ink"], "loch-logo-schwarz"), hell["ink"], hell["ink"]),
        "logo-weiss": (zeichen_einfarbig("#ffffff", "loch-logo-weiss"), "#ffffff", "#ffffff"),
    }
    groesse_logo = 52                        # Wortmarke im Logo: Bildmarke etwas höher als die Oberlängen
    for name, (marke, a, b) in lockups.items():
        x_text = z[2] * skala + 16
        # Grundlinie so, dass die x-Höhe mittig zur Bildmarke sitzt
        x_hoehe = font["OS/2"].sxHeight / font["head"].unitsPerEm * groesse_logo
        pfade, breite = wortmarke(font, [("stundenplan", a), ("-widget", b)], groesse_logo, x_text,
                                  mitte + x_hoehe / 2)
        gesamt = round(x_text + breite + 2)
        inhalt = (f'<g transform="translate({-z[0] * skala:g} {-z[1] * skala:g}) scale({skala:g})">{marke}</g>'
                  + pfade)
        dateien[name] = svg((0, 0, gesamt, round(z[3] * skala)), gesamt / 2, round(z[3] * skala) / 2, inhalt,
                            "stundenplan-widget")

    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in dateien.items():
        (OUT / f"{name}.svg").write_text(runden(text), encoding="utf-8")
        print(OUT / f"{name}.svg")


if __name__ == "__main__":
    main()
