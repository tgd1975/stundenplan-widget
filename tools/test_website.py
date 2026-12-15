"""Die Website hält die Vorgaben von docs/entwicklung/website.md und die Farben von docs/gestaltung/.

Start: python3 -m unittest -v tools/test_website.py   (braucht PyYAML – kommt mit docs/requirements.txt)
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
GESTALTUNG = DOCS / "gestaltung"
CSS = GESTALTUNG / "stundenplan.css"
ISSUES = "https://github.com/tgd1975/stundenplan-widget/issues/new/choose"
VERBOTEN = ("einfach", "kinderleicht", "super", "perfekt", "optimal", "schnell")
REITER = ["Start", "Widgets", "Einrichten", "Design & Feste", "Hilfe"]
# Darauf verlinken das README, die iPhone- und die Mac-App und die Issue-Vorlagen
FESTE_ADRESSEN = [f"anleitung/{n}.md" for n in ("windows", "android", "iphone", "mac", "linux", "faq")]
BILDER = DOCS / "assets" / "bilder"
JAHRESZEITEN = ("standard", "winter", "fruehling", "sommer", "herbst")
FESTE = ("advent", "weihnachten", "neujahr", "chanukka", "ramadan", "zuckerfest", "geburtstag")
VORLAGEN = ("weltraum", "ozean", "dschungel", "einhorn", "lava", "goth")
BILDNAME = re.compile(r"(android|iphone|windows|mac|linux)-[a-z]+(_[a-z]+)*-(%s)-(hell|dunkel)\.png"
                      % "|".join(JAHRESZEITEN + FESTE + VORLAGEN))
# Noch nach altem Muster benannt; die Liste wird mit konzepte/erledigt/website.md leer
ALTE_BILDER = {"schmuck.png"}
UMGELEITET = {"anleitung/index.md": "anleitung/was-du-brauchst.md", "anleitung/widgets.md": "widgets/index.md"}


class _Loader(yaml.SafeLoader):
    """mkdocs.yml mit !!python/name:…-Tags lesen (der Tag-Name genügt hier)."""


_Loader.add_multi_constructor("tag:yaml.org,2002:python/name:", lambda loader, suffix, node: suffix)


def config() -> dict:
    return yaml.load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"), Loader=_Loader)


def tokens() -> dict:
    return json.loads((GESTALTUNG / "tokens.json").read_text(encoding="utf-8"))


def farbe(name: str, thema: str) -> str:
    wert = {t["name"]: t["value"] for t in tokens()["color"]["tokens"]}[name]
    return (wert[thema] if isinstance(wert, dict) else wert).lower()


def kontrast(a: str, b: str) -> float:
    def lum(h: str) -> float:
        c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hell, dunkel = sorted((lum(a), lum(b)), reverse=True)
    return (hell + 0.05) / (dunkel + 0.05)


def seiten() -> list[Path]:
    return [DOCS / "index.md", *sorted((DOCS / "widgets").glob("*.md")), *sorted((DOCS / "anleitung").glob("*.md"))]


class AussehenTest(unittest.TestCase):
    def test_css_mit_hash(self):
        h = hashlib.sha256(CSS.read_bytes()).hexdigest()[:8]
        self.assertEqual(config()["extra_css"], [f"gestaltung/stundenplan.css?v={h}"],
                         "stundenplan.css geändert: neuen Hash in mkdocs.yml eintragen")

    def test_theme_in_den_farben_der_gestaltung(self):
        theme = config()["theme"]
        self.assertTrue((DOCS / theme["logo"]).is_file())
        # dunkel die gelbe Bildmarke aus der eigenen Vorlage
        logo = (ROOT / config()["theme"]["custom_dir"] / "partials" / "logo.html").read_text(encoding="utf-8")
        self.assertIn("gestaltung/bildmarke-gelb.svg", logo)
        self.assertTrue((GESTALTUNG / "bildmarke-gelb.svg").is_file())
        self.assertTrue((DOCS / theme["favicon"]).is_file())
        self.assertEqual(theme["font"]["text"], "Lexend")
        for p in theme["palette"]:
            self.assertEqual((p["primary"], p["accent"]), ("custom", "custom"))

    def test_nichts_von_fremden_servern_und_fusszeile(self):
        cfg = config()
        plugins = [p if isinstance(p, str) else next(iter(p)) for p in cfg["plugins"]]
        self.assertIn("privacy", plugins)
        self.assertIn(ISSUES, cfg["copyright"])

    def test_kein_abruf_bei_github(self):
        """Material holt für den Link zum Repository Sterne und Release-Nummer von api.github.com,
        sobald das Element data-md-component="source" heißt – die eigene Vorlage lässt das weg."""
        cfg = config()
        self.assertEqual(cfg["theme"]["custom_dir"], "docs/theme")
        vorlage = (ROOT / cfg["theme"]["custom_dir"] / "partials" / "source.html").read_text(encoding="utf-8")
        html = re.sub(r"\{#.*?#\}", "", vorlage, flags=re.S)
        self.assertIn("config.repo_url", html)
        self.assertNotIn("data-md-component", html)

    def test_css_farben_wie_tokens(self):
        """Jede Farbe mit Token-Kommentar in stundenplan.css hat den Wert aus tokens.json."""
        geprueft = 0
        for block, inhalt in re.findall(r"([^{}]+)\{([^}]*)\}", CSS.read_text(encoding="utf-8")):
            thema = "dark" if "slate" in block else "light"
            for wert, name, anders in re.findall(
                    r":\s*(#[0-9a-fA-F]{6})(?:[0-9a-fA-F]{2})?;\s*/\*\s*([a-z-]+)(?::[^*]*)?(?:\s*\((hell|dunkel)\))?",
                    inhalt):
                t = {"hell": "light", "dunkel": "dark"}.get(anders, thema)
                self.assertEqual(wert.lower(), farbe(name, t), f"{name} ({t}) in stundenplan.css")
                geprueft += 1
        self.assertGreaterEqual(geprueft, 15)

    def test_logo_nur_in_farben_der_gestaltung(self):
        erlaubt = {"#ffffff", "#fff", "#000", "#000000"}
        for t in tokens()["color"]["tokens"]:
            erlaubt |= set(t["value"].values()) if isinstance(t["value"], dict) else {t["value"]}
        dateien = sorted(GESTALTUNG.glob("*.svg"))
        self.assertGreaterEqual(len(dateien), 14)
        for f in dateien:
            fremd = set(re.findall(r"#[0-9a-fA-F]{3,6}\b", f.read_text(encoding="utf-8"))) - erlaubt
            self.assertEqual(fremd, set(), f.name)


class MusterTest(unittest.TestCase):
    """docs/gestaltung/muster.html (Quelle von muster.png) trägt die Werte aus tokens.json."""

    def test_muster_quelle_passt_zu_tokens(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import muster_bild
        tokens = json.loads((DOCS / "gestaltung" / "tokens.json").read_text(encoding="utf-8"))
        html = (DOCS / "gestaltung" / "muster.html").read_text(encoding="utf-8")
        self.assertEqual(html, muster_bild.quelle_erneuern(html, tokens),
                         "muster.html passt nicht zu tokens.json – uv run tools/muster_bild.py")
        self.assertTrue((DOCS / "gestaltung" / "muster.png").is_file())


class KontrastTest(unittest.TestCase):
    def test_textfarben(self):
        for thema in ("light", "dark"):
            for grund in ("bg", "surface", "now"):
                for text in ("ink", "muted", "accent", "cancel", "change", "exam"):
                    k = kontrast(farbe(text, thema), farbe(grund, thema))
                    self.assertGreaterEqual(k, 4.5, f"{text} auf {grund} ({thema}): {k:.2f}")
            self.assertGreaterEqual(kontrast(farbe("faded", thema), farbe("bg", thema)), 3.0, thema)
            for status in ("cancel", "change", "exam", "accent"):
                k = kontrast(farbe("on-status", thema), farbe(status, thema))
                self.assertGreaterEqual(k, 4.5, f"on-status auf {status} ({thema}): {k:.2f}")
        self.assertGreaterEqual(kontrast(farbe("on-tinte", "light"), farbe("tinte", "light")), 4.5)

    def test_website(self):
        """Lektüre-Gelb und Graphit: Text auf den Gründen der Website, Schrift im Kopf, Links, Marke „Stabil“."""
        for thema in ("light", "dark"):
            for grund in ("web-bg", "web-surface"):
                for text in ("web-ink", "web-muted", "change"):
                    k = kontrast(farbe(text, thema), farbe(grund, thema))
                    self.assertGreaterEqual(k, 4.5, f"{text} auf {grund} ({thema}): {k:.2f}")
            self.assertGreaterEqual(kontrast(farbe("web-ink", thema), farbe("now", thema)), 4.5, f"<mark> ({thema})")
        paare = {   # Schrift, Grund
            "Kopf hell": (farbe("graphit", "light"), farbe("gelb", "light")),
            "Links hell": (farbe("graphit", "light"), farbe("web-bg", "light")),
            "Kopf dunkel": (farbe("gelb", "dark"), farbe("web-surface", "dark")),
            "Links dunkel": (farbe("gelb", "dark"), farbe("web-bg", "dark")),
            "Stabil hell": (farbe("on-status", "light"), farbe("graphit", "light")),
            "Stabil dunkel": (farbe("on-status", "dark"), farbe("gelb", "dark")),
        }
        for name, (text, grund) in paare.items():
            self.assertGreaterEqual(kontrast(text, grund), 4.5, f"{name}: {kontrast(text, grund):.2f}")

    def test_farbvorlagen(self):
        for name, v in tokens()["templates"]["palettes"].items():
            for thema in ("light", "dark"):
                bg = v[thema]["bg"]
                modus = "dark" if v.get("alwaysDark") else thema   # Goth: immer dunkle Textfarben
                for farbname in ("ink", "muted", "cancel", "change", "exam"):
                    k = kontrast(farbe(farbname, modus), bg)
                    self.assertGreaterEqual(k, 4.5, f"{farbname} auf {name} ({thema}): {k:.2f}")
                self.assertGreaterEqual(kontrast(farbe("faded", modus), bg), 3.0, f"{name} ({thema})")
                self.assertGreaterEqual(kontrast(v[thema]["accent"], bg), 4.5, f"{name} ({thema})")
                for farbe_darauf in (farbe("ink", modus), farbe("muted", modus), v[thema]["accent"]):
                    k = kontrast(farbe_darauf, v[thema]["now"])
                    self.assertGreaterEqual(k, 4.5, f"{farbe_darauf} auf now von {name} ({thema}): {k:.2f}")

    def test_saisonale_designs(self):
        for name, themen in tokens()["seasonal"]["palettes"].items():
            for thema, p in themen.items():
                k = kontrast(p["accent"], p["bg"])
                self.assertGreaterEqual(k, 4.5, f"{name} ({thema}): {k:.2f}")

    def test_jahreszeiten_wie_farbvorlagen(self):   # färben auch den Hintergrund und die laufende Stunde
        for name in ("winter", "fruehling", "sommer", "herbst"):
            for thema, p in tokens()["seasonal"]["palettes"][name].items():
                for farbname in ("ink", "muted", "cancel", "change", "exam"):
                    k = kontrast(farbe(farbname, thema), p["bg"])
                    self.assertGreaterEqual(k, 4.5, f"{farbname} auf {name} ({thema}): {k:.2f}")
                self.assertGreaterEqual(kontrast(farbe("faded", thema), p["bg"]), 3.0, f"{name} ({thema})")
                for farbe_darauf in (farbe("ink", thema), farbe("muted", thema), p["accent"]):
                    k = kontrast(farbe_darauf, p["now"])
                    self.assertGreaterEqual(k, 4.5, f"{farbe_darauf} auf now von {name} ({thema}): {k:.2f}")


class NavigationTest(unittest.TestCase):
    def eintraege(self) -> list[tuple[str, list[tuple[str, str]]]]:
        reiter = []
        for eintrag in config()["nav"]:
            (titel, ziel), = eintrag.items()
            # ohne Titel: Startseite des Reiters (navigation.indexes), zählt nicht als Eintrag
            unter = [next(iter(e.items())) for e in ziel if isinstance(e, dict)] if isinstance(ziel, list) else [(titel, ziel)]
            reiter.append((titel, unter))
        return reiter

    def unterpunkte(self, ziel) -> list[tuple[str, str]]:
        """Seiten unter einem Eintrag mit eigener Untergliederung („Stundenplan“ mit „Nächste Stunde“), sonst der Eintrag selbst."""
        if not isinstance(ziel, list):
            return []
        return [next(iter(e.items())) for e in ziel if isinstance(e, dict)]

    def test_hoechstens_acht_eintraege_und_fuenf_woerter(self):
        for titel, unter in self.eintraege():
            self.assertLessEqual(len(unter), 8, titel)
            for t, z in [(titel, None), *unter]:
                self.assertLessEqual(len(t.split()), 5, t)
                for t2, _ in self.unterpunkte(z):
                    self.assertLessEqual(len(t2.split()), 5, t2)

    def ziele(self) -> set[str]:
        startseiten = {e for eintrag in config()["nav"] for ziel in eintrag.values() if isinstance(ziel, list)
                       for e in ziel if isinstance(e, str)}
        alle = set(startseiten)
        for _, unter in self.eintraege():
            for _, z in unter:
                if isinstance(z, list):   # ein Eintrag mit Unterpunkten: erst seine Startseite, dann die Unterpunkte
                    alle |= {e for e in z if isinstance(e, str)} | {u for _, u in self.unterpunkte(z)}
                else:
                    alle.add(z)
        return alle

    def test_reiter_nach_frage(self):
        self.assertEqual([titel for titel, _ in self.eintraege()], REITER)

    def test_jede_seite_in_der_navigation(self):
        ziele = self.ziele()
        fehlen = [p.relative_to(DOCS).as_posix() for p in seiten() if p.relative_to(DOCS).as_posix() not in ziele]
        self.assertEqual(fehlen, [])

    def test_feste_adressen_bleiben(self):
        self.assertEqual([a for a in FESTE_ADRESSEN if a not in self.ziele()], [])

    def test_alte_adressen_leiten_um(self):
        karte = next(p["redirects"]["redirect_maps"] for p in config()["plugins"]
                     if isinstance(p, dict) and "redirects" in p)
        for alt, neu in UMGELEITET.items():
            self.assertEqual(karte.get(alt), neu, alt)
        for alt, neu in karte.items():
            self.assertFalse((DOCS / alt).exists(), f"{alt} gibt es noch, die Umleitung würde sie verdecken")
            self.assertIn(neu.split("#")[0], self.ziele(), alt)


class BilderTest(unittest.TestCase):
    def test_namen(self):
        """<plattform>-<widget>[_<zeichen>]-<design>-<hell|dunkel>.png, hell und dunkel paarweise."""
        namen = {p.name for p in BILDER.glob("*.png")} - ALTE_BILDER
        self.assertEqual([n for n in sorted(namen) if not BILDNAME.fullmatch(n)], [])
        for n in sorted(namen):
            if n.startswith("android-"):
                paar = n.replace("-hell.png", "-dunkel.png") if n.endswith("-hell.png") else n.replace("-dunkel.png", "-hell.png")
                self.assertIn(paar, namen, n)

    def test_jedes_bild_wird_verwendet(self):
        texte = [ROOT / "README.md", *DOCS.rglob("*.md"), *(DOCS / "theme").rglob("*.py")]
        alles = "".join(p.read_text(encoding="utf-8") for p in texte)
        self.assertEqual([p.name for p in sorted(BILDER.glob("*.png")) if p.name not in alles], [])

    def test_jede_widget_seite_hat_ein_bild_hell_und_dunkel(self):
        for seite in sorted((DOCS / "widgets").glob("*.md")):
            if seite.stem in ("index", "bedienung"):
                continue
            text = seite.read_text(encoding="utf-8")
            for modus, thema in (("hell", "light"), ("dunkel", "dark")):
                bild = f"android-{seite.stem.replace('-', '_')}-standard-{modus}.png"
                self.assertIn(f"../assets/bilder/{bild}#only-{thema}", text, seite.name)
                self.assertTrue((BILDER / bild).is_file(), bild)

    def test_readme_bilder_vorhanden(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        namen = re.findall(r"docs/assets/bilder/([\w.-]+\.png)", text)
        self.assertTrue(namen)
        for n in namen:
            self.assertTrue((BILDER / n).is_file(), n)
            m = BILDNAME.fullmatch(n)
            self.assertFalse(m and m[3] in FESTE, f"README: {n}")

    def test_feste_nur_auf_ihrer_seite(self):
        for seite in seiten():
            if seite == DOCS / "anleitung" / "design.md":
                continue
            for name in re.findall(r"assets/bilder/([\w.-]+\.png)", seite.read_text(encoding="utf-8")):
                m = BILDNAME.fullmatch(name)
                self.assertFalse(m and m[3] in FESTE, f"{seite.name}: {name}")


class SeitenTest(unittest.TestCase):
    def test_keine_inhalte_von_fremden_servern(self):
        fremd = re.compile(r"!\[[^\]]*\]\(https?://|<(?:img|script|iframe|video|audio)[^>]+src=[\"']?https?://", re.I)
        for p in seiten():
            self.assertIsNone(fremd.search(p.read_text(encoding="utf-8")), p.name)

    def test_keine_superlative(self):
        muster = re.compile(r"\b(" + "|".join(VERBOTEN) + r")\b", re.I)
        for p in seiten():
            text = re.sub(r"```.*?```|`[^`]*`", "", p.read_text(encoding="utf-8"), flags=re.S)
            self.assertEqual(muster.findall(text), [], p.name)

    def test_keine_abkuerzungen_und_pfeile_nur_in_klickwegen(self):
        klickweg = re.compile(r"\*\*[^*]+\*\*(?:\s+→\s+\*\*[^*]+\*\*)+")
        for p in seiten():
            text = re.sub(r"```.*?```|`[^`]*`", "", p.read_text(encoding="utf-8"), flags=re.S)
            self.assertEqual(re.findall(r"\bbzw\.|\bz\.\s?B\.|\bo\.\s?Ä\.", text), [], p.name)
            self.assertNotIn("→", klickweg.sub("", text), p.name)


sys.path.insert(0, str(DOCS / "theme"))
import hooks  # noqa: E402


class GeprueftTest(unittest.TestCase):
    """docs/geprueft.yml passt zu den Workflows und ergibt Seite und Zeilen."""

    def setUp(self):
        self.daten = hooks.geprueft_daten()
        lesen = lambda n: yaml.safe_load((ROOT / ".github" / "workflows" / n).read_text(encoding="utf-8"))["jobs"]
        self.ci, self.emulator = lesen("ci.yml"), lesen("android-emulator.yml")

    def test_versionen_wie_in_den_workflows(self):
        android = [m["name"] for m in self.emulator["emulator"]["strategy"]["matrix"]["include"]]
        self.assertEqual(self.daten["android"]["versionen"], android)
        self.assertEqual(self.daten["linux"]["versionen"], self.ci["linux"]["strategy"]["matrix"]["python"])
        for plattform, job in (("iphone", "ios"), ("windows", "windows"), ("mac", "mac"), ("linux", "linux")):
            runner = self.ci[job]["runs-on"]
            self.assertEqual(self.daten[plattform]["runner"], runner, plattform)
            if runner.startswith("macos-"):
                self.assertIn("macOS " + runner.split("-")[1], self.daten[plattform]["womit"], plattform)

    def test_jede_plattformseite_hat_ihre_zeile(self):
        for plattform in self.daten:
            text = (DOCS / "anleitung" / f"{plattform}.md").read_text(encoding="utf-8")
            self.assertEqual(text.count(f"<!-- geprueft: {plattform} -->"), 1, plattform)

    def test_einstieg_nennt_die_mindestversion(self):
        for plattform, e in self.daten.items():
            text = (DOCS / "anleitung" / f"{plattform}.md").read_text(encoding="utf-8")
            einstieg = " ".join(text.split("\n## ")[0].split())
            self.assertIn(e["ab"], einstieg, plattform)

    def test_geraete_vollstaendig(self):
        for plattform, e in self.daten.items():
            for g in e["geraete"]:
                self.assertEqual(set(g), {"geraet", "system", "version", "datum"}, plattform)
                self.assertIsNotNone(hooks.Version.lesen(str(g["version"])), g["version"])
                self.assertRegex(str(g["datum"]), r"^\d{4}-\d{2}-\d{2}$")

    def test_tabelle_mit_version_auf_xy_basis(self):
        e = dict(self.daten["android"])
        e["geraete"] = [{"geraet": "Testgerät", "system": "Android 15", "version": "2.1.3", "datum": "2026-12-10"}]
        V = hooks.Version.lesen
        seite = hooks.geprueft_seite({"android": e}, V("2.1.5"))
        self.assertEqual(seite.count("| Plattform |"), 1)
        self.assertIn('<span id="android"></span>', seite)
        self.assertIn("Testgerät, Android 15<br>Version 2.1 am 10.12.2026 |", seite)   # Patch zählt nicht
        seite = hooks.geprueft_seite({"android": e}, V("3.0.0-beta.1"), {"android": V("2.2.0")})
        self.assertIn("Version 2.1 am 10.12.2026 – nicht die neueste Version (2.2)", seite)
        self.assertIn("Version 3.0", seite)
        self.assertIn("Beta", seite)
        self.assertIn("zuletzt mit Version 2.1 geprüft.", hooks.geprueft_zeile({"android": e}, "android", V("2.1.0")))
        self.assertIn("nicht mit der neuesten.", hooks.geprueft_zeile({"android": e}, "android", V("2.2.0")))
        e["geraete"] = []
        self.assertIn("| noch nicht |", hooks.geprueft_seite({"android": e}, V("2.1.0")))
        self.assertIn("Noch nicht auf einem Gerät geprüft.", hooks.geprueft_zeile({"android": e}, "android", V("2.1.0")))

    def test_issue_vorlage(self):
        self.assertTrue((ROOT / ".github" / "ISSUE_TEMPLATE" / "geraet.yml").is_file())
        self.assertIn("template=geraet.yml", (DOCS / "anleitung" / "geprueft.md").read_text(encoding="utf-8"))

    def test_zeile_nennt_die_aktuelle_version(self):
        zeile = hooks.geprueft_zeile(self.daten, "android", hooks.Version.lesen("2.0.0"), "2.0.0")
        self.assertIn("Aktuell ist Version 2.0.0. [Was ist neu](neu.md)", zeile)
        self.assertIn("<!-- verlauf -->", (DOCS / "anleitung" / "neu.md").read_text(encoding="utf-8"))

    def test_zeile_verlinkt_die_datei_der_plattform(self):
        # SI-9: jeder Knopf zeigt auf die Release-Seite des eigenen Repos, mit dem vollständigen Anfang der Adresse
        release, aktuell = hooks.Version.lesen("2.0.0-beta.15"), "2.0.0-beta.11"
        self.assertEqual({"windows", "android", "iphone", "mac", "linux"}, set(hooks.DOWNLOADS))
        for plattform, (datei, _) in hooks.DOWNLOADS.items():
            zeile = hooks.geprueft_zeile(self.daten, plattform, release, aktuell)
            ziel = ("(https://github.com/tgd1975/stundenplan-widget/releases/download/v2.0.0-beta.15/"
                    f"{datei.format(aktuell)})")
            self.assertIn(ziel, zeile, plattform)
        self.assertEqual("https://github.com/tgd1975/stundenplan-widget/releases", hooks.RELEASES)

    def test_download_dateien_heissen_wie_in_den_workflows(self):
        self.assertEqual(set(self.daten), set(hooks.DOWNLOADS))
        workflows = "".join(p.read_text(encoding="utf-8") for p in (ROOT / ".github" / "workflows").glob("*.yml"))
        for datei, _ in hooks.DOWNLOADS.values():
            self.assertIn(datei.split("{}")[0], workflows)

    def test_wichtigstes_heisst_wie_eine_stabile_version(self):
        for p in (DOCS / "wichtigstes").glob("*.md"):
            if p.name != "README.md":
                v = hooks.Version.lesen(p.stem)
                self.assertTrue(v and v.stabil, p.name)

    def test_website_wird_nach_dem_release_gebaut(self):
        pages = yaml.safe_load((ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8"))
        release = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
        ausloeser = pages[True]   # YAML liest den Schlüssel „on“ als wahr
        # Außerdem nach jedem Lauf von CI und Bilder auf main: dann sind deren Bild-Artefakte da (tools/ci/bilder_holen.py)
        namen = [yaml.safe_load((ROOT / ".github" / "workflows" / n).read_text(encoding="utf-8"))["name"]
                 for n in ("ci.yml", "bilder.yml")]
        self.assertEqual(ausloeser["workflow_run"]["workflows"], [release["name"], *namen])
        schritte = pages["jobs"]["build"]["steps"]
        self.assertEqual((schritte[0]["with"]["ref"], schritte[0]["with"]["fetch-depth"]), ("main", 0))

    def test_website_wird_von_main_gebaut(self):
        # Besitzer, 2026-12-08: die Website zeigt den Stand von main, nicht den von release
        pages = yaml.safe_load((ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8"))
        push = pages[True]["push"]
        self.assertEqual(push["branches"], ["main"])
        for pfad in ("docs/**", "mkdocs.yml", "tools/versionen.py"):
            self.assertIn(pfad, push["paths"])

    def test_bau_nach_ci_und_bilder_nur_fuer_pushes_auf_main(self):
        # SI-8: Nach CI und Bilder baut Pages nur für Pushes auf main dieses Repositorys, nie für Pull Requests oder Forks
        pages = yaml.safe_load((ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8"))
        bedingung = " ".join(str(pages["jobs"]["build"]["if"]).split())
        for teil in ("github.event.workflow_run.conclusion == 'success'",
                     "github.event.workflow_run.head_repository.full_name == github.repository",
                     "github.event.workflow_run.head_branch == 'main'", "github.event.workflow_run.event == 'push'"):
            self.assertIn(teil, bedingung)
        self.assertEqual(pages[True]["workflow_run"]["branches"], ["main", "release"])

    def test_bilder_workflow_nur_lesen_und_ohne_secrets(self):
        text = (ROOT / ".github" / "workflows" / "bilder.yml").read_text(encoding="utf-8")
        bilder = yaml.safe_load(text)
        self.assertEqual(bilder["permissions"], {"contents": "read"})
        for name, job in bilder["jobs"].items():
            self.assertNotIn("permissions", job, name)
        self.assertNotIn("secrets.", text)

    def test_website_bau_holt_nur_die_tags_dazu(self):
        # SI-8: Der Workflow der Website braucht für die Tags keine weiteren Rechte
        pages = yaml.safe_load((ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8"))
        # Der Bau installiert Pakete von außen: er bekommt nur Lesen, die Rechte zum Veröffentlichen hat allein
        # der Job „deploy“ (RFB-18).
        self.assertEqual(pages["permissions"], {"contents": "read"})
        # … und zusätzlich Lesen der Bild-Artefakte; das Token sieht nur der Schritt mit bilder_holen.py, nie pip
        self.assertEqual(pages["jobs"]["build"]["permissions"], {"contents": "read", "actions": "read"})
        schritte = pages["jobs"]["build"]["steps"]
        mit_token = [i for i, schritt in enumerate(schritte) if "GH_TOKEN" in schritt.get("env", {})]
        self.assertEqual(len(mit_token), 1)
        self.assertEqual(schritte[mit_token[0]]["run"], 'python -I -S tools/ci/bilder_holen.py "$RUNNER_TEMP/bilder"')
        # SI-8: vor dem Schritt mit Token läuft kein pip install und nichts von außen außer den festgelegten Aktionen
        for schritt in schritte[:mit_token[0]]:
            self.assertNotIn("pip", schritt.get("run", ""))
            self.assertNotIn("GH_TOKEN", str(schritt.get("env", {})))
        self.assertIn("setup-python", schritte[mit_token[0] - 1].get("uses", ""))
        self.assertTrue(any("pip install" in schritt.get("run", "") for schritt in schritte[mit_token[0] + 1:]))
        self.assertEqual(pages["jobs"]["deploy"]["permissions"],
                         {"contents": "read", "pages": "write", "id-token": "write"})


class WorkflowsTest(unittest.TestCase):
    """Regeln für .github/workflows/ (RFB-17, RFB-18, RFB-50; docs/entwicklung/releases.md)."""

    def workflows(self):
        return sorted((ROOT / ".github" / "workflows").glob("*.yml"))

    def test_aktionen_haengen_an_einer_commit_sha(self):
        for datei in self.workflows():
            for nr, zeile in enumerate(datei.read_text(encoding="utf-8").splitlines(), 1):
                m = re.match(r"\s*(?:- )?uses: (\S+)(.*)$", zeile)
                if not m or m.group(1).startswith("./"):
                    continue
                self.assertRegex(m.group(1), r"@[0-9a-f]{40}$", f"{datei.name}:{nr} ohne SHA")
                self.assertRegex(m.group(2), r"^ # v\d", f"{datei.name}:{nr} ohne Version als Kommentar")

    def test_jeder_job_hat_eine_zeitgrenze(self):
        for datei in self.workflows():
            jobs = yaml.safe_load(datei.read_text(encoding="utf-8"))["jobs"]
            for name, job in jobs.items():
                if "uses" in job:   # ruft einen anderen Workflow auf; dessen Jobs haben ihre eigene Grenze
                    continue
                self.assertIn("timeout-minutes", job, f"{datei.name}: Job {name} ohne timeout-minutes")

    def test_gradle_cache_ohne_geschlossene_komponente(self):
        # setup-gradle lädt ab v6 sonst ein Caching ohne offenen Quellcode, auch im Release-Lauf mit Schlüssel
        gefunden = 0
        for datei in self.workflows():
            for name, job in yaml.safe_load(datei.read_text(encoding="utf-8"))["jobs"].items():
                for schritt in job.get("steps", []):
                    if str(schritt.get("uses", "")).startswith("gradle/actions/setup-gradle@"):
                        gefunden += 1
                        self.assertEqual("basic", schritt.get("with", {}).get("cache-provider"), f"{datei.name}: {name}")
        self.assertGreater(gefunden, 0)

    def test_checkout_ohne_gespeicherte_anmeldung(self):
        # Nur der Job „release“ pusht (Tags); überall sonst bleibt das Token nicht im Checkout liegen
        for datei in self.workflows():
            jobs = yaml.safe_load(datei.read_text(encoding="utf-8"))["jobs"]
            for name, job in jobs.items():
                for schritt in job.get("steps", []):
                    if str(schritt.get("uses", "")).startswith("actions/checkout@"):
                        erlaubt = (datei.name, name) == ("release.yml", "release")
                        gesetzt = schritt.get("with", {}).get("persist-credentials") is False
                        self.assertEqual(gesetzt, not erlaubt, f"{datei.name}: Job {name}")

    def test_signaturschluessel_nur_im_release_lauf(self):
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        release = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
        self.assertIsInstance(release["jobs"]["build"]["secrets"], dict)   # einzeln, nicht „inherit“
        self.assertNotIn("secrets.ANDROID_", ci)   # die Repo-Secrets liest nur der Release-Workflow
        self.assertRegex(ci, r"if: inputs\.android_version != ''\n\s+env:\n\s+KEYSTORE_BASE64")
        self.assertRegex(ci, r"if: always\(\)\n\s+run: rm -f android/release\.keystore")

    def test_store_zugang_nur_im_store_job_mit_schutzregel(self):
        """GU-5, SI-8: Die vier Secrets des Microsoft Store stehen nur im Job „store“ des Release-Workflows, im Environment mit Schutzregel,
        in genau einem Schritt, und in keinem anderen Workflow; der Trockenlauf und der Bau des Pakets sehen sie nie."""
        text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        release = yaml.safe_load(text)
        job = release["jobs"]["store"]
        self.assertEqual(job["environment"], "microsoft-store")
        self.assertEqual(job["permissions"], {"contents": "read"})
        schritte = [s for s in job["steps"] if "secrets." in yaml.safe_dump(s)]
        self.assertEqual(len(schritte), 1)
        for name in ("MSSTORE_TENANT_ID", "MSSTORE_CLIENT_ID", "MSSTORE_CLIENT_SECRET", "MSSTORE_SELLER_ID"):
            self.assertEqual(len(re.findall(rf"secrets\.{name}\b", text)), 1, name)
            self.assertIn(f"secrets.{name}", yaml.safe_dump(schritte[0]))
        self.assertEqual(len(re.findall(r"secrets\.MSSTORE", text)), 4)
        for datei in self.workflows():
            if datei.name != "release.yml":
                self.assertNotIn("MSSTORE", datei.read_text(encoding="utf-8"), datei.name)
        # der Upload läuft erst nach dem Release, nie im Trockenlauf, und nur mit einem gebauten Paket
        bedingung = job["if"]
        self.assertIn("needs.release.result == 'success'", bedingung)
        self.assertIn("!inputs.trockenlauf", bedingung)
        self.assertIn("needs.paket.result == 'success'", bedingung)

    def test_store_cli_wird_selbst_geholt_und_geprueft(self):
        """GU-5, SI-8, SI-10: Statt einer fremden Aktion lädt ein eigener Schritt die msstore-CLI, rechnet die Prüfsumme nach (fester Wert im
        Workflow) und prüft die Signatur; vorher läuft nichts aus der Datei."""
        text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        release = yaml.safe_load(text)
        self.assertNotIn("microsoft-store-apppublisher", text)
        self.assertRegex(release["env"]["MSSTORE_CLI_SHA256"], r"^[0-9a-f]{64}$")
        self.assertRegex(release["env"]["MSSTORE_CLI_VERSION"], r"^v\d+\.\d+\.\d+$")
        for name in ("store", "store-probe"):
            holen = [s for s in release["jobs"][name]["steps"] if "msstore_holen.ps1" in s.get("run", "")]
            self.assertEqual(len(holen), 1, name)
            self.assertIn("$env:MSSTORE_CLI_SHA256", holen[0]["run"])
            self.assertIn("$env:MSSTORE_CLI_VERSION", holen[0]["run"])
            schritte = release["jobs"][name]["steps"]
            self.assertLess(schritte.index(holen[0]), min(i for i, s in enumerate(schritte) if "store_einreichen.py" in s.get("run", "")), name)
        skript = (ROOT / "tools" / "ci" / "msstore_holen.ps1").read_text(encoding="utf-8")
        self.assertIn("https://github.com/microsoft/msstore-cli/releases/download/", skript)
        self.assertNotIn("http://", skript)
        self.assertIn("Get-AuthenticodeSignature", skript)
        self.assertIn("O=Microsoft Corporation", skript)
        self.assertNotIn("--enableTelemetry", skript, "die Telemetrie schaltet store_einreichen.py nach dem Einrichten aus: davor verweigert sich die CLI")
        for verboten in ("Invoke-Expression", "iex ", "-SkipCertificateCheck", "Set-ExecutionPolicy"):
            self.assertNotIn(verboten, skript)
        # nichts aus der Datei läuft vor der Prüfsumme: Entpacken und Starten stehen hinter dem Vergleich
        vergleich = skript.index("-ne $Sha256")
        for danach in ("Expand-Archive", "& $exe"):
            self.assertGreater(skript.index(danach), vergleich, danach)
        self.assertLess(skript.index("throw", vergleich), skript.index("Expand-Archive"))

    def test_fehler_beim_store_paket_haelt_das_release_nicht_auf(self):
        """GU-5, Grundsatz 5: Das Release läuft auch, wenn der Bau des Store-Pakets scheitert; der Upload verlangt dagegen ein gebautes Paket."""
        jobs = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))["jobs"]
        self.assertIn("needs.paket.result == 'failure'", jobs["release"]["if"])
        self.assertIn("always()", jobs["release"]["if"])
        self.assertIn("needs.build.result == 'success'", jobs["release"]["if"])     # die Pakete der Plattformen müssen da sein
        self.assertNotIn("needs.paket.result == 'cancelled'", jobs["release"]["if"])
        self.assertIn("needs.paket.result == 'success'", jobs["store"]["if"])
        self.assertNotIn("failure", jobs["store"]["if"])

    def test_ablageort_der_daten_ist_ein_pflichtschritt(self):
        """GU-5: Weicht der gemessene Ablageort der Daten von der Dokumentation ab, scheitert der Ablauf Windows-Paket (kein continue-on-error)."""
        jobs = yaml.safe_load((ROOT / ".github" / "workflows" / "windows-paket.yml").read_text(encoding="utf-8"))["jobs"]
        job = jobs["ablageort"]
        self.assertNotIn("continue-on-error", job)
        self.assertEqual(job["needs"], "aktivierung")
        self.assertIn("always()", job["if"])
        self.assertIn("ablageort_pruefen.py", yaml.safe_dump(job["steps"]))
        self.assertTrue(jobs["aktivierung"].get("continue-on-error"), "die Messung selbst bleibt ein Befund")

    def test_trockenlauf_veroeffentlicht_nichts(self):
        """GU-5: Release → Run workflow mit Trockenlauf darf auf jedem Branch laufen, weil kein Job mit Tags, Release oder Upload mitläuft."""
        release = yaml.safe_load((ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
        self.assertEqual(release[True]["workflow_dispatch"]["inputs"]["trockenlauf"]["type"], "boolean")
        self.assertEqual(release[True]["workflow_dispatch"]["inputs"]["trockenlauf"]["default"], False)
        jobs = release["jobs"]
        self.assertIn("refs/heads/release", jobs["plan"]["if"])
        for name in ("build", "release", "store"):
            self.assertIn("!inputs.trockenlauf", jobs[name]["if"], name)
        self.assertIn("github.ref == 'refs/heads/release'", jobs["release"]["if"])   # Tags setzt nur der Release-Lauf auf release
        for name, job in jobs.items():   # was im Trockenlauf läuft, schreibt nichts: kein Job außer „release“ hat mehr als Lesen
            if name != "release":
                self.assertLessEqual(set(job.get("permissions", {})), {"contents", "actions"}, name)
                self.assertNotIn(job.get("permissions", {}).get("contents"), ("write",), name)
        # die Probe im Trockenlauf hat kein Environment und keine Secrets
        probe = yaml.safe_dump(jobs["store-probe"])
        self.assertNotIn("secrets.", probe)
        self.assertNotIn("environment", jobs["store-probe"])
        # Das Store-Paket kommt in die Release-Dateien (Prüfsumme und Herkunftsnachweis gelten für alles in dist/)
        self.assertIn("windows-store", yaml.safe_dump(jobs["release"]["steps"]))

    def emulator_jobs(self):
        return yaml.safe_load((ROOT / ".github/workflows/android-emulator.yml").read_text(encoding="utf-8"))["jobs"]

    def test_emulator_baut_nur_einmal(self):
        # TD-70: App und Test-APK entstehen im Job „bauen“; die Emulator-Jobs übersetzen nichts mehr
        jobs = self.emulator_jobs()
        text = lambda name: yaml.safe_dump(jobs[name], allow_unicode=True)
        self.assertIn("assembleDebug assembleDebugAndroidTest", text("bauen"))
        self.assertNotIn("gradle", text("emulator"))
        self.assertIn("bauen", jobs["emulator"]["needs"])
        self.assertIn("APKS=apks bash tools/android_bilder.sh", text("emulator").replace("\n", " "))
        for name, job in jobs.items():
            self.assertIn("permissions", job, name)
            self.assertIn(job["permissions"], ({}, {"contents": "read"}), name)
            self.assertNotIn("secrets.", text(name), name)

    def test_emulator_pflichtpruefung(self):
        # Der letzte Job läuft hier wirklich: übersprungene Emulator-Jobs zählen nur ohne Android-Änderung
        ergebnis = self.emulator_jobs()["ergebnis"]
        self.assertEqual(ergebnis["if"], "always()")
        # „sperrbildschirm“ (GU-10) ist kein Pflichtjob: „ergebnis“ wartet nicht darauf
        self.assertEqual(sorted(ergebnis["needs"]), sorted(set(self.emulator_jobs()) - {"ergebnis", "sperrbildschirm"}))
        (schritt,) = ergebnis["steps"]

        def gruen(pfade, android, bau, emulator):
            env = {"PFADE": pfade, "ANDROID": android, "BAU": bau, "ERGEBNIS": emulator}
            self.assertEqual(set(env), set(schritt["env"]))
            return subprocess.run(["bash", "-e", "-c", schritt["run"]], env=env, capture_output=True).returncode == 0

        self.assertTrue(gruen("success", "true", "success", "success"))
        self.assertTrue(gruen("success", "false", "skipped", "skipped"))
        for rot in (("success", "true", "failure", "skipped"), ("success", "true", "cancelled", "skipped"),
                    ("success", "true", "skipped", "skipped"), ("success", "true", "success", "failure"),
                    ("success", "true", "success", "cancelled"), ("success", "true", "success", "skipped"),
                    ("success", "", "skipped", "skipped"), ("failure", "", "skipped", "skipped"),
                    ("cancelled", "false", "skipped", "skipped")):
            self.assertFalse(gruen(*rot), rot)

    def test_dependabot_beobachtet_die_aktionen(self):
        d = yaml.safe_load((ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
        self.assertIn("github-actions", [u["package-ecosystem"] for u in d["updates"]])


if __name__ == "__main__":
    unittest.main()
