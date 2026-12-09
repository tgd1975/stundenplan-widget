"""Fehlersuche: die anonymisierte Diagnose der Serverantworten (SI-7) und die Angaben für den Fehlerbericht
(Gerät, System, Version, Link zur Meldung).

In die Diagnose gehört nichts vom Zugang: keine Namen, Texte, Kennungen, Server, Schulen (anonymize in untis.py);
Fehler stehen als feste Texte darin, nie als Text einer Ausnahme.
"""
import datetime as dt
import json
import os
import urllib.parse
from pathlib import Path
from typing import Optional

import konfig
import schluessel
import untis as u
import texte


WEBSITE = "https://tgd1975.github.io/stundenplan-widget/"
ISSUES = "https://github.com/tgd1975/stundenplan-widget/issues/new/choose"

GERAET_LINK_TEXT = texte.GERAET_LINK_TEXT

GERAET_VORLAGE = "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml"

PLATTFORM_LINUX = texte.PLATTFORM_LINUX   # die Plattformen wie im Platzhalter von .github/ISSUE_TEMPLATE/geraet.yml

PLATTFORMEN = (texte.PLATTFORM_WINDOWS, texte.PLATTFORM_MAC, texte.PLATTFORM_ANDROID, texte.PLATTFORM_IOS, PLATTFORM_LINUX)


def geraet_link(plattform: str, geraet: str, system: str, version: str) -> str:
    """Adresse der Issue-Vorlage geraet.yml, schon ausgefüllt (Referenz für alle Plattformen; Feldnamen = id in
    geraet.yml). Werte: getrimmt, UTF-8, jedes Byte außer A-Z a-z 0-9 - . _ ~ als %XX (Leerzeichen %20); ein leerer
    Wert fällt weg, das Feld bleibt leer. Nie Rechner-, Benutzername, Seriennummer oder Zugang (SI-7)."""
    felder = (("plattform", plattform), ("geraet", geraet), ("system", system), ("version", version))
    teile = [f"{name}={urllib.parse.quote(wert.strip(), safe='')}" for name, wert in felder if wert.strip()]
    return GERAET_VORLAGE + "".join("&" + t for t in teile)


def geraet_modell(hersteller: str, produkt: str) -> str:
    """Hersteller und Modell zu einem Gerätenamen; steht der Hersteller schon am Anfang des Modells, nicht doppelt."""
    h, p = (hersteller or "").strip(), (produkt or "").strip()
    if not h or p.lower().startswith(h.lower()):
        return p
    return f"{h} {p}".strip()


def geraet_dmi(ordner: str = "/sys/class/dmi/id") -> str:
    """Gerätemodell aus der Firmware (sys_vendor + product_name); fehlt etwas, ist es leer."""
    def lies(name):
        try:
            return (Path(ordner) / name).read_text("utf-8", "replace").strip()
        except OSError:
            return ""
    return geraet_modell(lies("sys_vendor"), lies("product_name"))


def system_text(os_release: str = "/etc/os-release", desktop: Optional[str] = None, sitzung: Optional[str] = None) -> str:
    """Betriebssystem für die Meldung: „Ubuntu 24.04.1 LTS, GNOME (wayland)“ – Name aus PRETTY_NAME, Sitzung wenn bekannt."""
    name = ""
    try:
        for zeile in Path(os_release).read_text("utf-8", "replace").splitlines():
            if zeile.startswith("PRETTY_NAME="):
                name = zeile.split("=", 1)[1].strip().strip("\"'")
                break
    except OSError:
        pass
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "") if desktop is None else desktop
    sitzung = os.environ.get("XDG_SESSION_TYPE", "") if sitzung is None else sitzung
    desktop = desktop.split(":")[-1]   # „ubuntu:GNOME“ → „GNOME“
    sitz = (desktop.strip() + (f" ({sitzung.strip()})" if sitzung.strip() else "")).strip()
    return ", ".join(t for t in (name, sitz) if t)


def geraet_link_hier() -> str:
    version = konfig.app_version()
    # „Entwicklungsstand“ (ohne VERSION-Datei) ist keine Version: das Feld bleibt dann leer
    return geraet_link(PLATTFORM_LINUX, geraet_dmi(), system_text(), version if version[:1].isdigit() else "")


def report_foreign_error(e: Exception) -> str:
    """Fehlertext der Diagnose für eine fremde Ausnahme: nur der Name des Typs (SI-7)."""
    return f"0: {type(e).__name__}"


DIAGNOSE_VORHER = texte.DIAGNOSE_VORHER
DIAGNOSE_NACHHER = texte.DIAGNOSE_NACHHER

DIAGNOSE_DATEI = "stundenplan-diagnose.json"

DIAGNOSE_OHNE_ZUGANG = texte.DIAGNOSE_OHNE_ZUGANG

DIAGNOSE_LAEUFT = texte.DIAGNOSE_LAEUFT

DIAGNOSE_FEHLER = texte.DIAGNOSE_FEHLER   # fest: nie Text einer Ausnahme (SI-7)


def write_diagnose(cfg: konfig.Config, out: Path, say=print):
    """Alle vollständigen Zugänge abrufen, die Antworten anonymisieren und in out speichern. say meldet je Zugang eine
    Zeile (das Fenster gibt keine aus: nichts davon gehört in die Oberfläche)."""
    report = {"version": 2, "created": dt.datetime.now().isoformat(timespec="minutes"), "accounts": []}
    ids: dict = {}   # Kennung → Ersatznummer, für den ganzen Bericht (SI-7)
    for i, acc in enumerate(a for a in cfg.accounts if a.complete):
        trace: list = []
        entry = {"account": i + 1, "error": None, "serverVersion": ""}
        try:
            data = u.fetch_account(acc.server, acc.school, acc.user, schluessel.require_password(acc), acc.className, trace=trace)
            entry["serverVersion"] = data.serverVersion   # nur Ziffern und Punkte (VERSION_RE), „“ = unbekannt
            entry["children"] = len(data.children)
            entry["sectionErrors"] = [cd.errorsReport for cd in data.children]
            entry["messagesError"] = data.messagesErrorReport
        except u.UntisError as e:
            entry["error"] = e.report()   # fester Text: nichts vom Zugang oder vom Server
        except Exception as e:  # noqa: BLE001 – fremde Meldungen können Pfade, Namen oder Adressen enthalten
            entry["error"] = report_foreign_error(e)
        try:
            entry["calls"] = [{"what": w, "status": st, "body": u.anonymize(body, ids=ids)} for w, st, body in trace]
        except Exception as e:  # noqa: BLE001 – kein Inhalt in die Meldung; die übrigen Zugänge laufen weiter
            entry["calls"] = []
            entry["error"] = entry["error"] or report_foreign_error(e)
        report["accounts"].append(entry)
        say(texte.diagnose_zugang_zeile_fehler(i + 1, len(trace), entry["error"]) if entry["error"]
            else texte.diagnose_zugang_zeile(i + 1, len(trace)))
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), "utf-8")
