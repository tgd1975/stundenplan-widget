"""Widgets: Conky-Dateien und Autostart schreiben, anordnen, die Höhe messen (X11), Conky starten und neu starten.

Die Vorlage der Dateien und das, was in ihnen steht, kommt aus conky.py; Einstellungen aus konfig.py. Wer die Einstellungen
speichert und die laufenden Widgets danach anpassen will, ruft `save_and_reload` (konfig.save_config schreibt nur).
"""
import argparse
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import List, Optional

import untis as u
import konfig
import schluessel
import abruf
import bildschirm
import conky
import texte


POSITIONS = {"top_right": texte.POSITION_OBEN_RECHTS, "top_left": texte.POSITION_OBEN_LINKS,
             "top_middle": texte.POSITION_OBEN_MITTE, "bottom_right": texte.POSITION_UNTEN_RECHTS,
             "bottom_left": texte.POSITION_UNTEN_LINKS, "bottom_middle": texte.POSITION_UNTEN_MITTE,
             "middle_right": texte.POSITION_MITTE_RECHTS, "middle_left": texte.POSITION_MITTE_LINKS,
             "middle_middle": texte.POSITION_MITTE}

RAND, SLOT_GAP = 24, 24   # sichtbarer Abstand der Widgets zum Rand und zueinander (wie unter Windows und auf dem Mac)

CONKY_VERSATZ = 16        # Conky setzt das Fenster so weit außerhalb des gap_x/gap_y (Außenrand): gemessen 15 bis 16 px

EDGE_GAP = RAND + CONKY_VERSATZ   # gap_x und gap_y zum Rand, damit der sichtbare Abstand RAND beträgt

EDGE_TOP = 70                     # gap_y oben, wenn die Höhe der Leiste unbekannt ist (siehe top_edge)

MAX_PANEL = 150                   # höher ist keine Leiste: dann passt die Arbeitsfläche nicht zum Bildschirm

LAYOUTS = {"frei": texte.ANORDNUNG_FREI, "zeile": texte.ANORDNUNG_ZEILE,
           "spalte": texte.ANORDNUNG_SPALTE, "block": texte.ANORDNUNG_BLOCK}

SIDES = {konfig.SIDE_RECHTS: texte.SEITE_RECHTS, konfig.SIDE_LINKS: texte.SEITE_LINKS, konfig.SIDE_MITTE: texte.SEITE_MITTE}


def _side(position: str) -> str:
    return position.rsplit("_", 1)[-1]   # right, left oder middle


def edge_gap(percent: int = 100) -> int:
    """gap_x und gap_y zum Rand: sichtbarer Abstand RAND mal die Skalierung des Bildschirms, dazu der Versatz von Conky."""
    return konfig.scaled(RAND, percent) + CONKY_VERSATZ


def slot_gap(percent: int = 100) -> int:
    """Sichtbarer Abstand zweier Widgets, mal die Skalierung des Bildschirms."""
    return konfig.scaled(SLOT_GAP, percent)


def _slots(w: konfig.Widget) -> range:
    """Waagrechter Bereich, den ein Widget auf seiner Seite belegt (gap_x bis gap_x + Breite)."""
    return range(w.gapX, w.gapX + conky.outer_width(w) + SLOT_GAP)


def free_gap_x(widgets: List[konfig.Widget], position: str, width: int, ignore: Optional[konfig.Widget] = None,
               scale: int = konfig.SCALE_DEFAULT) -> int:
    """Erster freier Platz auf der Seite von position. Widgets einer Seite stehen nebeneinander, nie übereinander:
    ihre Höhe hängt vom Inhalt ab und ist vorher nicht bekannt. width: Breite des neuen Widgets (Ausgangswert), scale: seine
    Größe in Prozent."""
    taken = [_slots(w) for w in widgets if w is not ignore and _side(w.position) == _side(position)]
    x = 0 if _side(position) == "middle" else EDGE_GAP
    span = konfig.window_scaled(width, scale) + conky.window_extra(scale)[0] + SLOT_GAP
    while any(x < r.stop and r.start < x + span for r in taken):
        x = max(r.stop for r in taken if x < r.stop and r.start < x + span)
    return x


def default_gap_y(position: str, mon: Optional[bildschirm.Monitor] = None) -> int:
    return top_edge(mon) if position.startswith("top") else (EDGE_GAP if position.startswith("bottom") else 0)


def move_to_free_place(widgets: List[konfig.Widget], w: konfig.Widget, mon: Optional[bildschirm.Monitor] = None):
    """w auf den ersten freien Platz seiner Seite; mon: der Bildschirm der Anordnung (Vorgabe: der Hauptbildschirm)."""
    w.gapX = free_gap_x(widgets, w.position, w.width, ignore=w, scale=w.scale)
    w.gapY = default_gap_y(w.position, mon)


def place(widgets: List[konfig.Widget], w: konfig.Widget):
    """w auf einen freien Platz seiner Seite setzen, falls es ein früheres Widget überdeckt."""
    earlier = widgets[:next(i for i, o in enumerate(widgets) if o is w)]
    if any(_side(o.position) == _side(w.position) and w.gapX < _slots(o).stop and o.gapX < _slots(w).stop
           for o in earlier):
        move_to_free_place(earlier, w)


