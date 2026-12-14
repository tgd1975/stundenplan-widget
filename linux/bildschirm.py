"""Bildschirme: lesen (`xrandr --listmonitors`), beschreiben, wählen – die Regeln für „Zeile, Spalte und Block ordnen auf
einem wählbaren Bildschirm an“ (DESIGN.md, „Größe und Bildschirme“; Fälle: gemeinsam/faelle/anordnung.json).

Reine Rechnung bis auf `monitors()`, das xrandr fragt. Keine Einstellungen, kein Fenster: widgets.py und conky.py rechnen
damit. Unter Wayland sieht dieses Programm nur, was XWayland meldet; ohne Angaben gibt es keinen Bildschirm in der Liste und
alles gilt für den Hauptbildschirm.
"""
import dataclasses
import os
import re
import shutil
import subprocess
from typing import List, Optional, Tuple

import texte


@dataclasses.dataclass(frozen=True)
class Monitor:
    index: int            # Nummer in `xrandr --listmonitors` (ab 0); Conky zählt ebenso (`xinerama_head`)
    width: int
    height: int
    x: int
    y: int
    primary: bool = False
    scale: int = 100      # Prozent: wie stark dieser Bildschirm vergrößert (X11 kennt nur eine Skalierung für alle: immer 100)
    inset_top: int = 0    # Höhe der Leiste oben in px (Arbeitsbereich = Bildschirm ohne sie), 0 = unbekannt oder keine
    inset_bottom: int = 0   # Höhe der Leiste unten in px (Taskleiste), 0 = unbekannt oder keine
    inset_left: int = 0     # Breite einer Leiste links (Dock) in px
    inset_right: int = 0    # Breite einer Leiste rechts in px


def parse_monitors(output: str) -> List[Monitor]:
    """Bildschirme aus der Ausgabe von `xrandr --listmonitors`, in der Reihenfolge der Liste (der Hauptbildschirm steht vorn)."""
    found = re.findall(r"^\s*(\d+): \+(\*?)\S+ (\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)", output, re.M)
    return [Monitor(int(i), int(w), int(h), int(x), int(y), bool(star)) for i, star, w, h, x, y in found]


def monitors() -> List[Monitor]:
    """Alle Bildschirme; leer, wenn xrandr oder die grafische Sitzung fehlt."""
    if not shutil.which("xrandr") or not os.environ.get("DISPLAY"):
        return []
    try:
        out = subprocess.run(["xrandr", "--listmonitors"], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_monitors(out)


def main_monitor(mons: List[Monitor]) -> Optional[Monitor]:
    """Der Hauptbildschirm: der als primär gemeldete, sonst der erste."""
    return next((m for m in mons if m.primary), mons[0] if mons else None)


def ordered(mons: List[Monitor]) -> List[Monitor]:
    """Hauptbildschirm zuerst, die übrigen in der Reihenfolge der Liste: ihre Plätze sind „Bildschirm 1“, „Bildschirm 2“ …"""
    main = main_monitor(mons)
    return ([main] if main else []) + [m for m in mons if m is not main]


def number(mons: List[Monitor], m: Monitor) -> int:
    """Nummer eines Bildschirms (Hauptbildschirm: 1)."""
    return ordered(mons).index(m) + 1


def key(m: Monitor, main: Monitor) -> str:
    """Schlüssel zum Speichern: Auflösung und Lage zum Hauptbildschirm („2560x1440+1920+0“, „1920x1080-1920+0“). Zwei gleiche
    Monitore unterscheidet die Lage; wird alles zusammen verschoben, bleibt der Schlüssel gleich. Der Hauptbildschirm wird
    nicht mit einem Schlüssel gespeichert, sondern als leerer Text."""
    return f"{m.width}x{m.height}{m.x - main.x:+d}{m.y - main.y:+d}"


LINKS, RECHTS, OBEN, UNTEN = "links", "rechts", "oben", "unten"   # kennung: Lage zum Hauptbildschirm (gemeinsam/faelle/anordnung.json)


def position(m: Monitor, main: Monitor) -> str:
    """Lage zum Hauptbildschirm: LINKS, RECHTS, OBEN oder UNTEN – nach dem Versatz der Mitten, bei gleichem Versatz
    waagrecht."""
    dx = (m.x * 2 + m.width) - (main.x * 2 + main.width)
    dy = (m.y * 2 + m.height) - (main.y * 2 + main.height)
    if abs(dx) >= abs(dy):
        return RECHTS if dx > 0 else LINKS
    return UNTEN if dy > 0 else OBEN


POSITION_TEXT = {LINKS: texte.BILDSCHIRM_LAGE_LINKS, RECHTS: texte.BILDSCHIRM_LAGE_RECHTS,
                 OBEN: texte.BILDSCHIRM_LAGE_OBEN, UNTEN: texte.BILDSCHIRM_LAGE_UNTEN}


def describe(mons: List[Monitor], m: Monitor) -> str:
    """„Bildschirm 2 · 2560 × 1440 · rechts vom Hauptbildschirm“."""
    main = main_monitor(mons)
    return texte.einst_bildschirm_zeile(number(mons, m), m.width, m.height, POSITION_TEXT[position(m, main)])


def choose(mons: List[Monitor], stored: str) -> Tuple[Optional[Monitor], bool]:
    """Der Bildschirm, auf dem angeordnet wird, und ob der gespeicherte gefunden wurde. Leer, nicht (mehr) da oder
    unbekannt: der Hauptbildschirm (gefunden = False nur, wenn ein Schlüssel gespeichert war und fehlt). Die Einstellung selbst
    bleibt unberührt: kommt der Bildschirm wieder, gilt er wieder."""
    main = main_monitor(mons)
    if main is None or not stored:
        return main, True
    for m in mons:
        if m is not main and key(m, main) == stored:
            return m, True
    return main, False


def with_inset(m: Monitor, inset_top: int, inset_bottom: int = 0, inset_left: int = 0, inset_right: int = 0) -> Monitor:
    return dataclasses.replace(m, inset_top=max(0, inset_top), inset_bottom=max(0, inset_bottom),
                               inset_left=max(0, inset_left), inset_right=max(0, inset_right))


def of_window(mons: List[Monitor], x: int, y: int, width: int, height: int) -> Optional[Monitor]:
    """Der Bildschirm, zu dem ein Fenster (linke obere Ecke x, y, Größe) gehört: der, auf dem sein Mittelpunkt liegt; liegt er
    auf keinem, der Hauptbildschirm („Frei“: jedes Widget bleibt, wo es ist; steht es auf keinem Bildschirm, gilt der
    Hauptbildschirm). None ohne Bildschirme."""
    cx, cy = x + width // 2, y + height // 2
    for m in ordered(mons):
        if m.x <= cx < m.x + m.width and m.y <= cy < m.y + m.height:
            return m
    return main_monitor(mons)
