#!/usr/bin/env python3
"""Android-Lint auswerten: schwere Funde melden und die CI scheitern lassen.

Gradle läuft mit `abortOnError = false`, der Lauf selbst scheitert also nie an Funden. Hier zählt,
was die Prüfung ernst nimmt: Fatal und Error sowie die Funde, die eine App auf älteren Android-Versionen
abstürzen lassen (NewApi, InlinedApi, UnspecifiedRegisterReceiverFlag). Alles andere wird nur gezählt.

  python3 tools/ci/lint_pruefen.py android/app/build/reports/lint-results-release.xml

Rückgabe: 0 ohne schwere Funde, 1 mit schweren Funden, 2 ohne lesbaren Bericht.
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET

SCHWER = ("Fatal", "Error")
IMMER = ("NewApi", "InlinedApi", "UnspecifiedRegisterReceiverFlag")


def ist_schwer(issue: ET.Element) -> bool:
    return issue.get("severity") in SCHWER or issue.get("id") in IMMER


def ort(issue: ET.Element) -> str:
    loc = issue.find("location")
    if loc is None:
        return ""
    return f'{loc.get("file", "").split("/src/")[-1]}:{loc.get("line", "")}'


def auswerten(pfad: str) -> tuple[int, list[str]]:
    """(Anzahl aller Funde, Meldungen für die schweren)."""
    funde = ET.parse(pfad).getroot().findall("issue")
    meldungen = [f'::error title=Lint {i.get("id")}::{ort(i)} {i.get("message")}' for i in funde if ist_schwer(i)]
    return len(funde), meldungen


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        gesamt, schwer = auswerten(argv[0])
    except (OSError, ET.ParseError) as e:
        print(f"::error title=Lint::Kein lesbarer Bericht ({argv[0]}): {e}")
        return 2
    for m in schwer:
        print(m)
    print(f"Lint: {gesamt} Hinweise, davon {len(schwer)} schwer")
    return 1 if schwer else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
