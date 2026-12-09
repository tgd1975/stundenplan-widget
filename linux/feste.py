"""stundenplan-widget – Jahreszeiten- und Feste-Design (Referenzimplementierung).

Bestimmt für einen Zeitpunkt das aktive Design: Geburtstag, Neujahr, das gewählte Fest oder die
Jahreszeit. Geburtstag sowie Silvester und Neujahr (31. Dezember und 1. Jänner) gelten immer,
unabhängig vom Fest. Ein Design besteht nur aus Farben und einem Schmuckbild – kein Text
(Regeln: docs/feste/fest.md). Eine Familie wählt höchstens ein Fest: Weihnachten (Advent bis 6. Jänner; im Advent am
Sonntag der Adventkranz, am Nikolaustag der Stiefel, sonst täglich ein anderes Bild, danach Krippe, Christbaum,
Engel und Stern),
Chanukka oder Ramadan und Zuckerfest. Alle Plattformen setzen dieselben Regeln um (siehe docs/DESIGN.md).

Kalender:
- Chanukka: 25. Kislew im jüdischen Kalender, acht Tage. Exakte Berechnung nach
  Dershowitz/Reingold, "Calendrical Calculations".
- Ramadan/Zuckerfest: islamischer Mondkalender, hier der arithmetische (tabellarische)
  Kalender. Der tatsächliche Beginn hängt von der Mondsichtung ab und kann je nach
  Land/Gemeinde um 1–2 Tage abweichen → einstellbare Verschiebung (islamicOffset).
"""
import dataclasses
import datetime as dt
from typing import Dict, List, Optional, Tuple

import texte

# Wählbare Feste – höchstens eines. "ramadan" umfasst Ramadan und Zuckerfest.
FESTIVALS = ("weihnachten", "chanukka", "ramadan")
FESTIVAL_NAMES = {"weihnachten": texte.FEST_WEIHNACHTEN, "chanukka": texte.FEST_CHANUKKA,
                  "ramadan": texte.FEST_RAMADAN}

# Farbvorlagen: feste Farben ohne Schmuckbild, wählbar statt "standard" oder "saisonal".
COLOR_THEMES = {"weltraum": texte.DESIGN_WELTRAUM, "ozean": texte.DESIGN_OZEAN, "dschungel": texte.DESIGN_DSCHUNGEL,
                "einhorn": texte.DESIGN_EINHORN, "lava": texte.DESIGN_LAVA, "goth": texte.DESIGN_GOTH}
ALWAYS_DARK = ("goth",)   # schwarz, auch wenn das Widget oder Gerät auf hell steht
DESIGNS = ("standard", "saisonal", *COLOR_THEMES)
SEASONS = ("winter", "fruehling", "sommer", "herbst")
# Farbvorlagen und Jahreszeiten färben auch Titel und laufende Stunde; Feste nur Akzent und Schmuck.
VIVID = (*COLOR_THEMES, *SEASONS)


def festival_from_list(old) -> str:
    """Auswahl älterer Versionen (Liste, mehrere Feste) → ein Fest: das erste der Liste,
    "zuckerfest" zählt als "ramadan"."""
    for f in old or ():
        f = "ramadan" if f == "zuckerfest" else f
        if f in FESTIVALS:
            return f
    return ""


# =========================================================================== Jüdischer Kalender
HEBREW_EPOCH = -1373427   # R.D. des 1. Tischri 1 (= 7. Oktober 3761 v. Chr., julianisch)


def _hebrew_elapsed_days(y: int) -> int:
    months = (235 * y - 234) // 19
    parts = 12084 + 13753 * months
    days = 29 * months + parts // 25920
    return days + 1 if (3 * (days + 1)) % 7 < 3 else days


def _hebrew_new_year(y: int) -> int:
    ny0, ny1, ny2 = _hebrew_elapsed_days(y - 1), _hebrew_elapsed_days(y), _hebrew_elapsed_days(y + 1)
    correction = 2 if ny2 - ny1 == 356 else 1 if ny1 - ny0 == 382 else 0
    return HEBREW_EPOCH + ny1 + correction


