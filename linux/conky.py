"""Ausgabe für Conky: der Text eines Widgets (`Out`, `render*`), die Vorlage der Conky-Datei (`CONKY_TEMPLATE`,
`conky_text`) und die Anpassung vorhandener Dateien an die Vorlage (`adopt_*`).

Diese Datei kennt weder Prozesse noch Fenster: Conky starten, Anordnen und Messen steht in widgets.py.
"""
import datetime as dt
import re
import textwrap
import time
from pathlib import Path
from typing import List, Optional

import konfig
import abruf
import bildschirm
import untis as u
import feste
import texte


ICONS = {"news": texte.SYMBOL_NACHRICHT_DES_TAGES, "message": texte.SYMBOL_MITTEILUNG, "cancel": texte.SYMBOL_ENTFALL,
         "change": texte.SYMBOL_AENDERUNG, "exam": texte.SYMBOL_TEST, "homework": texte.SYMBOL_HAUSUEBUNG,
         "absence": texte.SYMBOL_ABWESENHEIT, "entry": texte.SYMBOL_EINTRAG}


# Gestaltung (docs/gestaltung/README.md): Statusbalken 4 × 34 px, laufende Stunde auf `now`, Pill in `on-status` auf der
# Statusfarbe. Conky kennt keine abgerundeten Flächen und keine Hintergrundfarbe für Text: Balken, Zeilenhintergrund und
# Pill sind Rechtecke (`execbar` und `hr`), die vor dem Text gezeichnet werden.
BAR_W, BAR_H = 4, 34              # Statusbalken: zwei Zeilen zu je LINE_H
PILL_H, PILL_PAD = 15, 6          # Höhe und Innenabstand seitlich (README: 6 px)
PILL_SIZE = 9                     # pt wie die Zeile; README: 10 px. Eine kleinere Schrift in der Zeile macht sie 2 bis 3 px höher
PILL_DY = -2                      # `hr` liegt mit der Mitte 9 px unter dem Zeilenanfang; die Pill mittig zum Text
FIT_RESERVE = 12                  # px, die bei fester Höhe unter der letzten Zeile frei bleiben (Out.fit)
LINE_H = 17                       # Höhe einer Zeile in Standardschrift (line_height)
TEXT_GAP = 6                      # px, die zwischen einem Text und dem, was rechts steht, mindestens frei bleiben
# `goto X` zählt ab dem Fensterrand, `alignr` endet am rechten Rand des Textbereichs (hinter dem Innenrand): von X bis dort
# sind es width + RIGHT_EXTRA - X px (mit Conky 1.22 bei 96 dpi gemessen; bei anderer Auflösung wächst alles im selben Maß).
RIGHT_EXTRA = 13

# Breite der Zeichen von DejaVu Sans Bold in Tausendstel der Schriftgröße. Conky kennt die Breite eines Textes nicht, die
# Pill braucht sie; mit einer anderen Schrift ist es eine Näherung (unbekannte Zeichen: 650).
_ZEICHEN_BREITE = ((343, "ijl"), (348, " "), (365, "/"), (372, "IJ"), (380, "."), (415, "-"), (435, "f"), (478, "t"),
                   (493, "r"), (582, "z"), (593, "c"), (595, "s"), (637, "L"), (645, "x"), (652, "vy"), (665, "k"),
                   (675, "aä"), (678, "e"), (682, "T"), (683, "EF"), (687, "oö"), (696, "0123456789"), (712, "hnuü"),
                   (716, "bdgpq"), (719, "ß"), (720, "S"), (724, "Y"), (725, "Z"), (733, "P"), (734, "C"), (762, "B"),
                   (770, "R"), (771, "X"), (774, "AVÄ"), (775, "K"), (812, "UÜ"), (821, "G"), (830, "D"), (837, "HN"),
                   (850, "OQÖ"), (924, "w"), (995, "M"), (1042, "m"), (1103, "W"),
                   (380, ",."), (400, ":;"), (457, "()"), (500, "–"), (838, "✉✎✗⇄+"), (896, "★☐☰⚑"), (1000, "…—"))
ZEICHEN_BREITE = {c: w for w, cs in _ZEICHEN_BREITE for c in cs}
NORMAL = 0.89   # nicht fette Schrift ist um so viel schmäler (DejaVu Sans, an Wörtern gemessen)


def text_width(text: str, size: float, bold: bool = True) -> int:
    """Breite von Text in px bei dieser Schriftgröße (pt, 96 dpi), fett oder normal."""
    return round(sum(ZEICHEN_BREITE.get(c, 650) for c in text) * size * 96 / 72 / 1000 * (1 if bold else NORMAL))


def fit_text(text: str, size: float, px: int, minimum: int = 4, bold: bool = True) -> str:
    """Text so weit kürzen („…“), dass er bei dieser Schriftgröße in px Platz hat; mindestens `minimum` Zeichen."""
    text = (text or "").replace("\n", " ")
    for n in range(len(text), minimum, -1):
        cut = u._cut(text, n)
        if text_width(cut, size, bold) <= px:
            return cut
    return u._cut(text, minimum)


