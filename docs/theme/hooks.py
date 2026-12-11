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
    ("naechste-stunde", "Nächste Stunde", "Was jetzt ist und was als Nächstes kommt."),
    ("hausuebungen", "Hausübungen", "Was offen ist und bis wann."),
    ("tests", "Tests", "Die nächsten Tests und Schularbeiten."),
    ("klassenbuch", "Klassenbucheinträge", "Was Lehrkräfte ins Klassenbuch geschrieben haben."),
    ("abwesenheiten", "Abwesenheiten", "Abwesenheiten und Verspätungen, offen oder entschuldigt."),
    ("mitteilungen", "Mitteilungen", "Nachrichten des Tages und Mitteilungen der Schule."),
    ("sammelwidget", "Sammelwidget", "Mehrere Bereiche an einem Platz, als Liste."),
    ("uebersicht", "Übersicht", "Nur das, worum du dich kümmern solltest."),
]
MARKE = "<!-- widget-karten -->"


def karten(seite: str) -> str:
    """Die neun Karten, mit Pfaden relativ zur Seite `seite` (Quelldatei unter docs/)."""
    ordner = posixpath.dirname(seite) or "."
    pfad = lambda ziel: posixpath.relpath(ziel, ordner)
    zeilen = ['<div class="grid cards sw-karten" markdown>', ""]
    for name, titel, satz in WIDGETS:
        ziel = pfad(f"widgets/{name}.md")
        bilder = " ".join(
            f"![](" + pfad(f"assets/bilder/android-{name.replace('-', '_')}-standard-{modus}.png") + f"#only-{thema})"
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


def xy(v: Version) -> str:
    """Version auf x.y-Basis: Patches und Vorabstufen zählen nicht."""
    return f"{v.x}.{v.y}"


def plattform_version(plattform: str, version: Version) -> Version:
    """Die neueste Version dieser Plattform, ohne eigenes Release die des ganzen Projekts."""
    return Version.lesen(artefakt_version(plattform)) or version


def geraete(eintrag: dict) -> list[dict]:
    """Die gemeldeten Geräte, neueste Meldung zuerst."""
    return sorted(eintrag["geraete"], key=lambda g: str(g["datum"]), reverse=True)


def zelle_geraet(g: dict, aktuell: Version) -> str:
    """Gerät, Betriebssystem, x.y der Widgets, Datum; ein Hinweis, wenn x.y älter ist."""
    v = Version.lesen(str(g["version"]))
    jahr, monat, tag = str(g["datum"]).split("-")
    zelle = f"{g['geraet']}, {g['system']}<br>Version {xy(v)} am {tag}.{monat}.{jahr}"
    if (v.x, v.y) < (aktuell.x, aktuell.y):
        zelle += f" – nicht die neueste Version ({xy(aktuell)})"
    return zelle


def geprueft_seite(daten: dict, version: Version, aktuell: dict[str, Version] | None = None) -> str:
    """Eine Tabelle, eine Zeile je Plattform. `aktuell`: neueste Version je Plattform (sonst `version`)."""
    aktuell = aktuell or {}
    z = [f"Die Angaben gelten für **Version {xy(version)}**."]
    if not version.stabil:
        z[0] += " Sie ist noch eine **Beta**, also eine Vorabversion zum Ausprobieren."
    z += ["", "Jede neue Version wird automatisch geprüft, mit einem nachgebauten WebUntis-Server und",
          "erfundenen Daten. Ob sie auf einem echten Gerät lief, hängt an deinen Meldungen.", "",
          "| Plattform | Automatisch geprüft | Auf einem Gerät geprüft |", "|---|---|---|"]
    for schluessel, e in daten.items():
        v = aktuell.get(schluessel, version)
        liste = geraete(e)
        auf_geraet = "<br><br>".join(zelle_geraet(g, v) for g in liste) if liste else "noch nicht"
        z.append(f'| <span id="{schluessel}"></span>**{e["name"]}**<br>ab {e["ab"]} '
                 f"| {text(e, 'womit')}<br>{e['dabei']} | {auf_geraet} |")
    return "\n".join(z)


def artefakt_version(plattform: str) -> str:
    """Die neueste veröffentlichte Version dieser Plattform ("" ohne Release)."""
    tags = versionen.versionen({"iphone": "ios"}.get(plattform, plattform) + "-v", [])
    return str(tags[-1][0]) if tags else ""


# Plattform -> (Dateiname im Release, Text des Knopfs)
DOWNLOADS = {
    "windows": ("StundenplanWidget-Windows-{}.zip", "Für Windows herunterladen (ZIP)"),
    "android": ("StundenplanWidget-{}.apk", "Für Android herunterladen (APK)"),
    "iphone": ("StundenplanWidget-iOS-{}.ipa", "Für das iPhone herunterladen (IPA)"),
    "mac": ("StundenplanWidget-macOS-{}.zip", "Für den Mac herunterladen (ZIP)"),
    "linux": ("stundenplan-widget-linux-{}.tar.gz", "Für Linux herunterladen (tar.gz)"),
}
RELEASES = "https://github.com/tgd1975/stundenplan-widget/releases"


def download_knopf(plattform: str, release: Version, aktuell: str) -> str:
    """Direkt zur Datei: Das neueste Release (vX) enthält von jeder Plattform ihre neueste Version."""
    datei, beschriftung = DOWNLOADS[plattform]
    return (f"[:material-download: {beschriftung}]({RELEASES}/download/v{release}/{datei.format(aktuell)})"
            "{ .md-button .md-button--primary }")


def geprueft_zeile(daten: dict, schluessel: str, version: Version, aktuell: str = "") -> str:
    e = daten[schluessel]
    v = Version.lesen(aktuell) or version
    liste = geraete(e)
    if not liste:
        geraet = "Noch nicht auf einem Gerät geprüft."
    else:
        neueste = max(Version.lesen(str(g["version"])) for g in liste)
        geraet = (f"Auf einem Gerät zuletzt mit Version {xy(neueste)} geprüft"
                  + ("." if (neueste.x, neueste.y) >= (v.x, v.y) else ", nicht mit der neuesten."))
    zeile = (f"Automatisch geprüft {text(e, 'zeile')}. {geraet}\n"
             f"[Geprüfte Geräte](geprueft.md#{schluessel})")
    if aktuell:
        zeile += (f"\n\nAktuell ist Version {aktuell}. [Was ist neu](neu.md)"
                  f"\n\n{download_knopf(schluessel, version, aktuell)}")
    return zeile


def on_page_markdown(markdown, *, page, config, **kwargs):
    markdown = markdown.replace(MARKE, karten(page.file.src_uri))
    if "<!-- verlauf -->" in markdown:
        aktuelle_version()   # ohne Tags nicht still eine leere Seite bauen
        markdown = markdown.replace("<!-- verlauf -->", versionen.website(versionen.verlauf(), config.repo_url))
    if "<!-- geprueft" in markdown:
        daten, version = geprueft_daten(), aktuelle_version()
        aktuell = {p: plattform_version(p, version) for p in daten}
        markdown = markdown.replace("<!-- geprueft -->", geprueft_seite(daten, version, aktuell))
        markdown = re.sub(r"<!-- geprueft: (\w+) -->", lambda m: geprueft_zeile(daten, m[1], version, artefakt_version(m[1])),
                          markdown)
    return markdown
