#!/usr/bin/env python3
"""Bilder der Linux-Widgets für die Website, aufgenommen in der CI (Workflow bilder.yml) – nie auf dem Rechner eines Benutzers.

Das echte Programm (linux/) läuft gegen tools/mock_untis.py, mit eigenen Ordnern: `linux/test_hilfe.py` legt zuerst einen
Testordner für Einstellungen, Zwischenspeicher und Daten an (XDG-Variablen), erst danach liest das Programm seine Pfade; das
Skript bricht ab, wenn ein Pfad darauf nicht zeigt. Das Passwort kommt in einen Ersatz für `secret-tool` im Testordner, wie in
den Tests; echte Zugangsdaten gibt es nicht (SI-7). Den Mock auf http erlaubt nur dieser Prozess (test_hilfe), nicht das Programm.

  - Conky: ein Stundenplan-Widget hell und dunkel in einem eigenen Xvfb, Bildschirmfoto mit ImageMagick, zugeschnitten
    auf das Fenster des Widgets; dazu der Stundenplan kompakt (eine Zeile je Stunde), der Stundenplan mit wenig Höhe (die
    laufende Stunde steht oben), die Hausübungen mit überfälligen (Mock: ueberfaellig=1) und „Nächste Stunde“ (um 9:50 läuft
    die dritte Stunde, danach entfällt eine und eine wird vertreten; Conky rechnet aus der Uhr, hier der von faketime);
    dazu der Stundenplan auf 80 % (Größe je Widget, `scale=80`);
  - linux/einstellungen.py --bild: die fünf Reiter Zugänge, Widgets, Anordnung, Darstellung und Allgemein, hell und dunkel.

Namen wie auf der Website (docs/entwicklung/website.md): linux-<widget>[_<variante>]-standard-<hell|dunkel>.png.

Den Xvfb startet das Skript selbst (tools/ci/eigener_xvfb.py) und ignoriert ein geerbtes DISPLAY: es fotografiert nie den
Bildschirm des Rechners, auf dem es läuft (SI-7).

  STUNDENPLAN_MOCK=http://127.0.0.1:8765 faketime '2026-11-09 09:50:00' python3 tools/ci/linux_bilder.py <Ausgabeordner>
"""
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eigener_xvfb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "linux"))
import test_hilfe  # noqa: E402,F401  – zuerst: eigene Ordner, bevor die Module ihre Pfade lesen
from test_hilfe import FAKE_SECRET_TOOL, TEST_HOME  # noqa: E402
import abruf  # noqa: E402
import konfig  # noqa: E402
import schluessel  # noqa: E402
import widgets  # noqa: E402

# Ein Schultag mit Entfall, Vertretung, Raumänderung und Prüfung im Mock (bilder=1), 9:50 Uhr: die dritte Stunde läuft.
# Die Uhr stellt `faketime` (libfaketime) für alle Prozesse, auch Conky und das Einstellungsfenster; sie läuft von dort aus weiter.
TAG = dt.date(2026, 11, 9)
RAND = 12       # Pixel Rand ums Widget, in dessen Hintergrundfarbe
KIND = "1234"   # Max Muster, das Kind mit dem Tag voller Besonderheiten (statt „alle“: das wechselt alle 20 s)


def mock_einstellen(mock: str, abfrage: str):
    urllib.request.urlopen(f"{mock}/_config?{abfrage}", timeout=10).read()


def aufnehmen(ziel: Path):
    subprocess.run(["import", "-window", "root", str(ziel)], check=True, timeout=60)


def fenster(titel: str) -> tuple:
    """(x, y, Breite, Höhe) des Fensters mit diesem Titel auf dem Bildschirm."""
    text = subprocess.run(["xwininfo", "-name", titel], capture_output=True, text=True, timeout=30, check=True).stdout
    werte = {k: int(re.search(rf"{k}:\s+(-?\d+)", text).group(1)) for k in ("Absolute upper-left X", "Absolute upper-left Y",
                                                                           "Width", "Height")}
    return werte["Absolute upper-left X"], werte["Absolute upper-left Y"], werte["Width"], werte["Height"]


