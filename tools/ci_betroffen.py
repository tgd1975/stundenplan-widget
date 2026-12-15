#!/usr/bin/env python3
"""Welche Bereiche ein Pull Request betrifft – damit die CI nur laufen lässt, was nötig ist.

Regeln (Konzept: konzepte/erledigt/ci-sparsam.md):

- Verglichen wird der ganze Pull Request (Basis gegen Kopf), nicht nur der letzte Push.
- Eine Datei, die in keiner Zeile steht, betrifft alle Bereiche.
- Steht sie in einer Zeile und in „keiner“, gilt der genauere (längere) Eintrag: `docs/feste/` löst
  nichts aus, obwohl `docs/` die Dokumentation betrifft.
- Release-Lauf, Start von Hand oder fehlgeschlagener Vergleich: alle Bereiche.

Dazu je nach Lauf (Konzept: konzepte/erledigt/release-branch.md):

- Pull Request auf main: ohne die Apple-Jobs (iPhone, Mac); „swift“ (Kern und Mac unter Linux) läuft.
- Merge auf main: die Apple-Jobs, für die Dateien dieses Merges; dazu (in ci.yml) immer die Jobs mit
  Abdeckungsmessung – ihre Zahlen sind der Vergleichswert der Ratsche.
- Pull Request auf release: nur von main (sonst Abbruch), dann alle Bereiche.

Die Tabelle ist getrennt von ARTEFAKTE in versionen.py: Dort zählt, was ins Paket geht (Tests
nicht), hier, was einen Test nötig macht (Tests schon). Deshalb steht in jeder Zeile auch, was die
Tests und der Bau des Bereichs lesen (Testdaten, `tokens.json`, `LICENSE`, der Mock). Dieselbe Tabelle
steht in docs/entwicklung/releases.md („Was im Pull Request läuft“); tools/test_ci_betroffen.py
vergleicht beide.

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
    # Die Tests lesen die Testfälle (gemeinsam/) und die Farben (docs/gestaltung/tokens.json) mit; tools/gemeinsam.py
    # läuft in diesem Job.
    "linux": ["linux/", "assets/decor/", "tools/mock_untis.py", "tools/gemeinsam.py",
              "tools/gemeinsam_texte.py", "LICENSE", *GEMEINSAM],
    # Die Tests lesen die Testfälle (gemeinsam/), die Farben (docs/gestaltung/tokens.json, Linkfarbe der Info), LICENSE
    # und VORAB (tools/versionen.py) mit.
    "windows": ["windows/", "assets/decor/", "tools/mock_untis.py",
                "tools/versionen.py", "LICENSE", *GEMEINSAM],
    # Build und Emulator; die Tests lesen tokens.json, der Bau LICENSE (Info) und die Schmuckbilder (Gradle kopiert
    # sie aus assets/decor/) mit.
    "android": ["android/", "assets/decor/", "tools/mock_untis.py", "tools/android_bilder.sh", "LICENSE", *GEMEINSAM,
                "tools/versionen.py"],   # der Bau rechnet versionCode und versionName damit
    # Die Kern-Tests lesen die Testfälle (gemeinsam/) und LICENSE mit.
    "ios": ["ios/", "assets/decor/", "tools/mock_untis.py", "LICENSE", *GEMEINSAM],
    # Der Mac übersetzt die Quelltexte des Datenkerns mit.
    "mac": ["mac/", "ios/Core/", "assets/decor/", "tools/mock_untis.py", "LICENSE",
            "ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png", *GEMEINSAM],   # App-Symbol
    # Kern und Mac ohne Schlüsselbund und Oberfläche unter Linux; läuft im Pull Request (iPhone und Mac erst nach dem Merge).
    "swift": ["ios/Core/", "mac/", "assets/decor/", "tools/mock_untis.py", "LICENSE",
              *GEMEINSAM],
    # Die Website-Tests lesen README.md und die Vorlage für geprüfte Geräte mit.
    "docs": ["docs/", "mkdocs.yml", "README.md", ".github/ISSUE_TEMPLATE/geraet.yml", "tools/test_website.py",
             "tools/versionen.py",    # die Website nutzt die Versionsrechnung
             "tools/website_bilder.py", "tools/test_website_bilder.py", "tools/muster_bild.py"],
}
ALLE = [".github/workflows/", "tools/ci_betroffen.py", "tools/ci/"]   # tools/ci/: Schritte der Workflows
# Laufen auf macOS: nicht im Pull Request auf main, sondern erst nach dem Merge und im Release.
APPLE = ("ios", "mac")
# Außerdem keiner: *.md im Wurzelverzeichnis (ohne README.md).
KEINER = [".github/ISSUE_TEMPLATE/", ".gitignore", "tools/test_versionen.py",
          "tools/test_ci_betroffen.py", "tools/test_gemeinsam.py", "tools/test_gemeinsam_texte.py", "tools/test_ci_skripte.py", "tools/test_pr_warten.py", "tools/test_mac_signieren.py", "tools/test_store_einreichen.py", "tools/make_decor.py",
          "tools/make_ios_icon.py", "tools/make_logo.py",
          "konzepte/",  # nur im Repo, nicht auf der Website
          "docs/feste/",  # Fest-Konzepte: nur im Repo (mkdocs.yml: exclude_docs), bauen die Website nicht
          "probe/",  # Proben: nur der eigene Workflow (windows-probe.yml) prüft sie
          ".claude/", "tools/pr_warten.py"]  # Skills, Agents und Werkzeug der Chats


def passt(datei: str, muster: list[str]) -> bool:
    return any(datei.startswith(m) if m.endswith("/") else datei == m for m in muster)


def bereiche_fuer(datei: str) -> list[str]:
    """Die Bereiche, die eine geänderte Datei betrifft."""
    if passt(datei, ALLE):
        return list(TABELLE)
    treffer = [b for b, muster in TABELLE.items() if passt(datei, muster)]
    if treffer:
        # Ein genauerer Eintrag in „keiner“ gewinnt (docs/feste/ gegen docs/).
        laenge = max(len(m) for muster in TABELLE.values() for m in muster if passt(datei, [m]))
        if any(len(m) > laenge for m in KEINER if passt(datei, [m])):
            return []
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
                "Nach dem Merge laufen die Apple-Jobs und, für die Abdeckung, Linux, Windows, Android und Swift (Linux); alles andere ist im Pull Request geprüft.")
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
