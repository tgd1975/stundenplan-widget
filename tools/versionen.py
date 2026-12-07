#!/usr/bin/env python3
"""Versionen der Artefakte (Android, Windows, Linux) und der Sammelversion aus Git berechnen.

Regeln (ausführlich in docs/entwicklung/releases.md):

- Ein Artefakt ist geändert, wenn ein Commit seit dem letzten Release eine Datei ändert, die in
  sein Paket eingeht (ARTEFAKTE). Jede solche Änderung hebt es mindestens um eine Patch-Stufe.
- Der Commit-Typ hebt die Stufe: „feat“ → Minor, „!“ nach Typ/Bereich oder „BREAKING CHANGE:“
  im Text → Major. Pro Artefakt zählt die höchste Stufe aller Commits.
- Sammelversion: Major, wenn ein Artefakt Major hat; sonst Minor, wenn eines Minor hat; sonst
  Patch. Ist kein Artefakt geändert, gibt es kein Release.
- Versionen stehen nur in Git-Tags: vX.Y.Z (Release), android-vX.Y.Z, windows-vX.Y.Z,
  linux-vX.Y.Z (Artefakte).

Aufrufe:
  python3 tools/versionen.py plan [--bis REF] [--github] [--notizen DATEI]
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
        "pfade": ["android/"],
        "ausser": ["android/app/src/test/", "android/app/src/androidTest/", "android/README.md",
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
        "ausser": ["linux/test_stundenplan.py"],
    },
}

# Erste stabile Version: gilt, solange es noch kein Release vX.Y.Z gibt.
STARTVERSION = (2, 0, 0)

TYPEN = ("feat", "fix", "perf", "refactor", "build", "revert", "style", "chore", "test", "docs", "ci")
KOPF = re.compile(r"^(?P<typ>[a-z]+)(?:\((?P<bereich>[a-z0-9,-]+)\))?(?P<bruch>!)?: (?P<text>\S.*)$")
STABIL = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")

STUFEN = {None: 0, "patch": 1, "minor": 2, "major": 3}
STUFE_TEXT = {"major": "Major (inkompatibel)", "minor": "Minor (neue Funktion)",
              "patch": "Patch (Korrektur)", None: "unverändert", "start": "erste stabile Version"}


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


@dataclass
class Artefakt:
    schluessel: str
    alt: tuple[int, int, int] | None
    stufe: str | None = None
    commits: list[Commit] = field(default_factory=list)
    neu: tuple[int, int, int] | None = None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def text(v) -> str:
    return "%d.%d.%d" % v if v else "–"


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


def neueste_version(praefix: str, bis: str, auch_vorab: bool = False):
    """Höchster Tag <praefix>X.Y.Z, der von <bis> aus erreichbar ist → (Version, Tag)."""
    beste = None
    for tag in git("tag", "--list", praefix + "*", "--merged", bis).split():
        rest = tag[len(praefix):]
        m = STABIL.match(rest)
        if m:
            v = tuple(int(g) for g in m.groups())
            if beste is None or v > beste[0]:
                beste = (v, tag)
        elif auch_vorab and re.match(r"^\d+\.\d+\.\d+-", rest):
            v = tuple(int(g) for g in rest.split("-")[0].split("."))
            if beste is None or v > beste[0]:
                beste = (v, tag)
    return beste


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


def planen(bis: str = "HEAD") -> dict:
    release = neueste_version("v", bis)
    start = release is None
    if start:
        # Noch kein stabiles Release: Bereich ab der letzten Vorabversion (falls vorhanden).
        vorab = neueste_version("v", bis, auch_vorab=True)
        bereich = f"{vorab[1]}..{bis}" if vorab else bis
    else:
        bereich = f"{release[1]}..{bis}"
    liste = commits(bereich)

    artefakte = {}
    for s in ARTEFAKTE:
        alt = neueste_version(f"{s}-v", bis)
        a = Artefakt(s, alt[0] if alt else None)
        for c in liste:
            if any(betrifft(s, d) for d in c.dateien):
                a.commits.append(c)
                if STUFEN[c.stufe] > STUFEN[a.stufe]:
                    a.stufe = c.stufe
        artefakte[s] = a

    geaendert = any(a.stufe for a in artefakte.values())
    if not geaendert:
        stufe, neu = None, None
    elif start:
        stufe, neu = "start", STARTVERSION
        for a in artefakte.values():
            a.neu = STARTVERSION
    else:
        stufe = max((a.stufe for a in artefakte.values()), key=lambda st: STUFEN[st])
        neu = heben(release[0], stufe)
        for a in artefakte.values():
            a.neu = heben(a.alt or STARTVERSION, a.stufe)

    return {
        "bis": git("rev-parse", bis).strip(),
        "bereich": bereich,
        "release": {"alt": text(release[0]) if release else None, "neu": text(neu) if neu else None,
                    "stufe": stufe, "tag_alt": release[1] if release else None},
        "artefakte": {
            s: {"name": ARTEFAKTE[s]["name"], "alt": text(a.alt) if a.alt else None,
                "neu": text(a.neu) if a.neu else None,
                "stufe": a.stufe if not start else ("start" if geaendert else None),
                "geaendert": a.stufe is not None,
                "commits": [{"sha": c.sha[:7], "stufe": c.stufe, "typ": c.teile["typ"] if c.teile else None,
                             "text": c.beschreibung} for c in a.commits]}
            for s, a in artefakte.items()
        },
    }


def tabelle(plan: dict) -> str:
    z = ["| Artefakt | Version | Vorher | Stufe |", "|---|---|---|---|"]
    for a in plan["artefakte"].values():
        neu = a["neu"] or a["alt"] or "–"
        z.append(f"| {a['name']} | **{neu}** | {a['alt'] or '–'} | {STUFE_TEXT[a['stufe']]} |")
    return "\n".join(z)


def notizen(plan: dict, repo: str | None) -> str:
    r = plan["release"]
    z = [f"Sammelversion **{r['neu']}** – {STUFE_TEXT[r['stufe']]}.", "", tabelle(plan), ""]
    gruppen = (("Inkompatibel", "major"), ("Neu", "minor"), ("Behoben und geändert", "patch"))
    for a in plan["artefakte"].values():
        if not a["geaendert"]:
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


def befehl_plan(args) -> int:
    plan = planen(args.bis)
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
            if a["geaendert"] or r["stufe"] == "start":
                tags.append(f"{s}-v{a['neu']}")
        if r["neu"]:
            tags.append(f"v{r['neu']}")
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
    a.add_argument("--github", action="store_true", help="GITHUB_OUTPUT und Zusammenfassung schreiben")
    a.add_argument("--notizen", help="Release-Notizen in diese Datei schreiben")
    a.set_defaults(f=befehl_plan)
    b = sub.add_parser("pruefen", help="Commit-Nachrichten eines Pull Requests prüfen und Plan zeigen")
    b.add_argument("--basis", required=True, help="Stand von main, auf dem der PR aufsetzt")
    b.add_argument("--kopf", required=True, help="letzter Commit des PR")
    b.add_argument("--plan-bis", help="Stand für den Plan (z. B. der Merge-Stand des PR); Standard: --kopf")
    b.add_argument("--github", action="store_true")
    b.set_defaults(f=befehl_pruefen)
    args = p.parse_args(argv)
    return args.f(args)


if __name__ == "__main__":
    sys.exit(main())
