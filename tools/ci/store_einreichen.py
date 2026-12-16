#!/usr/bin/env python3
"""Das Store-Paket im Release-Lauf in den Microsoft Store hochladen (GU-5): `msstore reconfigure`, dann `msstore publish`.

  python3 tools/ci/store_einreichen.py --bundle StundenplanWidget-Windows-Store-<version>.msixbundle [--trocken]

Die Zugangsdaten kommen nur aus der Umgebung des Schritts (GitHub-Secrets des Environments „microsoft-store“, SI-8):
MSSTORE_TENANT_ID, MSSTORE_CLIENT_ID, MSSTORE_CLIENT_SECRET, MSSTORE_SELLER_ID. Die Produkt-ID steht in windows/paket/identitaet.json.

- Fehlt eines der vier Secrets (vor der ersten Einreichung von Hand, docs/entwicklung/store.md), meldet das Skript es als Hinweis mit den Namen
  der fehlenden, lädt nichts hoch und endet mit Erfolg: der Release läuft durch. Es fällt auf nichts zurück (kein anderes Paket, keine andere Anmeldung).
- Sind alle da, scheitert jeder Fehler laut (Exit 1): ein Upload, der nur halb gelang, darf nicht still durchgehen.
- Zugangsdaten stehen nie in einer Ausgabe: gemeldet werden nur Namen und Befehle ohne Argumente. `msstore reconfigure` kennt keinen anderen Weg als
  Argumente (laut Microsoft-Doku: --tenantId, --sellerId, --clientId, --clientSecret; weder Umgebungsvariablen noch Standardeingabe noch Datei,
  nur alternativ ein Zertifikat). Sie stehen deshalb in der Argumentliste des Prozesses, nicht in einer Befehlszeile des Protokolls; der Runner ist
  eine für diesen Lauf angelegte, danach verworfene Maschine, und GitHub maskiert die Werte im Protokoll.
- Nach `reconfigure` und vor dem Upload schaltet es die Telemetrie der CLI aus (`msstore settings --enableTelemetry false`; vorher geht es nicht,
  die CLI verlangt eine eingerichtete Konfiguration).
- --trocken: prüft Paket und Secrets und sagt, was geschähe; ruft die CLI nicht auf.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(WURZEL / "windows" / "paket"))
import manifest  # noqa: E402

SECRETS = ("MSSTORE_TENANT_ID", "MSSTORE_CLIENT_ID", "MSSTORE_CLIENT_SECRET", "MSSTORE_SELLER_ID")
GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
ZEITGRENZE = 1800   # Sekunden je Aufruf der CLI


def hinweis(text: str, titel: str = "Microsoft Store") -> None:
    print(f"::notice title={titel}::{text}")


def fehler(text: str, titel: str = "Microsoft Store") -> int:
    print(f"::error title={titel}::{text}")
    return 1


def zusammenfassung(text: str) -> None:
    pfad = os.environ.get("GITHUB_STEP_SUMMARY")
    if pfad:
        with open(pfad, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def fehlende(umgebung) -> list[str]:
    return [n for n in SECRETS if not (umgebung.get(n) or "").strip()]


def befehle(bundle: Path, umgebung, produkt_id: str) -> list[list[str]]:
    """Die beiden Aufrufe der CLI. Enthält die Secrets als Argumente: nie ausgeben."""
    return [
        ["msstore", "reconfigure", "--tenantId", umgebung["MSSTORE_TENANT_ID"].strip(), "--sellerId", umgebung["MSSTORE_SELLER_ID"].strip(),
         "--clientId", umgebung["MSSTORE_CLIENT_ID"].strip(), "--clientSecret", umgebung["MSSTORE_CLIENT_SECRET"].strip()],
        # `settings` verlangt eine eingerichtete CLI („SellerId is not set“ davor), deshalb erst nach `reconfigure`, noch vor dem Upload
        ["msstore", "settings", "--enableTelemetry", "false"],
        ["msstore", "publish", str(bundle), "--appId", produkt_id],
    ]


def einreichen(bundle: Path, umgebung=None, trocken: bool = False, ausfuehren=subprocess.run, suchen=shutil.which, identitaet=manifest.identitaet) -> int:
    umgebung = os.environ if umgebung is None else umgebung
    fehlt = fehlende(umgebung)
    if fehlt:
        text = ("Upload übersprungen: im Environment „microsoft-store“ fehlen die Secrets " + ", ".join(fehlt) +
                ". Das ist vor der ersten Einreichung von Hand richtig (docs/entwicklung/store.md); der Release läuft ohne den Upload durch.")
        hinweis(text)
        zusammenfassung("### Microsoft Store\n\n" + text)
        return 0
    if not bundle.is_file():
        return fehler(f"Das Paket {bundle.name} fehlt: ohne Paket gibt es nichts hochzuladen.")
    try:
        produkt_id = identitaet("store")["produkt_id"]
    except manifest.IdentitaetFehler as e:
        return fehler(str(e))
    for name in ("MSSTORE_TENANT_ID", "MSSTORE_CLIENT_ID"):
        if not GUID.match(umgebung[name].strip()):
            return fehler(f"{name} hat nicht die Form einer GUID (der Wert steht nicht im Protokoll). Secret im Environment prüfen.")
    if trocken:
        hinweis(f"Trockenlauf: {bundle.name} würde mit `msstore publish` eingereicht (Produkt-ID {produkt_id}); die Secrets sind vollständig, nichts wird hochgeladen.")
        return 0
    if not suchen("msstore"):
        return fehler("Die Microsoft Store Developer CLI (msstore) ist nicht installiert (Aktion microsoft/microsoft-store-apppublisher fehlt oder ist gescheitert).")
    for befehl in befehle(bundle, umgebung, produkt_id):
        print(f"msstore {befehl[1]} …", flush=True)
        try:
            ergebnis = ausfuehren(befehl, timeout=ZEITGRENZE)
        except subprocess.TimeoutExpired:
            return fehler(f"msstore {befehl[1]} hat nach {ZEITGRENZE // 60} Minuten nicht geantwortet.")
        if ergebnis.returncode != 0:
            return fehler(f"msstore {befehl[1]} ist gescheitert (Code {ergebnis.returncode}). Die Ausgabe darüber (ohne Zugangsdaten) nennt den Grund; "
                          "häufig: Client-Geheimnis abgelaufen oder die erste Einreichung von Hand fehlt noch (docs/entwicklung/store.md).")
    hinweis(f"{bundle.name} ist eingereicht (Produkt-ID {produkt_id}); die Zertifizierung läuft in Partner Center.")
    zusammenfassung(f"### Microsoft Store\n\n`{bundle.name}` eingereicht, Produkt-ID {produkt_id}.")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--bundle", required=True, type=Path)
    p.add_argument("--trocken", action="store_true")
    a = p.parse_args(argv)
    return einreichen(a.bundle, trocken=a.trocken)


if __name__ == "__main__":
    sys.exit(main())
