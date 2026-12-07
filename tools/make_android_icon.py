#!/usr/bin/env python3
"""Adaptives App-Symbol für Android aus docs/gestaltung/app-symbol.svg.

Schreibt android/app/src/main/res/drawable/ic_launcher_foreground.xml (farbig) und
ic_launcher_monochrome.xml (Android 13+: einfarbig, vom System getönt); der Grund ist die Farbe
icon_bg (`tinte`) in values/icon.xml. Die Bildmarke steht mit ihrer Schutzzone – eine Zeilenhöhe
auf jeder Seite (docs/gestaltung/README.md) – ganz in der sicheren Zone des adaptiven Symbols
(Kreis mit 66 dp Durchmesser in 108 dp), so bleibt sie unter jeder Maske des Startbildschirms frei.

Aufruf: python3 tools/make_android_icon.py
"""
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SVG = ROOT / "docs/gestaltung/app-symbol.svg"
OUT = ROOT / "android/app/src/main/res/drawable"

SIZE = 108          # dp, Ebene des adaptiven Symbols
SAFE = 66           # dp, Durchmesser der sicheren Zone


def rect_path(x, y, w, h, r):
    """Abgerundetes Rechteck als Pfad (Uhrzeigersinn)."""
    f = lambda v: f"{v:g}"
    return (f"M{f(x + r)},{f(y)}h{f(w - 2 * r)}a{f(r)},{f(r)} 0,0 1 {f(r)},{f(r)}v{f(h - 2 * r)}"
            f"a{f(r)},{f(r)} 0,0 1 {f(-r)},{f(r)}h{f(-(w - 2 * r))}a{f(r)},{f(r)} 0,0 1 {f(-r)},{f(-r)}"
            f"v{f(-(h - 2 * r))}a{f(r)},{f(r)} 0,0 1 {f(r)},{f(-r)}z")


def main():
    svg = SVG.read_text()
    tinte = re.search(r'<rect width="64" height="64" rx="[\d.]+" fill="(#[0-9a-f]{6})"', svg).group(1)
    marker = re.search(r'<path d="([^"]+)" fill="(#[0-9a-f]{6})" stroke="#[0-9a-f]{6}" stroke-width="([\d.]+)"', svg)
    marker_d, marker_fill, marker_stroke = marker.group(1), marker.group(2), float(marker.group(3))
    rows = [(float(x), float(y), float(w), float(h), float(rx), fill) for x, y, w, h, rx, fill in re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="([\d.]+)" fill="(#[0-9a-f]{6})"/>', svg)]
    assert len(rows) == 6, rows
    marker_d = marker_d.replace(" L", "L").replace(" Z", "Z").replace(" ", ",")
    marker_pts = [tuple(map(float, p.split(","))) for p in re.findall(r"[ML]([\d.]+,[\d.]+)", marker_d)]

    # Umriss der Bildmarke (Marker samt Strich, Zeilen) und Schutzzone = eine Zeilenhöhe
    xs = [p[0] for p in marker_pts] + [x for x, *_ in rows] + [x + w for x, _, w, *_ in rows]
    ys = [p[1] for p in marker_pts] + [y for _, y, *_ in rows] + [y + h for _, y, _, h, *_ in rows]
    pad = marker_stroke / 2
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    zone = rows[0][3]
    w, h = x1 - x0 + 2 * zone, y1 - y0 + 2 * zone
    scale = math.floor(SAFE / math.hypot(w, h) * 1000) / 1000
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    group = (f'    <group android:pivotX="{cx:g}" android:pivotY="{cy:g}" android:scaleX="{scale:g}" '
             f'android:scaleY="{scale:g}" android:translateX="{SIZE / 2 - cx:g}" android:translateY="{SIZE / 2 - cy:g}">')
    head = ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<!-- Erzeugt von tools/make_android_icon.py aus docs/gestaltung/app-symbol.svg – nicht von Hand ändern. -->\n'
            f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="{SIZE}dp" '
            f'android:height="{SIZE}dp" android:viewportWidth="{SIZE}" android:viewportHeight="{SIZE}">')
    stroke = (f'android:strokeWidth="{marker_stroke:g}" android:strokeLineJoin="round"')

    color = [head, group,
             f'        <path android:fillColor="{marker_fill.upper()}" android:strokeColor="{marker_fill.upper()}" {stroke} '
             f'android:pathData="{marker_d}" />']
    for x, y, rw, rh, rx, fill in rows:
        color.append(f'        <path android:fillColor="{fill.upper()}" android:pathData="{rect_path(x, y, rw, rh, rx)}" />')
    color += ["    </group>", "</vector>", ""]

    # Einfarbig: der Marker als Fläche, die mittlere Zeile ausgespart (wie bildmarke-weiss.svg)
    middle = [r for r in rows if r[5] == tinte]
    others = [r for r in rows if r[5] != tinte]
    holes = "".join(rect_path(x, y, rw, rh, rx) for x, y, rw, rh, rx, _ in middle)
    mono = [head, group,
            f'        <path android:strokeColor="#FFFFFF" {stroke} android:pathData="{marker_d}" />',
            f'        <path android:fillColor="#FFFFFF" android:fillType="evenOdd" android:pathData="{marker_d}{holes}" />']
    for x, y, rw, rh, rx, _ in others:
        mono.append(f'        <path android:fillColor="#FFFFFF" android:pathData="{rect_path(x, y, rw, rh, rx)}" />')
    mono += ["    </group>", "</vector>", ""]

    (OUT / "ic_launcher_foreground.xml").write_text("\n".join(color))
    (OUT / "ic_launcher_monochrome.xml").write_text("\n".join(mono))
    print(f"Maßstab {scale} dp je Einheit, Bildmarke {(x1 - x0) * scale:.1f} × {(y1 - y0) * scale:.1f} dp, "
          f"Schutzzone {zone * scale:.1f} dp, Grund {tinte}")


if __name__ == "__main__":
    main()
