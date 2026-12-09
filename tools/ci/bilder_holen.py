#!/usr/bin/env python3
"""Holt die Bild-Artefakte der CI für den Pages-Bau (pages.yml) in einen Ordner, ein Unterordner je Artefakt.

Danach legt `tools/website_bilder.py --artefakte <Ordner>` sie nach docs/assets/bilder/. Pro Artefakt gilt das
neueste, das

- noch nicht abgelaufen ist (Aufbewahrung 90 Tage),
- aus einem Lauf stammt, der auf main gepusht wurde (Ereignis `push`, Branch `main`, dasselbe Repository – nie ein
  Pull Request, auch keiner aus einem Fork mit einem Branch namens main) und
- aus einem erfolgreichen Lauf kommt.

Nur PNG-Dateien werden entpackt, Pfade mit `..` oder absolute Pfade nie, und nur bis zu einer Obergrenze an Größe.
Fehlt ein Artefakt oder scheitert der Abruf, steht eine Warnung im Protokoll und der Bau läuft mit den eingecheckten
Bildern weiter (Rückfall); dieses Skript scheitert deshalb nie wegen fehlender Artefakte.

  GH_TOKEN=… GITHUB_REPOSITORY=besitzer/name python3 tools/ci/bilder_holen.py <Ordner>

Braucht das Recht `actions: read`, nichts sonst.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ARTEFAKTE = ["mac-bildschirmfotos", "ios-bildschirmfotos", "windows-bilder", "linux-bilder", "android-bilder"]
HOECHSTGROESSE = 150 * 1024 * 1024   # entpackt, je Artefakt
HOECHSTZAHL = 500


def gh_json(pfad: str) -> dict:
    """GET auf die GitHub-API mit dem gh-Werkzeug (GH_TOKEN aus der Umgebung)."""
    ergebnis = subprocess.run(["gh", "api", pfad], capture_output=True, check=True)
    return json.loads(ergebnis.stdout)


def gh_bytes(pfad: str) -> bytes:
    return subprocess.run(["gh", "api", pfad], capture_output=True, check=True).stdout


def vertrauenswuerdig(repo: str, kandidat: dict, laeufe: dict) -> bool:
    """Ein Artefakt eines erfolgreichen Push-Laufs auf main dieses Repositorys."""
    if kandidat.get("expired"):
        return False
    lauf = kandidat.get("workflow_run") or {}
    if lauf.get("head_branch") != "main" or not lauf.get("id"):
        return False
    if lauf["id"] not in laeufe:
        laeufe[lauf["id"]] = gh_json(f"repos/{repo}/actions/runs/{lauf['id']}")
    echt = laeufe[lauf["id"]]
    return (echt.get("event") == "push" and echt.get("head_branch") == "main"
            and echt.get("conclusion") == "success"
            and (echt.get("head_repository") or {}).get("full_name") == repo)


def entpacken(daten: bytes, ziel: Path) -> int:
    """Nur PNG, nur relative Pfade ohne `..`, mit Obergrenzen. Gibt die Zahl der Dateien zurück."""
    anzahl = gesamt = 0
    with zipfile.ZipFile(io.BytesIO(daten)) as z:
        for info in z.infolist():
            pfad = PurePosixPath(info.filename)
            if info.is_dir() or pfad.suffix.lower() != ".png":
                continue
            if pfad.is_absolute() or ".." in pfad.parts or "\\" in info.filename:
                raise ValueError(f"unerlaubter Pfad im Artefakt: {info.filename}")
            gesamt += info.file_size
            anzahl += 1
            if gesamt > HOECHSTGROESSE or anzahl > HOECHSTZAHL:
                raise ValueError("Artefakt zu groß")
            ausgabe = ziel.joinpath(*pfad.parts)
            ausgabe.parent.mkdir(parents=True, exist_ok=True)
            ausgabe.write_bytes(z.read(info))
    return anzahl


def holen(repo: str, ordner: Path) -> dict[str, str]:
    """Gibt je Artefakt zurück, was geschah: „Lauf <id>“ oder der Grund für den Rückfall."""
    ordner.mkdir(parents=True, exist_ok=True)
    laeufe: dict = {}
    bericht = {}
    for name in ARTEFAKTE:
        try:
            liste = gh_json(f"repos/{repo}/actions/artifacts?name={name}&per_page=50").get("artifacts", [])
            liste.sort(key=lambda a: a.get("created_at", ""), reverse=True)
            wahl = next((a for a in liste if vertrauenswuerdig(repo, a, laeufe)), None)
            if wahl is None:
                bericht[name] = "kein Artefakt eines grünen Laufs auf main"
                continue
            ziel = ordner / name
            try:
                anzahl = entpacken(gh_bytes(f"repos/{repo}/actions/artifacts/{wahl['id']}/zip"), ziel)
            except Exception:
                shutil.rmtree(ziel, ignore_errors=True)   # nie ein halbes Artefakt liegen lassen
                raise
            bericht[name] = f"Lauf {wahl['workflow_run']['id']} ({wahl.get('created_at', '?')}), {anzahl} Bilder"
        except Exception as e:   # Netz, Rechte, kaputte Zip-Datei: der Bau läuft mit den eingecheckten Bildern weiter
            bericht[name] = f"{type(e).__name__}: {e}"
    return bericht


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if len(argv) != 1 or not repo:
        print(__doc__)
        return 2
    ordner = Path(argv[0])
    for name, was in holen(repo, ordner).items():
        if (ordner / name).is_dir():
            print(f"{name}: {was}")
        else:
            print(f"::warning title=Bilder {name}::{was} – es bleiben die eingecheckten Bilder")
    return 0


if __name__ == "__main__":
    sys.exit(main())