def zuschneiden(quelle: Path, ziel: Path, x: int, y: int, b: int, h: int, rand: int = 0):
    """Das Fenster ausschneiden; mit `rand` ringsum so viele Pixel in der Farbe des Widgets dazu, damit die Statusbalken am
    Rand und die Ecken nicht an der Bildkante kleben (wie auf den bisherigen Bildern)."""
    befehl = ["convert", str(quelle), "-crop", f"{b}x{h}+{x}+{y}", "+repage"]
    if rand:
        farbe = subprocess.run(["convert", str(quelle), "-crop", f"1x1+{x + 2}+{y + 2}", "+repage", "-format", "%[pixel:p{0,0}]", "info:"],
                               capture_output=True, text=True, check=True, timeout=60).stdout.strip()
        befehl += ["-bordercolor", farbe, "-border", str(rand)]
    subprocess.run(befehl + [str(ziel)], check=True, timeout=60)


def widget_bild(ordner: Path, theme: str, env: dict, widget: str = "stundenplan", variante: str = "", **opts) -> Path:
    cfg = konfig.load_config()
    # kurz: Conky schneidet lange Befehle in ${texeci} bei etwa 255 Zeichen ab
    name = ("w" if not variante else "v") + ("h" if theme == konfig.THEME_HELL else "d")
    w = widgets.add_widget(cfg, widget, KIND, "top_left", name=name, theme=theme, **{"width": 320, "gapX": 40, "gapY": 40, **opts})
    # Ohne Compositor (Xvfb) zeigt X ein durchscheinendes Fenster dunkler als gemeint; deshalb deckend (255 statt 220).
    konfig.write_private(w.file, w.file.read_text("utf-8").replace("own_window_argb_value = 220", "own_window_argb_value = 255"))
    widgets.render_widget_file(w.file)
    proc = subprocess.Popen(["conky", "-c", str(w.file)], env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=open(ordner / "conky.log", "w"))
    try:
        titel = re.search(r"own_window_title = '([^']*)'", w.file.read_text("utf-8")).group(1)
        for _ in range(40):
            time.sleep(0.5)
            try:
                x, y, b, h = fenster(titel)
                break
            except subprocess.CalledProcessError:
                continue
        else:
            raise SystemExit(f"Das Conky-Fenster {titel} ist nicht erschienen")
        time.sleep(3)   # Conky liest den Inhalt (catp) alle 2 s
        dateiname = f"linux-{widget}{'_' + variante if variante else ''}-standard-{'hell' if theme == konfig.THEME_HELL else 'dunkel'}.png"
        roh = ordner / "roh" / dateiname
        roh.parent.mkdir(exist_ok=True)
        aufnehmen(roh)
        x, y, b, h = fenster(titel)
        ziel = ordner / dateiname
        zuschneiden(roh, ziel, x, y, b, h, rand=RAND)
        return ziel
    finally:
        proc.terminate()
        proc.wait(timeout=10)
        cfg = konfig.load_config()
        w = next((o for o in cfg.widgets or [] if o.name == name), None)
        if w:
            widgets.remove_widget(cfg, w)


def einstellungen_bild(ordner: Path, seite: str, name: str, modus: str, env: dict, aufklappen: bool = False):
    ziel = ordner / f"linux-einstellung_{name}-standard-{'hell' if modus == '--hell' else 'dunkel'}.png"
    subprocess.run([sys.executable, str(ROOT / "linux" / "einstellungen.py"), "--bild", str(ziel), "--seite", seite, modus] + (["--aufklappen"] if aufklappen else []),
                   env=env, check=True, timeout=120)
    return ziel