# =========================================================================== Ausgabe (Conky)
class Out:
    """Baut Conky-Text; esc() schützt '$' in Daten."""

    def __init__(self, font: str, width: int, theme: Optional[feste.ThemeState] = None, dark: bool = True,
                 max_height: int = 0):
        self.font, self.width, self.lines = font, width, []
        self.groups: List[Optional[int]] = []   # je Zeile: Nummer des Eintrags (kürzbar) oder None (bleibt)
        self.group: Optional[int] = None
        self.entries = 0
        self.cur_sect = 0                       # Sammelwidget: Nummer des Abschnitts
        self.heads: dict = {}                   # Zeilennummer einer Abschnittsüberschrift -> Abschnitt
        self.group_sect: dict = {}              # Eintrag -> Abschnitt
        self.err_sect: dict = {}                # Zeilennummer einer Fehlerzeile eines Abschnitts -> Abschnitt
        self.footer_at = None                   # Zeilennummer, ab der der Fuß (Fehler der Zugänge, Stand) beginnt
        self.more_n: dict = {}                  # Zeilennummer einer Zeile „+ N weitere“ (Kürzung) -> N
        self.max_height = max_height            # Höhe des Inhalts in px; 0: beliebig
        self.focus: Optional[tuple] = None      # (Einträge der Stunden von heute in Reihenfolge, Index der Stunde, die oben stehen soll)
        self.chars = max(14, (width - 110) // 7)
        self.theme = theme or feste.ThemeState("standard")
        self.accent = "${color #" + self.theme.palette(dark).accent + "}" if self.theme.key != "standard" else "${color4}"

    @staticmethod
    def esc(s) -> str:
        return str(s).replace("$", "$$")

    def b(self, size): return f"${{font {self.font}:bold:size={size}}}"
    def r(self, size): return f"${{font {self.font}:size={size}}}"
    def add(self, s):
        self.lines.append(s)
        self.groups.append(self.group)

    @staticmethod
    def bar(col: str, first: bool = True) -> str:
        """Statusbalken BAR_W px breit und eine Zeile (LINE_H) hoch, am Anfang der Zeile; zwei Zeilen übereinander
        ergeben den Balken von 34 px. Conky zeichnet einen Pixel mehr, als `execbar` verlangt, und mittig zur Zeile; das
        `voffset` davor und danach rückt ihn an den Zeilenanfang (die erste Zeile eines Eintrags ist mit der fetten
        Schrift 1 px höher). Höher als eine Zeile darf `execbar` nicht sein: sonst wächst die Zeile um die Höhe des
        Balkens."""
        dy = 3 if first else 2
        return f"${{voffset {dy}}}{col}${{execbar {LINE_H - 1},{BAR_W - 1} echo 100}}${{voffset {-dy}}}${{color}}"

    @staticmethod
    def now_box(h: int) -> str:
        """Hintergrund der laufenden Stunde (`now`, color7) über die ganze Breite, h px hoch, 2 px über der Zeile
        beginnend; `hr` zeichnet h Pixel, die Mitte 9 px unter dem Anfang der Zeile."""
        dy = round(h / 2 - 9 - 2)
        return f"${{voffset {dy}}}${{color7}}${{hr {h}}}${{voffset {-dy}}}${{color}}${{goto 0}}"

    def pill(self, col: str, text: str, size: int = PILL_SIZE) -> str:
        """Pill am rechten Rand: Rechteck in der Statusfarbe, Schrift in `on-status` (color9) mit PILL_PAD px Abstand
        seitlich. Ersetzt `${alignr}` und Text in der Zeile. Die Fläche ist ein `hr`, das ab `goto` bis zum rechten Rand
        reicht: anders als `execbar` ist es vom ersten Bild an gefüllt (Conky liest den Wert eines `execbar` erst im
        zweiten Durchlauf, bis dahin stünde die Schrift in `on-status` auf leerem Grund)."""
        w = text_width(text, size) + 2 * PILL_PAD
        x = self.width - w
        return (f"${{goto {x}}}${{voffset {PILL_DY}}}{col}${{hr {PILL_H}}}${{voffset {-PILL_DY}}}"
                f"${{goto {x + PILL_PAD}}}{self.b(size)}${{color9}}{self.esc(text)}${{font}}${{color}}")

    def entry(self):
        """Nächste Zeilen gehören zu einem neuen Eintrag – bei fester Höhe fallen ganze Einträge weg."""
        self.entries += 1
        self.group = self.entries
        self.group_sect[self.group] = self.cur_sect

    def end_entries(self):
        self.group = None

    def header(self, title: str, right: str, sub: str = ""):
        img = konfig.decor_path(self.theme.ornament)
        pad, taken = "", 0
        if img:
            size = 40
            self.add(f"${{image {img} -p {self.width - size},0 -s {size}x{size}}}${{voffset -14}}")
            taken = size + 8
            pad = f" {taken}"
        taken += text_width(right, 10, False) + TEXT_GAP if right else 0
        title = fit_text(title, 14, self.width - taken)   # „Klassenbucheinträge“ lief neben einem Schmuckbild ins Datum
        title_color = self.accent if self.theme.key in feste.VIVID else "${color}"
        self.add(f"{self.b(14)}{title_color}{self.esc(title)}${{font}}${{alignr{pad}}}{self.r(10)}${{color1}}{self.esc(right)}${{font}}${{color}}")
        if sub:
            self.add(f"{self.r(9)}${{color1}}{self.esc(sub)}${{font}}${{color}}")
        self.add("${voffset -4}${color8}${hr 1}${color}${voffset 2}")   # Trennlinie in `line`, in jedem Design

    def section(self, title: str):
        self.cur_sect += 1
        self.heads[len(self.lines)] = self.cur_sect
        self.add(f"${{voffset 4}}{self.b(10)}{self.accent}{self.esc(title)}${{font}}${{color}}")

    def more(self, n: int):
        """Zeile „+ N weitere“ unter einer gekürzten Liste (Sammelwidget); n = 0: nichts."""
        if n > 0:
            self.more_n[len(self.lines)] = n
            self.note(u.more_text(n))

    def note(self, text: str, color="${color1}", error=False):
        for ln in textwrap.wrap(text, self.chars + 10)[:3]:
            if error:
                self.err_sect[len(self.lines)] = self.cur_sect
            self.add(f"{self.r(9)}{color}{self.esc(ln)}${{font}}${{color}}")

    def item(self, marker_col: str, left: str, title: str, right: str, detail: str, title_col="${color}",
             right_col="${color1}", detail_col="${color1}", left_col="${color1}", faded=False, icon="",
             icon_col="${color1}", extra="", box=""):
        """Zwei Zeilen: [Markierung] links | [Symbol] Titel [extra] …… rechts / Detail (mit Zeilenumbruch mehrere Zeilen, nur die letzte in detail_col). extra: gedämpfter Zusatz hinter
        dem Titel (Lehrkraft); box: Hintergrund der laufenden Stunde (now_box) vor der Zeile."""
        self.entry()
        cut = u._cut
        right = cut(right, 14)
        room = self.width + RIGHT_EXTRA - 74 - (text_width(f"{icon} ", 10) if icon else 0) \
            - (text_width(right, 10, False) + TEXT_GAP if right else 0)
        if faded:
            title_col = left_col = right_col = detail_col = "${color6}" if title_col != "${color2}" else title_col
        lead, lead2 = (self.bar(marker_col), self.bar(marker_col, False)) if marker_col else (" ", " ")
        sym = f"{icon_col}{self.esc(icon)} " if icon else ""
        tail = f"{self.r(9)}${{color1}} {self.esc(extra)}${{font}}" if extra else ""
        title = fit_text(title, 10, room - (text_width(f" {extra}", 9, False) if extra else 0))
        self.add(f"${{goto 0}}{box}{lead}${{goto 10}}{self.r(9)}{left_col}{self.esc(left)}${{font}}"
                 f"${{goto 74}}{self.b(10)}{sym}{title_col}{self.esc(title)}${{font}}{tail}"
                 f"${{alignr}}{right_col}{self.esc(right)}${{color}}")
        if detail:
            lines = detail.split("\n")   # mehrere Zeilen: je eine Detailzeile
            for i, ln in enumerate(lines):
                self.add(f"${{goto 0}}{lead2}${{goto 74}}{self.r(9)}{detail_col if i == len(lines) - 1 else '${color1}'}"
                         f"{self.esc(cut(ln, self.chars + 8))}${{font}}${{color}}"
                         + ("${voffset 2}" if i == len(lines) - 1 else ""))
        else:
            self.add("${voffset -6}")
        self.end_entries()

    def drop_entry(self, group: int):
        """Alle Zeilen eines Eintrags entfernen; die Zeilennummern in heads, more_n, err_sect und footer_at rücken nach."""
        keep = [i for i, g in enumerate(self.groups) if g != group]
        new_index = {old: new for new, old in enumerate(keep)}
        def remap(d):
            return {new_index[i]: v for i, v in d.items() if i in new_index}
        self.heads, self.more_n, self.err_sect = remap(self.heads), remap(self.more_n), remap(self.err_sect)
        if self.footer_at is not None:
            self.footer_at = sum(1 for i in keep if i < self.footer_at)
        self.lines = [self.lines[i] for i in keep]
        self.groups = [self.groups[i] for i in keep]

    def trim_top(self):
        """Passt der Inhalt nicht in die feste Höhe, steht die laufende Stunde möglichst weit oben (u.first_visible): die
        früheren Stunden des heutigen Tages fallen oben weg, nur so viele, wie nötig sind, und höchstens bis zur laufenden.
        Kein Hinweis darauf: die Stundennummer zeigt, dass frühere fehlen."""
        limit = self.max_height - FIT_RESERVE
        if not self.max_height or not self.focus:
            return
        groups, index = self.focus
        for g in groups[:index]:
            if text_height(self.lines) <= limit:
                break
            self.drop_entry(g)

    def fit(self):
        """Bei fester Höhe: letzte Einträge weglassen, bis alles hineinpasst, dafür „+ N weitere“.
        Im Sammelwidget fällt eine Überschrift mit ihrem letzten Eintrag weg, die Zeilen „+ N weitere“ der
        einzelnen Bereiche gehen in eine einzige Zeile am Ende ein, die alles zählt, was fehlt.
        FIT_RESERVE bleibt frei: Conky setzt die Zeilen etwas höher, als line_height rechnet; gemessen reichte das bis
        zu 11 px, dann stand „Stand“ im unteren Rand des Fensters und wurde angeschnitten."""
        limit = self.max_height - FIT_RESERVE
        if not self.max_height or text_height(self.lines) <= limit:
            return
        self.trim_top()
        if text_height(self.lines) <= limit:
            return
        sectioned = bool(self.heads)
        def more(n):
            return f"{self.r(9)}${{color1}}{self.esc(texte.weitere_n(n))}${{font}}${{color}}"
        sect_groups: dict = {}
        for g, sc in self.group_sect.items():
            sect_groups.setdefault(sc, set()).add(g)
        already = sum(self.more_n.values()) if sectioned else 0

        def kept(dropped):
            out = []
            for i, (ln, g) in enumerate(zip(self.lines, self.groups)):
                if g in dropped:
                    continue
                if sectioned and i in self.more_n:
                    continue
                if sectioned and i in self.heads and sect_groups.get(self.heads[i]) \
                        and sect_groups[self.heads[i]] <= dropped:
                    continue
                if sectioned and i in self.err_sect and self.footer_at is not None \
                        and sect_groups.get(self.err_sect[i]) and sect_groups[self.err_sect[i]] <= dropped:
                    # Eine Fehlerzeile fällt nie weg: die eines weggekürzten Abschnitts steht im Fuß, bei den Zugangsfehlern
                    out.append((self.footer_at - 0.5, ln, g))
                    continue
                out.append((i, ln, g))
            out.sort(key=lambda t: t[0])
            return out

        dropped = set()
        while any(g is not None and g not in dropped for g in self.groups):
            dropped.add(max(g for g in self.groups if g is not None and g not in dropped))
            if text_height([ln for _, ln, _ in kept(dropped)]) + line_height(more(0)) <= limit:
                break
        rest = kept(dropped)
        total = len(dropped) + already
        if sectioned:
            last = len(self.lines) - 1
        else:
            last = max((i for i, g in enumerate(self.groups) if g is not None and g not in dropped), default=None)
            if last is None:   # kein Eintrag passt: Hinweis nach der letzten festen Zeile vor den Einträgen
                last = next((i - 1 for i, g in enumerate(self.groups) if g is not None), len(self.lines) - 1)
        lines, groups, put = [], [], False
        for i, ln, g in rest:
            if i > last and not put:
                lines.append(more(total))
                groups.append(None)
                put = True
            lines.append(ln)
            groups.append(g)
        if not put:
            lines.append(more(total))
            groups.append(None)
        self.lines, self.groups = lines, groups

    def text(self):
        self.fit()
        return "\n".join(self.lines)


# Zeilenhöhe in Conky: größte Schrift der Zeile (am Anfang gilt die Standardschrift, size=10) plus voffset.
# Geeicht an laufenden Widgets: Fensterhöhe = Summe der Zeilen + WINDOW_EXTRA_H (Rand 2 × 14 und Rahmen).
def line_height(line: str, default_size: float = 10) -> int:
    """Höhe einer Zeile in px. default_size: die Standardschrift des Widgets (10 pt; bei einer Größe ≠ 100 % die verkleinerte
    bzw. vergrößerte, wie in der Conky-Datei `font = …:size=`) – für Zeilen, die nicht mit einer Schrift beginnen."""
    sizes = [float(x) for x in re.findall(r"\$\{font [^}]*size=([\d.]+)\}", line)]
    starts_with_font = re.match(r"(\$\{(goto|voffset|image|color)[^}]*\})*\$\{font [^}]*size=", line)
    size = max(sizes + ([] if starts_with_font else [default_size]))
    return round(size * 96 / 72 * 1.17) + 1 + sum(int(v) for v in re.findall(r"\$\{voffset (-?\d+)\}", line))


def text_height(lines: List[str], default_size: float = 10) -> int:
    return sum(line_height(ln, default_size) for ln in lines)


# =========================================================================== Größe
# Ein Widget mit der Größe g % entsteht, indem der Text, den Out und die render_* in Standardmaßen (100 %) bauen, zuletzt
# Zeichen für Zeichen mit g multipliziert wird: Schrift, Abstände, Linien, Balken, Bilder (`scale_text`), dazu die Breite, der
# Innenrand und die Standardschrift in der Conky-Datei. Umbruch, Kürzungen und „+ N weitere“ entscheiden vorher, in Standardmaßen,
# und bleiben deshalb bei jeder Größe gleich (DESIGN.md, „Größe“).
def font_size(size: float, percent: int) -> str:
    """Schriftgröße in pt für Conky, auf ganze pt gerundet (mindestens 1): Conky liest `size=` nur als ganze Zahl, bei „7.7“
    nimmt es eine Ersatzschrift (gemessen mit Conky 1.22)."""
    return str(max(1, konfig.scaled(int(size), percent)))


_DIRECTIVE = re.compile(r"(?<!\$)\$\{(font|goto|voffset|hr|alignr|execbar|image)\b([^}]*)\}")   # `$${` ist ein Text, kein Befehl


def _scale_directive(m, percent: int) -> str:
    name, args = m.group(1), m.group(2)

    def px(v) -> str:
        return str(konfig.scaled(int(v), percent))
    if name == "font":   # ${font} (zurück zur Standardschrift) bleibt
        return "${font " + re.sub(r"size=(\d+)$", lambda n: "size=" + font_size(int(n.group(1)), percent), args.lstrip()) + "}" \
            if args.strip() else m.group(0)
    if name in ("goto", "voffset", "hr", "alignr"):
        return "${" + name + (" " + px(args) if args.strip() else "") + "}"
    if name == "execbar":
        h, b, rest = re.fullmatch(r" (\d+),(\d+)(.*)", args).groups()
        return "${execbar " + px(h) + "," + px(b) + rest + "}"
    path, x, y, w, h = re.fullmatch(r" (.*) -p (-?\d+),(-?\d+) -s (\d+)x(\d+)", args).groups()
    return "${image " + path + " -p " + px(x) + "," + px(y) + " -s " + px(w) + "x" + px(h) + "}"


def scale_text(text: str, percent: int) -> str:
    """Den Conky-Text eines Widgets auf `percent` % bringen (100: unverändert)."""
    return text if percent == 100 else _DIRECTIVE.sub(lambda m: _scale_directive(m, percent), text)


MARGIN = 14   # border_inner_margin der Conky-Datei in Standardgröße


def window_extra(percent: int) -> tuple:
    """(Breite, Höhe), um die das Conky-Fenster größer ist als sein Inhalt: Innenrand zweimal plus Rahmen (gemessen: 32 und 34
    bei 100 %). Der Innenrand wächst mit, der Rahmen nicht."""
    m = konfig.scaled(MARGIN, percent)
    return 2 * m + WINDOW_EXTRA_W - 2 * MARGIN, 2 * m + WINDOW_EXTRA_H - 2 * MARGIN


def outer_width(w: "konfig.Widget") -> int:
    """Breite des Conky-Fensters in px."""
    return konfig.window_scaled(w.width, w.scale) + window_extra(w.scale)[0]


def _subject(cfg: konfig.Config, l: u.Lesson):
    return u.lesson_subject(l, cfg.shortNames)


TOKEN_COLOR = {"": "", "cancel": "${color2}", "change": "${color3}", "exam": "${color5}", "accent": "${color4}"}   # u.CompactLine
ONE_LINE_TIME_W = 84      # px für „08:00–08:45“ (9 pt) samt Abstand
ONE_LINE_GAP = 8          # px zwischen Fach, Raum und Pill


def render_timetable_one_line(o: Out, cfg: konfig.Config, view: u.DayView, now: dt.datetime):
    """Kompakte Sicht (Einstellung „Kompakt – eine Zeile je Stunde“): je Stunde eine Zeile mit Nummer, Uhrzeit von–bis,
    Fach, Raum und bei einer Änderung der Pill (u.compact_line). Die Pill steht ganz rechts, der Raum davor: Conky malt die
    Fläche der Pill (`hr`) immer bis zum rechten Rand, ein Raum dahinter läge unter ihr. Das Fach bekommt die Breite, die
    dann frei bleibt (text_width)."""
    grid = any(l.periodFrom for l in view.lessons)
    xt = 46 if grid else 12
    xs = xt + ONE_LINE_TIME_W
    for l in view.lessons:
        c = u.compact_line(l, now, cfg.shortNames, grid)
        fg, mu = ("${color6}", "${color6}") if c.faded else ("${color}", "${color1}")
        bar = TOKEN_COLOR[c.bar]
        box = o.now_box(LINE_H + 4) if c.current else ""
        lead = o.bar(bar) if bar else " "
        subject = texte.stunde_entfall_fach(c.subject) if c.strike else c.subject
        room = u._cut(c.room, 10) if c.room else ""
        pill_w = text_width(c.pill, PILL_SIZE) + 2 * PILL_PAD if c.pill else 0
        room_w = text_width(room, 10) if room else 0
        room_x = o.width - (pill_w + ONE_LINE_GAP if pill_w else 0) - room_w
        end = (room_x if room else o.width - (pill_w if pill_w else 0)) - ONE_LINE_GAP
        line = f"${{goto 0}}{box}{lead}"
        if grid:
            line += f"${{goto 10}}{o.b(10)}{mu}{o.esc(c.period)}${{font}}"
        line += (f"${{goto {xt}}}{o.r(9)}{'${color4}' if c.current else mu}{o.esc(c.time)}${{font}}"
                 f"${{goto {xs}}}{o.b(10)}{TOKEN_COLOR[c.subject_accent] or fg}"
                 f"{o.esc(fit_text(subject, 10, end - xs))}${{font}}")
        if room:
            line += f"${{goto {room_x}}}{TOKEN_COLOR[c.room_accent] or mu}{o.esc(room)}"
        if c.pill:
            line += o.pill(TOKEN_COLOR[c.pill_accent], c.pill)
        o.entry()
        o.add(line + "${color}")
        o.end_entries()


def render_timetable(o: Out, cfg: konfig.Config, kid: abruf.Kid, now: dt.datetime, compact=False, one_line=False):
    """compact: Zeile im Sammelwidget (nur der Beginn); one_line: kompakte Sicht des Widgets (Nummer, von–bis, Fach, Raum)."""
    view = u.pick_day(kid.data.lessons, now)
    if view is None:
        o.note(texte.LEER_STUNDENPLAN if kid.data.lessons or not kid.data.errors.get("timetable") else "")
        return None
    first = o.entries + 1
    if one_line:
        render_timetable_one_line(o, cfg, view, now)
        o.focus = (list(range(first, o.entries + 1)), u.lesson_focus(view.lessons, now))
        return view
    now_min = now.hour * 60 + now.minute
    grid = any(l.periodFrom for l in view.lessons)
    xt, xs = (46, 94) if grid else (12, 60)
    for l in view.lessons:
        subject = _subject(cfg, l)
        tag = u.lesson_tag(l)
        is_now = view.is_today and u.minutes(l.start) <= now_min < u.minutes(l.end)
        past = view.is_today and now_min >= u.minutes(l.end)
        faded = past or l.cancelled
        fg, mu = ("${color6}", "${color6}") if faded else ("${color}", "${color1}")
        bar = ("${color2}" if l.cancelled else "${color5}" if l.exam else "${color3}" if l.changed
               else "${color4}" if is_now else "")
        box = o.now_box(BAR_H + 4 if not compact else LINE_H + 4) if is_now else ""
        lead, lead2 = (o.bar(bar), o.bar(bar, False)) if bar else (" ", " ")
        tm = "${color4}" if is_now else mu
        period = l.periodFrom if not l.periodTo or l.periodTo == l.periodFrom else texte.von_bis(l.periodFrom, l.periodTo)
        room = l.room or l.roomLong
        room_col = "${color3}" if l.roomChanged and not l.cancelled else mu
        if l.cancelled:
            subject = texte.stunde_entfall_fach(subject)
        room = u._cut(room, 10)
        right_tag = tag if compact and tag and l.cancelled else ""   # im Sammelwidget steht „Entfall“ hinter dem Raum
        right_w = text_width(room, 10, False) + (text_width(f" {right_tag}", 8, False) if right_tag else 0)
        subject_w = o.width + RIGHT_EXTRA - xs - (right_w + TEXT_GAP if right_w else 0)
        line1 = (f"${{goto 0}}{box}{lead}${{goto 10}}{o.b(10)}{mu}{o.esc(period)}${{font}}" if grid else f"${{goto 0}}{box}{lead}")
        line1 += (f"${{goto {xt}}}{o.r(9)}{tm}{u.hhmm(l.start)}${{font}}"
                  f"${{goto {xs}}}{o.b(10)}{'${color2}' if l.cancelled else fg}"
                  f"{o.esc(fit_text(subject, 10, subject_w))}${{font}}"
                  f"${{alignr}}{room_col}{o.esc(room)}")
        o.entry()
        if compact:
            o.add(line1 + (f" {o.r(8)}${{color2}}{o.esc(right_tag)}${{font}}" if right_tag else "") + "${color}")
            o.end_entries()
            continue
        parts = []
        if cfg.showTeacher:
            t = (l.teacher or l.teacherLong) if cfg.shortNames else (l.teacherLong or l.teacher)
            if l.teacherChanged and l.teacherOrg:
                t = (t + " " if t else "") + texte.stunde_lehrkraft_statt(l.teacherOrg)
            if t:
                parts.append(t)
        if l.roomChanged and l.roomOrg and l.roomOrg != l.room:
            parts.append(texte.stunde_raum_statt(l.roomOrg))
        if l.info:
            parts.append(l.info)
        detail = " · ".join(parts)
        tag_col = "${color2}" if l.cancelled else "${color5}" if l.exam else "${color3}"
        det_col = "${color3}" if l.changed and not l.cancelled and not past else mu
        short_tag = texte.STUNDE_MARKE_RAUM_KURZ if tag == texte.TAG_RAUMAENDERUNG else tag
        if short_tag:   # vor der Pill enden, sonst deckt ihre Fläche den Text zu
            detail = fit_text(detail, 9, o.width - xs - (text_width(short_tag, PILL_SIZE) + 2 * PILL_PAD) - TEXT_GAP, bold=False)
        else:
            detail = u._cut(detail, o.chars + 4)
        line2 = (f"${{goto 0}}{lead2}${{goto {xt}}}{o.r(9)}{tm}{u.hhmm(l.end)}"
                 f"${{goto {xs}}}{det_col}{o.esc(detail)}"
                 + (o.pill(tag_col, short_tag) if short_tag else "") + "${font}")
        o.add(line1 + "${color}")
        o.add(line2 + "${color}${voffset 3}")
        o.end_entries()
    o.focus = (list(range(first, o.entries + 1)), u.lesson_focus(view.lessons, now))
    return view


def render_next(o: Out, cfg: konfig.Config, view: u.NextView):
    """„Nächste Stunde“ (u.next_lesson): Jetzt, Pause, Dann, Danach – je eine Zeile mit Fach, Lehrkraft und Raum, darunter
    Zeit und Änderung. Änderungen tragen Zeichen und Wort (Grundsatz 3): ⇄ in Orange, ✗ Entfall in Rot (Conky kann nicht
    durchstreichen, wie im Stundenplan steht das ✗ vor dem Fach). Die laufende Stunde hat den Hintergrund `now`."""
    head = textwrap.wrap(view.head, o.chars + 2)   # fett, bei Bedarf umbrochen
    for i, line in enumerate(head):
        o.add(f"${{goto 10}}{o.b(10)}{o.esc(line)}${{font}}${{color}}" + ("${voffset 2}" if i == len(head) - 1 else ""))
    for r in view.rows:
        if r.key == "pause":
            o.item("", r.label, r.when, "", "", title_col="${color1}")
            continue
        changed = bool(r.sign) and not r.strike
        bar = "${color2}" if r.strike else "${color3}" if changed else "${color4}" if r.key == "now" else ""
        parts = [x for x in (r.when, f"{r.sign} {r.change}" if changed else "") if x]
        detail = " · ".join(parts)
        if len(detail) > o.chars + 8:   # Zeit und Änderung passen nicht in eine Zeile: je eine
            detail = "\n".join(parts)
        o.item(bar, r.label, texte.stunde_entfall_fach(r.subject) if r.strike else r.subject,
               r.change if r.strike else r.room, detail,
               title_col="${color2}" if r.strike else "${color}",
               right_col="${color2}" if r.strike else "${color3}" if r.room_accent else "${color1}",
               detail_col="${color3}" if changed else "${color1}", left_col="${color1}",
               extra=r.teacher if cfg.showTeacher and not r.strike else "",
               box=o.now_box(LINE_H * (1 + len(detail.split("\n"))) + 4) if r.key == "now" else "")


def cut(section: str, items: list, compact: bool):
    """Einträge eines Bereichs und wie viele weitere wegfallen: im Sammelwidget nach u.list_cut, sonst bis 12."""
    shown, more = u.list_cut(section, len(items)) if compact else (min(len(items), 12), 0)
    return items[:shown], more


def render_homework(o: Out, kid: abruf.Kid, today: dt.date, compact=False, overdue=False):
    """overdue: Einstellung „Überfällige Hausübungen zeigen“ – überfällige zuerst, in Rot (cancel)."""
    items = u.homework_view(kid.data.homework, today, overdue)
    if not items:
        o.note(texte.LEER_HAUSUEBUNGEN)
    items, more = cut("homework", items, compact)
    for h in items:
        col = TOKEN_COLOR[u.homework_accent(h, today)]
        o.item(col, u.day_label(h.dueDate, today), texte.hausuebung_erledigt(h.subject) if h.completed else h.subject,
               "", texte.hausuebung_text_mit_bemerkung(h.text, h.remark) if h.remark else h.text,
               left_col=col or "${color1}", faded=h.completed)
    o.more(more)


def render_exams(o: Out, kid: abruf.Kid, today: dt.date, compact=False):
    items = u.exams_view(kid.data.exams, today)
    if not items:
        o.note(texte.LEER_TESTS)
    items, more = cut("exams", items, compact)
    for e in items:
        soon = u.exam_due_soon(e, today)
        right = u.hhmm(e.start) if e.start else ""
        o.item("${color5}" if soon else "", u.day_label(e.date, today), f"{e.subject}", right,
               " · ".join(x for x in (e.kind, e.text or e.name, e.rooms) if x),
               left_col="${color5}" if soon else "${color1}")
    o.more(more)


def render_classreg(o: Out, kid: abruf.Kid, today: dt.date, compact=False):
    """Klassenbucheinträge der letzten 30 Tage."""
    if kid.data.errors.get("classreg") == u.CLASSREG_NOT_OFFERED:
        o.note(u.CLASSREG_NOT_OFFERED)   # kein Fehler, und „keine Einträge“ wüssten wir nicht
        return
    items = u.classreg_view(kid.data.classreg, today)
    if not items:
        o.note(texte.LEER_KLASSENBUCH)
    items, more = cut("classreg", items, compact)
    for c in items:
        o.item("", u.day_label(c.date, today), c.title or texte.KLASSENBUCH_EINTRAG_STANDARD, c.subject, c.text)
    o.more(more)


def render_absences(o: Out, kid: abruf.Kid, today: dt.date, compact=False, hide_excused=u.HIDE_EXCUSED_DAYS):
    """Abwesenheiten und Verspätungen der letzten 30 Tage; nicht entschuldigte in Rot. hide_excused: Einstellung
    „Entschuldigte ausblenden“ (Tage, 0 = nie)."""
    items = u.classreg_view(kid.data.classreg, today, entries=False, hide_excused=hide_excused)
    if not items:
        o.note(texte.LEER_ABWESENHEITEN_AKTUELL if hide_excused else texte.LEER_ABWESENHEITEN)
    items, more = cut("absences", items, compact)
    for c in items:
        col = "${color2}" if c.excused is False else "${color1}"
        time_txt = texte.von_bis(u.hhmm(c.start), u.hhmm(c.end)) if c.start else ""
        art = texte.ABWESENHEIT_VERSPAETUNG if c.kind == "late" else texte.ABWESENHEIT_ABWESEND
        o.item(col if c.excused is False else "", u.day_label(c.date, today),
               texte.abwesenheit_mit_titel(art, c.title) if c.title and c.title != texte.ABWESENHEIT_VERSPAETUNG else art,
               c.status, " · ".join(x for x in (time_txt, c.text) if x), right_col=col)
    o.more(more)


def render_messages(o: Out, messages: List[u.Message], today: dt.date, compact=False, error="",
                    hide_read=u.HIDE_READ_DAYS):
    """Nachrichten des Tages (★) und Mitteilungen (✉); Nachrichten und Ungelesenes mit Balken in Blau (color4).
    error (Fehler beim Laden): rote Zeilen unter dem Hinweis bzw. der Liste, wie in jedem Bereich (TD-54).
    hide_read: Einstellung „Gelesene ausblenden“ (Tage, 0 = nie)."""
    items = u.messages_view(messages, today, hide_read=hide_read)
    if not items:
        o.note(texte.LEER_MITTEILUNGEN_NEU if hide_read else texte.LEER_MITTEILUNGEN)
    items, more = cut("messages", items, compact)
    for m in items:
        news = m.kind == "news"
        col = "${color4}" if news or m.unread else ""
        o.item(col, u.day_label(m.date, today), m.subject or (texte.MITTEILUNG_NACHRICHT_DES_TAGES if news else texte.MITTEILUNG_STANDARD),
               m.sender, m.preview, left_col=col or "${color1}", icon=ICONS.get(m.kind, texte.SYMBOL_MITTEILUNG),
               icon_col=col or "${color1}")
    o.more(more)
    error_lines(o, error)


def error_lines(o: Out, error: str):
    """Rote Fehlerzeilen eines Bereichs, direkt unter seinem Hinweis bzw. seiner Liste (TD-54)."""
    for line in error.splitlines():
        o.note(line, "${color2}", error=True)


def section_error(kid: abruf.Kid, states: dict, section: str) -> str:
    """Fehlerzeile eines Bereichs („⚠ Hausübungen: …“) oder leer; „von der Schule nicht angeboten“ ist kein Fehler."""
    e = states[kid.acc.id].messagesError if section == "messages" else kid.data.errors.get(section)
    return texte.fehler_bereich_zeile(u.SECTION_TITLES[section], e) if e and e != u.CLASSREG_NOT_OFFERED else ""


def messages_error(accounts: List[konfig.Account], states: dict, multi: bool) -> str:
    """Fehler beim Laden der Mitteilungen (gilt je Zugang); Zugänge mit allgemeinem Fehler zählen nicht."""
    bad = [a for a in accounts if not states[a.id].error and states[a.id].messagesError][:2]
    return "\n".join(texte.fehler_mitteilungen_zeile_konto(a.user, states[a.id].messagesError) if multi
                     else texte.fehler_mitteilungen_zeile(states[a.id].messagesError) for a in bad)


def render_section(section: str, o: Out, kid: abruf.Kid, today: dt.date, compact=False, overdue=False,
                   hide_excused=u.HIDE_EXCUSED_DAYS):
    if section == "homework":
        render_homework(o, kid, today, compact, overdue)
    elif section == "absences":
        render_absences(o, kid, today, compact, hide_excused)
    else:
        SECTION_RENDER[section](o, kid, today, compact)


SECTION_RENDER = {"exams": render_exams, "classreg": render_classreg}   # ohne eigene Einstellung


def render_overview(o: Out, items: List[u.OverviewItem], today: dt.date):
    if not items:
        o.note(texte.LEER_UEBERSICHT)
    colors = {"news": "${color4}", "message": "${color4}", "cancel": "${color2}", "change": "${color3}",
              "exam": "${color5}", "homework": "${color3}", "absence": "${color2}", "entry": "${color1}"}
    for it in items:
        col = colors.get(it.kind, "${color1}")
        title = f"{ICONS.get(it.kind, texte.SYMBOL_STANDARD)} {it.title}"
        o.item(col, u._cut(it.child, 7), title, "", it.detail, left_col=col)


def mit_hinweis(satz: str, hinweis: str) -> str:
    """Hauptsatz und Bedienhinweis der Plattform mit einem Leerzeichen; ein leerer Hinweis fällt weg."""
    return f"{satz} {hinweis}" if hinweis else satz


def tag_datum(today: dt.date) -> str:
    """Kopfzeile rechts: „Mo, 07.12.“"""
    return texte.kopf_wochentag_datum(u.DAY_SHORT[today.weekday()], f"{today:%d.%m.}")


def theme_for(cfg: konfig.Config, kids: List[abruf.Kid], now: dt.datetime) -> feste.ThemeState:
    bdays = [(k.name, cfg.birthdays.get(k.key, "")) for k in kids]
    return feste.theme_for(now, cfg.theme_settings(), bdays)


def render(cfg: konfig.Config, states: dict, widget: str, child_spec: str, now: dt.datetime, font="DejaVu Sans",
           width=320, rotate=20, loading=False, dark=True, height=0, sections=None, one_line=False, overdue=False,
           hide_excused=u.HIDE_EXCUSED_DAYS, hide_read=u.HIDE_READ_DAYS, scale=konfig.SCALE_DEFAULT) -> str:
    """Conky-Text eines Widgets in der Größe `scale` % (width und height sind die Ausgangswerte: gerechnet wird in
    Standardmaßen, scale_text rechnet den fertigen Text um). Alles Weitere wie _render."""
    return scale_text(_render(cfg, states, widget, child_spec, now, font, width, rotate, loading, dark, height, sections,
                              one_line, overdue, hide_excused, hide_read), scale)


def _render(cfg: konfig.Config, states: dict, widget: str, child_spec: str, now: dt.datetime, font="DejaVu Sans",
            width=320, rotate=20, loading=False, dark=True, height=0, sections=None, one_line=False, overdue=False,
            hide_excused=u.HIDE_EXCUSED_DAYS, hide_read=u.HIDE_READ_DAYS) -> str:
    """Conky-Text eines Widgets in Standardmaßen. sections: Bereiche des Sammel-Widgets (leer = alle). one_line: kompakte Sicht des Stundenplans
    (Stundenplan-Widget und Bereich Stundenplan im Sammelwidget). overdue: Hausübungen mit den überfälligen (Hausübungen-Widget
    und Bereich Hausübungen im Sammelwidget). hide_excused, hide_read: entschuldigte Abwesenheiten bzw. gelesene
    Mitteilungen nach so vielen Tagen ausblenden, 0 = nie (eigenes Widget und Bereich im Sammelwidget)."""
    today = now.date()
    sel = abruf.select_kids(abruf.all_kids(cfg, states), child_spec) if cfg.complete else []
    if widget not in konfig.ALL_TOGETHER and len(sel) > 1:   # wechselnde Anzeige: Design des gerade gezeigten Kindes
        sel = [sel[int(time.time() // max(5, rotate)) % len(sel)]]
    o = Out(font, width, theme_for(cfg, sel, now), dark or cfg.theme in feste.ALWAYS_DARK, max(0, height - WINDOW_EXTRA_H) if height else 0)
    titles = {b.art: b.kopf for b in konfig.BEREICHE}
    is_all = (child_spec or "").strip().lower() in ("", "alle", "all", "*")
    if not cfg.complete:
        o.header(titles[widget], "")
        o.note(mit_hinweis(texte.LEER_NICHT_EINGERICHTET, texte.HINWEIS_NICHT_EINGERICHTET))
        return o.text()
    kids = abruf.select_kids(abruf.all_kids(cfg, states), child_spec)
    acc_errors = [texte.fehler_konto_zeile(a.user, states[a.id].error) for a in cfg.accounts if states[a.id].error]

    if widget == "overview":
        msgs = [m for a in cfg.accounts for m in states[a.id].messages] if is_all else \
               [m for k in kids for m in states[k.acc.id].messages]
        items = u.overview([k.data for k in kids], u.unique_messages(msgs), now)
        names = ", ".join(u.first_name(k.name) for k in kids) if 0 < len(kids) <= 3 else ""
        o.header(texte.BEREICH_UEBERSICHT, tag_datum(today), names)
        render_overview(o, items, today)
    elif widget == "messages":
        # Mitteilungen gehören zum Zugang: alle gezeigten Zugänge zusammen, ohne Wechsel
        accs = cfg.accounts if is_all else list({k.acc.id: k.acc for k in kids}.values())
        o.header(texte.BEREICH_MITTEILUNGEN, tag_datum(today),
                 "" if is_all else ", ".join(u.first_name(k.name) for k in kids[:3]))
        msgs = [m for a in accs for m in states[a.id].messages]
        msg_error = messages_error(accs, states, len(cfg.accounts) > 1)
        if not accs or not (msgs or msg_error or any(states[a.id].children for a in accs)):
            o.note(mit_hinweis(texte.LEER_KEIN_KIND, texte.HINWEIS_KIND)
                   if not accs and any(s.children for s in states.values())
                   else mit_hinweis(texte.LEER_KEINE_DATEN, texte.HINWEIS_ZUM_LADEN))
        else:
            render_messages(o, msgs, today, error=msg_error, hide_read=hide_read)
    else:
        if not kids:
            o.header(titles[widget], "")
            o.note(mit_hinweis(texte.LEER_KEIN_KIND, texte.HINWEIS_KIND)
                   if states and any(s.children for s in states.values())
                   else mit_hinweis(texte.LEER_KEINE_DATEN, texte.HINWEIS_ZUM_LADEN))
        else:
            idx = int(time.time() // max(5, rotate)) % len(kids) if len(kids) > 1 else 0
            kid = kids[idx]
            pos = "  " + texte.kopf_kind_nummer(idx + 1, len(kids)) if len(kids) > 1 else ""
            sub = kid.name + pos
            if widget == "timetable":
                view = u.pick_day(kid.data.lessons, now)
                o.header(view.title if view else texte.BEREICH_STUNDENPLAN, view.date_text if view else "", sub)
                render_timetable(o, cfg, kid, now, one_line=one_line)
                error_lines(o, section_error(kid, states, widget))
            elif widget == "next":
                o.header(titles[widget], tag_datum(today), sub)
                view = u.next_lesson(kid.data.lessons, now, cfg.shortNames)
                if not (view.state == "none" and not kid.data.lessons and kid.data.errors.get("timetable")):
                    render_next(o, cfg, view)   # sonst steht nur der Fehler, wie im Stundenplan
                error_lines(o, section_error(kid, states, "timetable"))
            elif widget == "all":
                o.header(u.first_name(kid.name) + pos, tag_datum(today))
                for s in konfig.shown_sections(sections):   # gewählte Bereiche untereinander: Stundenplan ganz, sonst u.list_cut
                    if s == "timetable":
                        view = u.pick_day(kid.data.lessons, now)
                        o.section(texte.sammel_stundenplan_titel(view.title, view.date_text) if view
                                  else texte.BEREICH_STUNDENPLAN)
                        render_timetable(o, cfg, kid, now, compact=True, one_line=one_line)
                        error_lines(o, section_error(kid, states, s))
                    elif s == "messages":   # Mitteilungen des Zugangs des gezeigten Kindes
                        o.section(u.SECTION_TITLES[s])
                        render_messages(o, states[kid.acc.id].messages, today, compact=True,
                                        error=section_error(kid, states, s), hide_read=hide_read)
                    else:
                        o.section(u.SECTION_TITLES[s])
                        render_section(s, o, kid, today, compact=True, overdue=overdue, hide_excused=hide_excused)
                        error_lines(o, section_error(kid, states, s))   # TD-54: je Bereich unter seinem Hinweis
            else:
                o.header(titles[widget], tag_datum(today), sub)
                render_section(widget, o, kid, today, overdue=overdue, hide_excused=hide_excused)
                error_lines(o, section_error(kid, states, widget))
    o.footer_at = len(o.lines)
    for e in acc_errors[:2]:
        o.note(e, "${color2}")
    fetched = [states[a.id].fetchedAt for a in cfg.accounts if states[a.id].fetchedAt]
    status = texte.STATUS_AKTUALISIERE if loading else ""
    if not status and fetched:
        f = dt.datetime.fromtimestamp(min(fetched))
        status = u.stand_text(f, now)[0]   # eine Regel für alle Widgets (DESIGN.md, „Stand“)
    if status:
        o.add(f"${{alignr}}{o.r(8)}${{color1}}{o.esc(status)}${{font}}${{color}}")
    o.add(" ")   # Luft unten, sonst schneidet Conky die letzte Zeile an
    return o.text()


# =========================================================================== Ausgabe (Terminal)
def render_plain(cfg: konfig.Config, states: dict, widget: str, child_spec: str, now: dt.datetime, sections=None,
                 one_line=False, overdue=False, hide_excused=u.HIDE_EXCUSED_DAYS, hide_read=u.HIDE_READ_DAYS) -> str:
    """Einfache Textfassung – nutzt die Conky-Ausgabe und entfernt die Formatierung."""
    import re
    kids = abruf.select_kids(abruf.all_kids(cfg, states), child_spec)
    if widget not in konfig.ALL_TOGETHER and len(kids) > 1:   # im Terminal alle Kinder nacheinander statt im Wechsel
        return "\n\n".join(render_plain(cfg, states, widget, k.key, now, sections, one_line, overdue, hide_excused, hide_read)
                           for k in kids)
    txt = render(cfg, states, widget, child_spec, now, rotate=10 ** 9, sections=sections, one_line=one_line, overdue=overdue,
                 hide_excused=hide_excused, hide_read=hide_read)
    txt = re.sub(r"\$\{image [^}]*\}", "", txt)
    txt = re.sub(r"\$\{goto (\d+)\}", lambda m: "" if int(m.group(1)) <= 10 else "   ", txt)   # RFB-21: Spalten nicht zusammenkleben
    txt = re.sub(r"\$\{alignr\}", "   ", txt)
    txt = re.sub(r"\$\{hr 1\}", "─" * 40, txt)
    txt = re.sub(rf"\$\{{execbar \d+,{BAR_W - 1} echo 100\}}", "▌", txt)   # Statusbalken
    txt = re.sub(r"\$\{[^}]*\}", "", txt).replace("$$", "$").replace("▍", "▌")
    return "\n".join(ln.rstrip() for ln in txt.splitlines() if ln.strip())


# ----------------------------------------------------------------------------- Widgets verwalten
OPTIONS_PREFIX = "-- Optionen: "   # gelesen von widgets.read_conkyrc
OPTIONS_COMMENT = ("-- Was es zeigt, liest das Skript ebenfalls dort, denn Conky schneidet lange Befehle ab. Die folgende Zeile dient\n"
                   "-- nur dazu, die Einstellungen aus dieser Datei wiederherzustellen, falls config.json fehlt.\n"
                   + OPTIONS_PREFIX + "{options}\n")
CONKY_TEMPLATE = """-- stundenplan-widget: {title}
-- Angelegt mit: stundenplan.py add-widget {widget} --position {pos} --name {name}
-- Welches Kind es zeigt, steht in config.json (SI-6): hier nur die Kennung des Widgets.
{options_comment}conky.config = {{
    disable_auto_reload = true,   -- Conky lädt die geänderte Datei sonst selbst neu und stürzt dabei ab und zu ab (xcb)
    alignment = '{pos}',
{head_line}    gap_x = {gx},
    gap_y = {gy},
    minimum_width = {width},
    maximum_width = {width},
    minimum_height = {minh},
    own_window = true,
    own_window_type = 'dock',     -- „Desktop anzeigen“ (Super+D) minimiert nur normale Fenster
    own_window_class = 'Conky',
    own_window_title = '{window_title}',
    own_window_hints = 'undecorated,below,sticky,skip_taskbar,skip_pager',
    own_window_argb_visual = true,
    own_window_argb_value = 220,
    own_window_colour = '{bg}',
    -- Wayland (KDE Plasma, Sway, Hyprland): out_to_wayland = true, out_to_x = false,
    border_inner_margin = {margin},
    double_buffer = true,
    draw_shades = false,
    use_xft = true,
    override_utf8_locale = true,
    font = '{font}:size={size}',
    update_interval = 2,          -- zeigt nur den fertigen Inhalt; gerechnet wird im Hintergrund
    text_buffer_size = 32768,     -- catp schneidet ab, was nicht in beide Puffer passt (execpi tat das nicht)
    max_user_text = 65536,
    default_color = '{fg}',
    color1 = '{muted}',   -- gedämpft
    color2 = '{red}',     -- Entfall, unentschuldigt
    color3 = '{orange}',  -- Änderung, bald fällig
    color4 = '{blue}',    -- laufende Stunde, Überschriften
    color5 = '{purple}',  -- Tests
    color6 = '{faded}',   -- vergangen, erledigt
    color7 = '{now}',     -- Hintergrund der laufenden Stunde
    color8 = '{line}',    -- Trennlinie
    color9 = '{on_status}',   -- Schrift auf gefüllten Pills
}}
conky.text = [[
${{texeci {interval} python3 '{script}' conky --name {name} --anzeige}}${{catp {out}}}
]]
"""

# Farben je Design aus docs/gestaltung/tokens.json (color.tokens, dunkel und hell); ein Test vergleicht jeden Wert. Die
# Namen sind die der Conky-Vorlage: fg = ink, red = cancel, orange = change, blue = accent, purple = exam.
THEMES = {konfig.THEME_DUNKEL: dict(bg="151931", fg="ECEEF8", muted="A2A8C6", faded="666C90", line="2D3358", blue="8EA0FF",
                                    now="403A1A", red="FF7B72", orange="FFAE57", purple="C3A2FF", on_status="151931"),
          konfig.THEME_HELL: dict(bg="FBFAF6", fg="191C32", muted="596079", faded="868CA5", line="E2E4EE", blue="2B45D4",
                                  now="FFF2A8", red="C42A22", orange="A35000", purple="7A3BDB", on_status="FFFFFF")}

WINDOW_EXTRA_W, WINDOW_EXTRA_H = 32, 34      # Conky-Fenster minus Inhalt (Rand 2 × 14, Rahmen); gemessen
COMMAND_MAX = 254   # Bytes: mehr kommt vom Befehl in ${texeci} nicht an, Conky schneidet den Rest still ab (1.22, gemessen)


def widget_title(w: konfig.Widget) -> str:
    b = konfig.BEREICH_NACH_NAME.get(w.widget)
    return b.titel if b else w.widget


def wechselt(w: konfig.Widget) -> bool:
    """Wechselt das Widget zwischen Kindern? Nur bei „alle“ und nicht bei Übersicht und Mitteilungen (die zeigen alles
    zusammen); ob es dann wirklich mehrere Kinder gibt, weiß erst der Abruf – im Zweifel gilt „wechselt“."""
    return konfig.WIDGETS.get(w.widget, w.widget) not in konfig.ALL_TOGETHER and w.kind.strip().lower() in ("", "alle", "all", "*")


NEXT_INTERVAL = 30   # „Nächste Stunde“ rechnet aus dem Zwischenspeicher: der Stundenwechsel erscheint höchstens 30 s später


def refresh_interval(w: konfig.Widget) -> int:
    """Sekunden zwischen zwei Läufen von `stundenplan.py conky`. Wechselt das Widget das Kind, folgt der Lauf dem Wechsel
    (RFB-19): bei 60 sprang der Index bei `rotate 20` je Lauf um drei, bei drei Kindern zeigte es immer dasselbe. Nie unter
    5 s wie der Wechsel selbst (render rechnet mit max(5, rotate)) und nie über 60 s, damit die laufende Stunde und
    „Stand“ höchstens eine Minute alt sind. Ein Widget ohne Wechsel bleibt bei 60 s."""
    limit = NEXT_INTERVAL if konfig.WIDGETS.get(w.widget) == "next" else 60
    return max(5, min(w.rotate, limit)) if wechselt(w) else limit


def widget_options(w: konfig.Widget) -> str:
    """Die Einstellungen eines Widgets als Optionen von `stundenplan.py conky`. Bis 2.x standen sie im Befehl selbst, jetzt
    nur in einer Kommentarzeile der Datei (OPTIONS_COMMENT)."""
    sections = konfig.norm_sections(w.sections) if w.widget == "sammel" else []
    return (f"-w {w.widget} --rotate {w.rotate} --font '{w.font}' --width {w.width}"
            + (" --hell" if w.theme == konfig.THEME_HELL else "")
            + (f" --height {w.height}" if w.height else "")
            + (f" --bereiche {','.join(sections)}" if sections else "")
            + (" --kompakt" if w.compact and w.widget in ("stundenplan", "sammel") else "")
            + (" --ueberfaellig" if w.overdue and w.widget in ("hausuebungen", "sammel") else "")
            + (f" --groesse {w.scale}" if w.scale != konfig.SCALE_DEFAULT else ""))


def head_line(index: int) -> str:
    """Zeile `xinerama_head`: auf welchem Bildschirm das Widget steht. Auf dem ersten (der Vorgabe von Conky) fehlt sie – so
    bleiben die Dateien von Widgets auf dem Hauptbildschirm, wie sie waren."""
    return f"    xinerama_head = {index},   -- Bildschirm der Anordnung (xrandr --listmonitors)\n" if index else ""


def screen_head(screen: str) -> int:
    """Nummer des Bildschirms (Conky zählt ab 0) für den gespeicherten Schlüssel; der Hauptbildschirm, wenn er leer ist oder
    fehlt (bildschirm.choose)."""
    mon, _found = bildschirm.choose(bildschirm.monitors(), screen)
    return mon.index if mon else 0


def conky_text(w: konfig.Widget, head: Optional[int] = None) -> str:
    """Die Conky-Datei eines Widgets. head: Nummer des Bildschirms (Conky zählt ab 0); ohne Angabe der der Einstellung
    „Bildschirm“ (Reiter Anordnung), sonst der Hauptbildschirm."""
    cfg = konfig.load_config()
    design = cfg.theme
    if head is None:
        head = screen_head(cfg.screen)
    colors = dict(THEMES[konfig.THEME_DUNKEL] if design in feste.ALWAYS_DARK else THEMES.get(w.theme, THEMES[konfig.THEME_DUNKEL]))
    look = feste.season(konfig.now().date()) if design == "saisonal" else design
    if look in feste.VIVID:
        palette = feste.PALETTES[look][1 if w.theme == konfig.THEME_HELL else 0]
        colors.update(bg=palette.bg, blue=palette.accent, now=palette.now or colors["now"])
    extra_h = window_extra(w.scale)[1]
    return CONKY_TEMPLATE.format(title=w.widget,
                                 widget=w.widget, pos=w.position, name=w.name, head_line=head_line(head),
                                 minh=max(0, konfig.window_scaled(w.height, w.scale) - extra_h) if w.height else 0,   # RFB-21: war WINDOW_EXTRA_W
                                 options_comment=OPTIONS_COMMENT.format(options=widget_options(w)),
                                 interval=refresh_interval(w), gx=w.gapX, gy=w.gapY, width=konfig.window_scaled(w.width, w.scale),
                                 margin=konfig.scaled(MARGIN, w.scale), size=font_size(10, w.scale), font=w.font,
                                 script=konfig.SKRIPT, window_title=konfig.WINDOW_TITLE.format(w.name),
                                 out=konfig.output_file(w.name), **colors)


OLD_WINDOW_TYPE = "    own_window_type = 'normal',\n"   # Vorgabe bis 2.0.0-beta: verschwand mit „Desktop anzeigen“


def adopt_window_type(f: Path) -> bool:
    """Den Fenstertyp der Vorlage in eine vorhandene Datei übernehmen – nur die alte Vorgabezeile, ein von Hand
    gesetzter Typ bleibt."""
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    if OLD_WINDOW_TYPE not in text:
        return False
    new = next(ln for ln in CONKY_TEMPLATE.splitlines(keepends=True) if "own_window_type" in ln)
    f.write_text(text.replace(OLD_WINDOW_TYPE, new), "utf-8")
    return True


OLD_TEXT_LINE = r"^\$\{execpi 60 (python3 '[^']*' conky .*)\}$"   # bis 2.x: rechnete bei jedem Start, Fenster 1–2 s leer
OLD_UPDATE = "    update_interval = 30,\n"

OLD_BUFFER = "    text_buffer_size = 4096,\n"   # zu klein für catp: lange Widgets fehlten unten


def adopt_text_line(f: Path) -> bool:
    """Inhalt aus einer Datei (catp) statt direkt vom Skript (execpi) – nur die alte Vorgabezeile, eigene Zeilen
    bleiben."""
    import re
    import shlex
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    m = re.search(OLD_TEXT_LINE, text, re.M)
    if not m:
        return False
    out = konfig.output_file(f.stem)
    line = f"${{texeci 60 {m.group(1)} --datei {shlex.quote(str(out))}}}${{catp {out}}}"
    text = text[:m.start()] + line + text[m.end():]
    f.write_text(text.replace(OLD_UPDATE, template_lines("update_interval")), "utf-8")
    return True


def template_lines(*keys: str) -> str:
    """Die Zeilen der Vorlage mit diesen Schlüsseln (mit Zeilenende)."""
    return "".join(ln for ln in CONKY_TEMPLATE.splitlines(keepends=True) if ln.split("=")[0].strip() in keys)


AUTO_RELOAD_KEY = "disable_auto_reload"


def adopt_auto_reload(f: Path) -> bool:
    """Ohne Selbst-Neuladen: Conky stürzte dabei ab und zu ab, ein Widget fehlte dann bis zum nächsten Start. Eine
    Datei, die den Schlüssel schon nennt (auch von Hand), bleibt."""
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    head = "conky.config = {\n"
    if AUTO_RELOAD_KEY in text or head not in text:
        return False
    konfig.write_private(f, text.replace(head, head + template_lines(AUTO_RELOAD_KEY), 1))
    return True


def adopt_buffer(f: Path) -> bool:
    """Puffer für den ganzen Inhalt (catp) – nur die alte Vorgabezeile, eine von Hand geänderte bleibt."""
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    if OLD_BUFFER not in text or "max_user_text" in text:
        return False
    f.write_text(text.replace(OLD_BUFFER, template_lines("text_buffer_size", "max_user_text")), "utf-8")
    return True


KIND_OPT = r" -k (?:'[^']*'|\S+)"   # die Option -k mit ihrem Wert (shlex.quote: einfache Anführungszeichen)


def adopt_kind_free(f: Path) -> bool:
    """Das Kind (Vorname, aus dem Fenster Konto und Schüler-ID) aus der Conky-Datei nehmen: Das Widget liest es unter
    seinem Namen aus config.json (RFB-12, SI-6). Betrifft die Befehlszeile und die Kommentare am Anfang."""
    import re
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    new = []
    for ln in text.split("\n"):
        if ln.startswith("-- stundenplan-widget: "):
            ln = re.sub(r" \(.*\)$", "", ln)
        elif ln.startswith("-- Angelegt mit: "):
            ln = re.sub(KIND_OPT, "", ln)
        elif re.match(r"^\$\{(?:texeci|execpi) \d+ python3 '[^']*' conky ", ln):
            ln = re.sub(KIND_OPT, "", ln, count=1)
        new.append(ln)
    if "\n".join(new) == text:
        return False
    konfig.write_private(f, "\n".join(new))
    return True


TEXECI_LINE = r"^(\$\{texeci )60( python3 '[^']*' conky )"   # Vorgabe bis 2.x: immer 60 s (RFB-19)


def adopt_interval(f: Path, interval: int) -> bool:
    """Der Lauf folgt dem Wechsel der Kinder (RFB-19, interval aus refresh_interval). Nur die alte Vorgabe 60 wird
    angepasst; ein von Hand gesetzter Wert bleibt."""
    import re
    if interval == 60:
        return False
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    m = re.search(TEXECI_LINE, text, re.M)
    if not m:
        return False
    konfig.write_private(f, text[:m.start()] + f"{m.group(1)}{interval}{m.group(2)}" + text[m.end():])
    return True


LONG_COMMAND_LINE = r"^(\$\{texeci \d+ python3 '[^']*' conky )(.*)(\}\$\{catp [^}]*\})$"


def adopt_short_command(f: Path, w: konfig.Widget) -> bool:
    """Die Optionen aus dem Befehl nehmen, sonst schneidet Conky ihn ab (COMMAND_MAX): Das Skript liest sie unter dem Namen
    des Widgets aus config.json. Nur der erzeugte Befehl wird ersetzt, dessen Werte zu den Einstellungen passen; ein von
    Hand geänderter bleibt (seine Optionen gehen weiter vor)."""
    import re
    import shlex
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    m = re.search(LONG_COMMAND_LINE, text, re.M)
    if not m:
        return False
    generated = f"{widget_options(w)} --name {w.name} --datei {shlex.quote(str(konfig.output_file(w.name)))}"
    if m.group(2) != generated:
        return False
    text = text[:m.start()] + f"{m.group(1)}--name {w.name} --anzeige{m.group(3)}" + text[m.end():]
    head = "conky.config = {\n"
    if OPTIONS_PREFIX not in text:
        text = text.replace(head, OPTIONS_COMMENT.format(options=widget_options(w)) + head, 1)
    konfig.write_private(f, text)
    return True


def adopt_min_height(f: Path, height: int) -> bool:
    """Mindesthöhe mit WINDOW_EXTRA_H statt WINDOW_EXTRA_W (RFB-21): nur die alte Vorgabe, ein von Hand geänderter Wert bleibt."""
    old, new = max(0, height - WINDOW_EXTRA_W), max(0, height - WINDOW_EXTRA_H)
    if not height or old == new:
        return False
    try:
        text = f.read_text("utf-8")
    except OSError:
        return False
    line_old, line_new = f"    minimum_height = {old},\n", f"    minimum_height = {new},\n"
    if line_old not in text:
        return False
    konfig.write_private(f, text.replace(line_old, line_new, 1))
    return True
