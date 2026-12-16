#!/usr/bin/env python3
"""Abdeckung lesen, zusammenfassen und als Pflicht prüfen (GU-3, konzepte/erledigt/abdeckung.md).

Zwei Schritte, beide in der CI (.github/workflows/ci.yml):

  einlesen   Der Bericht eines Werkzeugs (coverage.py, Kover/JaCoCo, llvm-cov/lcov, coverlet/Cobertura) wird in eine
             kleine, für alle Plattformen gleiche JSON-Datei übersetzt: je Quelldatei die gedeckten und die offenen
             Zeilen. Läuft im Job der Plattform; die Datei geht als Artefakt an den Job „Abdeckung“.
  auswerten  Der Job „Abdeckung“ fasst alle Plattformen zusammen, schreibt die Zahlen je Modul in den Job-Bericht und
             prüft im Pull Request auf main die Pflicht (GUE-4):
               Ratsche      – die Abdeckung eines Moduls (einer Quelldatei) sinkt gegenüber main nicht;
               Neuer Code   – mindestens 90 % der neuen und geänderten Zeilen (je Plattform) sind gedeckt;
               Vollständig  – jede Quelldatei ist gemessen oder steht mit Grund in tools/ci/abdeckung.json
                              (keine stillen Ausschlüsse, auch nicht durch Marken im Quelltext, die Code aus der Messung nehmen).
             Der Vergleichswert ist die Datei „abdeckung-zahlen.json“ des letzten Laufs auf main (Artefakt, nicht im
             Repository: dort würde jeder Pull Request sie ändern und mit jedem anderen in Konflikt geraten). Fehlt sie
             oder die Plattform darin, wird nicht verglichen – das blockiert nie.
  tabelle    Die Zahlen als Markdown-Tabelle „Modul – Abdeckung“ (für konzepte/erledigt/abdeckung.md).

Aufruf: siehe `abdeckung.py <Befehl> --help`. Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

KONFIG = Path(__file__).with_name("abdeckung.json")
# Wo im Pfad einer Datei das Repository beginnt (Berichte nennen absolute Pfade: /repo/…, D:\a\…\windows\src\…).
WURZELN = ("linux", "tools", "android", "ios", "mac", "windows")
# Zeichen im Quelltext, die Code stillschweigend aus der Messung nehmen würden (Grundsatz 4: keine stillen Ausschlüsse).
# Die Marken sind zerlegt geschrieben, damit diese Datei sich nicht selbst meldet.
STILLE_AUSSCHLUESSE = re.compile(
    r"pragma:" r"\s*no\s*(cover|branch)|Exclude" r"FromCodeCoverage|LCOV" r"_EXCL|@Exclude" r"FromCoverage|Kover" r"Ignore|\bcoverage:" r"\s*ignore")


# ---------------------------------------------------------------- Konfiguration

def konfig_laden(pfad: Path = KONFIG) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def glob_regex(muster: str) -> re.Pattern:
    """`*` ohne Schrägstrich, `**/` beliebig viele Verzeichnisse (auch keines), `**` am Ende alles."""
    out, i = "", 0
    while i < len(muster):
        if muster.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif muster.startswith("**", i):
            out += ".*"
            i += 2
        elif muster[i] == "*":
            out += "[^/]*"
            i += 1
        elif muster[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(muster[i])
            i += 1
    return re.compile(out + r"\Z")


def passt(datei: str, muster: list[str]) -> bool:
    return any(glob_regex(m).match(datei) for m in muster)


def quelldateien(konfig: dict, alle: list[str]) -> dict[str, list[str]]:
    """Je Plattform die Quelldateien, die gemessen werden sollen (aus `git ls-files`)."""
    return {p: sorted(d for d in alle if passt(d, c["quellen"]) and not passt(d, c.get("ohne", [])))
            for p, c in konfig["plattformen"].items()}


def pruefe_konfig(konfig: dict, quellen: dict[str, list[str]]) -> list[str]:
    """Fehler in der Ausnahmeliste selbst: Grund fehlt, Plattform unbekannt, Muster trifft nichts."""
    fehler = []
    for liste in ("ausnahmen", "senkungen"):
        for e in konfig.get(liste, []):
            plattform = e.get("plattform")
            if plattform not in konfig["plattformen"]:
                fehler.append(f"{liste}: unbekannte Plattform {plattform!r}")
                continue
            if len(str(e.get("grund", "")).strip()) < 15:
                fehler.append(f"{liste} {plattform} {e.get('dateien')}: ohne Grund (mindestens ein ganzer Satz)")
            for muster in e.get("dateien", []):
                if not any(glob_regex(muster).match(d) for d in quellen[plattform]):
                    fehler.append(f"{liste} {plattform}: „{muster}“ trifft keine Quelldatei (Eintrag veraltet?)")
    for plattform, dateien in konfig.get("sicherheit", {}).items():
        if plattform not in konfig["plattformen"]:
            fehler.append(f"sicherheit: unbekannte Plattform {plattform!r}")
            continue
        for datei in dateien:
            if datei not in quellen[plattform]:
                fehler.append(f"sicherheit {plattform}: „{datei}“ ist keine Quelldatei (Eintrag veraltet?)")
            elif ist_ausgenommen(datei, ausgenommen(konfig, plattform)):
                fehler.append(f"sicherheit {plattform}: „{datei}“ steht auch in der Ausnahmeliste – Sicherheitsrelevantes wird gemessen")
    return fehler


def ausgenommen(konfig: dict, plattform: str) -> list[dict]:
    """Die Einträge der Ausnahmeliste für die Plattform."""
    return [e for e in konfig.get("ausnahmen", []) if e["plattform"] == plattform]


def ist_ausgenommen(datei: str, eintraege: list[dict]) -> bool:
    return any(passt(datei, e["dateien"]) for e in eintraege)


# ---------------------------------------------------------------- Berichte lesen

def repo_pfad(pfad: str) -> str | None:
    """Pfad aus einem Bericht → Pfad im Repository (`linux/untis.py`), None bei fremden Pfaden."""
    p = pfad.replace("\\", "/")
    if re.match(r"^(?:[A-Za-z]:)?/", p):   # absolut: ab dem ersten Wurzelordner hinter dem Arbeitsordner
        for m in re.finditer(r"/(" + "|".join(WURZELN) + r")/", p):
            return p[m.start() + 1:]
        return None
    return p[2:] if p.startswith("./") else p


def _fuellen(ziel: dict[str, dict[int, bool]], datei: str | None, zeile: int, gedeckt: bool) -> None:
    if datei is None:
        return
    z = ziel.setdefault(datei, {})
    z[zeile] = z.get(zeile, False) or gedeckt


def lies_coverage_json(pfad: Path) -> dict[str, dict[int, bool]]:
    """coverage.py (`coverage json`): executed_lines und missing_lines je Datei."""
    ziel: dict[str, dict[int, bool]] = {}
    for datei, d in json.loads(pfad.read_text(encoding="utf-8"))["files"].items():
        for z in d["executed_lines"]:
            _fuellen(ziel, repo_pfad(datei), z, True)
        for z in d["missing_lines"]:
            _fuellen(ziel, repo_pfad(datei), z, False)
    return ziel


def lies_jacoco(pfad: Path, dateien: list[str]) -> dict[str, dict[int, bool]]:
    """Kover (JaCoCo-XML): Paket und Dateiname → Datei im Repository (`dateien` = git ls-files)."""
    ziel: dict[str, dict[int, bool]] = {}
    for paket in ET.parse(pfad).getroot().iter("package"):
        for sf in paket.findall("sourcefile"):
            ende = f"/{paket.get('name')}/{sf.get('name')}"
            treffer = [d for d in dateien if ("/" + d).endswith(ende) and "/src/main/" in d]
            if len(treffer) != 1:
                raise SystemExit(f"{pfad}: {ende[1:]} ist im Repository nicht eindeutig zu finden ({treffer})")
            for line in sf.findall("line"):
                _fuellen(ziel, treffer[0], int(line.get("nr")), int(line.get("ci")) > 0)
    return ziel


def lies_lcov(pfad: Path) -> dict[str, dict[int, bool]]:
    """llvm-cov export -format=lcov: SF: Datei, DA: Zeile,Anzahl."""
    ziel: dict[str, dict[int, bool]] = {}
    datei = None
    for zeile in pfad.read_text(encoding="utf-8", errors="replace").splitlines():
        if zeile.startswith("SF:"):
            datei = repo_pfad(zeile[3:].strip())
        elif zeile.startswith("DA:"):
            nr, anzahl = zeile[3:].split(",")[:2]
            _fuellen(ziel, datei, int(nr), int(float(anzahl)) > 0)
        elif zeile == "end_of_record":
            datei = None
    return ziel


def lies_cobertura(pfad: Path) -> dict[str, dict[int, bool]]:
    """coverlet (Cobertura): der Dateiname gilt relativ zu <source>."""
    ziel: dict[str, dict[int, bool]] = {}
    wurzel = ET.parse(pfad).getroot()
    quellen = [(s.text or "").strip() for s in wurzel.iter("source")] or [""]
    for klasse in wurzel.iter("class"):
        name = klasse.get("filename", "").replace("\\", "/")
        if re.match(r"^(?:[A-Za-z]:)?/", name):
            kandidaten = [name]
        else:
            kandidaten = [q.replace("\\", "/").rstrip("/") + "/" + name for q in quellen]
        datei = next((r for r in map(repo_pfad, kandidaten) if r), None)
        for line in klasse.iter("line"):
            _fuellen(ziel, datei, int(line.get("number")), int(line.get("hits")) > 0)
    return ziel


def einlesen(plattform: str, format_: str, berichte: list[Path], konfig: dict, alle: list[str]) -> dict:
    ziel: dict[str, dict[int, bool]] = {}
    for b in berichte:
        if format_ == "coverage-json":
            teil = lies_coverage_json(b)
        elif format_ == "jacoco":
            teil = lies_jacoco(b, alle)
        elif format_ == "lcov":
            teil = lies_lcov(b)
        elif format_ == "cobertura":
            teil = lies_cobertura(b)
        else:
            raise SystemExit(f"unbekanntes Format {format_}")
        for datei, zeilen in teil.items():
            for z, g in zeilen.items():
                _fuellen(ziel, datei, z, g)
    sollen = set(quelldateien(konfig, alle)[plattform])
    dateien = {}
    for datei, zeilen in sorted(ziel.items()):
        if datei in sollen and zeilen:
            dateien[datei] = {"gedeckt": sorted(z for z, g in zeilen.items() if g),
                              "offen": sorted(z for z, g in zeilen.items() if not g)}
    return {"version": 1, "plattform": plattform, "dateien": dateien}


# ---------------------------------------------------------------- Auswerten

def zahlen(bericht: dict) -> dict[str, dict[str, int]]:
    """Je Datei {gedeckt, gesamt} (ohne die Zeilen; das ist auch der Vergleichswert von main)."""
    return {d: {"gedeckt": len(v["gedeckt"]), "gesamt": len(v["gedeckt"]) + len(v["offen"])}
            for d, v in bericht["dateien"].items()}


def prozent(gedeckt: int, gesamt: int) -> float:
    return 100.0 * gedeckt / gesamt if gesamt else 100.0


def pz(wert: float) -> str:
    """Prozent mit Komma für die Ausgabe: 94,3 %."""
    return f"{wert:.1f}".replace(".", ",") + " %"


def neue_zeilen(basis: str, kopf: str) -> dict[str, set[int]]:
    """Die in `kopf` neuen oder geänderten Zeilen je Datei (git diff, ohne Verschiebungen)."""
    roh = subprocess.run(["git", "diff", "-U0", "--no-renames", "--no-color", basis, kopf],
                         check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return neue_zeilen_aus_diff(roh)


def neue_zeilen_aus_diff(diff: str) -> dict[str, set[int]]:
    ergebnis: dict[str, set[int]] = {}
    datei = None
    for zeile in diff.splitlines():
        if zeile.startswith("+++ "):
            datei = None if zeile.endswith("/dev/null") else zeile[6:] if zeile.startswith("+++ b/") else zeile[4:]
        elif zeile.startswith("@@") and datei:
            m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", zeile)
            if m:
                start, anzahl = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
                ergebnis.setdefault(datei, set()).update(range(start, start + anzahl))
    return ergebnis


def stille_ausschluesse(quellen: dict[str, list[str]], wurzel: Path) -> list[str]:
    funde = []
    for dateien in quellen.values():
        for d in dateien:
            try:
                text = (wurzel / d).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for nr, zeile in enumerate(text.splitlines(), 1):
                if STILLE_AUSSCHLUESSE.search(zeile):
                    funde.append(f"{d}:{nr}")
    return funde


def auswerten(berichte: dict[str, dict], erwartet: list[str], basis: dict | None, neu: dict[str, set[int]] | None,
              konfig: dict, quellen: dict[str, list[str]], stille: list[str], pflicht: bool) -> dict:
    """Rechnet alles aus. `pflicht`: Ratsche und Neuer Code gelten (Pull Request auf main)."""
    fehler: list[str] = pruefe_konfig(konfig, quellen)
    fehler += [f"{f}: Ausschluss aus der Messung im Quelltext – stattdessen in tools/ci/abdeckung.json mit Grund" for f in stille]
    grenze = konfig["pflicht"]["neuer_code_prozent"]
    toleranz = konfig["pflicht"]["toleranz_prozentpunkte"]
    ergebnis = {"plattformen": {}, "fehler": fehler, "hinweise": []}
    for plattform in erwartet:
        if plattform not in berichte:
            fehler.append(f"{plattform}: Der Job lief durch, aber es gibt keinen Bericht (Messung kaputt?)")
    for plattform, bericht in berichte.items():
        if plattform not in konfig["plattformen"]:
            fehler.append(f"{plattform}: unbekannte Plattform im Bericht")
            continue
        ausn = ausgenommen(konfig, plattform)
        senk = {m for e in konfig.get("senkungen", []) if e["plattform"] == plattform for m in e["dateien"]}
        gemessen = {d: z for d, z in bericht["dateien"].items() if not ist_ausgenommen(d, ausn)}
        zahl = zahlen({"dateien": gemessen})
        # Vollständig: jede Quelldatei gemessen oder ausgenommen
        fehlt = [d for d in quellen[plattform] if d not in bericht["dateien"] and not ist_ausgenommen(d, ausn)]
        fehler += [f"{d}: nicht gemessen und nicht in der Ausnahmeliste (tools/ci/abdeckung.json, mit Grund)" for d in fehlt]
        zeilen_ausgenommen = []
        for e in ausn:
            dateien = [d for d in quellen[plattform] if passt(d, e["dateien"])]
            n = sum(len(v["gedeckt"]) + len(v["offen"]) for d, v in bericht["dateien"].items() if d in dateien)
            zeilen_ausgenommen.append({"dateien": dateien, "zeilen": n, "grund": e["grund"]})
        alt = (basis or {}).get("plattformen", {}).get(plattform)
        if basis is not None and not alt:
            ergebnis["hinweise"].append(f"Im Vergleichswert von main fehlt die Plattform {plattform}: ihre Ratsche entfällt in diesem Lauf.")
        module = {}
        for datei, z in sorted(zahl.items()):
            eintrag = {"gedeckt": z["gedeckt"], "gesamt": z["gesamt"], "prozent": prozent(z["gedeckt"], z["gesamt"])}
            if alt and datei in alt:
                a = alt[datei]
                eintrag["basis"] = prozent(a["gedeckt"], a["gesamt"])
                if (pflicht and datei not in senk and eintrag["prozent"] < eintrag["basis"] - toleranz):
                    fehler.append(f"Ratsche {plattform}: {datei} sinkt von {pz(eintrag['basis'])} auf {pz(eintrag['prozent'])} "
                                  f"({a['gedeckt']}/{a['gesamt']} → {z['gedeckt']}/{z['gesamt']} Zeilen)")
            module[datei] = eintrag
        # Sicherheitsrelevantes (TCS-2): jede ausführbare Zeile von Tests erreicht, auch ohne Vergleichswert
        for datei in konfig.get("sicherheit", {}).get(plattform, []):
            if pflicht and datei in module and module[datei]["prozent"] < 100:
                m = module[datei]
                fehler.append(f"Sicherheit {plattform}: {datei} ist nur zu {pz(m['prozent'])} gedeckt "
                              f"({m['gedeckt']}/{m['gesamt']} Zeilen), verlangt sind 100 %")
        gedeckt = sum(z["gedeckt"] for z in zahl.values())
        gesamt = sum(z["gesamt"] for z in zahl.values())
        info = {"gedeckt": gedeckt, "gesamt": gesamt, "prozent": prozent(gedeckt, gesamt), "module": module,
                "ausnahmen": zeilen_ausgenommen, "verglichen": bool(alt)}
        if alt:
            ag = sum(z["gedeckt"] for d, z in alt.items() if d in zahl)
            at = sum(z["gesamt"] for d, z in alt.items() if d in zahl)
            info["basis"] = prozent(ag, at)
        if neu is not None:
            n_ges = n_ged = 0
            offen: dict[str, list[int]] = {}
            for datei, zeilen in neu.items():
                if datei not in gemessen:
                    continue
                v = gemessen[datei]
                gedeckt_z, offen_z = set(v["gedeckt"]), set(v["offen"])
                n_ged += len(zeilen & gedeckt_z)
                n_ges += len(zeilen & (gedeckt_z | offen_z))
                if zeilen & offen_z:
                    offen[datei] = sorted(zeilen & offen_z)
            info["neu"] = {"gedeckt": n_ged, "gesamt": n_ges, "prozent": prozent(n_ged, n_ges), "offen": offen}
            if pflicht and n_ges and prozent(n_ged, n_ges) < grenze:
                fehler.append(f"Neuer Code {plattform}: {pz(prozent(n_ged, n_ges))} ({n_ged} von {n_ges} neuen oder geänderten "
                              f"Zeilen gedeckt), verlangt sind {grenze} %")
        ergebnis["plattformen"][plattform] = info
    if pflicht and basis is None:
        ergebnis["hinweise"].append("Kein Vergleichswert von main gefunden (erster Lauf oder Artefakt abgelaufen): "
                                    "die Ratsche wird übersprungen, der neue Code wird trotzdem geprüft.")
    return ergebnis


def zusammenfassung(ergebnis: dict, konfig: dict, pflicht: bool, neu_gerechnet: bool) -> str:
    z = ["## Abdeckung", ""]
    if ergebnis["fehler"]:
        z += ["**Nicht bestanden:**", ""] + [f"- {f}" for f in ergebnis["fehler"]] + [""]
    elif pflicht:
        z += ["Pflicht erfüllt (Ratsche, 90 % für neuen Code, 100 % für Sicherheitsrelevantes, jede Quelldatei gemessen oder mit Grund ausgenommen).", ""]
    else:
        z += ["Nur Zahlen, keine Prüfung (die Pflicht gilt im Pull Request auf main).", ""]
    z += [f"- {h}" for h in ergebnis["hinweise"]] + ([""] if ergebnis["hinweise"] else [])
    z += ["| Plattform | Zeilen gedeckt | Abdeckung | main | neuer Code |", "|---|---:|---:|---:|---:|"]
    for p, i in ergebnis["plattformen"].items():
        neu = i.get("neu")
        neu_text = (f"{pz(neu['prozent'])} ({neu['gedeckt']}/{neu['gesamt']})" if neu and neu["gesamt"]
                    else ("keine neuen Zeilen" if neu_gerechnet else "–"))
        z.append(f"| {konfig['plattformen'][p]['name']} | {i['gedeckt']} / {i['gesamt']} | {pz(i['prozent'])} | "
                 f"{pz(i['basis']) if 'basis' in i else '–'} | {neu_text} |")
    for p, i in ergebnis["plattformen"].items():
        z += ["", f"<details><summary>{konfig['plattformen'][p]['name']}: Abdeckung je Modul</summary>", "",
              "| Modul | Zeilen | Abdeckung | main |", "|---|---:|---:|---:|"]
        for datei, m in i["module"].items():
            z.append(f"| `{datei}` | {m['gedeckt']} / {m['gesamt']} | {pz(m['prozent'])} | "
                     f"{pz(m['basis']) if 'basis' in m else '–'} |")
        if i["ausnahmen"]:
            z += ["", "Ausgenommen (die Liste steht mit allen Gründen in `tools/ci/abdeckung.json`):", "",
                  "| Dateien | Zeilen | Grund |", "|---|---:|---|"]
            for a in i["ausnahmen"]:
                namen = [d.rsplit("/", 1)[-1] for d in a["dateien"]]
                z.append(f"| {len(namen)} Dateien: {', '.join('`%s`' % n for n in namen[:4])}{' …' if len(namen) > 4 else ''} | {a['zeilen']} | {a['grund']} |")
        neu = i.get("neu")
        if neu and neu["offen"]:
            z += ["", "Neue oder geänderte Zeilen ohne Test:", ""]
            z += [f"- `{d}`: {', '.join(map(str, zl[:40]))}{' …' if len(zl) > 40 else ''}" for d, zl in neu["offen"].items()]
        z += ["", "</details>"]
    return "\n".join(z) + "\n"


def tabelle(zahlen_json: dict, konfig: dict) -> str:
    """Markdown „Modul – Abdeckung“ aus der Datei abdeckung-zahlen.json."""
    z = ["| Plattform | Modul | Zeilen | Abdeckung |", "|---|---|---:|---:|"]
    for p, dateien in zahlen_json["plattformen"].items():
        name = konfig["plattformen"][p]["name"]
        gedeckt = sum(v["gedeckt"] for v in dateien.values())
        gesamt = sum(v["gesamt"] for v in dateien.values())
        z.append(f"| **{name}** | **gesamt** | **{gesamt}** | **{pz(prozent(gedeckt, gesamt))}** |")
        for datei, v in sorted(dateien.items()):
            z.append(f"| {name} | `{datei}` | {v['gesamt']} | {pz(prozent(v['gedeckt'], v['gesamt']))} |")
    return "\n".join(z) + "\n"


# ---------------------------------------------------------------- Aufruf

def git_dateien() -> list[str]:
    roh = subprocess.run(["git", "ls-files", "-z"], check=True, capture_output=True).stdout
    return [d for d in roh.decode("utf-8", "replace").split("\0") if d]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="befehl", required=True)
    e = sub.add_parser("einlesen", help="Bericht eines Werkzeugs in die gemeinsame JSON-Form bringen")
    e.add_argument("--plattform", required=True)
    e.add_argument("--format", required=True, choices=["coverage-json", "jacoco", "lcov", "cobertura"])
    e.add_argument("--aus", required=True, type=Path)
    e.add_argument("berichte", nargs="+", type=Path)
    a = sub.add_parser("auswerten", help="Plattformen zusammenfassen und die Pflicht prüfen")
    a.add_argument("--berichte", required=True, type=Path, help="Ordner mit den Dateien <plattform>.json")
    a.add_argument("--erwartet", default="", help="Plattformen, deren Job gelaufen ist (Komma): ihr Bericht muss da sein")
    a.add_argument("--basis-zahlen", type=Path, help="abdeckung-zahlen.json von main (fehlt: keine Ratsche)")
    a.add_argument("--diff", nargs=2, metavar=("BASIS", "KOPF"), help="neue Zeilen = git diff BASIS KOPF")
    a.add_argument("--pflicht", action="store_true", help="Ratsche und Neuer Code lassen den Lauf scheitern")
    a.add_argument("--zahlen-aus", type=Path, help="Zahlen als JSON ablegen (Vergleichswert für spätere Läufe)")
    a.add_argument("--bericht-aus", type=Path, help="Markdown anhängen (GITHUB_STEP_SUMMARY); sonst Standardausgabe")
    t = sub.add_parser("tabelle", help="Markdown-Tabelle Modul – Abdeckung")
    t.add_argument("zahlen", type=Path)
    args = ap.parse_args(argv)
    konfig = konfig_laden()
    if args.befehl == "tabelle":
        print(tabelle(json.loads(args.zahlen.read_text(encoding="utf-8")), konfig), end="")
        return 0
    alle = git_dateien()
    if args.befehl == "einlesen":
        bericht = einlesen(args.plattform, args.format, args.berichte, konfig, alle)
        args.aus.parent.mkdir(parents=True, exist_ok=True)
        args.aus.write_text(json.dumps(bericht, separators=(",", ":")), encoding="utf-8")
        n = sum(len(v["gedeckt"]) + len(v["offen"]) for v in bericht["dateien"].values())
        print(f"{args.plattform}: {len(bericht['dateien'])} Dateien, {n} Zeilen -> {args.aus}")
        return 0
    berichte = {}
    for datei in sorted(args.berichte.glob("*.json")):
        b = json.loads(datei.read_text(encoding="utf-8"))
        if b.get("plattform"):
            berichte[b["plattform"]] = b
    basis = None
    if args.basis_zahlen and args.basis_zahlen.exists():
        basis = json.loads(args.basis_zahlen.read_text(encoding="utf-8"))
    neu = neue_zeilen(*args.diff) if args.diff else None
    quellen = quelldateien(konfig, alle)
    stille = stille_ausschluesse(quellen, Path.cwd())
    erg = auswerten(berichte, [p for p in args.erwartet.split(",") if p], basis, neu, konfig, quellen, stille, args.pflicht)
    text = zusammenfassung(erg, konfig, args.pflicht, neu is not None)
    if args.bericht_aus:
        with args.bericht_aus.open("a", encoding="utf-8") as f:
            f.write(text)
    else:
        print(text)
    if args.zahlen_aus:
        out = {"version": 1, "plattformen": {p: {d: {"gedeckt": m["gedeckt"], "gesamt": m["gesamt"]} for d, m in i["module"].items()}
                                              for p, i in erg["plattformen"].items()}}
        args.zahlen_aus.parent.mkdir(parents=True, exist_ok=True)
        args.zahlen_aus.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    for f in erg["fehler"]:
        print(f"::error title=Abdeckung::{f}")
    for p, i in erg["plattformen"].items():
        for datei, zeilen in (i.get("neu") or {}).get("offen", {}).items():
            if args.pflicht:
                print(f"::warning file={datei},line={zeilen[0]},title=Abdeckung::neue Zeilen ohne Test: {', '.join(map(str, zeilen[:20]))}")
    return 1 if erg["fehler"] else 0


if __name__ == "__main__":
    sys.exit(main())