def main(argv) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    mock = os.environ.get("STUNDENPLAN_MOCK", "")
    if not mock.startswith("http://127.0.0.1:"):
        print("STUNDENPLAN_MOCK=http://127.0.0.1:<Port> setzen.")
        return 2
    for ordner in (konfig.pfade.config_dir, konfig.pfade.cache_dir, konfig.pfade.data_dir, konfig.pfade.autostart_dir):
        if not ordner.resolve().is_relative_to(TEST_HOME):   # kein assert: das fiele mit python -O weg
            raise SystemExit(f"Abbruch: {ordner} liegt nicht im Testordner")
    if dt.date.today() != TAG:
        print(f"Die Uhr muss auf {TAG} stehen: faketime '{TAG} 09:50:00' python3 tools/ci/linux_bilder.py …")
        return 2
    ordner = Path(argv[0])
    ordner.mkdir(parents=True, exist_ok=True)

    # Ein geerbtes DISPLAY (der echte Bildschirm) zählt nie: wir fotografieren nur den eigenen Xvfb.
    os.environ.pop("DISPLAY", None)
    try:
        xvfb, os.environ["DISPLAY"] = eigener_xvfb.starten()
    except RuntimeError as fehler:
        print(f"Abbruch: {fehler}")
        return 1
    try:
        return aufnehmen_alle(ordner, mock)
    finally:
        eigener_xvfb.beenden(xvfb)


def aufnehmen_alle(ordner: Path, mock: str) -> int:
    # Ersatz für secret-tool im Testordner (wie linux/test_hilfe.py::sandbox) – das Programm findet ihn über PATH
    bin_dir = TEST_HOME / "bin"
    bin_dir.mkdir()
    tool = bin_dir / "secret-tool"
    tool.write_text(FAKE_SECRET_TOOL.replace("/usr/bin/env python3", sys.executable))
    tool.chmod(0o700)
    os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
    os.environ["FAKE_KEYRING"] = str(TEST_HOME / "keyring.json")
    os.environ.pop("WAYLAND_DISPLAY", None)   # Xvfb ist ein X11-Bildschirm, auch wenn die Sitzung drumherum Wayland ist
    os.environ["XDG_SESSION_TYPE"] = "x11"
    env = dict(os.environ)

    mock_einstellen(mock, "reset=1")
    mock_einstellen(mock, "bilder=1&ueberfaellig=1&heute=20261109")
    try:
        acc = konfig.Account("a1", mock, "gym-musterstadt", "eltern")
        cfg = konfig.Config(accounts=[acc], theme="standard")
        schluessel.store_password(acc, "geheim")
        konfig.save_config(cfg)
        abruf.refresh_all(cfg, force=True)
        if not abruf.load_state(acc).children:
            print("Der Abruf gegen den Mock-Server hat keine Kinder geliefert.")
            return 1
        fertig = []
        for theme in (konfig.THEME_HELL, konfig.THEME_DUNKEL):
            fertig.append(widget_bild(ordner, theme, env))
            fertig.append(widget_bild(ordner, theme, env, variante="kompakt", compact=True))
            # wenig Höhe: drei der sieben Stunden passen, die laufende (dritte) steht ganz oben; darunter „+ 2 weitere“
            fertig.append(widget_bild(ordner, theme, env, variante="laufende_stunde", height=230))
            fertig.append(widget_bild(ordner, theme, env, widget="hausuebungen", variante="ueberfaellig", overdue=True))
            fertig.append(widget_bild(ordner, theme, env, widget="naechste"))
            fertig.append(widget_bild(ordner, theme, env, variante="80_prozent", scale=80))
        # Für die Seite „Widgets“ zwei Widgets (angelegt, nicht gestartet): die Übersicht, aufgeklappt, und der Stundenplan
        cfg = konfig.load_config()
        widgets.add_widget(cfg, "uebersicht", "alle", "top_right")
        widgets.add_widget(cfg, "stundenplan", "alle", "top_right", height=300)
        for modus in ("--hell", "--dunkel"):
            fertig.append(einstellungen_bild(ordner, "widgets", "widgets", modus, env, aufklappen=True))
            fertig.append(einstellungen_bild(ordner, "darstellung", "design", modus, env))
            fertig.append(einstellungen_bild(ordner, "zugaenge", "zugaenge", modus, env))
            fertig.append(einstellungen_bild(ordner, "anordnung", "anordnung", modus, env))
            fertig.append(einstellungen_bild(ordner, "allgemein", "allgemein", modus, env))
        for f in fertig:
            print(f"{f.name}: {f.stat().st_size} Bytes")
        return 0
    finally:
        mock_einstellen(mock, "reset=1")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