def widget_height(cfg: konfig.Config, states: dict, w: konfig.Widget, now: dt.datetime) -> int:
    """Fensterhöhe in px: fest, oder aus dem Inhalt berechnet – bei wechselnden Kindern die größte. Beide in der Größe des
    Widgets (w.scale): die feste Höhe ist wie die Breite ein Ausgangswert."""
    if w.height:
        return konfig.window_scaled(w.height, w.scale)
    widget = konfig.WIDGETS.get(w.widget, "overview")
    specs = [w.kind]
    if widget not in konfig.ALL_TOGETHER and cfg.complete:
        kids = abruf.select_kids(abruf.all_kids(cfg, states), w.kind)
        if len(kids) > 1:
            specs = [k.key for k in kids]
    default = float(conky.font_size(10, w.scale))   # Standardschrift in der Größe des Widgets
    return max(conky.text_height(conky.render(cfg, states, widget, spec, now, w.font, w.width, rotate=10 ** 9,
                                  dark=w.theme != konfig.THEME_HELL, sections=w.sections, one_line=w.compact, overdue=w.overdue,
                                  hide_excused=w.hideExcused, hide_read=w.hideRead, scale=w.scale).split("\n"), default)
               for spec in specs) + conky.window_extra(w.scale)[1] + height_corrections().get(w.name, 0)


HEIGHTS_FILE_NAME = "hoehen.json"   # im Zwischenspeicher: je Widget Korrektur und zuletzt geschätzte Höhe


