#!/usr/bin/env python3
"""Hilfe für den Emulator-Lauf „Sperrbildschirm“ (tools/ci/android_sperrbildschirm.sh, GU-10, SB-3).

Der Lauf öffnet am Emulator mit Android 16 QPR2 die Auswahl „Lock screen widgets“ und liest ihre Oberfläche mit
`uiautomator dump`. Dieses Skript wertet die Abzüge aus; was welches Widget sein soll, steht nicht hier, sondern im
Quelltext der App: gesperrt ist, wer eine Datei in `res/xml-v36/` hat (SBE-5).

  erwartung RES MANIFEST            JSON {"erlaubt": [...], "gesperrt": [...]} mit den Namen, wie die Auswahl sie zeigt
  suche ABZUG TEXT [--enthaelt]     „x y“ der Mitte des Knotens mit diesem Text (oder Beschreibung); Exit 1, wenn es ihn nicht gibt
  texte ABZUG                       alle Texte und Beschreibungen, einer je Zeile
  pruefen RES MANIFEST ABZUG...     Exit 0 nur, wenn die Auswahl genau die erlaubten Widgets der App zeigt und keines der gesperrten
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID = "{http://schemas.android.com/apk/res/android}"
APP = "Stundenplan"  # Name der App in der Auswahl (android:label der Anwendung)


def namen(res: Path) -> dict[str, str]:
    """`@string/<name>` -> Text aus res/values/texte.xml."""
    wurzel = ET.parse(res / "values" / "texte.xml").getroot()
    return {s.get("name"): (s.text or "") for s in wurzel.iter("string")}


def widgets(res: Path, manifest: Path) -> list[tuple[str, str, bool]]:
    """(Klasse, Name in der Auswahl, am Sperrbildschirm gesperrt) je Widget der App, nach der Quelle.

    Gesperrt heißt: Es gibt `res/xml-v36/<info>.xml`, und diese Datei nennt die Kategorie 8 (`not_keyguard`)."""
    texte = namen(res)
    ergebnis = []
    for r in ET.parse(manifest).getroot().iter("receiver"):
        meta = r.find("meta-data")
        if meta is None or meta.get(ANDROID + "name") != "android.appwidget.provider":
            continue
        info = meta.get(ANDROID + "resource").removeprefix("@xml/")
        label = texte[r.get(ANDROID + "label").removeprefix("@string/")]
        datei = res / "xml-v36" / f"{info}.xml"
        gesperrt = False
        if datei.is_file():
            wert = ET.parse(datei).getroot().get(ANDROID + "widgetCategory", "")
            kategorien = int(wert) if wert.isdigit() else sum({"home_screen": 1, "keyguard": 2, "searchbox": 4, "not_keyguard": 8}[t] for t in wert.split("|") if t)
            gesperrt = bool(kategorien & 8)
        ergebnis.append((r.get(ANDROID + "name").lstrip("."), label, gesperrt))
    return ergebnis


def erwartung(res: Path, manifest: Path) -> dict[str, list[str]]:
    alle = widgets(res, manifest)
    return {"erlaubt": [n for _, n, g in alle if not g], "gesperrt": [n for _, n, g in alle if g]}


def knoten(abzug: str) -> list[dict]:
    wurzel = ET.fromstring(abzug)
    return [{"text": k.get("text", ""), "beschreibung": k.get("content-desc", ""), "bounds": k.get("bounds", "")} for k in wurzel.iter("node")]


def texte(abzug: str) -> list[str]:
    """Texte und Beschreibungen in der Reihenfolge des Abzugs (leere und doppelte unmittelbar hintereinander fallen weg)."""
    ergebnis: list[str] = []
    for k in knoten(abzug):
        for t in (k["text"], k["beschreibung"]):
            if t and (not ergebnis or ergebnis[-1] != t):
                ergebnis.append(t)
    return ergebnis


def mitte(bounds: str) -> tuple[int, int]:
    x1, y1, x2, y2 = (int(z) for z in re.findall(r"\d+", bounds))
    return (x1 + x2) // 2, (y1 + y2) // 2


def suche(abzug: str, text: str, enthaelt: bool = False) -> tuple[int, int] | None:
    for k in knoten(abzug):
        for t in (k["text"], k["beschreibung"]):
            if t == text or (enthaelt and text in t):
                return mitte(k["bounds"])
    return None


def pruefen(abzuege: list[str], erlaubt: list[str], gesperrt: list[str]) -> list[str]:
    """Fehler, die die Auswahl der App gegenüber der Erwartung zeigt (leer = alles gut)."""
    fehler = []
    alle: list[str] = []
    gruppe = None
    for a in abzuege:
        t = texte(a)
        alle += t
        for i, wert in enumerate(t[:-1]):
            m = re.fullmatch(r"(\d+) widgets?", t[i + 1])
            if wert == APP and m:
                gruppe = int(m.group(1))
    if gruppe is None:
        fehler.append(f"die Gruppe „{APP}“ steht nicht in der Auswahl")
    elif gruppe != len(erlaubt):
        fehler.append(f"die Auswahl bietet {gruppe} Widgets der App, erwartet {len(erlaubt)} ({', '.join(erlaubt)})")
    for n in erlaubt:
        if n not in alle:
            fehler.append(f"erlaubtes Widget „{n}“ fehlt in der Auswahl")
    for n in gesperrt:
        if n in alle:
            fehler.append(f"gesperrtes Widget „{n}“ steht in der Auswahl")
    return fehler


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="befehl", required=True)
    e = sub.add_parser("erwartung")
    e.add_argument("res", type=Path)
    e.add_argument("manifest", type=Path)
    s = sub.add_parser("suche")
    s.add_argument("abzug", type=Path)
    s.add_argument("text")
    s.add_argument("--enthaelt", action="store_true")
    t = sub.add_parser("texte")
    t.add_argument("abzug", type=Path)
    c = sub.add_parser("pruefen")
    c.add_argument("res", type=Path)
    c.add_argument("manifest", type=Path)
    c.add_argument("abzuege", type=Path, nargs="+")
    a = p.parse_args(argv)
    if a.befehl == "erwartung":
        print(json.dumps(erwartung(a.res, a.manifest), ensure_ascii=False))
    elif a.befehl == "suche":
        punkt = suche(a.abzug.read_text(encoding="utf-8"), a.text, a.enthaelt)
        if punkt is None:
            return 1
        print(*punkt)
    elif a.befehl == "texte":
        print("\n".join(texte(a.abzug.read_text(encoding="utf-8"))))
    else:
        soll = erwartung(a.res, a.manifest)
        fehler = pruefen([f.read_text(encoding="utf-8") for f in a.abzuege], soll["erlaubt"], soll["gesperrt"])
        for f in fehler:
            print(f"FEHLER: {f}")
        if not fehler:
            print(f"in Ordnung: {len(soll['erlaubt'])} Widgets der App in der Auswahl ({', '.join(soll['erlaubt'])}), "
                  f"nicht dabei: {', '.join(soll['gesperrt'])}")
        return 1 if fehler else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
