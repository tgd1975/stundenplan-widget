#!/usr/bin/env python3
"""Braucht der iPhone-Lauf die Bildschirmfotos im Simulator? (knapp 9 der 17 Minuten des Jobs)

Sie zeigen App und Widgets und gehören nur dann in den Lauf, wenn sich etwas ändert, das man dort sieht:
`ios/App/`, `ios/Widgets/`, `ios/Shared/`, `ios/project.yml`, die Schmuckbilder und der Workflow selbst.
Nur am Datenkern (`ios/Core/`) oder an Tests ändert sich nichts auf den Bildern – `swift test` prüft das.

- Release-Lauf (Version gesetzt): nie; der Commit lief schon auf main.
- Merge auf main: nur bei Änderungen an obigen Pfaden.
- Start von Hand: immer.

  python3 tools/ci/ios_fotos.py --github --ereignis push --basis VOR --kopf SHA [--version V]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ci_betroffen  # noqa: E402

ANSICHT = ["ios/App/", "ios/Widgets/", "ios/Shared/", "ios/project.yml", "assets/decor/",
           ".github/workflows/ci.yml"]


def noetig(ereignis: str, basis: str | None, kopf: str | None, version: str = "") -> bool:
    if version:
        return False
    if ereignis != "push":
        return ereignis == "workflow_dispatch"
    if not basis or not kopf or set(basis) == {"0"}:   # neuer Zweig: kein Vergleich möglich
        return True
    try:
        dateien = ci_betroffen.geaenderte_dateien(basis, kopf)
    except Exception as e:  # lieber Bilder zu viel als keine
        print(f"Vergleich fehlgeschlagen: {e}", file=sys.stderr)
        return True
    return any(ci_betroffen.passt(d, ANSICHT) for d in dateien)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--basis")
    p.add_argument("--kopf")
    p.add_argument("--ereignis", default="")
    p.add_argument("--version", default="", help="gesetzt im Release-Lauf")
    p.add_argument("--github", action="store_true")
    args = p.parse_args(argv)
    ja = noetig(args.ereignis, args.basis, args.kopf, args.version)
    print(f"Bildschirmfotos im iPhone-Lauf: {'ja' if ja else 'nein'}")
    if args.github:
        ci_betroffen.ausgeben("GITHUB_OUTPUT", f"ios_fotos={'true' if ja else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
