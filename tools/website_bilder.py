# /// script
# requires-python = ">=3.10"
# dependencies = ["pyoxipng==9.1.1", "pillow==11.3.0"]
# ///
"""Bildschirmfotos verlustfrei verkleinern und nach docs/assets/bilder/ legen.

Android aus tools/android_bilder.sh, Mac aus dem CI-Artefakt mac-bildschirmfotos, iPhone aus
ios-bildschirmfotos, Windows aus windows-bilder; Linux nimmt man selbst auf (Skill `linux-lokal` und `lokal-testen`:
eigene Ordner, Mock-Server) und legt die fertigen Bilder mit --fertig ab.

    uv run tools/website_bilder.py            standard (alle Widgets und Ausschnitte)
    uv run tools/website_bilder.py chanukka   die Bilder dieser Designs
    uv run tools/website_bilder.py --mac <ordner>   die Mac-Bilder aus dem entpackten Artefakt
    uv run tools/website_bilder.py --ios <ordner>   die iPhone-Bilder aus dem entpackten Artefakt
    uv run tools/website_bilder.py --windows <ordner>   die Windows-Bilder (Namen wie im Artefakt windows-bilder)
    uv run tools/website_bilder.py --fertig <ordner>    alle PNG im Ordner, schon nach Schema benannt (Linux)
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
       "14-einstellungen": ("mac-einstellung_design", (0, 1360, 1080, 1865))}
# iPhone: das mittlere Stundenplan-Widget aus der Vorschau in der App und der Abschnitt „Design“ und „Feste“ der Einstellungen.
# Beides in Pixeln des Simulators (1206 × 2622); nach einem Umbau der App oder der Einstellungen ansehen.
IOS = {"2-mittel-a": ("iphone-stundenplan", (24, 684, 1182, 1200)),
       "1-einstellungen": ("iphone-einstellung_design", (0, 1440, 1206, 2160))}
OPTIONEN = {"level": 6, "strip": oxipng.StripChunks.safe()}


def mac(ordner: Path) -> int:
    return artefakt(ordner, MAC)


def ios(ordner: Path) -> int:
    return artefakt(ordner, IOS)


# Windows: die CI zeichnet die Widgets mit dem Programmcode selbst (windows/tests/Bilder.cs); die Namen stimmen schon.
WINDOWS = ["windows-stundenplan-standard"]


def windows(ordner: Path) -> int:
    namen = [f"{n}-{a}.png" for n in WINDOWS for a in ("hell", "dunkel")]
    fehlt = [n for n in namen if not (ordner / n).is_file()]
    if fehlt:
        print(f"Fehlt in {ordner}: {', '.join(fehlt)}")
        return 1
    return fertig(ordner, namen)


def fertig(ordner: Path, namen: list | None = None) -> int:
    """PNG aus dem Ordner, schon nach dem Namensschema benannt, verlustfrei verkleinert nach docs/assets/bilder/."""
    dateien = [ordner / n for n in namen] if namen else sorted(ordner.glob("*.png"))
    if not dateien:
        print(f"Keine PNG in {ordner}")
        return 1
    for f in dateien:
        oxipng.optimize(f, ZIEL / f.name, **OPTIONEN)
    print(f"{len(dateien)} Bilder nach {ZIEL}")
    return 0


def artefakt(ordner: Path, tabelle: dict) -> int:
    from PIL import Image
    for quelle, (name, ausschnitt) in tabelle.items():
        for aussehen, deutsch in (("light", "hell"), ("dark", "dunkel")):
            daten = (ordner / f"{quelle}-{aussehen}.png").read_bytes()
            if ausschnitt:
                bild = Image.open(io.BytesIO(daten))
                puffer = io.BytesIO()
                bild.crop(ausschnitt).save(puffer, "PNG", icc_profile=bild.info.get("icc_profile"))
                daten = puffer.getvalue()
            (ZIEL / f"{name}-standard-{deutsch}.png").write_bytes(oxipng.optimize_from_memory(daten, **OPTIONEN))
    print(f"{2 * len(tabelle)} Bilder nach {ZIEL}")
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
    if sys.argv[1:2] == ["--mac"]:
        sys.exit(mac(Path(sys.argv[2])))
    if sys.argv[1:2] == ["--ios"]:
        sys.exit(ios(Path(sys.argv[2])))
    if sys.argv[1:2] == ["--windows"]:
        sys.exit(windows(Path(sys.argv[2])))
    if sys.argv[1:2] == ["--fertig"]:
        sys.exit(fertig(Path(sys.argv[2])))
    sys.exit(main(sys.argv[1:] or ["standard"]))
