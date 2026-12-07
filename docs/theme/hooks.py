"""MkDocs-Hooks: was auf mehreren Seiten gleich steht, kommt aus einer Quelle (mkdocs.yml, „hooks“)."""
import posixpath
import re
import subprocess
import sys
from pathlib import Path

import yaml
from mkdocs.exceptions import PluginError

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import versionen  # noqa: E402  (dieselben Versionsregeln wie beim Release)
from versionen import Version  # noqa: E402

versionen.ORDNER = str(ROOT)

# Seite, Titel, ein Satz – für die Karten auf der Startseite und im Überblick
WIDGETS = [
    ("stundenplan", "Stundenplan", "Dein Schultag mit Entfall, Vertretung und Raumänderungen."),
    ("hausuebungen", "Hausübungen", "Was offen ist und bis wann."),
    ("tests", "Tests", "Die nächsten Tests und Schularbeiten."),
    ("klassenbuch", "Klassenbucheinträge", "Was Lehrkräfte ins Klassenbuch geschrieben haben."),
    ("abwesenheiten", "Abwesenheiten", "Abwesenheiten und Verspätungen, offen oder entschuldigt."),
    ("mitteilungen", "Mitteilungen", "Nachrichten des Tages und Mitteilungen der Schule."),
    ("sammelwidget", "Sammelwidget", "Mehrere Bereiche an einem Platz, mit Reitern nach Wahl."),
    ("uebersicht", "Übersicht", "Nur das, worum du dich kümmern solltest."),
]
MARKE = "<!-- widget-karten -->"


def karten(seite: str) -> str:
    """Die acht Karten, mit Pfaden relativ zur Seite `seite` (Quelldatei unter docs/)."""
    ordner = posixpath.dirname(seite) or "."
    pfad = lambda ziel: posixpath.relpath(ziel, ordner)
    zeilen = ['<div class="grid cards sw-karten" markdown>', ""]
    for name, titel, satz in WIDGETS:
        ziel = pfad(f"widgets/{name}.md")
        bilder = " ".join(
            f"![](" + pfad(f"assets/bilder/android-{name}-standard-{modus}.png") + f"#only-{thema})"
            for modus, thema in (("hell", "light"), ("dunkel", "dark")))
        zeilen += [f"- [{bilder}]({ziel})", "", f"    **[{titel}]({ziel})**: {satz}", ""]
    return "\n".join(zeilen + ["</div>"])


# ---- Geprüfte Geräte (docs/geprueft.yml)

def geprueft_daten() -> dict:
    return yaml.safe_load((ROOT / "docs" / "geprueft.yml").read_text(encoding="utf-8"))


def aktuelle_version() -> Version:
    """Die neueste veröffentlichte Version, aus den Tags vX.Y.Z[-beta.N]."""
    tags = subprocess.run(["git", "-C", str(ROOT), "tag", "--list", "v*"],
                          check=True, capture_output=True, text=True).stdout.split()
    versionen = sorted(v for v in (Version.lesen(t[1:]) for t in tags) if v)
    if not versionen:
        raise PluginError("Keine Release-Tags gefunden – erst „git fetch --tags“ (CI: fetch-depth: 0).")
    return versionen[-1]


def aufzaehlen(werte: list[str]) -> str:
    kurz = [w.removesuffix(".0") for w in werte]
    return ", ".join(kurz[:-1]) + " und " + kurz[-1] if len(kurz) > 1 else kurz[0]


def text(eintrag: dict, feld: str) -> str:
    return eintrag[feld].format(versionen=aufzaehlen(eintrag.get("versionen", [""])))


def geraete(eintrag: dict, haupt: int, aktuell: bool) -> list[dict]:
    """Die Geräte der aktuellen Hauptversion (aktuell) oder die älterer."""
    return [g for g in eintrag["geraete"] if (Version.lesen(str(g["version"])).x == haupt) == aktuell]


def tabelle_geraete(liste: list[dict]) -> list[str]:
    zeilen = ["| Gerät | Betriebssystem | Version der Widgets | Datum |", "|---|---|---|---|"]
    for g in sorted(liste, key=lambda g: str(g["datum"]), reverse=True):
        jahr, monat, tag = str(g["datum"]).split("-")
        zeilen.append(f"| {g['geraet']} | {g['system']} | {g['version']} | {tag}.{monat}.{jahr} |")
    return zeilen


def geprueft_seite(daten: dict, version: Version) -> str:
    z = [f"Die Angaben gelten für **Version {version.x}**."]
    if not version.stabil:
        z[0] += " Sie ist noch eine **Beta**, also eine Vorabversion zum Ausprobieren."
    z += ["", "Jede neue Version wird automatisch geprüft, mit einem nachgebauten WebUntis-Server und",
          "erfundenen Daten. Ob sie auf einem echten Gerät lief, steht je Gerät darunter.", ""]
    for schluessel, e in daten.items():
        z += [f"## {e['name']} {{ #{schluessel} }}", "", f"Unterstützt ab {e['ab']}.", "",
              "| Automatisch geprüft | Was dabei läuft |", "|---|---|",
              f"| {text(e, 'womit')} | {e['dabei']} |", ""]
        neu, alt = geraete(e, version.x, True), geraete(e, version.x, False)
        if neu:
            z += ["**Auf einem Gerät geprüft:**", ""] + tabelle_geraete(neu) + [""]
        else:
            z += ["**Noch nicht auf einem Gerät geprüft.**", ""]
        for haupt in sorted({Version.lesen(str(g["version"])).x for g in alt}, reverse=True):
            z += [f"Zuletzt mit Version {haupt} geprüft:", ""]
            z += tabelle_geraete([g for g in alt if Version.lesen(str(g["version"])).x == haupt]) + [""]
    return "\n".join(z)


def artefakt_version(plattform: str) -> str:
    """Die neueste veröffentlichte Version dieser Plattform ("" ohne Release)."""
    tags = versionen.versionen({"iphone": "ios"}.get(plattform, plattform) + "-v", [])
    return str(tags[-1][0]) if tags else ""


def geprueft_zeile(daten: dict, schluessel: str, version: Version, aktuell: str = "") -> str:
    e = daten[schluessel]
    geraet = "Auf einem Gerät geprüft." if geraete(e, version.x, True) else "Noch nicht auf einem Gerät geprüft."
    zeile = (f"Automatisch geprüft {text(e, 'zeile')}. {geraet}\n"
             f"[Geprüfte Geräte](geprueft.md#{schluessel})")
    if aktuell:
        zeile += f"\n\nAktuell ist Version {aktuell}. [Was ist neu](neu.md)"
    return zeile


def on_page_markdown(markdown, *, page, config, **kwargs):
    markdown = markdown.replace(MARKE, karten(page.file.src_uri))
    if "<!-- verlauf -->" in markdown:
        aktuelle_version()   # ohne Tags nicht still eine leere Seite bauen
        markdown = markdown.replace("<!-- verlauf -->", versionen.website(versionen.verlauf(), config.repo_url))
    if "<!-- geprueft" in markdown:
        daten, version = geprueft_daten(), aktuelle_version()
        markdown = markdown.replace("<!-- geprueft -->", geprueft_seite(daten, version))
        markdown = re.sub(r"<!-- geprueft: (\w+) -->", lambda m: geprueft_zeile(daten, m[1], version, artefakt_version(m[1])),
                          markdown)
    return markdown
