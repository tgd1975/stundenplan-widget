# /// script
# requires-python = ">=3.10"
# dependencies = ["pyoxipng==9.1.1", "pillow==11.3.0"]
# ///
"""Bildschirmfotos verlustfrei verkleinern und nach docs/assets/bilder/ legen.

Android aus tools/android_bilder.sh, Mac aus dem CI-Artefakt mac-bildschirmfotos.

    uv run tools/website_bilder.py            standard (alle Widgets und Ausschnitte)
    uv run tools/website_bilder.py chanukka   die Bilder dieser Designs
    uv run tools/website_bilder.py --mac <ordner>   die Mac-Bilder aus dem entpackten Artefakt
"""
import io
import sys
from pathlib import Path

import oxipng

ROOT = Path(__file__).resolve().parent.parent
QUELLE = ROOT / "android" / "app" / "build" / "bilder"
ZIEL = ROOT / "docs" / "assets" / "bilder"
# Datei im Artefakt -> Name auf der Website, Ausschnitt (None = ganzes Bild).
# Der Ausschnitt ist der Abschnitt „Design“ im Einstellungsfenster; nach dessen Umbau ansehen.
MAC = {"1-timetable": ("mac-stundenplan", None),
       "15-zugang": ("mac-zugang", None),
       "14-einstellungen": ("mac-einstellung_design", (0, 1395, 1080, 1765))}
OPTIONEN = {"level": 6, "strip": oxipng.StripChunks.safe()}


def mac(ordner: Path) -> int:
    from PIL import Image
    for quelle, (name, ausschnitt) in MAC.items():
        for aussehen, deutsch in (("light", "hell"), ("dark", "dunkel")):
            daten = (ordner / f"{quelle}-{aussehen}.png").read_bytes()
            if ausschnitt:
                bild = Image.open(io.BytesIO(daten))
                puffer = io.BytesIO()
                bild.crop(ausschnitt).save(puffer, "PNG", icc_profile=bild.info.get("icc_profile"))
                daten = puffer.getvalue()
            (ZIEL / f"{name}-standard-{deutsch}.png").write_bytes(oxipng.optimize_from_memory(daten, **OPTIONEN))
    print(f"{2 * len(MAC)} Bilder nach {ZIEL}")
    return 0


def main(designs: list[str]) -> int:
    dateien = [f for f in sorted(QUELLE.glob("android-*.png")) if f.stem.split("-")[2] in designs]
    if not dateien:
        print(f"Keine Bilder für {', '.join(designs)} in {QUELLE} – erst tools/android_bilder.sh")
        return 1
    for f in dateien:
        oxipng.optimize(f, ZIEL / f.name, **OPTIONEN)
    print(f"{len(dateien)} Bilder nach {ZIEL}")
    return 0


if __name__ == "__main__":
    sys.exit(mac(Path(sys.argv[2])) if sys.argv[1:2] == ["--mac"] else main(sys.argv[1:] or ["standard"]))
