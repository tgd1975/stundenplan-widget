# /// script
# requires-python = ">=3.10"
# dependencies = ["pyoxipng==9.1.1", "pillow==11.3.0"]
# ///
"""Bildschirmfotos verlustfrei verkleinern und nach docs/assets/bilder/ legen.

Der Normalfall ist --artefakte: Der Pages-Bau (.github/workflows/pages.yml) holt die Bild-Artefakte des
neuesten grünen Laufs auf main mit tools/ci/bilder_holen.py in einen Ordner (ein Unterordner je Artefakt) und ruft
danach dieses Werkzeug auf. Was die CI erzeugt:

    mac-bildschirmfotos   (ci.yml, Mac)         ios-bildschirmfotos  (ci.yml, iPhone)
    windows-bilder        (bilder.yml, Windows) linux-bilder         (bilder.yml, Linux)
    android-bilder        (bilder.yml, Android 15 im Emulator)

Fehlt ein Artefakt oder eine Datei darin, bleiben die eingecheckten Bilder liegen (Rückfall, Warnung im Protokoll).
Die eingecheckten Bilder sind der Stand für Pull Requests, die README und den Rückfall; von Hand aktualisiert man sie
nur, wenn der Rückfall nicht mehr zur Seite passt (Artefakt eines grünen Laufs herunterladen, dieselben Befehle):

    uv run tools/website_bilder.py --artefakte <ordner>   alle Artefakte aus <ordner>/<artefaktname>/ (Pages-Bau)
    uv run tools/website_bilder.py            Android: standard (alle Widgets und Ausschnitte) aus android/app/build/bilder
    uv run tools/website_bilder.py chanukka   Android: die Bilder dieser Designs (tools/android_bilder.sh)
    uv run tools/website_bilder.py --mac <ordner>       die Mac-Bilder aus dem entpackten Artefakt
    uv run tools/website_bilder.py --ios <ordner>       die iPhone-Bilder aus dem entpackten Artefakt
    uv run tools/website_bilder.py --windows <ordner>   die Windows-Bilder (Namen wie im Artefakt windows-bilder)
    uv run tools/website_bilder.py --linux <ordner>     die Linux-Bilder (Namen wie im Artefakt linux-bilder)
    uv run tools/website_bilder.py --android <ordner>   die Android-Bilder aus dem Artefakt android-bilder
    uv run tools/website_bilder.py --fertig <ordner>    alle PNG im Ordner, schon nach Schema benannt
"""
import io
import sys
from pathlib import Path

import oxipng

ROOT = Path(__file__).resolve().parent.parent
QUELLE = ROOT / "android" / "app" / "build" / "bilder"
ZIEL = ROOT / "docs" / "assets" / "bilder"
# Datei im Artefakt -> Name auf der Website, Ausschnitt (None = ganzes Bild).
# Das Einstellungsfenster hat Reiter (GU-7): „Darstellung“ mit Grunddesign, Deckkraft, Design und Fest, ganz und ohne Ausschnitt.
MAC = {"1-timetable": ("mac-stundenplan", None),
       "2-next": ("mac-naechste", None),
       "15-zugang": ("mac-zugang", None),
       "14-einstellungen-widgets": ("mac-einstellung_widgets", None),
       "14-einstellungen-anordnung": ("mac-einstellung_anordnung", None),
       "14-einstellungen-darstellung": ("mac-einstellung_design", None)}
# Die Reiterleiste ist im dunklen Bild des Macs leer (weiße Leiste ohne Beschriftung): die Reiter gibt es nur hell, die Seiten
# zeigen das helle Bild in beiden Ansichten (GU-12).
MAC_NUR_HELL = {"mac-einstellung_widgets", "mac-einstellung_anordnung", "mac-einstellung_design"}
# iPhone: das mittlere Stundenplan-Widget aus der Vorschau in der App und der Abschnitt „Design“ und „Feste“ der Einstellungen.
# Beides in Pixeln des Simulators (1206 × 2622); nach einem Umbau der App oder der Einstellungen ansehen.
# Der Sperrbildschirm („Vorschau“ in der App, Beispieldaten): Nächste Stunde, dann Stundenplan, Tests und Hausübungen.
IOS = {"2-mittel-a": ("iphone-stundenplan", (24, 684, 1182, 1200)),
       "19-sperr-naechste-jetzt": ("iphone-sperr_naechste_stunde", (24, 495, 1182, 1010)),
       "22-sperr-stundenplan-tests-hausuebungen": ("iphone-sperr_stundenplan_tests_hausuebungen", (24, 495, 1182, 1765)),
       "12-naechste-pause": ("iphone-naechste_pause", (24, 690, 1182, 1690)),   # „Nächste Stunde“ klein und mittel
       "1-einstellungen": ("iphone-einstellung_design", (0, 1440, 1206, 2160))}
