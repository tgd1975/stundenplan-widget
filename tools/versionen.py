#!/usr/bin/env python3
"""Versionen der Artefakte (Android, Windows, Linux, iPhone, Mac) und der Sammelversion aus Git berechnen.

Regeln (ausführlich in docs/entwicklung/releases.md):

- Ein Artefakt ist geändert, wenn ein Commit seit dem letzten Release eine Datei ändert, die in
  sein Paket eingeht (ARTEFAKTE). Jede solche Änderung hebt es mindestens um eine Patch-Stufe.
- Der Commit-Typ hebt die Stufe: „feat“ → Minor, „!“ nach Typ/Bereich oder „BREAKING CHANGE:“
  im Text → Major. Pro Artefakt zählt die höchste Stufe aller Commits.
- Sammelversion: Major, wenn ein Artefakt Major hat; sonst Minor, wenn eines Minor hat; sonst
  Patch. Ist kein Artefakt geändert, gibt es kein Release.
- Versionen stehen nur in Git-Tags: vX.Y.Z (Release), android-vX.Y.Z, windows-vX.Y.Z,
  linux-vX.Y.Z, ios-vX.Y.Z, mac-vX.Y.Z (Artefakte).
- Releases entstehen auf dem Branch release, die Tags liegen dort auf Merge-Commits, die main
  nicht enthält. Deshalb zählen auch die Tags von origin/release (nicht mit --nur-bis, so rechnet
  der Release-Lauf selbst).
- Vorabphase (VORAB gesetzt): Zielversionen wie oben, aber gerechnet ab dem letzten stabilen
  Release; veröffentlicht wird X.Y.Z-beta.N, N zählt pro Ziel und Artefakt. Nur Artefakte, die
  seit dem letzten Release (auch Vorab) geändert sind, bekommen eine neue Version.

Aufrufe:
  python3 tools/versionen.py plan [--bis REF] [--nur-bis] [--github] [--notizen DATEI]
  python3 tools/versionen.py artefakt android|windows [--version V] [--lauf N] [--github]
  python3 tools/versionen.py msix VERSION   Versionsnummer des MSIX für den Microsoft Store (a.b.c.0), siehe msix_nummer
  python3 tools/versionen.py website      „Was ist neu“ als Markdown (setzt docs/theme/hooks.py ein)
  python3 tools/versionen.py pruefen --basis REF --kopf REF [--github]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field

# Pfade, die ins jeweilige Paket eingehen (Präfixe), und Ausnahmen davon.
ARTEFAKTE = {
    "android": {
        "name": "Android",
        "pfade": ["android/", "assets/decor/"],
        "ausser": ["android/app/src/test/", "android/core/src/test/", "android/app/src/androidTest/", "android/README.md",
                   "android/keystore.properties.example"],
    },
    "windows": {
        "name": "Windows",
        "pfade": ["windows/", "assets/decor/", "LICENSE"],
        "ausser": ["windows/tests/"],
    },
    "linux": {
        "name": "Linux",
        "pfade": ["linux/", "assets/decor/", "LICENSE"],
        "ausser": ["linux/test_"],
    },
    "ios": {
        "name": "iPhone",
        "pfade": ["ios/", "assets/decor/"],
        "ausser": ["ios/Core/Tests/", "ios/README.md"],
    },
    "mac": {
        # der Mac baut den Datenkern der iPhone-App mit ein
        "name": "Mac",
        "pfade": ["mac/", "ios/Core/Sources/", "assets/decor/", "LICENSE",
                  "ios/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png"],   # App-Symbol
        "ausser": ["mac/Tests/", "mac/README.md"],
    },
}

# Erste stabile Version: gilt, solange es noch kein Release vX.Y.Z gibt.
STARTVERSION = (2, 0, 0)

# Vorabphase: "beta" → Releases X.Y.Z-beta.N (Vorabversion auf GitHub). None → stabile Releases;
# das nächste Release nach dem Umstellen ist dann stabil, auch ohne geändertes Artefakt.
VORAB = "beta"

TYPEN = ("feat", "fix", "perf", "refactor", "build", "revert", "style", "chore", "test", "docs", "ci")
KOPF = re.compile(r"^(?P<typ>[a-z]+)(?:\((?P<bereich>[a-z0-9,-]+)\))?(?P<bruch>!)?: (?P<text>\S.*)$")
VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([a-z]+)\.(\d+))?$")

STUFEN = {None: 0, "patch": 1, "minor": 2, "major": 3}
STUFE_TEXT = {"major": "Major (inkompatibel)", "minor": "Minor (neue Funktion)",
              "patch": "Patch (Korrektur)", None: "unverändert", "start": "Ziel: erste stabile Version 2.0.0"}


@dataclass
class Commit:
    sha: str
    kopf: str
    text: str
    dateien: list[str]

    @property
    def teile(self):
        return KOPF.match(self.kopf)

    @property
    def stufe(self) -> str:
        m = self.teile
        if m and (m["bruch"] or re.search(r"^BREAKING[ -]CHANGE:", self.text, re.M)):
            return "major"
        if m and m["typ"] == "feat":
            return "minor"
        return "patch"

    @property
    def beschreibung(self) -> str:
        m = self.teile
        return m["text"] if m else self.kopf


@dataclass(frozen=True, order=True)
class Version:
    """X.Y.Z oder X.Y.Z-<vorab>.N; Vorabversionen ordnen vor der stabilen."""
    x: int
    y: int
    z: int
    stabil: bool = True
    n: int = 0
    vorab: str | None = None

    @classmethod
    def lesen(cls, text: str):
        m = VERSION.match(text)
        if not m:
            return None
        x, y, z, vorab, n = m.groups()
        if vorab:
            return cls(int(x), int(y), int(z), False, int(n), vorab)
        return cls(int(x), int(y), int(z))

    @property
    def kern(self) -> tuple[int, int, int]:
        return (self.x, self.y, self.z)

    def __str__(self):
        k = "%d.%d.%d" % self.kern
        return k if self.stabil else f"{k}-{self.vorab}.{self.n}"


ORDNER: str | None = None   # Git-Repo; None: das Arbeitsverzeichnis (der Website-Bau setzt es)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ORDNER, check=True, capture_output=True, text=True).stdout


def heben(v: tuple[int, int, int], stufe: str | None) -> tuple[int, int, int]:
    x, y, z = v
    if stufe == "major":
        return (x + 1, 0, 0)
    if stufe == "minor":
        return (x, y + 1, 0)
    if stufe == "patch":
        return (x, y, z + 1)
    return v


def betrifft(schluessel: str, datei: str) -> bool:
    a = ARTEFAKTE[schluessel]
    return (any(datei == p or datei.startswith(p) for p in a["pfade"])
            and not any(datei == p or datei.startswith(p) for p in a["ausser"]))


RELEASE_BRANCH = "origin/release"


def staende(bis: str, nur_bis: bool) -> list[str]:
    """Von hier aus erreichbare Tags gelten als veröffentlicht."""
    if nur_bis:
        return [bis]
    gibt_es = subprocess.run(["git", "rev-parse", "-q", "--verify", RELEASE_BRANCH], capture_output=True).returncode == 0
    return [bis, RELEASE_BRANCH] if gibt_es else [bis]


def versionen(praefix: str, von: list[str]) -> list[tuple[Version, str]]:
    """Alle Tags <praefix>X.Y.Z[-vorab.N], die von einem Stand in <von> aus erreichbar sind, aufsteigend."""
    liste = []
    for tag in git("tag", "--list", praefix + "*", *(f"--merged={s}" for s in von)).split():
        v = Version.lesen(tag[len(praefix):])
        if v:
            liste.append((v, tag))
    return sorted(liste)


def neueste(liste, nur_stabil=False):
    kandidaten = [e for e in liste if e[0].stabil or not nur_stabil]
    return kandidaten[-1] if kandidaten else None


def commits(bereich: str) -> list[Commit]:
    """Commits (ohne Merge-Commits) im Bereich A..B bzw. bis B, älteste zuerst."""
    roh = git("log", "--no-merges", "--reverse", "--format=%H%x1f%s%x1f%b%x1e", bereich)
    ergebnis = []
    for eintrag in roh.split("\x1e"):
        eintrag = eintrag.strip("\n")
        if not eintrag:
            continue
        sha, kopf, rumpf = eintrag.split("\x1f")
        dateien = git("diff-tree", "--no-commit-id", "--name-only", "-r", "--root", sha).split("\n")
        ergebnis.append(Commit(sha, kopf, rumpf, [d for d in dateien if d]))
    return ergebnis


def hoechste(liste: list[Commit], schluessel: str | None = None) -> str | None:
    stufe = None
    for c in liste:
        if schluessel is None or any(betrifft(schluessel, d) for d in c.dateien):
            if STUFEN[c.stufe] > STUFEN[stufe]:
                stufe = c.stufe
    return stufe


def naechste_n(vorhandene: list[tuple[Version, str]], kern) -> int:
    return max([v.n for v, _ in vorhandene if not v.stabil and v.vorab == VORAB and v.kern == kern] + [0]) + 1


def planen(bis: str = "HEAD", nur_bis: bool = False) -> dict:
    von = staende(bis, nur_bis)
    rel_tags = versionen("v", von)
    stabil = neueste(rel_tags, nur_stabil=True)   # letztes stabiles Release
    letzte = neueste(rel_tags)                     # letztes Release, auch Vorab
    start = stabil is None

    # Was ist seit dem letzten Release geändert (→ neue Version)?
    neu_commits = commits(f"{letzte[1]}..{bis}" if letzte else bis)
    # Ab wo zählen die Stufen für die Zielversion? Ab dem letzten stabilen Release.
    ziel_commits = neu_commits if stabil == letzte else commits(f"{stabil[1]}..{bis}" if stabil else bis)

    dateien = git("ls-tree", "-r", "--name-only", bis).split("\n")
    art = {}
    for s in ARTEFAKTE:
        tags = versionen(f"{s}-v", von)
        jetzt = neueste(tags)
        alt_stabil = neueste(tags, nur_stabil=True)
        geaendert = [c for c in neu_commits if any(betrifft(s, d) for d in c.dateien)]
        stufe = hoechste(ziel_commits, s)
        if start:
            ziel = STARTVERSION
        else:
            ziel = heben(alt_stabil[0].kern if alt_stabil else STARTVERSION, stufe)
        art[s] = {"tags": tags, "jetzt": jetzt[0] if jetzt else None, "geaendert": geaendert,
                  "stufe": stufe, "ziel": ziel,
                  "vorhanden": bool(tags) or any(betrifft(s, d) for d in dateien if d)}

    if start:
        rel_stufe, rel_ziel = "start", STARTVERSION
    else:
        rel_stufe = max((a["stufe"] for a in art.values()), key=lambda st: STUFEN[st])
        rel_ziel = heben(stabil[0].kern, rel_stufe)

    irgendwas = any(a["geaendert"] for a in art.values())
    stabil_werden = VORAB is None and letzte is not None and not letzte[0].stabil
    release = irgendwas or stabil_werden

    for s, a in art.items():
        if VORAB is None:
            # Stabil: jedes Artefakt steht auf seiner Zielversion.
            neu = Version(*a["ziel"])
        elif a["geaendert"]:
            neu = Version(*a["ziel"], False, naechste_n(a["tags"], a["ziel"]), VORAB)
        else:
            neu = a["jetzt"] or Version(*a["ziel"])
        if not a["vorhanden"]:
            neu = None   # Artefakt gibt es (in diesem Stand) noch nicht
        a["neu"] = neu if release else a["jetzt"]
        a["tag_neu"] = release and a["neu"] != a["jetzt"]

    if not release:
        rel_neu = None
    elif VORAB is None:
        rel_neu = Version(*rel_ziel)
    else:
        rel_neu = Version(*rel_ziel, False, naechste_n(rel_tags, rel_ziel), VORAB)

    return {
        "bis": git("rev-parse", bis).strip(),
        "release": {"alt": str(letzte[0]) if letzte else None, "neu": str(rel_neu) if rel_neu else None,
                    "stufe": rel_stufe if release else None, "tag_alt": letzte[1] if letzte else None,
                    "vorab": bool(rel_neu and not rel_neu.stabil)},
        "artefakte": {
            s: {"name": ARTEFAKTE[s]["name"], "alt": str(a["jetzt"]) if a["jetzt"] else None,
                "neu": str(a["neu"]) if a["neu"] else None, "tag": a["tag_neu"],
                "stufe": ("start" if start else a["stufe"]) if a["tag_neu"] else None,
                "geaendert": bool(a["geaendert"]),
                "commits": [{"sha": c.sha[:7], "stufe": c.stufe, "typ": c.teile["typ"] if c.teile else None,
                             "text": c.beschreibung} for c in a["geaendert"]]}
            for s, a in art.items()
        },
    }


def tabelle(plan: dict) -> str:
    z = ["| Artefakt | Version | Vorher | Stufe |", "|---|---|---|---|"]
    for a in plan["artefakte"].values():
        neu = a["neu"] or a["alt"] or "–"
        z.append(f"| {a['name']} | **{neu}** | {a['alt'] or '–'} | {STUFE_TEXT[a['stufe']] if a['tag'] else 'unverändert'} |")
    return "\n".join(z)


def notizen(plan: dict, repo: str | None) -> str:
    r = plan["release"]
    z = [f"Sammelversion **{r['neu']}** – {STUFE_TEXT[r['stufe']]}."]
    if r["vorab"]:
        z.append("Vorabversion: zum Ausprobieren, Einstellungen können sich bis zur stabilen Version noch ändern.")
    if wichtigstes(r["neu"]):
        z += ["", "## Das Wichtigste", "", wichtigstes(r["neu"])]
    z += ["", tabelle(plan), ""]
    gruppen = (("Inkompatibel", "major"), ("Neu", "minor"), ("Behoben und geändert", "patch"))
    for a in plan["artefakte"].values():
        if not a["tag"]:
            continue
        z.append(f"### {a['name']} {a['neu']}")
        for titel, stufe in gruppen:
            eintraege = [c for c in a["commits"] if c["stufe"] == stufe and c["typ"] not in ("test", "ci")]
            if eintraege:
                z.append(f"**{titel}**")
                z.extend(f"- {c['text']} ({c['sha']})" for c in eintraege)
        z.append("")
    if repo and r["tag_alt"]:
        z.append(f"Alle Änderungen: https://github.com/{repo}/compare/{r['tag_alt']}...v{r['neu']}")
    return "\n".join(z).rstrip() + "\n"


# ---- „Was ist neu“ auf der Website

WICHTIGSTES = "docs/wichtigstes"   # je Version, die einen Text für Leser bekommt, eine Datei X.Y.Z.md (stabil) oder X.Y.Z-beta.N.md
# Interne Kürzel in Commit-Texten: „(SI-5)“, „(W-2, TD-3)“, „(#26)“
KUERZEL = re.compile(r"\s*\((?=[^()]*(?:\b[A-Z]{1,3}-\d+|#\d+))[^()]*\)")
REITER = (("windows", "Windows"), ("android", "Android"), ("ios", "iPhone"), ("mac", "Mac"), ("linux", "Linux"))


def wichtigstes(version: str) -> str:
    try:
        with open(os.path.join(ORDNER or ".", WICHTIGSTES, f"{version}.md"), encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def lesbar(text: str) -> str:
    """Ein Commit-Text ohne Kürzel, groß begonnen; „<“ außerhalb von Code bleibt Text."""
    teile = KUERZEL.sub("", text).strip().split("`")
    teile[::2] = [t.replace("&", "&amp;").replace("<", "&lt;") for t in teile[::2]]
    t = "`".join(teile)
    return t[:1].upper() + t[1:]


def verlauf() -> list[dict]:
    """Alle veröffentlichten Versionen, neueste zuerst, aus Tags und Commits."""
    ergebnis, davor = [], None
    for v, tag in versionen("v", []):
        am_selben = git("tag", "--points-at", f"{tag}^{{commit}}").split()
        neu = commits(f"{davor}..{tag}") if davor else []
        artefakte = {}
        for s in ARTEFAKTE:
            bis_hier = versionen(f"{s}-v", [tag])
            if not bis_hier:
                continue
            eigene = [c for c in neu if c.teile and any(betrifft(s, d) for d in c.dateien)]
            artefakte[s] = {
                "version": str(bis_hier[-1][0]),
                "neue_version": bis_hier[-1][1] in am_selben,
                "neu": [lesbar(c.beschreibung) for c in eigene if c.teile["typ"] == "feat"],
                "behoben": [lesbar(c.beschreibung) for c in eigene if c.teile["typ"] in ("fix", "perf")],
            }
        ergebnis.append({"version": str(v), "stabil": v.stabil, "erste": davor is None, "artefakte": artefakte,
                         "datum": git("log", "-1", "--format=%cs", f"{tag}^{{commit}}").strip(),
                         "wichtigstes": wichtigstes(str(v))})
        davor = tag
    return ergebnis[::-1]


def website(eintraege: list[dict], repo_url: str) -> str:
    """Die Einträge als Markdown: je Version eine Marke und je Plattform ein Reiter."""
    z = []
    for e in eintraege:
        jahr, monat, tag = e["datum"].split("-")
        # Die Marke ist eine farbige Pille (docs/gestaltung/stundenplan.css), lesbar auch ohne Farbe.
        marke = ('<span class="sw-marke">Stabil</span>' if e["stabil"] else
                 '<span class="sw-marke sw-marke--beta">Beta</span> Vorabversion zum Ausprobieren ·')
        z += [f"## Version {e['version']} {{ #v{e['version'].replace('.', '-')} }}", "",
              f"{marke} {tag}.{monat}.{jahr} · [Herunterladen]({repo_url}/releases/tag/v{e['version']})", ""]
        if e["wichtigstes"]:
            z += ["**Das Wichtigste**", "", e["wichtigstes"], ""]
        for s, titel in REITER:
            a = e["artefakte"].get(s)
            if not a:
                continue
            z += [f'=== "{titel}"', ""]
            if e["erste"]:
                z += [f"    Version {a['version']}, die erste.", ""]
            elif not a["neue_version"]:
                z += [f"    Keine Änderung. Es bleibt Version {a['version']}.", ""]
            else:
                z += [f"    Version {a['version']}", ""]
                for kopf, punkte in (("Neu", a["neu"]), ("Behoben", a["behoben"])):
                    if punkte:
                        z += [f"    **{kopf}:**", ""] + [f"    - {p}" for p in punkte] + [""]
                if not a["neu"] and not a["behoben"]:
                    z += ["    Nur technische Änderungen.", ""]
    return "\n".join(z)


def zusammenfassung(plan: dict, titel: str) -> str:
    r = plan["release"]
    if not r["neu"]:
        return f"## {titel}\n\nKein Artefakt geändert – kein Release.\n"
    return (f"## {titel}\n\nRelease **v{r['neu']}** (vorher {r['alt'] or '–'}): "
            f"{STUFE_TEXT[r['stufe']]}\n\n{tabelle(plan)}\n")


def ausgeben(pfad_var: str, inhalt: str):
    pfad = os.environ.get(pfad_var)
    if pfad:
        with open(pfad, "a", encoding="utf-8") as f:
            f.write(inhalt)


def android_code(v: Version) -> int:
    """versionCode = (X·10 000 + Y·100 + Z)·100 + N bei X.Y.Z-beta.N, + 99 bei X.Y.Z (Y, Z ≤ 99, N ≤ 98)."""
    if v.y > 99 or v.z > 99 or (not v.stabil and v.n > 98):
        raise ValueError(f"Version {v} liegt außerhalb dessen, was der versionCode fasst (Y, Z ≤ 99, N ≤ 98)")
    return (v.x * 10000 + v.y * 100 + v.z) * 100 + (99 if v.stabil else v.n)


def windows_nummer(v: Version) -> str:
    """AssemblyVersion: X.Y.Z.0, bei Vorabversionen X.Y.Z.N."""
    return "%d.%d.%d.%d" % (*v.kern, 0 if v.stabil else v.n)


def msix_nummer(v: Version) -> str:
    """Version des MSIX für den Microsoft Store: vier Zahlen, die vierte gehört dem Store und bleibt 0, die erste ist nicht 0, jede ≤ 65535.
    X.Y.Z → X.Y.(Z·100+99).0, X.Y.Z-beta.N → X.Y.(Z·100+N).0: steigt mit jeder Windows-Version, Vorabversionen ordnen vor der stabilen
    (wie android_code). Z ≤ 654, N ≤ 98."""
    if v.x < 1 or v.x > 65535 or v.y > 65535:
        raise ValueError(f"Version {v}: X liegt nicht zwischen 1 und 65535 oder Y über 65535 (Store-Versionsnummer)")
    if not v.stabil and v.n > 98:
        raise ValueError(f"Version {v}: N über 98 passt nicht in die Store-Versionsnummer")
    dritte = v.z * 100 + (99 if v.stabil else v.n)
    if dritte > 65535:
        raise ValueError(f"Version {v}: Z über 654 passt nicht in die Store-Versionsnummer")
    return f"{v.x}.{v.y}.{dritte}.0"


def artefakt_werte(plattform: str, version: str, lauf: str) -> dict[str, str]:
    """Was der Bau eines Artefakts aus der Version braucht. Ohne Version (Pull Request, Merge auf main)
    ist es ein Entwicklungsstand 0.0.0-dev.<Laufnummer>."""
    v = Version.lesen(version) if version else None
    if version and not v:
        raise ValueError(f"Ungültige Version „{version}“")
    name = str(v) if v else f"0.0.0-dev.{lauf}"
    if plattform == "android":
        return {"VERSION": name, "VERSION_CODE": str(android_code(v)) if v else lauf}
    if plattform == "windows":
        # Entwicklungsstände behalten die Nummer im Quelltext (die Info zeigte sonst „0.0.0-beta.N“).
        return {"VERSION": name, "ASSEMBLY_VERSION": windows_nummer(v) if v else ""}
    raise ValueError(f"Unbekanntes Artefakt „{plattform}“")


def befehl_artefakt(args) -> int:
    try:
        werte = artefakt_werte(args.plattform, args.version, args.lauf)
    except ValueError as e:
        print(f"::error title=Version::{e}" if args.github else str(e))
        return 1
    text = "".join(f"{k}={v}\n" for k, v in werte.items())
    print(text, end="")
    pfad = os.environ.get("GITHUB_ENV") if args.github else None
    if pfad:   # newline="": unter Windows kein \r\n, das die Werte verfälschte
        with open(pfad, "a", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return 0


def befehl_msix(args) -> int:
    v = Version.lesen(args.version)
    try:
        if not v:
            raise ValueError(f"Ungültige Version „{args.version}“")
        print(msix_nummer(v))
    except ValueError as e:
        print(f"::error title=Version::{e}" if args.github else str(e))
        return 1
    return 0


def befehl_plan(args) -> int:
    plan = planen(args.bis, args.nur_bis)
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    if args.notizen and plan["release"]["neu"]:
        with open(args.notizen, "w", encoding="utf-8") as f:
            f.write(notizen(plan, os.environ.get("GITHUB_REPOSITORY")))
    if args.github:
        r = plan["release"]
        zeilen = [f"release={'true' if r['neu'] else 'false'}", f"version={r['neu'] or ''}"]
        tags = []
        for s, a in plan["artefakte"].items():
            zeilen.append(f"{s}={a['neu'] or ''}")
            if a["tag"]:
                tags.append(f"{s}-v{a['neu']}")
        if r["neu"]:
            tags.append(f"v{r['neu']}")
        # Für das Store-Paket: die Store-Nummer der Windows-Version und ob Windows in diesem Release eine neue Version hat
        # (der Store lehnt eine Version ab, die er schon hat). Gibt es die Windows-Version nicht (oder sprengt sie die Nummer), bleibt die Nummer leer.
        win = Version.lesen(plan["artefakte"]["windows"]["neu"] or "")
        try:
            zeilen.append(f"windows_msix={msix_nummer(win) if win else ''}")
        except ValueError as e:
            print(f"::warning title=Store-Version::{e}")
            zeilen.append("windows_msix=")
        # … und die der bisherigen Windows-Version (der Trockenlauf baut damit das Paket für die erste Einreichung von Hand: die Nummer des nächsten Releases bleibt frei)
        alt = Version.lesen(plan["artefakte"]["windows"]["alt"] or "")
        try:
            zeilen.append(f"windows_msix_alt={msix_nummer(alt) if alt else ''}")
        except ValueError:
            zeilen.append("windows_msix_alt=")
        zeilen.append(f"windows_neu={'true' if plan['artefakte']['windows']['tag'] else 'false'}")
        zeilen.append("tags=" + " ".join(tags))
        ausgeben("GITHUB_OUTPUT", "\n".join(zeilen) + "\n")
        ausgeben("GITHUB_STEP_SUMMARY", zusammenfassung(plan, "Release-Plan"))
    return 0


def befehl_pruefen(args) -> int:
    fehler = []
    for c in commits(f"{args.basis}..{args.kopf}"):
        m = c.teile
        if not m:
            fehler.append(f"{c.sha[:7]} „{c.kopf}“: erwartet „typ(bereich): Text“, z. B. „fix(android): …“")
        elif m["typ"] not in TYPEN:
            fehler.append(f"{c.sha[:7]} „{c.kopf}“: unbekannter Typ „{m['typ']}“ (erlaubt: {', '.join(TYPEN)})")
    plan = planen(args.kopf if args.plan_bis is None else args.plan_bis)
    bericht = zusammenfassung(plan, "Nach dem Merge")
    if fehler:
        bericht += "\n### Commit-Nachrichten passen nicht zum Format\n\n" + "\n".join(f"- {f}" for f in fehler) + "\n"
    print(bericht)
    if args.github:
        ausgeben("GITHUB_STEP_SUMMARY", bericht)
        for f in fehler:
            print(f"::error title=Commit-Nachricht::{f}")
    return 1 if fehler else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="befehl", required=True)
    a = sub.add_parser("plan", help="Versionen für ein Release aus <bis> berechnen")
    a.add_argument("--bis", default="HEAD")
    a.add_argument("--nur-bis", action="store_true", help="nur Tags zählen, die <bis> enthält (Release-Lauf)")
    a.add_argument("--github", action="store_true", help="GITHUB_OUTPUT und Zusammenfassung schreiben")
    a.add_argument("--notizen", help="Release-Notizen in diese Datei schreiben")
    a.set_defaults(f=befehl_plan)
    b = sub.add_parser("pruefen", help="Commit-Nachrichten eines Pull Requests prüfen und Plan zeigen")
    b.add_argument("--basis", required=True, help="Stand von main, auf dem der PR aufsetzt")
    b.add_argument("--kopf", required=True, help="letzter Commit des PR")
    b.add_argument("--plan-bis", help="Stand für den Plan (z. B. der Merge-Stand des PR); Standard: --kopf")
    b.add_argument("--github", action="store_true")
    b.set_defaults(f=befehl_pruefen)
    c = sub.add_parser("artefakt", help="Versionsnummern für den Bau eines Artefakts (Android, Windows)")
    c.add_argument("plattform", choices=["android", "windows"])
    c.add_argument("--version", default="", help="Version aus dem Release-Plan; leer: Entwicklungsstand")
    c.add_argument("--lauf", default="0", help="Laufnummer des Workflows (Entwicklungsstand, versionCode)")
    c.add_argument("--github", action="store_true", help="auch in GITHUB_ENV schreiben")
    c.set_defaults(f=befehl_artefakt)
    m = sub.add_parser("msix", help="Versionsnummer des MSIX für den Microsoft Store zu einer Windows-Version")
    m.add_argument("version")
    m.add_argument("--github", action="store_true")
    m.set_defaults(f=befehl_msix)
    w = sub.add_parser("website", help="„Was ist neu“ als Markdown ausgeben")
    w.add_argument("--repo-url", default="https://github.com/tgd1975/stundenplan-widget")
    w.set_defaults(f=lambda args: print(website(verlauf(), args.repo_url)) or 0)
    args = p.parse_args(argv)
    return args.f(args)


if __name__ == "__main__":
    sys.exit(main())
