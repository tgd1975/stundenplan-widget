#!/usr/bin/env python3
"""Prüft den Ablageort der Daten des Pakets gegen das dokumentierte Ergebnis (GU-5, SI-6, SI-11).

  python3 windows/paket/ablageort_pruefen.py <ordner mit uebernahme.txt> [<weitere Ordner> …]

uebernahme.ps1 misst auf einem Runner, was ein Programm mit der Identität des Pakets von %APPDATA%\\StundenplanWidget sieht und wohin es schreibt;
die letzten Zeilen („ERGEBNIS …“) fassen es zusammen. Die Dokumentation (konzepte/offen/gesamt.md, windows/README.md, windows/paket/README.md,
docs/anleitung/) stützt sich darauf. Weicht ein Wert ab (etwa weil Windows das Paket anders umleitet), scheitert dieser Schritt, damit die Dokumentation
nicht still falsch wird. Ein fehlender Befund ist ebenfalls ein Fehler.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Erwartung je Zeile. Schlüssel = Text vor dem „: “ im ERGEBNIS (ohne das Wort „ERGEBNIS“).
ERWARTET_ZIP = {
    "Programm lief mit Paketidentität": True,
    "das Paket liest Dateien der ZIP unter %APPDATA%": True,
    "liest das DPAPI-Geheimnis der ZIP": True,
    "schreibt in den privaten Speicher": False,
    "schreibt in den echten Ordner": True,
    "verändert die ZIP-Datei": True,
}
ERWARTET_NEU = {
    "ohne Ordner der ZIP schreibt das Paket in den echten Ordner": False,
    "ohne Ordner der ZIP schreibt das Paket in den privaten Speicher": True,
    "nach dem Deinstallieren bleibt die Datei im echten Ordner": False,
    "nach dem Deinstallieren bleibt die Datei im privaten Speicher": False,
    "nach dem Deinstallieren bleibt der Ordner der ZIP mit seinen Dateien": True,
}


def lies_ergebnis(text: str, kennung: str) -> dict[str, bool] | None:
    """Die Werte der Zeile „ERGEBNIS<kennung>: …“, oder None, wenn es sie nicht gibt."""
    for zeile in text.splitlines():
        zeile = zeile.lstrip("﻿").strip()
        m = re.match(rf"^ERGEBNIS{re.escape(kennung)}: (.*)$", zeile)
        if m:
            werte: dict[str, bool] = {}
            for teil in m.group(1).split("; "):
                k = re.match(r"^(.*): (True|False)\b", teil.strip())
                if k:
                    werte[k.group(1).strip()] = k.group(2) == "True"
            return werte
    return None


def pruefe(text: str, name: str = "uebernahme.txt") -> list[str]:
    fehler: list[str] = []
    for kennung, erwartet in ((" ", ERWARTET_ZIP), (" NEUINSTALLATION", ERWARTET_NEU)):
        if kennung == " ":
            werte = lies_ergebnis(text, "")
        else:
            werte = lies_ergebnis(text, kennung)
        if werte is None:
            fehler.append(f"{name}: keine Zeile „ERGEBNIS{kennung.rstrip()}“ (die Messung ist nicht durchgelaufen)")
            continue
        for schluessel, soll in erwartet.items():
            ist = werte.get(schluessel)
            if ist is None:
                fehler.append(f"{name}: „{schluessel}“ fehlt im Ergebnis")
            elif ist != soll:
                fehler.append(f"{name}: „{schluessel}“ ist {ist}, dokumentiert ist {soll}")
    return fehler


def main(argv=None) -> int:
    ordner = [Path(a) for a in (argv if argv is not None else sys.argv[1:])]
    if not ordner:
        print("Aufruf: ablageort_pruefen.py <ordner> [<ordner> …]", file=sys.stderr)
        return 2
    alle: list[str] = []
    for o in ordner:
        datei = o / "uebernahme.txt"
        if not datei.is_file():
            alle.append(f"{datei}: fehlt")
            continue
        alle += pruefe(datei.read_text(encoding="utf-8-sig"), str(datei))
        print(f"{datei}: gelesen")
    for f in alle:
        print(f"::error title=Ablageort der Daten::{f}")
    if alle:
        print("Der Ablageort der Daten weicht von der Dokumentation ab: Dokumentation (gesamt.md, windows/README.md, paket/README.md, docs/anleitung/) "
              "und diese Erwartung gemeinsam anpassen.")
        return 1
    print("Ablageort wie dokumentiert.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