OPTIONEN = {"level": 6, "strip": oxipng.StripChunks.safe()}


def mac(ordner: Path) -> int:
    return artefakt(ordner, MAC, MAC_NUR_HELL)


def ios(ordner: Path) -> int:
    return artefakt(ordner, IOS)


# Windows: die CI fotografiert das echte Programm (windows/tests/Bildschirmfoto.cs) und zeichnet die Widgets mit dem
# Programmcode (windows/tests/Bilder.cs); die Namen stimmen schon. Das Einstellungsfenster und das Menü sind unter
# Windows immer hell (kein dunkles Aussehen im Programm), deshalb gibt es sie nur hell.
WINDOWS = ["windows-stundenplan-standard-hell", "windows-stundenplan-standard-dunkel",
           "windows-naechste-standard-hell", "windows-naechste-standard-dunkel",
           "windows-stundenplan_kompakt-standard-hell", "windows-stundenplan_kompakt-standard-dunkel",
           "windows-stundenplan_laufende_stunde-standard-hell", "windows-stundenplan_laufende_stunde-standard-dunkel",
           "windows-hausuebungen_ueberfaellig-standard-hell", "windows-hausuebungen_ueberfaellig-standard-dunkel",
           "windows-einstellung_design-standard-hell", "windows-einstellung_widgets-standard-hell",
           "windows-einstellung_anordnung-standard-hell", "windows-menu-standard-hell"]
# Karten im Widget-Board (windows/tests/KartenBilder.cs): Datei im Artefakt -> Name auf der Website. Es gehen die Karten, die die Seiten
# zeigen; die Dichte ist doppelt, das Bild steht so auf der Website.
WINDOWS_KARTEN = {f"windows-karte-{art}-{groesse}-{a}": f"windows-karte_{name}_{groesse}-standard-{a}"
                  for art, name, groessen in (("stundenplan", "stundenplan", ("klein", "mittel", "gross")),
                                              ("naechstestunde", "naechste_stunde", ("klein", "mittel")),
                                              ("tests", "tests", ("klein",)), ("hausuebungen", "hausuebungen", ("klein",)))
                  for groesse in groessen for a in ("hell", "dunkel")}
# Linux: Conky im Xvfb und linux/einstellungen.py --bild gegen den Mock-Server (tools/ci/linux_bilder.py). Von der Seite
# „Darstellung“ der Einstellungen (vorher „Anzeige“) gilt der Abschnitt „Design“ mit „Feste“ (Pixel des Fensters, 670 breit);
# nach einem Umbau ansehen.
LINUX = [f"linux-{n}-standard-{a}" for n in ("stundenplan", "stundenplan_kompakt", "stundenplan_laufende_stunde",
                                              "hausuebungen_ueberfaellig", "naechste", "einstellung_widgets",
                                              "einstellung_anordnung", "einstellung_design")
         for a in ("hell", "dunkel")]
LINUX_AUSSCHNITT = {f"linux-einstellung_design-standard-{a}": (0, 100, 670, 350) for a in ("hell", "dunkel")}
PNG = b"\x89PNG\r\n\x1a\n"


def windows(ordner: Path) -> int:
    return uebernehmen(ordner, WINDOWS, umbenennen=WINDOWS_KARTEN)


def linux(ordner: Path) -> int:
    return uebernehmen(ordner, LINUX, LINUX_AUSSCHNITT)


def uebernehmen(ordner: Path, namen: list, ausschnitte: dict | None = None, umbenennen: dict | None = None) -> int:
    """Die Bilder mit diesen Namen (ohne .png) aus dem Ordner, ein Ausschnitt nur wo angegeben, dazu die Bilder aus `umbenennen`
    (Name im Ordner -> Name auf der Website). Fehlt oder taugt eines nicht, wird keines übernommen (die eingecheckten Bilder bleiben)."""
    ausschnitte = ausschnitte or {}
    umbenennen = umbenennen or {}
    ziele = {n: n for n in namen} | umbenennen
    namen = list(ziele)
    fehlt = [f"{n}.png" for n in namen if not (ordner / f"{n}.png").is_file()]
    if fehlt:
        print(f"Fehlt in {ordner}: {', '.join(fehlt)}")
        return 1
    kaputt = [f"{n}.png" for n in namen if (ordner / f"{n}.png").read_bytes()[:8] != PNG]
    if kaputt:   # lieber das eingecheckte Bild behalten als ein kaputtes veröffentlichen
        print(f"Kein gültiges PNG: {', '.join(kaputt)}")
        return 1
    ergebnis = {}
    for n in namen:
        daten = (ordner / f"{n}.png").read_bytes()
        if n in ausschnitte:
            from PIL import Image
            bild = Image.open(io.BytesIO(daten))
            puffer = io.BytesIO()
            bild.crop(ausschnitte[n]).save(puffer, "PNG", icc_profile=bild.info.get("icc_profile"))
            daten = puffer.getvalue()
        ergebnis[ZIEL / f"{ziele[n]}.png"] = oxipng.optimize_from_memory(daten, **OPTIONEN)
    for ziel, daten in ergebnis.items():   # erst schreiben, wenn alles da ist
        ziel.write_bytes(daten)
    print(f"{len(ergebnis)} Bilder nach {ZIEL}")
    return 0


