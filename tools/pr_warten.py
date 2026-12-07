#!/usr/bin/env python3
"""Auf die Prüfungen eines Pull Requests oder die Läufe nach einem Merge warten – für Monitor.

Jede Zeile auf stdout ist ein Ereignis: ein Job ändert seinen Stand, oder das Ende. Die letzte
Zeile beginnt mit „FERTIG“. So passt das Skript zu Monitor (ein Ereignis je Zeile) und ersetzt
Schleifen mit sleep.

  python3 tools/pr_warten.py pr 64                Pflichtprüfungen CI und Emulator
  python3 tools/pr_warten.py pr 70 --release      Pflichtprüfungen Release-CI und Release-Emulator
  python3 tools/pr_warten.py main f80fca1         Läufe auf main für diesen Commit (Apple-Jobs nach dem Merge)
  python3 tools/pr_warten.py pr 64 --einmal       nur den Stand zeigen, nicht warten

Rückgabe: 0 grün, 1 rot, 2 Fehler oder Zeit abgelaufen, 3 Pull Request geschlossen oder gemergt,
4 läuft noch (nur mit --einmal).

gh 2.46 kennt `gh pr checks --json` nicht; das Skript liest deshalb die Textausgabe
(Tab-getrennt: Name, Stand, Dauer, Link, Beschreibung).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

GRUEN = {"pass", "skipping", "success", "skipped", "neutral"}
ROT = {"fail", "cancel", "failure", "cancelled", "timed_out", "startup_failure", "action_required"}
PFLICHT = ["CI", "Emulator"]
PFLICHT_RELEASE = ["Release-CI", "Release-Emulator"]


def gh(*args: str) -> tuple[int, str]:
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def jetzt() -> str:
    return time.strftime("%H:%M")


def melden(text: str):
    print(f"{jetzt()} {text}", flush=True)


def checks_lesen(text: str) -> dict[str, tuple[str, str]]:
    """Textausgabe von `gh pr checks` → {Name: (Stand, Dauer)}. Ein Name kann in zwei Workflows
    vorkommen; dann zählt der schlechtere Stand."""
    rang = {"fail": 0, "cancel": 0, "pending": 1, "pass": 2, "skipping": 2}
    jobs: dict[str, tuple[str, str]] = {}
    for zeile in text.splitlines():
        teile = zeile.split("\t")
        if len(teile) < 2 or not teile[1]:
            continue
        name, stand = teile[0].strip(), teile[1].strip()
        dauer = teile[2].strip() if len(teile) > 2 else ""
        alt = jobs.get(name)
        if alt is None or rang.get(stand, 1) < rang.get(alt[0], 1):
            jobs[name] = (stand, dauer)
    return jobs


def urteil(jobs: dict[str, tuple[str, str]], pflicht: list[str]) -> str:
    """'gruen', 'rot' oder 'laeuft' für die Pflichtprüfungen."""
    if any(jobs.get(p, ("",))[0] in ROT for p in pflicht):
        return "rot"
    if all(jobs.get(p, ("",))[0] in GRUEN for p in pflicht):
        return "gruen"
    return "laeuft"


def rote_jobs(jobs: dict[str, tuple[str, str]]) -> list[str]:
    return sorted(n for n, (s, _) in jobs.items() if s in ROT)


def pr_zustand(nr: str) -> str:
    code, out = gh("pr", "view", nr, "--json", "state", "-q", ".state")
    return out if code == 0 else "?"


def warten_pr(nr: str, pflicht: list[str], alle: int, bis: float, einmal: bool) -> int:
    zustand = pr_zustand(nr)
    if zustand in ("MERGED", "CLOSED"):
        melden(f"FERTIG: Pull Request #{nr} ist {zustand.lower()}")
        return 3
    gesehen: dict[str, str] = {}
    runde = 0
    while True:
        code, out = gh("pr", "checks", nr)
        jobs = checks_lesen(out)
        if not jobs and code not in (0, 8):
            if "no checks" not in out:
                melden(f"Fehler bei gh pr checks {nr}: {out[:200]}")
        for name, (stand, dauer) in sorted(jobs.items()):
            if gesehen.get(name) != stand and (stand != "pending" or einmal or name in pflicht):
                melden(f"{name}: {stand}" + (f" ({dauer})" if dauer and dauer != "0" else ""))
            gesehen[name] = stand
        u = urteil(jobs, pflicht)
        if u == "gruen":
            melden(f"FERTIG grün: #{nr} – {', '.join(pflicht)} bestanden")
            return 0
        if u == "rot":
            melden(f"FERTIG rot: #{nr} – fehlgeschlagen: {', '.join(rote_jobs(jobs))}")
            return 1
        if einmal:
            offen = [n for n, (s, _) in jobs.items() if s == "pending"]
            melden(f"läuft noch: {', '.join(sorted(offen)) or 'Prüfungen noch nicht gestartet'}")
            return 4
        if time.time() > bis:
            melden(f"FERTIG Zeit abgelaufen: #{nr} – noch offen: "
                   + ", ".join(p for p in pflicht if jobs.get(p, ("",))[0] not in GRUEN))
            return 2
        runde += 1
        if runde % 10 == 0 and pr_zustand(nr) in ("MERGED", "CLOSED"):
            melden(f"FERTIG: Pull Request #{nr} wurde inzwischen geschlossen oder gemergt")
            return 3
        time.sleep(alle)


def commit_aufloesen(ref: str) -> str | None:
    r = subprocess.run(["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def warten_main(ref: str, alle: int, bis: float, einmal: bool) -> int:
    sha = commit_aufloesen(ref)
    if not sha:
        melden(f"FERTIG Fehler: Commit {ref} unbekannt (vorher git fetch?)")
        return 2
    gesehen: dict[str, str] = {}
    leer = 0
    while True:
        code, out = gh("run", "list", "--branch", "main", "--commit", sha, "--json",
                       "databaseId,workflowName,status,conclusion")
        laeufe = json.loads(out) if code == 0 and out.startswith("[") else []
        if code != 0:
            melden(f"Fehler bei gh run list: {out[:200]}")
        fertig = bool(laeufe)
        rot: list[str] = []
        for lauf in laeufe:
            c, o = gh("run", "view", str(lauf["databaseId"]), "--json", "jobs")
            jobs = json.loads(o).get("jobs", []) if c == 0 and o.startswith("{") else []
            for job in jobs:
                stand = job.get("conclusion") or job.get("status") or "?"
                schluessel = f"{lauf['workflowName']} / {job['name']}"
                if gesehen.get(schluessel) != stand:
                    melden(f"{schluessel}: {stand}")
                    gesehen[schluessel] = stand
                if stand in ROT:
                    rot.append(schluessel)
            if lauf["status"] != "completed":
                fertig = False
            elif lauf.get("conclusion") in ROT and not rot:
                rot.append(lauf["workflowName"])
        if fertig:
            if rot:
                melden(f"FERTIG rot: main {sha[:7]} – fehlgeschlagen: {', '.join(rot)}")
                return 1
            melden(f"FERTIG grün: main {sha[:7]} – alle Läufe bestanden")
            return 0
        if einmal:
            melden("läuft noch" if laeufe else f"noch kein Lauf für {sha[:7]}")
            return 4
        if not laeufe:
            leer += 1
            if leer * alle > 600:
                melden(f"FERTIG Fehler: nach 10 Minuten kein Lauf auf main für {sha[:7]}")
                return 2
        if time.time() > bis:
            melden(f"FERTIG Zeit abgelaufen: main {sha[:7]} – Läufe nicht fertig (Warteschlange der macOS-Runner?)")
            return 2
        time.sleep(alle)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("art", choices=["pr", "main"], help="pr: Pflichtprüfungen eines Pull Requests; main: Läufe nach dem Merge")
    p.add_argument("ziel", help="Nummer des Pull Requests bzw. Commit auf main")
    p.add_argument("--release", action="store_true", help="Pflichtprüfungen des Release-Pull-Requests")
    p.add_argument("--einmal", action="store_true", help="nur den Stand zeigen")
    p.add_argument("--alle", type=int, default=0, help="Sekunden zwischen zwei Abfragen (pr 30, main 60)")
    p.add_argument("--hoechstens", type=int, default=180, help="Minuten bis zum Abbruch")
    a = p.parse_args(argv)
    bis = time.time() + a.hoechstens * 60
    if a.art == "pr":
        return warten_pr(a.ziel, PFLICHT_RELEASE if a.release else PFLICHT, a.alle or 30, bis, a.einmal)
    return warten_main(a.ziel, a.alle or 60, bis, a.einmal)


if __name__ == "__main__":
    sys.exit(main())