def height_corrections() -> dict:
    try:
        d = json.loads((konfig.pfade.cache_dir / HEIGHTS_FILE_NAME).read_text("utf-8"))
        return {k: int(v.get("korrektur", 0)) for k, v in d.items() if isinstance(v, dict)}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def measure_window(name: str) -> int:
    """Höhe des Conky-Fensters „Stundenplan NAME“ in px (xwininfo; auch unter XWayland), 0 wenn unbekannt."""
    import re
    if not shutil.which("xwininfo") or not os.environ.get("DISPLAY"):
        return 0
    try:
        out = subprocess.run(["xwininfo", "-name", konfig.WINDOW_TITLE.format(name)], capture_output=True, text=True,
                             timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return 0
    m = re.search(r"Height: (\d+)", out)
    return int(m.group(1)) if m else 0


def learn_height(name: str, printed_height: int):
    """Schätzung mit dem echten Fenster vergleichen. Das Fenster zeigt noch die vorige Ausgabe, darum wird deren
    Schätzung gemerkt. Die Korrektur wächst nur (höchstens 60 px) – sonst sprängen wechselnde Kinder hin und her."""
    f = konfig.pfade.cache_dir / HEIGHTS_FILE_NAME
    measured = measure_window(name)   # vor der Sperre: xwininfo kann dauern
    with konfig.open_lock(konfig.pfade.cache_dir / "hoehen.lock") as lock:   # lesen, ändern, schreiben: ein Widget nach dem anderen (RFB-11)
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            d = json.loads(f.read_text("utf-8"))
            d = d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            d = {}
        e = d.get(name) if isinstance(d.get(name), dict) else {}
        before = int(e.get("geschaetzt", 0))
        if measured > 40 and before:   # 16 × 16: gerade gestartet, noch nichts gezeichnet
            e["korrektur"] = max(int(e.get("korrektur", 0)), min(60, measured - before))
        e["geschaetzt"] = printed_height
        d[name] = e
        konfig.write_private(f, json.dumps(d))


def primary_monitor() -> Optional[tuple]:
    """(Breite, Höhe, x, y) des Hauptbildschirms (an ihm richtet Conky die Widgets ohne `xinerama_head` aus), None wenn unbekannt."""
    mon = bildschirm.main_monitor(bildschirm.monitors())
    return (mon.width, mon.height, mon.x, mon.y) if mon else None


def screen_size() -> Optional[tuple]:
    """Breite und Höhe des Hauptbildschirms, None wenn unbekannt."""
    mon = primary_monitor()
    return mon[:2] if mon else None


def chosen_monitor(cfg: konfig.Config) -> Optional[bildschirm.Monitor]:
    """Der Bildschirm, auf dem angeordnet wird (Einstellung „Bildschirm“): der gewählte, sonst – leer oder abgesteckt – der
    Hauptbildschirm; None, wenn die Bildschirme nicht zu ermitteln sind."""
    return bildschirm.choose(bildschirm.monitors(), cfg.screen)[0]


def panel_height(workarea: str, monitor_y: int) -> Optional[int]:
    """Höhe der Leiste oben aus _NET_WORKAREA (Ausgabe von xprop: x, y, Breite, Höhe der ersten Arbeitsfläche) und
    der oberen Kante des Hauptbildschirms. None, wenn der Wert fehlt oder nicht zu einer Leiste passt, 0 ohne Leiste."""
    nums = [int(n) for n in re.findall(r"-?\d+", workarea.partition("=")[2])]
    if len(nums) < 4:
        return None
    inset = nums[1] - monitor_y
    return inset if 0 <= inset <= MAX_PANEL else None


def workarea() -> str:
    """Ausgabe von `xprop -root _NET_WORKAREA` (leer, wenn xprop oder die Sitzung fehlt)."""
    if not shutil.which("xprop"):
        return ""
    try:
        return subprocess.run(["xprop", "-root", "_NET_WORKAREA"], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def top_edge(mon: Optional[bildschirm.Monitor] = None) -> int:
    """gap_y oben. Conky rechnet es vom Bildschirm, nicht von der Arbeitsfläche (die Leiste des Desktops würde
    überdeckt; gemessen mit Conky 1.22): Leistenhöhe + Rand, sichtbar 24 px (mal die Skalierung des Bildschirms) unter der
    Leiste. mon: der Bildschirm (Vorgabe: der Hauptbildschirm); die Leiste ist die Differenz zwischen der oberen Kante der
    Arbeitsfläche (_NET_WORKAREA, für alle Bildschirme eine) und der des Bildschirms. Ist die Höhe nicht zu ermitteln oder
    meldet der Desktop keine Leiste (Wayland-Compositor ohne Angaben an XWayland), bleibt es bei EDGE_TOP."""
    mon = mon or bildschirm.main_monitor(bildschirm.monitors())
    percent = mon.scale if mon else 100
    if mon:
        inset = panel_height(workarea(), mon.y)
        if inset:
            return inset + edge_gap(percent)
    return konfig.scaled(EDGE_TOP, percent)


def side_insets(workarea_text: str, mon: bildschirm.Monitor) -> tuple:
    """(links, rechts, unten): Breite und Höhe der Leisten an den anderen drei Kanten aus _NET_WORKAREA – der Abstand zwischen
    der Kante des Bildschirms und der der Arbeitsfläche. 0 ohne Leiste, bei fehlendem Wert und wenn der Wert nicht zu einer
    Leiste passt (die Arbeitsfläche ist eine für alle Bildschirme: bei einem Bildschirm, der nicht an ihrer Kante liegt, kommt
    eine negative Zahl heraus)."""
    nums = [int(n) for n in re.findall(r"-?\d+", workarea_text.partition("=")[2])]
    if len(nums) < 4:
        return 0, 0, 0
    x, y, w, h = nums[:4]

    def valid(v: int) -> int:
        return v if 0 <= v <= MAX_PANEL else 0
    return valid(x - mon.x), valid(mon.x + mon.width - (x + w)), valid(mon.y + mon.height - (y + h))


def panel_insets(mon: Optional[bildschirm.Monitor]) -> tuple:
    """Leisten links, rechts und unten des Bildschirms (side_insets); die Widgets ordnen im Rest an."""
    return side_insets(workarea(), mon) if mon else (0, 0, 0)


def arrange(cfg: konfig.Config, heights: dict, screen: Optional[tuple] = None, top: Optional[int] = None,
            percent: int = 100, insets: tuple = (0, 0, 0)):
    """Position aller Widgets nach cfg.layout. Conky rechnet je Ecke vom Rand aus; bei „mitte“ von der
    Bildschirmmitte, dabei schiebt ein positives gap_x nach links. Passt eine Zeile oder ein Block nicht in die Breite
    oder eine Spalte nicht in die Höhe des Bildschirms, bricht sie um – sonst schöbe Conky die Fenster übereinander.
    screen: Breite und Höhe des Bildschirms, auf dem angeordnet wird;
    top: Abstand zu dessen oberer Kante (Leiste + Rand + Versatz von Conky, siehe top_edge), sonst EDGE_TOP;
    insets: (links, rechts, unten): Breite und Höhe der Leisten dort. Der Arbeitsbereich ist der Bildschirm ohne sie, mit dem
    Rand darin wird angeordnet (der Rechenkern bekommt nur dieses Rechteck).
    percent: Skalierung dieses Bildschirms: Abstand zum Rand und zwischen den Widgets wachsen mit (die Widgets haben
    ihre eigene Größe, w.scale)."""
    ws = cfg.widgets or []
    if cfg.layout == "frei" or not ws:
        return
    edge, gap = edge_gap(percent), slot_gap(percent)   # gap_x und gap_y zum Rand (mit Versatz), Abstand der Widgets
    rand = konfig.scaled(RAND, percent)                # der sichtbare Rand: nach ihm richtet sich, was noch passt
    top = konfig.scaled(EDGE_TOP, percent) if top is None else top
    side = cfg.layoutSide if cfg.layoutSide in SIDES else konfig.SIDE_RECHTS
    corner = {konfig.SIDE_RECHTS: "top_right", konfig.SIDE_LINKS: "top_left", konfig.SIDE_MITTE: "top_middle"}[side]
    sw, sh = screen or (0, 0)
    in_left, in_right, in_bottom = insets
    wa_w, wa_h = sw - in_left - in_right, sh - in_bottom   # Breite und Höhe des Arbeitsbereichs
    outer = [conky.outer_width(w) for w in ws]
    hs = [heights[w.name] for w in ws]
    cells = []   # (x, y): Abstand der Zelle vom Rand, an dem angeordnet wird, und von oben
    if cfg.layout == "spalte":
        x = y = col_w = 0
        for i in range(len(ws)):
            if y and sh and (top - CONKY_VERSATZ) + y + hs[i] > wa_h - rand:   # untere Kante des Fensters gegen Rand unten
                x, y, col_w = x + col_w + gap, 0, 0
            cells.append((x, y))
            y += hs[i] + gap
            col_w = max(col_w, outer[i])
    else:
        cols = len(ws) if cfg.layout == "zeile" else max(1, cfg.layoutColumns)
        if sw:   # Zeile und Block: höchstens so viele Spalten, wie in die Breite passen
            cols = max(1, min(cols, (wa_w - 2 * rand + gap) // (max(outer) + gap)))
        col_w = [max(outer[i] for i in range(c, len(ws), cols)) for c in range(min(cols, len(ws)))]
        row_h = [max(hs[r:r + cols]) for r in range(0, len(ws), cols)]
        for i in range(len(ws)):
            r, c = divmod(i, cols)
            cells.append((sum(col_w[:c]) + gap * c, sum(row_h[:r]) + gap * r))
    total_w = max(x + outer[i] for i, (x, _) in enumerate(cells))
    for i, w in enumerate(ws):
        x, y = cells[i]
        if side == konfig.SIDE_MITTE:   # Fenster links = Mitte des Bildschirms − Breite/2 − gap_x (Conky): die Gruppe steht mittig im Arbeitsbereich
            w.gapX = sw // 2 - outer[i] // 2 - (in_left + (wa_w - total_w) // 2 + x)
        else:
            w.gapX = edge + (in_left if side == konfig.SIDE_LINKS else in_right) + x
        w.gapY = top + y
        w.position = corner


def arranged_windows(layout: str, side: str, columns: int, sizes: List[tuple], mon: bildschirm.Monitor) -> Optional[List[tuple]]:
    """Wo die Fenster nach arrange() auf dem Desktop stehen: (x, y) der linken oberen Ecke je Widget, in der Reihenfolge von
    sizes (Breite und Höhe des Fensters in px), gerechnet auf dem Bildschirm mon (seine Lage, Skalierung und Leiste oben
    `inset_top`). None bei „frei“. Das ist die Rechnung, die gemeinsam/faelle/anordnung.json festhält: Mac und Windows
    rechnen mit ihrem Kern auf dem Arbeitsbereich desselben Bildschirms und kommen auf dieselben Ecken – ohne den Versatz von
    Conky (CONKY_VERSATZ), den hier erst arrange() hineinrechnet und diese Funktion wieder abzieht."""
    cfg = konfig.Config(layout=layout, layoutSide=side, layoutColumns=columns)
    ws = cfg.widgets = [konfig.Widget(f"w{i}", width=b - conky.window_extra(konfig.SCALE_DEFAULT)[0]) for i, (b, _) in enumerate(sizes)]
    arrange(cfg, {w.name: h for w, (_, h) in zip(ws, sizes)}, (mon.width, mon.height), top_edge_for(mon), mon.scale,
            (mon.inset_left, mon.inset_right, mon.inset_bottom))
    if layout == "frei" or not ws:
        return None if layout == "frei" else []
    out = []
    for w, (b, _) in zip(ws, sizes):
        if w.position == "top_right":
            x = mon.x + mon.width - (w.gapX - CONKY_VERSATZ) - b
        elif w.position == "top_left":
            x = mon.x + w.gapX - CONKY_VERSATZ
        else:   # mitte: Mitte des Bildschirms − Breite/2 − gap_x (gemessen mit Conky 1.22, ohne Versatz)
            x = mon.x + mon.width // 2 - b // 2 - w.gapX
        out.append((x, mon.y + w.gapY - CONKY_VERSATZ))
    return out


def top_edge_for(mon: bildschirm.Monitor) -> int:
    """gap_y oben für einen Bildschirm mit bekannter Leiste (mon.inset_top): Leiste + Rand, wie top_edge, aber ohne xprop zu fragen."""
    return mon.inset_top + edge_gap(mon.scale)


def apply_layout(cfg: konfig.Config, states: Optional[dict] = None, now_: Optional[dt.datetime] = None,
                 fresh: bool = False) -> int:
    """Widgets nach der Anordnung setzen; geänderte Dateien schreiben, laufende Widgets neu laden.
    Gibt die Zahl der geänderten Widgets zurück. Ein Prozess zur Zeit (Sperre), mehrere Conkys rufen es auf.
    fresh: die Einstellungen unter der Sperre neu laden (ein Conky-Lauf hat seine beim Start gelesen)."""
    changed = arrange_files(cfg, states, now_, fresh)
    restart_widgets(changed)
    return len(changed)


def arrange_files(cfg: konfig.Config, states: Optional[dict] = None, now_: Optional[dt.datetime] = None,
                   fresh: bool = False) -> List[Path]:
    """Wie apply_layout, ohne Neustart: gibt die geänderten Dateien zurück."""
    if cfg.layout == "frei" or not cfg.widgets:
        return []
    with konfig.open_lock(konfig.pfade.cache_dir / "layout.lock") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return []
        work = cfg
        if fresh:   # Änderungen aus dem Fenster seit dem Start dieses Laufs nicht überschreiben (RFB-11)
            now_cfg = konfig.load_config()
            if now_cfg.widgets is not None:
                work = now_cfg
        if not work.widgets or work.layout == "frei":
            return []
        if states is None or work is not cfg:
            states = {a.id: (states or {}).get(a.id) or abruf.load_state(a) for a in work.accounts}
        t = now_ or konfig.now()
        mon = chosen_monitor(work)
        head = mon.index if mon else 0
        arrange(work, {w.name: widget_height(work, states, w, t) for w in work.widgets},
                (mon.width, mon.height) if mon else None, top_edge(mon), mon.scale if mon else 100, panel_insets(mon))
        changed = []
        for w in work.widgets:
            try:
                same = w.file.read_text("utf-8") == conky.conky_text(w, head)
            except OSError:
                same = False
            if not same:
                write_widget(w, head)
                changed.append(w.file)
        if changed:
            konfig.save_config(work)   # Positionen merken (für den Wechsel zurück zu „frei“)
        if work is not cfg:   # neue Plätze auch in den Einstellungen des Aufrufers
            mine = {w.name: w for w in cfg.widgets}
            for w in work.widgets:
                if w.name in mine:
                    mine[w.name].position, mine[w.name].gapX, mine[w.name].gapY = w.position, w.gapX, w.gapY
        return changed


def recolor_widget(cfg: konfig.Config, name: str):
    """Das eine Widget neu schreiben und starten, wenn seine Conky-Datei nicht mehr zu den Farben passt."""
    for w in cfg.widgets or []:
        if w.name == name and w.file.exists() and w.file.read_text("utf-8") != conky.conky_text(w):
            write_widget(w)
            restart_widgets([w.file])


def conky_pids(files: List[Path]) -> List[int]:
    """Laufende Conky-Prozesse, die eine dieser Dateien zeigen (aus /proc, ohne pkill)."""
    wanted = {str(f) for f in files}
    pids = []
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            argv = (proc / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")
        except OSError:
            continue
        if argv and os.path.basename(argv[0]) == "conky" and any(a in wanted for a in argv[1:]):
            pids.append(int(proc.name))
    return pids


def _signal(files: List[Path], sig) -> int:
    n = 0
    for pid in conky_pids(files):
        try:
            os.kill(pid, sig)
            n += 1
        except OSError:
            pass
    return n


def all_widget_files() -> List[Path]:
    d = konfig.widgets_dir()
    return (sorted(d.glob("*.conkyrc")) if d.exists() else []) + [konfig.legacy_widget_file()]


SWAP_OVERLAP = 0.6   # s, die altes und neues Fenster gemeinsam stehen: das neue hat dann schon gezeichnet


def restart_widgets(files: List[Path], wait: bool = False, ensure: List[Path] = ()) -> int:
    """Laufende Widgets neu starten, damit sie Position und Farben zeigen – Conky liest sie nur beim Start (SIGUSR1
    baut das Fenster ebenso neu auf). Für neuen Inhalt reicht redraw_widgets. Nahtlos: erst steht das neue Fenster
    mit seinem Inhalt, dann geht das alte – alle zugleich und im Hintergrund, das Einstellungsfenster hängt nicht.
    Ohne grafische Sitzung bleiben die Widgets, wie sie sind. ensure: diese starten auch, wenn sie gerade nicht laufen.
    """
    if not can_start_conky():
        return 0
    running = [f for f in dict.fromkeys(files) if conky_pids([f])]
    running += [f for f in dict.fromkeys(ensure) if f not in running and f.exists()]
    if running:
        t = threading.Thread(target=_swap, args=(running, konfig.pfade.cache_dir / "tausch.lock"), name="widgets-tauschen")
        t.start()   # kein Daemon: ein Befehl endet erst, wenn getauscht ist
        if wait:
            t.join()
    return len(running)


def _swap(files: List[Path], lock_file: Path):
    import signal
    with konfig.open_lock(lock_file) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)   # nacheinander: ein zweiter Tausch sieht das neue Fenster als das alte
        old = {f: set(conky_pids([f])) for f in files}
        for f in files:
            launch_conky(f)
        for _ in range(40):   # bis zu 2 s, bis jedes neue Conky läuft
            if all(set(conky_pids([f])) - old[f] for f in files):
                break
            time.sleep(0.05)
        time.sleep(SWAP_OVERLAP)
        for pids in old.values():
            for pid in pids:
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass


def conky_output(args, layout=True):
    """Inhalt eines Widgets rechnen und ausgeben (Befehl conky): in die Datei --datei, die Conky liest, sonst nach stdout.
    Danach, falls nötig, Höhe lernen, Farben der Jahreszeit und Anordnung nachziehen. layout=False: nur der Inhalt."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    cfg = konfig.load_config()
    # Was das Widget zeigt, steht in seinen Einstellungen, nicht im Befehl der Conky-Datei: Conky schneidet lange Befehle in
    # ${texeci} ab (conky.COMMAND_MAX). Optionen gehen vor, wenn sie angegeben sind (von Hand, oder Dateien älterer Versionen).
    own = next((w for w in cfg.widgets or [] if w.name == args.name), None)
    mine = own or konfig.Widget(args.name, widget="stundenplan", kind="alle")

    def pick(value, default):
        return default if value is None else value
    widget = konfig.WIDGETS.get(pick(args.widget, mine.widget), "overview")
    kind = pick(args.kind, mine.kind)
    height = pick(args.height, mine.height)
    hide_excused = u.hide_days(args.entschuldigte_ausblenden, own.hideExcused if own else u.HIDE_EXCUSED_DAYS)
    hide_read = u.hide_days(args.gelesene_ausblenden, own.hideRead if own else u.HIDE_READ_DAYS)
    scale = konfig.norm_scale(pick(args.groesse, mine.scale))
    states = {a.id: abruf.load_state(a) for a in cfg.accounts}
    loading = abruf.lock_active()
    if cfg.complete and not loading and any(abruf.account_needs_refresh(cfg, a) for a in cfg.accounts if a.complete):
        # im Hintergrund laden, damit Conky nicht hängt
        try:
            subprocess.Popen([sys.executable, konfig.SKRIPT, "refresh", "--quiet", "--stale"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            loading = True
        except OSError:
            pass
    text = conky.render(cfg, states, widget, kind, konfig.now(), pick(args.font, mine.font), pick(args.width, mine.width),
                        pick(args.rotate, mine.rotate), loading, dark=not (args.hell or mine.theme == konfig.THEME_HELL),
                        height=height, sections=args.bereiche or mine.sections, one_line=args.kompakt or mine.compact,
                        overdue=args.ueberfaellig or mine.overdue, hide_excused=hide_excused, hide_read=hide_read, scale=scale)
    target = args.datei or (konfig.output_file(args.name) if args.anzeige and args.name else "")
    if target:
        konfig.write_private(Path(target), text)
    else:
        print(text, flush=True)
    if args.name and not height and cfg.layout != "frei":
        try:
            learn_height(args.name, conky.text_height(text.split("\n"), float(conky.font_size(10, scale)))
                         + conky.window_extra(scale)[1])
        except OSError:
            pass
    if layout and cfg.layout == "frei" and cfg.theme == "saisonal":
        try:   # neue Jahreszeit: Hintergrund und Akzent stehen in der Conky-Datei (sonst über apply_layout)
            recolor_widget(cfg, args.name)
        except Exception:  # noqa: BLE001 – die Anzeige geht vor
            pass
    if layout and cfg.layout != "frei" and cfg.widgets:
        try:   # Inhalt kann höher oder niedriger geworden sein: Widgets nachrücken (nur bei Änderung)
            apply_layout(cfg, states, fresh=True)
        except Exception:  # noqa: BLE001 – die Anzeige geht vor
            pass
    return 0


def render_widget_file(f: Path) -> bool:
    """Inhalt eines Widgets in seine Datei schreiben (ohne Anordnen). False bei einer Datei ohne catp – alt oder von
    Hand angepasst: die zeigt neuen Inhalt erst nach einem Neustart."""
    import re
    import shlex
    try:
        m = re.search(r"\$\{texeci \d+ python3 '[^']*' conky (.*?)\}\$\{catp ", f.read_text("utf-8", "replace"))
        if not m:
            return False
        p = argparse.ArgumentParser(add_help=False, exit_on_error=False)
        conky_args(p)
        conky_output(p.parse_args(shlex.split(m.group(1))), layout=False)
        return True
    except (OSError, ValueError, argparse.ArgumentError, SystemExit):
        return False


def render_all() -> List[Path]:
    """Alle Widgets neu zeichnen; gibt die Dateien zurück, die dafür neu starten müssen (ohne catp)."""
    return [f for f in all_widget_files() if f.exists() and not render_widget_file(f)]


def save_and_reload(cfg: konfig.Config):
    """Einstellungen speichern und die laufenden Widgets anpassen: Conky-Dateien, deren Farben nicht mehr passen, neu
    schreiben, alle neu zeichnen (Namen, Design … zeigen die Widgets so sofort), neu starten, was Conky erst beim Start liest."""
    konfig.save_config(cfg)
    changed = []
    for w in cfg.widgets or []:   # eine Farbvorlage steht in der Conky-Datei (Hintergrund, Akzent)
        if w.file.exists() and w.file.read_text("utf-8") != conky.conky_text(w):
            write_widget(w)
            changed.append(w.file)
    stale = render_all()
    restart_widgets(changed + stale + arrange_files(cfg))


def redraw_widgets() -> int:
    """Neuen Inhalt (frische Daten, Namen, Design) zeigen, ohne Widgets neu zu starten; nur wenn sich Höhen und damit
    Positionen ändern, starten die betroffenen nahtlos neu."""
    stale = render_all()
    return restart_widgets(stale + arrange_files(konfig.load_config()))


def stop_widget(f: Path):
    import signal
    _signal([f], signal.SIGTERM)


def systemd_user() -> bool:
    """Läuft ein systemd-Benutzerdienst, in dem Widgets eine eigene Einheit bekommen können?"""
    run = os.environ.get("XDG_RUNTIME_DIR", "")
    return bool(shutil.which("systemd-run") and run and Path(run, "systemd").is_dir())


def conky_command(f: Path) -> List[str]:
    """Conky in einer eigenen systemd-Einheit (Scope). Sonst gehört das Widget zur Einheit des Programms, das es
    startet – Einstellungsfenster, Terminal, Editor –, und GNOME rechnet seine Fenster diesem Programm zu: Beenden
    über das Dock schließt dann auch die Widgets. Ohne systemd wie bisher in einer eigenen Sitzung."""
    cmd = ["conky", "-c", str(f)]
    if systemd_user():
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect",
                "--description=" + texte.systemd_beschreibung(f.stem), *cmd]
    return cmd


def launch_conky(f: Path):
    subprocess.Popen(conky_command(f), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, env=schluessel.host_env())


def can_start_conky() -> bool:
    return bool(shutil.which("conky") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")))


def start_widget(w: konfig.Widget) -> bool:
    stop_widget(w.file)
    if not can_start_conky():
        return False
    render_widget_file(w.file)   # das erste Bild zeigt schon den Inhalt
    launch_conky(w.file)
    return True


def write_widget(w: konfig.Widget, head: Optional[int] = None):
    konfig.write_private(w.file, conky.conky_text(w, head))   # Ordner 0700, Datei 0600 (SI-6)
    write_autostart(w)


def write_autostart(w: konfig.Widget):
    konfig.write_private(konfig.autostart_file(w.name),
                  "[Desktop Entry]\nType=Application\n"
                  f"Name={texte.autostart_name(w.name)}\nComment={texte.AUTOSTART_BESCHREIBUNG}\n"
                  f"Exec=sh -c \"sleep 8; exec conky -c '{w.file}'\"\nX-GNOME-Autostart-enabled=true\n",
                  private_parent=False)   # ~/.config/autostart gehört auch anderen Programmen


def delete_widget(w: konfig.Widget):
    stop_widget(w.file)
    w.file.unlink(missing_ok=True)
    konfig.output_file(w.name).unlink(missing_ok=True)
    konfig.autostart_file(w.name).unlink(missing_ok=True)


def read_conkyrc(name: str, f: Path) -> konfig.Widget:
    import re
    import shlex
    t = f.read_text("utf-8", "replace")

    def val(pattern, default, conv=str):
        m = re.search(pattern, t)
        try:
            return conv(m.group(1)) if m else default
        except ValueError:
            return default
    cmd = []
    # erst die Kommentarzeile mit den Optionen, dann der Befehl: bei Dateien älterer Versionen stehen sie dort, und eine von
    # Hand in den Befehl geschriebene Option geht vor
    for pattern in (rf"^{conky.OPTIONS_PREFIX}(.*)$", r"\$\{(?:execpi|texeci) \d+ (.*?)\}(?:\$\{catp [^}]*\})?\s*$"):
        m = re.search(pattern, t, re.M)
        try:
            cmd += shlex.split(m.group(1)) if m else []
        except ValueError:
            pass
    opt = {a: cmd[i + 1] for i, a in enumerate(cmd[:-1]) if a.startswith("-")}

    def num(key, default):
        return int(opt[key]) if opt.get(key, "").isdigit() else default
    w = konfig.Widget(name=name, widget=konfig.WIDGET_NAMES.get(konfig.WIDGETS.get(opt.get("-w", ""), ""), "stundenplan"),
               kind=opt.get("-k", "alle"), position=val(r"alignment = '(\w+)'", "top_right"),
               gapX=val(r"gap_x = (\d+)", 40, int), gapY=val(r"gap_y = (\d+)", 70, int),
               width=num("--width", 320), font=opt.get("--font", "DejaVu Sans"), rotate=num("--rotate", 20),
               height=num("--height", 0), scale=konfig.norm_scale(num("--groesse", konfig.SCALE_DEFAULT)),
               theme=konfig.THEME_HELL if "--hell" in cmd else konfig.THEME_DUNKEL, sections=konfig.norm_sections(opt.get("--bereiche", "")),
               compact="--kompakt" in cmd, overdue="--ueberfaellig" in cmd)
    if w.position not in POSITIONS:
        w.position = "top_right"
    return w


def unique_name(widgets: List[konfig.Widget], base: str) -> str:
    names = {w.name for w in widgets}
    if base not in names:
        return base
    return next(f"{base}-{i}" for i in range(2, 1000) if f"{base}-{i}" not in names)


def adopt_widgets(cfg: konfig.Config) -> bool:
    """Widget-Dateien älterer Versionen in die Einstellungen übernehmen und übereinanderliegende auseinanderrücken.
    True, wenn sich etwas geändert hat (Einstellungen dann speichern)."""
    if cfg.widgets is not None:
        return False
    cfg.widgets = []
    d = konfig.widgets_dir()
    changed = []
    for f in sorted(d.glob("*.conkyrc")) if d.exists() else []:
        cfg.widgets.append(read_conkyrc(f.stem, f))
    legacy = konfig.legacy_widget_file()
    if legacy.exists():
        was_running = bool(conky_pids([legacy]))
        w = read_conkyrc(unique_name(cfg.widgets, "stundenplan"), legacy)
        cfg.widgets.insert(0, w)
        stop_widget(legacy)
        legacy.unlink()
        (konfig.pfade.autostart_dir / "stundenplan-widget.desktop").unlink(missing_ok=True)
        changed.append((w, was_running))
    for w in cfg.widgets:
        before = (w.gapX, w.gapY)
        place(cfg.widgets, w)
        if (w.gapX, w.gapY) != before and all(w is not c for c, _ in changed):
            changed.append((w, bool(conky_pids([w.file]))))
    for w, running in changed:
        write_widget(w)
        if running:
            start_widget(w)
    return True


def load_config_with_widgets() -> konfig.Config:
    cfg = konfig.load_config()
    if cfg.nicht_speichern:   # Einstellungen gerade nicht lesbar: nichts übernehmen, nichts schreiben
        return cfg
    if adopt_widgets(cfg) and (konfig.pfade.config_file.exists() or cfg.widgets):
        konfig.save_config(cfg)
    return cfg


def name_base(text: str, fallback: str = "") -> str:
    """Name eines Widgets für Dateinamen und Autostart-Zeile: nur a–z, 0–9, _ und -."""
    import re
    return re.sub(r"[^a-z0-9_-]+", "_", text.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
                  .replace("ß", "ss")).strip("_-") or fallback


def add_widget(cfg: konfig.Config, widget: str = "uebersicht", kind: str = "alle", position: str = "top_right",
               name: str = "", **opts) -> konfig.Widget:
    """Neues Widget auf dem ersten freien Platz; schreibt Datei und Autostart, speichert die Einstellungen."""
    if cfg.widgets is None:
        adopt_widgets(cfg)
    base = name_base(name or widget, widget)   # ohne das Kind: Name steht in Dateinamen und Prozessliste (SI-6)
    opts.setdefault("compact", konfig.compact_default(widget))
    w = konfig.Widget(name=base if name else unique_name(cfg.widgets, base), widget=widget, kind=kind, position=position,
               **opts)
    w.sections = konfig.norm_sections(w.sections)
    cfg.widgets = [o for o in cfg.widgets if o.name != w.name]
    w.scale = konfig.norm_scale(w.scale)
    if "gapX" not in opts:
        move_to_free_place(cfg.widgets, w, chosen_monitor(cfg))
    cfg.widgets.append(w)
    write_widget(w)
    konfig.save_config(cfg)
    apply_layout(cfg)
    return w


def update_widget(cfg: konfig.Config, w: konfig.Widget, **changes) -> konfig.Widget:
    """Art, Kind, Ecke, Höhe oder Design eines Widgets ändern; bei neuer Ecke auf einen freien Platz."""
    old_pos, old_width, old_scale = w.position, w.width, w.scale
    if changes.get("widget") == "sammel" and w.widget not in ("stundenplan", "sammel") and "compact" not in changes:
        w.compact = konfig.compact_default("sammel")   # neu als Sammel-Widget: die Vorgabe (von Stundenplan bleibt die Wahl)
    for k, v in changes.items():
        setattr(w, k, v)
    w.sections = konfig.norm_sections(w.sections)
    w.scale = konfig.norm_scale(w.scale)
    if w.scale != old_scale:
        forget_height(w.name)   # die gelernte Korrektur gilt für die alte Größe
    if cfg.layout == "frei" and (w.position != old_pos or w.width != old_width or w.scale != old_scale):
        move_to_free_place(cfg.widgets, w, chosen_monitor(cfg))   # Fenster breiter oder schmäler: Platz neu suchen
    konfig.save_config(cfg)
    if cfg.layout == "frei":
        write_widget(w)
        restart_widgets([w.file])   # Conky liest Position, Farben und Höhe nur beim Start
    else:
        apply_layout(cfg)           # schreibt jede geänderte Datei, auch die von w, und startet sie neu
    render_widget_file(w.file)      # sofort neu zeichnen: „… ausblenden“ ändert die Conky-Datei nicht
    return w


def remove_widget(cfg: konfig.Config, w: konfig.Widget):
    delete_widget(w)
    cfg.widgets = [o for o in cfg.widgets or [] if o is not w]
    konfig.save_config(cfg)
    apply_layout(cfg)


def move_widget(cfg: konfig.Config, w: konfig.Widget, delta: int):
    """Reihenfolge ändern (Zeile, Spalte und Block ordnen in dieser Reihenfolge an)."""
    ws = cfg.widgets or []
    i = ws.index(w)
    j = max(0, min(len(ws) - 1, i + delta))
    ws.insert(j, ws.pop(i))
    konfig.save_config(cfg)
    apply_layout(cfg)


def set_layout(cfg: konfig.Config, layout: str, side: str = "", columns: int = 0) -> int:
    """Anordnung wählen und gleich anwenden. „frei“ lässt alle Widgets, wo sie sind: Position und Platz stehen in
    ihren Dateien und in den Einstellungen, es muss nichts neu gestartet werden."""
    cfg.layout = layout if layout in LAYOUTS else "frei"
    cfg.layoutSide = side if side in SIDES else cfg.layoutSide
    cfg.layoutColumns = max(1, columns) if columns else cfg.layoutColumns
    konfig.save_config(cfg)
    return apply_layout(cfg) if cfg.layout != "frei" else 0


def kind_free_names(cfg: konfig.Config) -> tuple:
    """Widgets, deren Name noch das Kind trägt („hausuebungen-mia“), unter einer Kennung ohne Kind neu anlegen: Datei,
    Autostart-Eintrag, Ausgabe und gemerkte Höhe ziehen um, die Vorgaben der Datei bleiben. Gibt (Anzahl der
    umbenannten, neue Dateien der Widgets, die liefen – sie starten danach wieder) zurück."""
    import re
    running, count = [], 0
    for w in cfg.widgets or []:
        if w.kind in ("alle", "") or not has_kind_name(w):
            continue
        old_name, old_file = w.name, w.file
        was_running = bool(conky_pids([old_file]))
        try:
            text = old_file.read_text("utf-8")
        except OSError:
            text = ""
        stop_widget(old_file)
        w.name = unique_name([o for o in cfg.widgets if o is not w], name_base(w.widget, "widget"))
        if text:
            text = re.sub(f"--name {re.escape(old_name)}(?=\\s|$)", f"--name {w.name}",
                          text.replace(f"own_window_title = '{konfig.WINDOW_TITLE.format(old_name)}'",
                                       f"own_window_title = '{konfig.WINDOW_TITLE.format(w.name)}'")
                          .replace(str(konfig.output_file(old_name)), str(konfig.output_file(w.name))), flags=re.M)
            konfig.write_private(w.file, text)
            write_autostart(w)
            conky.adopt_kind_free(w.file)
        else:
            write_widget(w)
        old_file.unlink(missing_ok=True)
        konfig.output_file(old_name).unlink(missing_ok=True)
        konfig.autostart_file(old_name).unlink(missing_ok=True)
        _rename_height(old_name, w.name)
        count += 1
        if was_running:
            running.append(w.file)
    return count, running


def has_kind_name(w: konfig.Widget) -> bool:
    """Trägt der Name das Kind – so, wie add_widget ihn bis 2.x bildete (Art, Bindestrich, Kind, ggf. Zähler)?"""
    import re
    base = name_base(f"{w.widget}-{w.kind}")
    return bool(re.fullmatch(re.escape(base) + r"(-\d+)?", w.name))


def forget_height(name: str):
    """Gemerkte Höhe und Korrektur eines Widgets vergessen (die Größe hat sich geändert)."""
    f = konfig.pfade.cache_dir / HEIGHTS_FILE_NAME
    try:
        d = json.loads(f.read_text("utf-8"))
        if isinstance(d, dict) and name in d:
            del d[name]
            konfig.write_private(f, json.dumps(d))
    except (OSError, ValueError):
        pass


def _rename_height(old: str, new: str):
    f = konfig.pfade.cache_dir / HEIGHTS_FILE_NAME
    try:
        d = json.loads(f.read_text("utf-8"))
        if isinstance(d, dict) and old in d:
            d[new] = d.pop(old)
            konfig.write_private(f, json.dumps(d))
    except (OSError, ValueError):
        pass


BEREICHE_HELP = ("nur sammel: Bereiche mit Komma, z. B. stundenplan,klassenbuch,abwesenheiten,mitteilungen "
                 "(dazu hausuebungen, tests; leer = alle)")


def widget_args(sp, default="stundenplan", kind_default="alle"):
    sp.add_argument("-w", "--widget", default=default, choices=sorted(konfig.WIDGETS), metavar="ART",
                    help="stundenplan, naechste, hausuebungen, tests, klassenbuch, abwesenheiten, mitteilungen, "
                         "sammel, uebersicht")
    sp.add_argument("-k", "--kind", default=kind_default, help="Vorname, ID oder 'alle' (wechselt automatisch)")
    sp.add_argument("--bereiche", default="", help=BEREICHE_HELP)
    sp.add_argument("--kompakt", action="store_true", help="stundenplan, sammel: kompakte Sicht")
    sp.add_argument("--ueberfaellig", action="store_true", help="hausuebungen, sammel: auch überfällige Hausübungen zeigen")
    hide_options(sp)


def hide_options(sp):
    """Optionen zu „Entschuldigte ausblenden“ und „Gelesene ausblenden“; None = nicht angegeben (Einstellung bzw. Vorgabe)."""
    sp.add_argument("--entschuldigte-ausblenden", type=int, choices=u.HIDE_CHOICES, metavar="TAGE",
                    help="abwesenheiten, sammel: wann entschuldigte verschwinden – 3, 7 (Vorgabe) oder 14 Tage, 0 = nie")
    sp.add_argument("--gelesene-ausblenden", type=int, choices=u.HIDE_CHOICES, metavar="TAGE",
                    help="mitteilungen, sammel: wann gelesene verschwinden – 3, 7 oder 14 (Vorgabe) Tage, 0 = nie")


def conky_args(c):
    """Alle Optionen des Befehls conky. Was nicht angegeben ist (None), kommt aus den Einstellungen des Widgets --name."""
    widget_args(c, default=None, kind_default=None)
    c.add_argument("--font")
    c.add_argument("--width", type=int)
    c.add_argument("--groesse", type=int, help="Größe in Prozent (70 bis 130 in 5er-Schritten, Vorgabe 100)")
    c.add_argument("--rotate", type=int, help="Sekunden je Kind bei -k alle")
    c.add_argument("--hell", action="store_true", help="helles Conky-Design (für die Akzentfarben)")
    c.add_argument("--height", type=int, help="feste Fensterhöhe in px (kürzt den Inhalt)")
    c.add_argument("--name", default="", help=argparse.SUPPRESS)   # Widget-Name: Einstellungen, Ausgabe, Messen des Fensters
    c.add_argument("--anzeige", action="store_true", help=argparse.SUPPRESS)   # Inhalt in die Datei, die das Widget --name liest
    c.add_argument("--datei", default="", help=argparse.SUPPRESS)  # … in diese Datei (Befehl älterer Versionen)