def android(ordner: Path) -> int:
    """Die Android-Bilder aus dem Artefakt android-bilder, nur die, die es auf der Website schon gibt."""
    namen = [f.name for f in sorted(ordner.glob("android-*.png")) if (ZIEL / f.name).is_file()]
    if not namen:
        print(f"Keine Android-Bilder in {ordner}, die es auf der Website gibt")
        return 1
    return fertig(ordner, namen)


def fertig(ordner: Path, namen: list | None = None) -> int:
    """PNG aus dem Ordner, schon nach dem Namensschema benannt, verlustfrei verkleinert nach docs/assets/bilder/."""
    dateien = [ordner / n for n in namen] if namen else sorted(ordner.glob("*.png"))
    if not dateien:
        print(f"Keine PNG in {ordner}")
        return 1
    kaputt = [f.name for f in dateien if not f.is_file() or f.read_bytes()[:8] != PNG]
    if kaputt:   # lieber das eingecheckte Bild behalten als ein kaputtes veröffentlichen
        print(f"Kein gültiges PNG: {', '.join(kaputt)}")
        return 1
    for f in dateien:
        oxipng.optimize(f, ZIEL / f.name, **OPTIONEN)
    print(f"{len(dateien)} Bilder nach {ZIEL}")
    return 0


def artefakt(ordner: Path, tabelle: dict, nur_hell: set = frozenset()) -> int:
    from PIL import Image
    ergebnis = {}
    for quelle, (name, ausschnitt) in tabelle.items():
        for aussehen, deutsch in (("light", "hell"), ("dark", "dunkel")):
            if deutsch == "dunkel" and name in nur_hell:
                continue
            datei = ordner / f"{quelle}-{aussehen}.png"
            if not datei.is_file():
                print(f"Fehlt in {ordner}: {datei.name}")
                return 1
            daten = datei.read_bytes()
            if daten[:8] != PNG:
                print(f"Kein gültiges PNG: {datei.name}")
                return 1
            if ausschnitt:
                bild = Image.open(io.BytesIO(daten))
                puffer = io.BytesIO()
                bild.crop(ausschnitt).save(puffer, "PNG", icc_profile=bild.info.get("icc_profile"))
                daten = puffer.getvalue()
            ergebnis[ZIEL / f"{name}-standard-{deutsch}.png"] = oxipng.optimize_from_memory(daten, **OPTIONEN)
    for ziel, daten in ergebnis.items():   # erst schreiben, wenn alles da ist
        ziel.write_bytes(daten)
    print(f"{len(ergebnis)} Bilder nach {ZIEL}")
    return 0


# Artefakt (Name wie in der CI) -> Übernahme
ARTEFAKTE = {"mac-bildschirmfotos": mac, "ios-bildschirmfotos": ios, "windows-bilder": windows,
             "linux-bilder": linux, "android-bilder": android}


def artefakte(ordner: Path) -> int:
    """Alle Artefakte, die als Unterordner in `ordner` liegen. Fehlt eines oder ist es unbrauchbar, bleiben die
    eingecheckten Bilder dieser Plattform liegen (Warnung im Protokoll); das ist kein Fehler des Baus."""
    for name, uebernehmen in ARTEFAKTE.items():
        quelle = ordner / name
        if not quelle.is_dir():
            print(f"::warning title=Bilder {name}::Artefakt fehlt, es bleiben die eingecheckten Bilder")
            continue
        try:
            ok = uebernehmen(quelle) == 0
        except Exception as e:   # ein kaputtes Artefakt darf den Bau nicht abbrechen
            print(f"{type(e).__name__}: {e}")
            ok = False
        if ok:
            print(f"Bilder {name}: aus dem Artefakt")
        else:
            print(f"::warning title=Bilder {name}::Artefakt unvollständig, es bleiben die eingecheckten Bilder")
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
    if sys.argv[1:2] == ["--linux"]:
        sys.exit(linux(Path(sys.argv[2])))
    if sys.argv[1:2] == ["--android"]:
        sys.exit(android(Path(sys.argv[2])))
    if sys.argv[1:2] == ["--artefakte"]:
        sys.exit(artefakte(Path(sys.argv[2])))
    if sys.argv[1:2] == ["--fertig"]:
        sys.exit(fertig(Path(sys.argv[2])))
    sys.exit(main(sys.argv[1:] or ["standard"]))
