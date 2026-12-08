#!/usr/bin/env python3
"""Wertet die Ausgabe von `adb shell am instrument -r -w …` aus (Geräte-Tests im Emulator).

`am instrument` endet auch dann mit Exit-Code 0, wenn Tests scheitern, die App abstürzt oder gar
nichts läuft. Deshalb entscheidet allein diese Auswertung, ob der Job grün ist. Grün nur, wenn

- der Lauf zu Ende ging (`INSTRUMENTATION_CODE: -1`, Schlusszeile „OK (…)“, kein Absturz),
- jeder angekündigte Test ein Ergebnis hat,
- keiner gescheitert ist und
- mindestens einer bestanden hat (übersprungene zählen nicht).

Aufruf: python3 tools/ci/instrument_pruefen.py AUSGABE.txt [--bericht ORDNER]
Mit --bericht entsteht ORDNER/TEST-geraet.xml (JUnit-Format). Exit-Code 0 grün, 1 rot, 2 ohne Ausgabe.
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Statuscodes von AndroidJUnitRunner; 1 meldet den Beginn eines Tests.
ENDE = {0: "bestanden", -1: "gescheitert", -2: "gescheitert", -3: "übersprungen", -4: "übersprungen"}
ZEILE = re.compile(r"^INSTRUMENTATION_(STATUS|RESULT|STATUS_CODE|CODE|FAILED|ABORTED)\b:? ?(.*)$")


def lesen(text: str) -> dict:
    """Zerlegt die Rohausgabe. Werte dürfen über mehrere Zeilen gehen (Stacktraces)."""
    lauf = {"angekuendigt": None, "tests": [], "ergebnis": {}, "code": None, "abbruch": []}
    status: dict[str, str] = {}
    offen: tuple[dict[str, str], str] | None = None    # wohin Folgezeilen gehören
    for zeile in text.replace("\r", "").split("\n"):
        m = ZEILE.match(zeile)
        if not m:
            if "INSTRUMENTATION_FAILED" in zeile:
                lauf["abbruch"].append(zeile.strip())
            elif offen:
                offen[0][offen[1]] += "\n" + zeile
            continue
        art, rest = m.groups()
        offen = None
        if art in ("STATUS", "RESULT"):
            name, _, wert = rest.partition("=")
            ziel = status if art == "STATUS" else lauf["ergebnis"]
            ziel[name] = wert
            offen = (ziel, name)
        elif art == "STATUS_CODE":
            code = int(rest)
            if "numtests" in status:
                lauf["angekuendigt"] = int(status["numtests"])
            if "Error" in status:
                lauf["abbruch"].append(status["Error"].strip())
            if code in ENDE:
                lauf["tests"].append({"klasse": status.get("class", "?"), "name": status.get("test", "?"),
                                      "ausgang": ENDE[code], "stack": status.get("stack", "").strip()})
            status = {}
        elif art == "CODE":
            lauf["code"] = int(rest)
        else:
            lauf["abbruch"].append(zeile.strip())
    return lauf


def maengel(lauf: dict) -> list[str]:
    """Warum der Lauf nicht grün ist; leer heißt grün."""
    gruende = list(lauf["abbruch"])
    kurz = lauf["ergebnis"].get("shortMsg", "").strip()
    schluss = lauf["ergebnis"].get("stream", "")
    if kurz:
        gruende.append(f"Absturz: {kurz}")
    if lauf["code"] != -1:
        gruende.append(f"Lauf nicht zu Ende (INSTRUMENTATION_CODE: {lauf['code']})")
    if "FAILURES!!!" in schluss:
        gruende.append("Schlussmeldung: FAILURES!!!")
    elif not re.search(r"^OK \(\d+ tests?\)", schluss, re.M):
        gruende.append("Schlussmeldung „OK (…)“ fehlt")
    gescheitert = sum(t["ausgang"] == "gescheitert" for t in lauf["tests"])
    if gescheitert:
        gruende.append(f"{gescheitert} gescheitert")
    if lauf["angekuendigt"] is not None and lauf["angekuendigt"] != len(lauf["tests"]):
        gruende.append(f"{len(lauf['tests'])} von {lauf['angekuendigt']} Tests mit Ergebnis")
    if not any(t["ausgang"] == "bestanden" for t in lauf["tests"]):
        gruende.append("kein Test ausgeführt")
    return gruende


def junit(lauf: dict, gruende: list[str]) -> ET.ElementTree:
    zahl = lambda a: str(sum(t["ausgang"] == a for t in lauf["tests"]))
    suite = ET.Element("testsuite", name="Geräte-Tests", tests=str(len(lauf["tests"])),
                       failures=zahl("gescheitert"), skipped=zahl("übersprungen"), errors="0" if not gruende else "1")
    for t in lauf["tests"]:
        fall = ET.SubElement(suite, "testcase", classname=t["klasse"], name=t["name"])
        if t["ausgang"] == "gescheitert":
            ET.SubElement(fall, "failure").text = _xml(t["stack"])
        elif t["ausgang"] == "übersprungen":
            ET.SubElement(fall, "skipped")
    if gruende:
        ET.SubElement(suite, "system-err").text = _xml("\n".join(gruende))
    return ET.ElementTree(suite)


def _xml(text: str) -> str:
    """Ohne Steuerzeichen, die XML 1.0 nicht kennt."""
    return re.sub(r"[^\t\n\r\x20-퟿-�\U00010000-\U0010ffff]", "?", text)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ausgabe", help="Rohausgabe von am instrument -r -w")
    p.add_argument("--bericht", help="Ordner für TEST-geraet.xml")
    args = p.parse_args(argv)
    try:
        text = Path(args.ausgabe).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"::error title=Geräte-Tests::keine Ausgabe ({e.strerror})")
        return 2
    lauf = lesen(text)
    gruende = maengel(lauf)
    if args.bericht:
        ordner = Path(args.bericht)
        ordner.mkdir(parents=True, exist_ok=True)
        junit(lauf, gruende).write(ordner / "TEST-geraet.xml", encoding="utf-8", xml_declaration=True)
    print("===== Geräte-Tests =====")
    for t in lauf["tests"]:
        print(f"{t['ausgang']:<13}{t['klasse'].rsplit('.', 1)[-1]}.{t['name']}")
    for t in lauf["tests"]:
        if t["ausgang"] == "gescheitert":
            print(f"\n--- {t['klasse']}.{t['name']}\n{t['stack']}")
    anzahl = {a: sum(t["ausgang"] == a for t in lauf["tests"]) for a in ("bestanden", "übersprungen", "gescheitert")}
    print(f"\n{len(lauf['tests'])} Tests: " + ", ".join(f"{n} {a}" for a, n in anzahl.items()))
    for grund in gruende:
        print(f"::error title=Geräte-Tests::{grund.splitlines()[0]}")
    return 1 if gruende else 0


if __name__ == "__main__":
    sys.exit(main())
