# /// script
# requires-python = ">=3.10"
# dependencies = ["pyoxipng==9.1.1"]
# ///
"""Bilder aus tools/android_bilder.sh verlustfrei verkleinern und nach docs/assets/bilder/ legen.

    uv run tools/website_bilder.py            standard (alle Widgets und Ausschnitte)
    uv run tools/website_bilder.py chanukka   die Bilder dieser Designs
"""
import sys
from pathlib import Path

import oxipng

ROOT = Path(__file__).resolve().parent.parent
QUELLE = ROOT / "android" / "app" / "build" / "bilder"
ZIEL = ROOT / "docs" / "assets" / "bilder"


def main(designs: list[str]) -> int:
    dateien = [f for f in sorted(QUELLE.glob("android-*.png")) if f.stem.split("-")[2] in designs]
    if not dateien:
        print(f"Keine Bilder für {', '.join(designs)} in {QUELLE} – erst tools/android_bilder.sh")
        return 1
    for f in dateien:
        oxipng.optimize(f, ZIEL / f.name, level=6, strip=oxipng.StripChunks.safe())
    print(f"{len(dateien)} Bilder nach {ZIEL}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["standard"]))
