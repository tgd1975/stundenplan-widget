#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow==11.3.0"]
# ///
"""Erzeugt das App-Symbol für iOS (ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png).

Zeichnet noch das alte Motiv (android/…/drawable/ic_launcher_foreground.xml auf #1A73E8), nicht das
aktuelle Android-Symbol; die Umstellung gehört zu TD-20. Ohne Transparenz (iOS rundet die Ecken selbst). Entwickler-Werkzeug; das PNG liegt im Repo.
Start: uv run tools/make_ios_icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "ios" / "App" / "Assets.xcassets" / "AppIcon.appiconset" / "icon-1024.png"
VIEW = 108          # Android-Vektor: 108 × 108
SIZE = 1024
SS = 4              # Überabtastung für weiche Kanten
# Das Android-Motiv füllt nur die sichere Zone (72 von 108); auf iOS etwas größer zeichnen.
ZOOM = 1.3


def main() -> None:
    big = SIZE * SS
    im = Image.new("RGB", (big, big), "#1A73E8")
    d = ImageDraw.Draw(im)

    def xy(x: float, y: float) -> tuple[float, float]:
        c = VIEW / 2
        return ((c + (x - c) * ZOOM) / VIEW * big, (c + (y - c) * ZOOM) / VIEW * big)

    def rect(x0, y0, x1, y1, r, fill, corners=(True, True, True, True)):
        a, b = xy(x0, y0), xy(x1, y1)
        d.rounded_rectangle([a, b], radius=r / VIEW * big * ZOOM, fill=fill, corners=corners)

    rect(28, 36, 80, 48, 6, "#0E52BE", corners=(True, True, False, False))     # Kopf des Kalenderblatts
    rect(28, 48, 80, 74, 6, "#FFFFFF", corners=(False, False, True, True))     # Blatt
    rect(38, 30, 46, 42, 2, "#EBF0FA")                                         # Ringe
    rect(62, 30, 70, 42, 2, "#EBF0FA")
    rect(33, 53, 73, 57, 2, "#1A73E8")                                         # Zeilen (Stunden)
    rect(33, 60, 63, 64, 2, "#FFB45A")
    rect(33, 67, 73, 71, 2, "#1A73E8")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.resize((SIZE, SIZE), Image.LANCZOS).save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