def _hebrew_year_days(y: int) -> int:
    return _hebrew_new_year(y + 1) - _hebrew_new_year(y)


def hanukkah_first_day(greg_year: int) -> dt.date:
    """Erster Tag (25. Kislew) des Chanukka-Fests, das im Dezember (bzw. Ende November)
    des angegebenen Jahres liegt. Die erste Kerze brennt am Abend davor."""
    y = greg_year + 3761                       # jüdisches Jahr, das im Herbst dieses Jahres beginnt
    length = _hebrew_year_days(y)
    marheshvan = 30 if length in (355, 385) else 29
    # 1. Tischri + 30 Tage Tischri + Marcheschwan + 24 Tage = 25. Kislew
    rd = _hebrew_new_year(y) + 30 + marheshvan + 24
    return dt.date.fromordinal(rd)


# =========================================================================== Islamischer Kalender
ISLAMIC_EPOCH = 227015    # R.D. des 1. Muharram 1 (16. Juli 622, julianisch)


def islamic_to_date(year: int, month: int, day: int) -> dt.date:
    rd = (day + 29 * (month - 1) + (6 * month - 1) // 11 + (year - 1) * 354 + (3 + 11 * year) // 30
          + ISLAMIC_EPOCH - 1)
    return dt.date.fromordinal(rd)


def _islamic_years_around(greg_year: int) -> List[int]:
    approx = int((greg_year - 622) * 33 / 32) + 1
    return list(range(approx - 2, approx + 2))   # ein Gregorianisches Jahr kann zwei Ramadan-Monate berühren


def ramadan_ranges(greg_year: int, offset: int = 0) -> List[Tuple[dt.date, dt.date]]:
    """(1. Ramadan, letzter Ramadan-Tag) für alle Ramadan-Monate, die dieses Jahr berühren."""
    out = []
    for iy in _islamic_years_around(greg_year):
        start = islamic_to_date(iy, 9, 1) + dt.timedelta(days=offset)
        end = islamic_to_date(iy, 10, 1) + dt.timedelta(days=offset - 1)
        if start.year == greg_year or end.year == greg_year:
            out.append((start, end))
    return out


def eid_al_fitr_days(greg_year: int, offset: int = 0) -> List[dt.date]:
    """Erster Tag des Zuckerfests (1. Schawwal) – gefeiert werden meist drei Tage."""
    days = [islamic_to_date(iy, 10, 1) + dt.timedelta(days=offset) for iy in _islamic_years_around(greg_year)]
    return [d for d in days if d.year == greg_year]


# =========================================================================== Christliche Zeiten
def advent_sunday(year: int, n: int) -> dt.date:
    """n-ter Advent (1–4): der 4. Advent ist der Sonntag vor dem 25. Dezember."""
    xmas = dt.date(year, 12, 25)
    fourth = xmas - dt.timedelta(days=(xmas.weekday() + 1) % 7 or 7)
    return fourth - dt.timedelta(weeks=4 - n)


# Bilder an den Tagen zwischen den Adventsonntagen, der Reihe nach ab dem 1. Advent.
ADVENT_MOTIVE = ("tanne", "schneemann", "geschenk", "glocke", "kerze", "vanillekipferl", "strohstern", "kugel",
                 "schlitten", "bratapfel", "faeustlinge")


# Bilder im Ramadan, der Reihe nach ab dem 1. Ramadan (Tag 1 = Index 0), danach wieder von vorn.
RAMADAN_MOTIVE = ("ramadan", "ramadan_laterne", "ramadan_datteln", "ramadan_kalender", "ramadan_girlande", "ramadan_kekse",
                  "ramadan_fenster", "ramadan_pide", "ramadan_vollmond", "ramadan_tee", "ramadan_suppe", "ramadan_kaffee",
                  "ramadan_laternen", "ramadan_sterne", "ramadan_lokum")
