#!/usr/bin/env python3
"""Welche Bereiche ein Pull Request betrifft – damit die CI nur laufen lässt, was nötig ist.

Regeln (Konzept: docs/entwicklung/ci-sparsam.md):

- Verglichen wird der ganze Pull Request (Basis gegen Kopf), nicht nur der letzte Push.
- Eine Datei, die in keiner Zeile steht, betrifft alle Bereiche.
- Kein Pull Request (Release-Lauf, Start von Hand) oder fehlgeschlagener Vergleich: alle Bereiche.

Die Tabelle ist getrennt von ARTEFAKTE in versionen.py: Dort zählt, was ins Paket geht (Tests
nicht), hier, was einen Test nötig macht (Tests schon).

Aufruf:
  python3 tools/ci_betroffen.py [--basis REF --kopf REF] [--github]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

# Ein Eintrag mit „/“ am Ende ist ein Verzeichnis, sonst genau diese Datei.
TABELLE = {
    "linux": ["linux/", "assets/decor/", "tools/mock_untis.py", "LICENSE"],
    "windows": ["windows/", "assets/decor/", "tools/mock_untis.py", "LICENSE"],
    "android": ["android/", "tools/mock_untis.py", "tools/android_bilder.sh"],  # Build und Emulator
    # Die Kern-Tests lesen die Testdaten von Android mit.
    "ios": ["ios/", "assets/decor/", "android/app/src/test/resources/", "tools/mock_untis.py"],
    # Der Mac übersetzt die Quelltexte des Datenkerns mit.
    "mac": ["mac/", "ios/Core/", "assets/decor/", "android/app/src/test/resources/", "tools/mock_untis.py", "LICENSE",
            "ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png"],   # App-Symbol
    "docs": ["docs/", "mkdocs.yml", "tools/test_website.py"],
}
ALLE = [".github/workflows/", "tools/ci_betroffen.py"]
# Außerdem keiner: *.md im Wurzelverzeichnis.
KEINER = [".github/ISSUE_TEMPLATE/", ".gitignore", "tools/versionen.py", "tools/test_versionen.py",
          "tools/test_ci_betroffen.py", "tools/make_decor.py",
          "tools/make_ios_icon.py", "tools/make_logo.py",
          "konzepte/"]  # nur im Repo, nicht auf der Website


def passt(datei: str, muster: list[str]) -> bool:
    return any(datei.startswith(m) if m.endswith("/") else datei == m for m in muster)


def bereiche_fuer(datei: str) -> list[str]:
    """Die Bereiche, die eine geänderte Datei betrifft."""
    if passt(datei, ALLE):
        return list(TABELLE)
    treffer = [b for b, muster in TABELLE.items() if passt(datei, muster)]
    if treffer:
        return treffer
    if passt(datei, KEINER) or ("/" not in datei and datei.endswith(".md")):
        return []
    return list(TABELLE)  # unbekannt: lieber alles prüfen


def geaenderte_dateien(basis: str, kopf: str) -> list[str]:
    # --no-renames: beim Verschieben zählt auch der alte Ort.
    roh = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", f"{basis}...{kopf}"],
                         check=True, capture_output=True).stdout
    return [d for d in roh.decode("utf-8", "replace").split("\0") if d]


def betroffen(basis: str | None, kopf: str | None) -> dict[str, str | None]:
    """Pro Bereich der Grund, warum er betroffen ist, oder None."""
    if not basis or not kopf:
        return dict.fromkeys(TABELLE, "kein Pull Request")
    try:
        dateien = geaenderte_dateien(basis, kopf)
    except (OSError, subprocess.CalledProcessError) as e:
        meldung = getattr(e, "stderr", None)
        print(f"Vergleich fehlgeschlagen: {meldung.decode(errors='replace').strip() if meldung else e}",
              file=sys.stderr)
        return dict.fromkeys(TABELLE, "Vergleich fehlgeschlagen")
    gruende: dict[str, list[str]] = {b: [] for b in TABELLE}
    for datei in dateien:
        for b in bereiche_fuer(datei):
            gruende[b].append(datei)
    return {b: (f"`{d[0]}`" + (f" und {len(d) - 1} weitere" if len(d) > 1 else "")) if d else None
            for b, d in gruende.items()}


def tabelle(ergebnis: dict[str, str | None]) -> str:
    zeilen = ["| Bereich | betroffen | wegen |", "|---|---|---|"]
    zeilen += [f"| {b} | {'ja' if grund else 'nein'} | {grund or '–'} |" for b, grund in ergebnis.items()]
    return "\n".join(zeilen) + "\n"


def ausgeben(pfad_var: str, inhalt: str):
    pfad = os.environ.get(pfad_var)
    if pfad:
        with open(pfad, "a", encoding="utf-8") as f:
            f.write(inhalt)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--basis", help="Stand von main, auf dem der PR aufsetzt")
    p.add_argument("--kopf", help="letzter Commit des PR")
    p.add_argument("--github", action="store_true", help="GITHUB_OUTPUT und Zusammenfassung schreiben")
    args = p.parse_args(argv)
    ergebnis = betroffen(args.basis, args.kopf)
    bericht = "## Betroffene Bereiche\n\n" + tabelle(ergebnis)
    print(bericht)
    if args.github:
        ausgeben("GITHUB_OUTPUT", "".join(f"{b}={'true' if g else 'false'}\n" for b, g in ergebnis.items()))
        ausgeben("GITHUB_STEP_SUMMARY", bericht)
    return 0


if __name__ == "__main__":
    sys.exit(main())
