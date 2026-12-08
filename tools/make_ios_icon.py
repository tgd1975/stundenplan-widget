#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow==11.3.0"]
# ///
"""Erzeugt das App-Symbol für iOS (ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png).

Zeichnet das Motiv aus docs/gestaltung/app-symbol.svg (Heft & Marker: Textmarker-Strich über drei Zeilen auf
Tinte) – dieselbe Datei, aus der make_logo.py das Symbol aller Plattformen erzeugt. Ohne Transparenz und ohne
runde Ecken (iOS rundet selbst): die Fläche in `tinte` füllt das ganze Quadrat. Entwickler-Werkzeug; das PNG liegt im Repo.
Start: uv run tools/make_ios_icon.py
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SVG = ROOT / "docs" / "gestaltung" / "app-symbol.svg"
OUT = ROOT / "ios" / "App" / "Assets.xcassets" / "AppIcon.appiconset" / "icon-1024.png"
SIZE = 1024
SS = 4              # Überabtastung für weiche Kanten


def attrs(tag: str) -> dict[str, str]:
    return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))


def main() -> None:
    text = SVG.read_text(encoding="utf-8")
    view = [float(v) for v in attrs(re.search(r"<svg[^>]*>", text).group())["viewBox"].split()]
    scale = float(re.search(r"scale\(([\d.]+)\)", text).group(1))
    big = SIZE * SS
    unit = big / view[2]
    centre = view[2] / 2

    def xy(x: float, y: float) -> tuple[float, float]:
        return ((centre + (x - centre) * scale) * unit, (centre + (y - centre) * scale) * unit)

    # Die Fläche (erstes <rect> ohne x/y) in der Farbe des Symbols, quadratisch
    background = next(a for a in map(attrs, re.findall(r"<rect[^>]*/>", text)) if "x" not in a)["fill"]
    im = Image.new("RGB", (big, big), background)
    d = ImageDraw.Draw(im)

    for tag in re.findall(r"<(?:path|rect)[^>]*/>", text):
        a = attrs(tag)
        if "d" in a:
            # Marker: Polygon aus M/L-Punkten, Randlinie in der Füllfarbe rundet die Ecken
            points = [xy(float(x), float(y)) for x, y in re.findall(r"[ML]\s*([\d.]+)\s+([\d.]+)", a["d"])]
            width = float(a.get("stroke-width", 0)) * scale * unit
            d.polygon(points, fill=a["fill"])
            if width:
                d.line(points + [points[0]], fill=a["stroke"], width=round(width), joint="curve")
                for p in points:
                    r = width / 2
                    d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=a["stroke"])
        elif "x" in a:
            x, y, w, h = (float(a[k]) for k in ("x", "y", "width", "height"))
            d.rounded_rectangle([xy(x, y), xy(x + w, y + h)], radius=float(a.get("rx", 0)) * scale * unit, fill=a["fill"])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.resize((SIZE, SIZE), Image.LANCZOS).save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