# Bilder am 1., 2. und 3. Schawwal.
ZUCKERFEST_MOTIVE = ("zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk")


def season(d: dt.date) -> str:
    """Meteorologische Jahreszeit (Nordhalbkugel)."""
    return {12: "winter", 1: "winter", 2: "winter", 3: "fruehling", 4: "fruehling", 5: "fruehling",
            6: "sommer", 7: "sommer", 8: "sommer"}.get(d.month, "herbst")


# =========================================================================== Designs
@dataclasses.dataclass(frozen=True)
class Palette:
    bg: str          # Hintergrund
    accent: str      # Überschriften, laufende Stunde, Schmuckfarbe
    now: str = ""    # Hintergrund der laufenden Stunde; leer: der des Grunddesigns (tokens.json nennt keinen)


# Farben je Design: (dunkel, hell). Textfarben bleiben die des Grunddesigns (Lesbarkeit).
PALETTES: Dict[str, Tuple[Palette, Palette]] = {
    "standard":    (Palette("151931", "8EA0FF"), Palette("FBFAF6", "2B45D4")),
    "winter":      (Palette("122637", "DDF4FF", "283D4D"), Palette("E8F6FF", "0B628C", "D2E7F4")),
    "fruehling":   (Palette("132818", "8BE8A2", "203D27"), Palette("EDFAEF", "14743F", "D7EDDD")),
    "sommer":      (Palette("2A2406", "FFDA45", "41380D"), Palette("FFF8D6", "875800", "F3E8C1")),
    "herbst":      (Palette("2C1D0A", "F5A443", "422C10"), Palette("FDF3E3", "96480A", "F3E2CD")),
    "weihnachten": (Palette("2A1B1F", "E9C46A"), Palette("FBF6EC", "B22234")),
    "chanukka":    (Palette("172036", "A8CCFF"), Palette("F2F5FC", "1F4E9C")),
    "ramadan":     (Palette("1A1D33", "E9C46A"), Palette("F7F4EC", "866A1E")),
    "zuckerfest":  (Palette("211D36", "F2C94C"), Palette("FAF6FF", "7B3FB8")),
    "geburtstag":  (Palette("2A1E2D", "FF8FAB"), Palette("FFF4F7", "C2185B")),
    "neujahr":     (Palette("14202E", "7FE0D2"), Palette("F1F8F9", "0F766E")),
    "weltraum":    (Palette("181140", "FFD45C", "362A44"), Palette("F5F2FF", "5B2FC0", "E6DEF9")),
    "ozean":       (Palette("0A2231", "4FD8E8", "133A49"), Palette("ECFAFC", "006C7A", "D4ECEF")),
    "dschungel":   (Palette("13230F", "A6E35A", "263C19"), Palette("F2F9E9", "3D6B12", "E0EBD4")),
    "einhorn":     (Palette("2A1433", "FF8EE0", "462449"), Palette("FFF1FA", "A8158A", "F6DBEF")),
    "lava":        (Palette("29130F", "FF8A4C", "452217"), Palette("FFF3EC", "B23A00", "F7E1D4")),
    "goth":       (Palette("000000", "C9CED9", "1C1D1F"), Palette("000000", "C9CED9", "1C1D1F")),
}


@dataclasses.dataclass
class ThemeState:
    key: str                 # Schlüssel aus PALETTES
    ornament: str = ""       # Bildname ohne Endung (assets/decor/<ornament>.png), "" = keins
    candles: int = 0         # Chanukka: Zahl der Lichter (1–8)

    def palette(self, dark: bool) -> Palette:
        return PALETTES[self.key][0 if dark else 1]


@dataclasses.dataclass
class ThemeSettings:
    theme: str = "standard"                    # eines aus DESIGNS
    festival: str = ""                         # "" oder eines aus FESTIVALS
    islamicOffset: int = 0                     # −2 … +2 Tage


