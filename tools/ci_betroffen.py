#!/usr/bin/env python3
"""Welche Bereiche ein Pull Request betrifft – damit die CI nur laufen lässt, was nötig ist.

Regeln (Konzept: docs/entwicklung/ci-sparsam.md):

- Verglichen wird der ganze Pull Request (Basis gegen Kopf), nicht nur der letzte Push.
- Eine Datei, die in keiner Zeile steht, betrifft alle Bereiche.
- Release-Lauf, Start von Hand oder fehlgeschlagener Vergleich: alle Bereiche.

Dazu je nach Lauf (Konzept: docs/entwicklung/release-branch.md):

- Pull Request auf main: ohne die Apple-Jobs.
- Merge auf main: nur die Apple-Jobs, für die Dateien dieses Merges.
- Pull Request auf release: nur von main (sonst Abbruch), dann alle Bereiche.

Die Tabelle ist getrennt von ARTEFAKTE in versionen.py: Dort zählt, was ins Paket geht (Tests
nicht), hier, was einen Test nötig macht (Tests schon).

Aufruf:
  python3 tools/ci_betroffen.py [--basis REF --kopf REF] [--github]
                                [--ereignis NAME --ziel BRANCH --quelle BRANCH]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

# Ein Eintrag mit „/“ am Ende ist ein Verzeichnis, sonst genau diese Datei.
# gemeinsam/ (Testfälle, fiktive Daten, später die Texte) und die Gestaltungswerte docs/gestaltung/tokens.json lesen
# die Tests aller Plattformen; tools/gemeinsam.py erzeugt sie und läuft im Linux-Job.
GEMEINSAM = ["gemeinsam/", "docs/gestaltung/tokens.json"]
TABELLE = {
    "linux": ["linux/", "assets/decor/", "tools/mock_untis.py", "tools/gemeinsam.py", "LICENSE", *GEMEINSAM],
    # Die Tests lesen noch die Testfälle der Diagnose (android/app/src/test/resources/diagnose/) von Android mit,
    # bis sie auf gemeinsam/faelle/ umgestellt sind.
    "windows": ["windows/", "assets/decor/", "android/app/src/test/resources/", "tools/mock_untis.py", "LICENSE",
                *GEMEINSAM],
    "android": ["android/", "tools/mock_untis.py", "tools/android_bilder.sh", *GEMEINSAM],  # Build und Emulator
    # Die Kern-Tests lesen die Testdaten von Android mit (Übergang, bis sie auf gemeinsam/faelle/ umgestellt sind).
    "ios": ["ios/", "assets/decor/", "android/app/src/test/resources/", "tools/mock_untis.py", *GEMEINSAM],
    # Der Mac übersetzt die Quelltexte des Datenkerns mit.
    "mac": ["mac/", "ios/Core/", "assets/decor/", "android/app/src/test/resources/", "tools/mock_untis.py", "LICENSE",
            "ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png", *GEMEINSAM],   # App-Symbol
    "docs": ["docs/", "mkdocs.yml", "tools/test_website.py",
             "tools/versionen.py",    # die Website nutzt die Versionsrechnung
             "tools/website_bilder.py"],
}
ALLE = [".github/workflows/", "tools/ci_betroffen.py"]
# Laufen auf macOS: nicht im Pull Request auf main, sondern erst nach dem Merge und im Release.
APPLE = ("ios", "mac")
# Außerdem keiner: *.md im Wurzelverzeichnis.
KEINER = [".github/ISSUE_TEMPLATE/", ".gitignore", "tools/test_versionen.py",
          "tools/test_ci_betroffen.py", "tools/make_decor.py",
          "tools/make_ios_icon.py", "tools/make_logo.py",
          "konzepte/",  # nur im Repo, nicht auf der Website
          ".claude/", "tools/pr_warten.py"]  # Skills, Agents und Werkzeug der Chats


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


def fuer_lauf(ereignis: str, ziel: str, basis: str | None, kopf: str | None) -> tuple[dict[str, str | None], str]:
    """Die Bereiche, deren Jobs in diesem Lauf starten, und ein Hinweis, wenn der Lauf einschränkt.

    ereignis: github.event_name; ziel: Ziel-Branch des Pull Requests bzw. gepushter Branch.
    """
    if ereignis == "pull_request" and ziel == "release":
        return dict.fromkeys(TABELLE, "Pull Request auf release"), ""
    if ereignis == "pull_request":
        ergebnis = betroffen(basis, kopf)
        spaeter = [b for b in APPLE if ergebnis[b]]
        hinweis = (f"{', '.join(spaeter)}: betroffen, läuft aber erst nach dem Merge auf main und im Release."
                   if spaeter else "")
        return ergebnis | dict.fromkeys(APPLE), hinweis
    if ereignis == "push" and ziel == "main":
        ergebnis = betroffen(basis, kopf)
        return ({b: g if b in APPLE else None for b, g in ergebnis.items()},
                "Nach dem Merge laufen nur die Apple-Jobs; alles andere ist im Pull Request geprüft.")
    if not ereignis:   # Aufruf von Hand auf dem eigenen Rechner: nur die Tabelle
        return betroffen(basis, kopf), ""
    return dict.fromkeys(TABELLE, "Release oder Start von Hand"), ""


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
    p.add_argument("--ereignis", default="", help="github.event_name")
    p.add_argument("--ziel", default="", help="Ziel-Branch des PR bzw. gepushter Branch")
    p.add_argument("--quelle", default="", help="Branch des PR; leer bei einem PR aus einem Fork")
    args = p.parse_args(argv)
    if args.ereignis == "pull_request" and args.ziel == "release" and args.quelle != "main":
        meldung = "Quelle ist main: Ein Release entsteht nur aus einem Pull Request von main nach release."
        print(f"::error title=Quelle ist main::{meldung}" if args.github else meldung)
        return 1
    ergebnis, hinweis = fuer_lauf(args.ereignis, args.ziel, args.basis, args.kopf)
    bericht = "## Betroffene Bereiche\n\n" + tabelle(ergebnis) + (f"\n{hinweis}\n" if hinweis else "")
    print(bericht)
    if args.github:
        ausgeben("GITHUB_OUTPUT", "".join(f"{b}={'true' if g else 'false'}\n" for b, g in ergebnis.items()))
        ausgeben("GITHUB_STEP_SUMMARY", bericht)
    return 0


if __name__ == "__main__":
    sys.exit(main())