def parse_birthday(s: str) -> Optional[Tuple[int, int, int]]:
    """'14.03.' / '14.3' / '14.03.2014' → (Tag, Monat, Jahr oder 0)."""
    parts = [p for p in (s or "").strip().replace("-", ".").split(".") if p]
    try:
        d, m = int(parts[0]), int(parts[1])
        y = int(parts[2]) if len(parts) > 2 else 0
        dt.date(2000, m, d)   # gültig? (29.02. erlaubt)
        return d, m, y
    except (ValueError, IndexError):
        return None


def birthday_today(birthdays: List[Tuple[str, str]], d: dt.date) -> List[Tuple[str, int]]:
    """[(Name, Alter oder 0)] der Kinder mit Geburtstag am Tag d. Am 28.02. feiern 29.02.-Kinder
    in Nicht-Schaltjahren mit."""
    out = []
    for name, spec in birthdays:
        b = parse_birthday(spec)
        if not b:
            continue
        day, month, year = b
        hit = (d.day, d.month) == (day, month)
        if (day, month) == (29, 2) and not _is_leap(d.year):
            hit = (d.day, d.month) == (28, 2)
        if hit:
            out.append((name, d.year - year if year else 0))
    return out


def _is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def theme_for(now: dt.datetime, settings: ThemeSettings, birthdays: List[Tuple[str, str]] = ()) -> ThemeState:
    """Aktives Design: Geburtstag > Silvester und Neujahr > gewähltes Fest > gewähltes Design.
    Feste sind eine eigene Einstellung und gelten zu jedem Design."""
    d = now.date()
    fest = settings.festival

    if birthday_today(list(birthdays), d):
        return ThemeState("geburtstag", "geburtstag")

    if (d.month, d.day) == (12, 31) or (d.month == 1 and d.day == 1):   # Silvester und Neujahr: unabhängig vom Fest
        return ThemeState("neujahr", "neujahr")

    if fest == "weihnachten":
        first = advent_sunday(d.year, 1)
        if first <= d < dt.date(d.year, 12, 24):   # auch ein 1. Advent im November
            for n in range(1, 5):
                if d == advent_sunday(d.year, n):
                    return ThemeState("weihnachten", f"advent{n}")   # Adventkranz nur am Adventsonntag
            if (d.month, d.day) == (12, 6):
                return ThemeState("weihnachten", "stiefel")          # Nikolaus
            return ThemeState("weihnachten", ADVENT_MOTIVE[(d - first).days % len(ADVENT_MOTIVE)])   # sonst jeden Tag ein anderes Bild
        if (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day <= 6):
            bild = {(12, 24): "krippe", (12, 26): "engel", (1, 6): "stern"}.get((d.month, d.day), "weihnachten")
            return ThemeState("weihnachten", bild)   # Krippe, Engel, Stern zu Dreikönig, sonst Christbaum

    if fest == "chanukka":
        for y in (d.year, d.year - 1):
            first = hanukkah_first_day(y)
            eve = first - dt.timedelta(days=1)
            if eve <= d <= first + dt.timedelta(days=7):   # ganztägig (0–24 Uhr): der Tag zeigt das Licht des heutigen Abends
                n = min(8, (d - eve).days + 1)
                return ThemeState("chanukka", f"chanukka{n}", n)

    if fest == "ramadan":
        off = max(-2, min(2, settings.islamicOffset))
        for y in (d.year, d.year - 1):
            for first in eid_al_fitr_days(y, off):
                if first <= d <= first + dt.timedelta(days=2):
                    return ThemeState("zuckerfest", ZUCKERFEST_MOTIVE[(d - first).days])
        for y in (d.year, d.year - 1):
            for start, end in ramadan_ranges(y, off):
                if start <= d <= end:
                    return ThemeState("ramadan", RAMADAN_MOTIVE[(d - start).days % len(RAMADAN_MOTIVE)])   # jeden Tag ein anderes Bild

    if settings.theme == "saisonal":
        s = season(d)
        return ThemeState(s, s)
    return ThemeState(settings.theme if settings.theme in COLOR_THEMES else "standard")
