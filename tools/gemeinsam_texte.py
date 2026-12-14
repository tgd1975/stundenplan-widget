#!/usr/bin/env python3
"""Texte für alle Plattformen aus einer Datei: gemeinsam/texte.json (RF-6 in konzepte/erledigt/review.md).

Erzeugt je Plattform eine Datei, die im Repo liegt und mit „Erzeugt aus gemeinsam/texte.json – nicht von Hand
ändern“ beginnt. Nur Standardbibliothek (Python 3.9+).

  python3 tools/gemeinsam_texte.py                  schreibt die erzeugten Dateien neu – nur die, die es schon gibt
  python3 tools/gemeinsam_texte.py --pruefen        meldet veraltete oder von Hand geänderte Dateien und Texte, die
                                                    auf einer Plattform mit erzeugter Datei noch als Zeichenkette im
                                                    Code stehen oder vom Code aus Teilen zusammengesetzt werden
                                                    („Bruchstück“, TD-76) (Exit 1)
  python3 tools/gemeinsam_texte.py --anlegen linux  legt die Zieldatei(en) einer Plattform an (einmal, bei der
                                                    Umstellung der Plattform; danach gilt „nur die, die es gibt“)
  python3 tools/gemeinsam_texte.py --kopien linux   zeigt, welche Texte auf einer Plattform noch als Zeichenkette im
                                                    Code stehen (auch ohne erzeugte Datei – Arbeitsliste der Umstellung)

Das Format der Datei und die Regel für neue Texte: docs/entwicklung/texte.md. Der Erzeuger ist ein eigenes Stück
(Funktionen `lade`, `erzeuge`, `erzeugen`, `pruefen`, `kopien`), damit `tools/gemeinsam.py` ihn einhängen kann.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import unicodedata
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
TEXTE_JSON = "gemeinsam/texte.json"
KOPFZEILE = "Erzeugt aus gemeinsam/texte.json – nicht von Hand ändern."
NEU_ERZEUGEN = "Neu erzeugen: python3 tools/gemeinsam_texte.py"

PLATTFORMEN = ("linux", "android", "iphone", "mac", "windows")
# Zielplattform -> (Plattformen der Texte, erzeugte Dateien)
ZIELE = {
    "linux": (("linux",), ["linux/texte.py"]),
    "android": (("android",), ["android/core/src/main/kotlin/de/stundenplanwidget/app/core/Texte.kt",
                               "android/app/src/main/res/values/texte.xml"]),
    "apple": (("iphone", "mac"), ["ios/Core/Sources/StundenplanCore/Texte.swift"]),
    "windows": (("windows",), ["windows/src/Texte.cs"]),
}
# Welche Zielplattform eine Plattform der Texte erzeugt
ZIEL_VON = {"linux": "linux", "android": "android", "iphone": "apple", "mac": "apple", "windows": "windows"}
ZIEL_NAMEN = {"linux": "linux", "android": "android", "iphone": "apple", "mac": "apple", "ios": "apple",
              "apple": "apple", "windows": "windows"}

SCHLUESSEL = re.compile(r"^[a-z][a-z0-9_]*$")
PLATZHALTER = re.compile(r"\{([a-z][a-z0-9_]*)\}")
RESERVIERT = {
    "linux": {"and", "as", "assert", "break", "class", "continue", "def", "del", "elif", "else", "except", "finally",
              "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise",
              "return", "try", "while", "with", "yield", "none", "true", "false"},
    "android": {"as", "break", "class", "continue", "do", "else", "false", "for", "fun", "if", "in", "interface", "is",
                "null", "object", "package", "return", "super", "this", "throw", "true", "try", "typealias", "val",
                "var", "when", "while"},
    "apple": {"as", "break", "case", "class", "continue", "default", "defer", "do", "else", "enum", "extension", "for",
              "func", "guard", "if", "import", "in", "init", "is", "let", "nil", "operator", "private", "public",
              "return", "self", "static", "struct", "subscript", "super", "switch", "throw", "true", "try", "var",
              "where", "while", "false"},
    "windows": {"abstract", "as", "base", "bool", "break", "case", "catch", "char", "class", "const", "continue",
                "default", "do", "double", "else", "enum", "event", "false", "finally", "float", "for", "foreach",
                "if", "in", "int", "interface", "internal", "is", "lock", "namespace", "new", "null", "object",
                "operator", "out", "override", "params", "private", "public", "readonly", "ref", "return", "static",
                "string", "struct", "switch", "this", "throw", "true", "try", "using", "virtual", "void", "while"},
}


class TexteFehler(Exception):
    """Die Datei texte.json ist ungültig."""


# --------------------------------------------------------------------------- Lesen und prüfen
def _ist_mehrzahl(w) -> bool:
    return isinstance(w, dict) and set(w) == {"eins", "mehr"}


def _ist_fassung(w) -> bool:
    """Eine Fassung ist Zeichenkette, Liste von Zeichenketten oder Einzahl/Mehrzahl."""
    if isinstance(w, str):
        return True
    if isinstance(w, list):
        return all(isinstance(x, str) for x in w)
    return _ist_mehrzahl(w) and all(isinstance(x, str) for x in w.values())


def _plattformgruppen(schluessel: str) -> list[str]:
    return PLATTFORMEN if schluessel == "alle" else schluessel.split("+")


def lade(pfad: Path | str | None = None) -> dict:
    """Liest und prüft texte.json; gibt {Schlüssel: Wert} ohne die Anmerkungen („_…“) zurück."""
    pfad = Path(pfad) if pfad else WURZEL / TEXTE_JSON
    try:
        roh = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise TexteFehler(f"{pfad}: {e}")
    return pruefe_inhalt(roh)


def pruefe_inhalt(roh) -> dict:
    if not isinstance(roh, dict):
        raise TexteFehler("texte.json muss ein Objekt sein.")
    texte = {k: v for k, v in roh.items() if not k.startswith("_")}
    fehler: list[str] = []
    for k, w in texte.items():
        if not SCHLUESSEL.match(k):
            fehler.append(f"{k}: Schlüssel nur aus a-z, 0-9 und _, am Anfang ein Buchstabe")
            continue
        if _ist_fassung(w):
            fassungen = {"alle": w}
        elif isinstance(w, dict) and w:
            fassungen = w
            belegt: list[str] = []
            for g, f in w.items():
                ps = _plattformgruppen(g)
                if g == "alle" and len(w) > 1:
                    fehler.append(f"{k}: „alle“ darf nicht mit anderen Gruppen stehen")
                for p in ps:
                    if p not in PLATTFORMEN:
                        fehler.append(f"{k}: unbekannte Plattform „{p}“ (erlaubt: {', '.join(PLATTFORMEN)}, alle)")
                    elif p in belegt:
                        fehler.append(f"{k}: Plattform „{p}“ doppelt")
                    belegt.append(p)
                if not _ist_fassung(f):
                    fehler.append(f"{k}: Fassung „{g}“ muss Zeichenkette, Liste oder {{eins, mehr}} sein")
        else:
            fehler.append(f"{k}: Wert muss Zeichenkette, Liste, {{eins, mehr}} oder Plattform-Objekt sein")
            continue
        for g, f in fassungen.items():
            if not _ist_fassung(f):
                continue
            for t in _alle_zeichenketten(f):
                for pn in PLATZHALTER.findall(t):
                    if any(pn in r for r in RESERVIERT.values()):
                        fehler.append(f"{k}: Platzhalter „{pn}“ ist in einer Zielsprache ein reserviertes Wort")
                rest = PLATZHALTER.sub("", t)
                if "{" in rest or "}" in rest:
                    fehler.append(f"{k}: geschweifte Klammer ohne gültigen Platzhalter in „{t[:40]}“")
            if isinstance(f, list) and any(PLATZHALTER.search(x) for x in f):
                fehler.append(f"{k}: Platzhalter in Listen sind nicht erlaubt")
            if "android" in _plattformgruppen(g) or g == "alle":
                for t in _alle_zeichenketten(f):
                    if t != t.strip() and t != "":
                        fehler.append(f"{k}: Leerzeichen am Rand („{t[:30]}“) gehen in Android-Ressourcen verloren")
    for ziel, (_, _) in ZIELE.items():
        namen: dict[str, str] = {}
        for k in texte:
            if SCHLUESSEL.match(k):
                n = _bezeichner(k, ziel)
                if n.lower() in RESERVIERT[ziel] or k in RESERVIERT[ziel]:
                    fehler.append(f"{k}: als Bezeichner unter {ziel} reserviert")
                if n in namen and namen[n] != k:
                    fehler.append(f"{k}: Bezeichner „{n}“ wie bei {namen[n]} ({ziel})")
                namen[n] = k
    if fehler:
        raise TexteFehler("texte.json ungültig:\n  " + "\n  ".join(fehler))
    return texte


def _alle_zeichenketten(f) -> list[str]:
    if isinstance(f, str):
        return [f]
    if isinstance(f, list):
        return list(f)
    return list(f.values())


def fassung(wert, plattform: str):
    """Die Fassung eines Textes für eine Plattform (Zeichenkette, Liste, Mehrzahl) oder None, wenn es ihn dort nicht gibt."""
    if _ist_fassung(wert):
        return wert
    for g, f in wert.items():
        if plattform in _plattformgruppen(g):
            return f
    return None


def _teile(text: str) -> list[tuple[str, str]]:
    """Zerlegt einen Text in [("t", Literal), ("p", Platzhaltername), …]."""
    teile, pos = [], 0
    for m in PLATZHALTER.finditer(text):
        if m.start() > pos:
            teile.append(("t", text[pos:m.start()]))
        teile.append(("p", m.group(1)))
        pos = m.end()
    if pos < len(text):
        teile.append(("t", text[pos:]))
    return teile


def parameter(f) -> list[str]:
    """Platzhalter einer Fassung in der Reihenfolge des ersten Auftretens; bei Mehrzahl immer mit `n`."""
    if isinstance(f, list):
        return []
    texte = [f] if isinstance(f, str) else [f["eins"], f["mehr"]]
    namen: list[str] = []
    for t in texte:
        for m in PLATZHALTER.finditer(t):
            if m.group(1) not in namen:
                namen.append(m.group(1))
    if _ist_mehrzahl(f) and "n" not in namen:
        namen.insert(0, "n")
    return namen


def ist_zahl(name: str) -> bool:
    """Platzhalter `n` und `n_…` sind ganze Zahlen, alle anderen Zeichenketten."""
    return name == "n" or name.startswith("n_")


def _bezeichner(schluessel: str, ziel: str) -> str:
    teile = schluessel.split("_")
    if ziel == "linux":
        return schluessel
    if ziel == "windows":
        return "".join(t[:1].upper() + t[1:] for t in teile)
    return teile[0] + "".join(t[:1].upper() + t[1:] for t in teile[1:])


# --------------------------------------------------------------------------- Escapes
def _esc_python(s: str, f_string: bool) -> str:
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return out.replace("{", "{{").replace("}", "}}") if f_string else out


def _esc_kotlin(s: str) -> str:
    return (s.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("\n", "\\n")
            .replace("\r", "\\r").replace("\t", "\\t"))


def _esc_swift(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")


def _esc_cs(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")


def _esc_xml(s: str, formatiert: bool) -> str:
    out = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out = out.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    if formatiert:
        out = out.replace("%", "%%")
    if out[:1] in ("@", "?"):
        out = "\\" + out
    return out


# --------------------------------------------------------------------------- Zeichenketten je Sprache
def _py_literal(text: str) -> str:
    teile = _teile(text)
    if not any(a == "p" for a, _ in teile):
        return '"' + _esc_python(text, False) + '"'
    return 'f"' + "".join(_esc_python(t, True) if a == "t" else "{" + t + "}" for a, t in teile) + '"'


def _kt_literal(text: str) -> str:
    return '"' + "".join(_esc_kotlin(t) if a == "t" else "${" + t + "}" for a, t in _teile(text)) + '"'


def _sw_literal(text: str) -> str:
    return '"' + "".join(_esc_swift(t) if a == "t" else "\\(" + t + ")" for a, t in _teile(text)) + '"'


def _cs_literal(text: str, zahlen: set[str]) -> str:
    if not any(a == "p" for a, _ in _teile(text)):
        return '"' + _esc_cs(text) + '"'
    stuecke = []
    for a, t in _teile(text):
        if a == "t":
            stuecke.append('"' + _esc_cs(t) + '"')
        else:
            stuecke.append(t + ".ToString()" if t in zahlen else t)
    return " + ".join(stuecke)


def _typ(name: str, ziel: str) -> str:
    zahl = ist_zahl(name)
    return {"linux": "int" if zahl else "str", "android": "Int" if zahl else "String",
            "apple": "Int" if zahl else "String", "windows": "int" if zahl else "string"}[ziel]


# --------------------------------------------------------------------------- Python
def _eintrag_python(k: str, f) -> list[str]:
    if isinstance(f, list):
        return [f"{k.upper()} = (" + ", ".join(_py_literal(x) for x in f) + ("," if len(f) == 1 else "") + ")"]
    ps = parameter(f)
    if not ps:
        return [f"{k.upper()} = {_py_literal(f)}"]
    kopf = f"def {k}(" + ", ".join(f"{p}: {_typ(p, 'linux')}" for p in ps) + ") -> str:"
    if _ist_mehrzahl(f):
        return [kopf, f"    return {_py_literal(f['eins'])} if n == 1 else {_py_literal(f['mehr'])}"]
    return [kopf, f"    return {_py_literal(f)}"]


def erzeuge_python(texte: dict) -> str:
    z = ['"""' + KOPFZEILE + "\n" + NEU_ERZEUGEN + '\n"""']
    funktionen, konstanten = [], []
    for k, w in texte.items():
        f = fassung(w, "linux")
        if f is None:
            continue
        zeilen = _eintrag_python(k, f)
        (funktionen if zeilen[0].startswith("def ") else konstanten).append(zeilen)
    out = "\n".join(z) + "\n\n" + "\n".join("\n".join(x) for x in konstanten)
    for fn in funktionen:
        out += "\n\n\n" + "\n".join(fn)
    return out + "\n"


# --------------------------------------------------------------------------- Kotlin und XML
def _eintrag_kotlin(k: str, f) -> list[str]:
    n = _bezeichner(k, "android")
    if isinstance(f, list):
        return [f"    val {n} = listOf(" + ", ".join('"' + _esc_kotlin(x) + '"' for x in f) + ")"]
    ps = parameter(f)
    if not ps:
        return [f"    const val {n} = {_kt_literal(f)}"]
    kopf = f"    fun {n}(" + ", ".join(f"{p}: {_typ(p, 'android')}" for p in ps) + "): String ="
    if _ist_mehrzahl(f):
        return [f"{kopf} if (n == 1) {_kt_literal(f['eins'])} else {_kt_literal(f['mehr'])}"]
    return [f"{kopf} {_kt_literal(f)}"]


def erzeuge_kotlin(texte: dict) -> str:
    out = ["package de.stundenplanwidget.app.core", "", "// " + KOPFZEILE, "// " + NEU_ERZEUGEN, "",
           "object Texte {"]
    for k, w in texte.items():
        f = fassung(w, "android")
        if f is not None:
            out += _eintrag_kotlin(k, f)
    out.append("}")
    return "\n".join(out) + "\n"


def _xml_text(text: str, ps: list[str]) -> str:
    """Text mit `%1$s`/`%2$d` für die Platzhalter (Nummer = Stelle in der Parameterliste)."""
    formatiert = bool(ps)
    stuecke = []
    for a, t in _teile(text):
        if a == "t":
            stuecke.append(_esc_xml(t, formatiert))
        else:
            stuecke.append(f"%{ps.index(t) + 1}${'d' if ist_zahl(t) else 's'}")
    ergebnis = "".join(stuecke)
    if not stuecke:
        ergebnis = ""
    return ergebnis


def erzeuge_xml(texte: dict) -> str:
    out = ['<?xml version="1.0" encoding="utf-8"?>', "<!-- " + KOPFZEILE + " -->", "<!-- " + NEU_ERZEUGEN + " -->",
           "<resources>"]
    for k, w in texte.items():
        f = fassung(w, "android")
        if f is None:
            continue
        if isinstance(f, list):
            out.append(f'    <string-array name="{k}">')
            out += [f"        <item>{_xml_text(x, [])}</item>" for x in f]
            out.append("    </string-array>")
            continue
        ps = parameter(f)
        if _ist_mehrzahl(f):
            out.append(f'    <plurals name="{k}">')
            out.append(f'        <item quantity="one">{_xml_text(f["eins"], ps)}</item>')
            out.append(f'        <item quantity="other">{_xml_text(f["mehr"], ps)}</item>')
            out.append("    </plurals>")
        else:
            attr = ' formatted="false"' if not ps and "%" in f else ""
            out.append(f'    <string name="{k}"{attr}>{_xml_text(f, ps)}</string>')
    out.append("</resources>")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- Swift
def _eintrag_swift(k: str, f) -> list[str]:
    n = _bezeichner(k, "apple")
    if isinstance(f, list):
        return [f"    static let {n} = [" + ", ".join('"' + _esc_swift(x) + '"' for x in f) + "]"]
    ps = parameter(f)
    if not ps:
        return [f"    static let {n} = {_sw_literal(f)}"]
    kopf = f"    static func {n}(" + ", ".join(f"_ {p}: {_typ(p, 'apple')}" for p in ps) + ") -> String {"
    if _ist_mehrzahl(f):
        return [kopf, f"        n == 1 ? {_sw_literal(f['eins'])} : {_sw_literal(f['mehr'])}", "    }"]
    return [kopf, f"        {_sw_literal(f)}", "    }"]


def erzeuge_swift(texte: dict) -> str:
    out = ["// " + KOPFZEILE, "// " + NEU_ERZEUGEN, "", "enum Texte {"]
    for k, w in texte.items():
        ip, mac = fassung(w, "iphone"), fassung(w, "mac")
        if ip is None and mac is None:
            continue
        if ip is not None and ip == mac:
            out += _eintrag_swift(k, ip)
        else:
            if ip is not None and mac is not None:
                out += ["    #if os(macOS)"] + _eintrag_swift(k, mac) + ["    #else"] + _eintrag_swift(k, ip)
            elif mac is not None:
                # nicht `os(macOS)`: Der Mac-Code wird auch unter Linux übersetzt und getestet (Docker, swift:6.1)
                out += ["    #if !os(iOS)"] + _eintrag_swift(k, mac)
            else:
                out += ["    #if !os(macOS)"] + _eintrag_swift(k, ip)
            out.append("    #endif")
    out.append("}")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- C#
def _eintrag_cs(k: str, f) -> list[str]:
    n = _bezeichner(k, "windows")
    if isinstance(f, list):
        return [f"        public static readonly string[] {n} = new string[] {{ "
                + ", ".join('"' + _esc_cs(x) + '"' for x in f) + " };"]
    ps = parameter(f)
    zahlen = {p for p in ps if ist_zahl(p)}
    if not ps:
        return [f"        public const string {n} = {_cs_literal(f, zahlen)};"]
    kopf = f"        public static string {n}(" + ", ".join(f"{_typ(p, 'windows')} {p}" for p in ps) + ")"
    if _ist_mehrzahl(f):
        return [kopf, "        {",
                f"            return n == 1 ? {_cs_literal(f['eins'], zahlen)} : {_cs_literal(f['mehr'], zahlen)};",
                "        }"]
    return [kopf, "        {", f"            return {_cs_literal(f, zahlen)};", "        }"]


def erzeuge_csharp(texte: dict) -> str:
    out = ["// " + KOPFZEILE, "// " + NEU_ERZEUGEN, "// C# mit .NET 8 (net8.0-windows); schlichter Quelltext, Platzhalter mit +.", "",
           "namespace StundenplanWidget", "{", "    public static class Texte", "    {"]
    for k, w in texte.items():
        f = fassung(w, "windows")
        if f is not None:
            out += _eintrag_cs(k, f)
    out += ["    }", "}"]
    return "\ufeff" + "\r\n".join(out) + "\r\n"


# --------------------------------------------------------------------------- Erzeugen und prüfen
def erzeuge(texte: dict) -> dict[str, str]:
    """Inhalt aller erzeugten Dateien: {Pfad relativ zur Wurzel: Text}."""
    return {
        "linux/texte.py": erzeuge_python(texte),
        "android/core/src/main/kotlin/de/stundenplanwidget/app/core/Texte.kt": erzeuge_kotlin(texte),
        "android/app/src/main/res/values/texte.xml": erzeuge_xml(texte),
        "ios/Core/Sources/StundenplanCore/Texte.swift": erzeuge_swift(texte),
        "windows/src/Texte.cs": erzeuge_csharp(texte),
    }


def _pfade_von(ziel: str) -> list[str]:
    return ZIELE[ziel][1]


def _schreibe(wurzel: Path, pfad: str, inhalt: str) -> bool:
    """Schreibt, wenn sich etwas ändert; True, wenn geändert."""
    ziel = wurzel / pfad
    alt = ziel.read_bytes() if ziel.exists() else None
    neu = inhalt.encode("utf-8")
    if alt == neu:
        return False
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(neu)
    return True


def erzeugen(wurzel: Path | str = WURZEL, anlegen: str | None = None) -> list[str]:
    """Schreibt die erzeugten Dateien neu, **nur die, die es schon gibt**. Mit `anlegen` (Zielplattform) legt es
    deren Dateien an. Gibt die geänderten Pfade zurück."""
    wurzel = Path(wurzel)
    texte = lade(wurzel / TEXTE_JSON)
    inhalte = erzeuge(texte)
    angelegt = set(_pfade_von(ZIEL_NAMEN[anlegen])) if anlegen else set()
    geaendert = []
    for pfad, inhalt in inhalte.items():
        if (wurzel / pfad).exists() or pfad in angelegt:
            if _schreibe(wurzel, pfad, inhalt):
                geaendert.append(pfad)
    return geaendert


def plattformen_mit_datei(wurzel: Path | str = WURZEL) -> list[str]:
    """Zielplattformen, für die es schon eine erzeugte Datei gibt."""
    wurzel = Path(wurzel)
    return [z for z, (_, pfade) in ZIELE.items() if any((wurzel / p).exists() for p in pfade)]


# --------------------------------------------------------------------------- Kopierte Texte finden
def _unescape(s: str) -> str:
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t", "r": "\r"}.get(m.group(1), m.group(1)), s)


_ANF = re.compile(r'"((?:[^"\\\n]|\\.)*)"')

# Stellen, an denen ein Literal einen Wert einsetzt: Kotlin `${…}` und `$name`, Swift `\(…)`, C# und Python `{…}`,
# Formatstrings `%s`, `%1$d`. Ihre Teile dazwischen sind die festen Stücke des Literals.
_EINSATZ = re.compile(r"\$\{[^}]*\}|(?<!\\)\$[A-Za-z_]\w*|\\\((?:[^()]|\([^()]*\))*\)|\{[^{}]*\}|%[0-9]*\$?[sdf@]")


def _stuecke(text: str, entschluesseln: bool = False) -> list[str]:
    """Die festen Stücke eines Literals zwischen den Stellen, an denen es etwas einsetzt."""
    return [_unescape(t) if entschluesseln else t for t in _EINSATZ.split(text)]


def _literale_python(pfad: Path) -> list[tuple[int, str, list[str]]]:
    try:
        baum = ast.parse(pfad.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return []
    doc: set[int] = set()
    for n in ast.walk(baum):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant):
            doc.add(id(n.body[0].value))
    # Ein f-String ist ein Literal mit Einsetzungen: seine festen Teile sind die Stücke (wie `${…}` oder `\\(…)` sonst).
    out, in_f = [], set()
    for n in ast.walk(baum):
        if isinstance(n, ast.JoinedStr):
            teile = [v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else None for v in n.values]
            in_f |= {id(v) for v in n.values if isinstance(v, ast.Constant)}
            out.append((n.lineno, n.col_offset, "".join("{}" if t is None else t for t in teile),
                        _f_stuecke(teile)))
    for n in ast.walk(baum):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc and id(n) not in in_f:
            out.append((n.lineno, n.col_offset, n.value, _stuecke(n.value)))
    return [(z, t, st) for z, _, t, st in sorted(out, key=lambda x: (x[0], x[1]))]


def _f_stuecke(teile: list) -> list[str]:
    """Stücke eines f-Strings: die Zeichenketten zwischen den Einsetzungen (None = eingesetzter Wert)."""
    stuecke, akt = [], ""
    for t in teile:
        if t is None:
            stuecke.append(akt)
            akt = ""
        else:
            akt += t
    stuecke.append(akt)
    return [x for a in stuecke for x in _stuecke(a)]


def _literale_regex(pfad: Path) -> list[tuple[int, str, list[str]]]:
    out = []
    try:
        zeilen = pfad.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return out
    for i, z in enumerate(zeilen, 1):
        if z.strip().startswith(("//", "*", "/*")):
            continue
        for m in _ANF.finditer(z):
            out.append((i, _unescape(m.group(1)), _stuecke(m.group(1), True)))
    return out


def _literale_xml(pfad: Path) -> list[tuple[int, str, list[str]]]:
    out = []
    try:
        zeilen = pfad.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for i, z in enumerate(zeilen, 1):
        for m in re.finditer(r'android:(?:text|label|description|contentDescription|hint|title)="([^"@][^"]*)"', z):
            out.append((i, m.group(1), _stuecke(m.group(1))))
        for m in re.finditer(r"<string[^>]*>([^<]+)</string>", z):
            out.append((i, m.group(1), _stuecke(m.group(1))))
    return out


def _quelldateien(wurzel: Path, ziel: str) -> list[tuple[Path, str]]:
    """Quelldateien einer Zielplattform ohne erzeugte Dateien und ohne Tests: [(Pfad, Art)]."""
    def lauf(wo: str, muster: str, art: str, ausser=()):
        basis = wurzel / wo
        if not basis.is_dir():
            return []
        out = []
        for p in sorted(basis.rglob(muster)):
            rel = p.relative_to(wurzel).as_posix()
            if p.is_symlink() or any(part in ("build", "Tests", "tests", "test", "androidTest", ".build")
                                     for part in p.parts):
                continue
            if rel in ausser or p.name.startswith("test_"):
                continue
            if p.name.startswith("widget_preview"):   # Vorschau der Widget-Auswahl: Beispieldaten, keine Texte (texte.md)
                continue
            out.append((p, art))
        return out
    erzeugt = set(sum((z[1] for z in ZIELE.values()), []))
    if ziel == "linux":
        quellen = lauf("linux", "*.py", "py")
    elif ziel == "android":
        quellen = (lauf("android/app/src/main", "*.kt", "regex") + lauf("android/app/src/main", "*.xml", "xml")
                   + lauf("android/core/src/main", "*.kt", "regex"))
    elif ziel == "apple":
        quellen = lauf("ios", "*.swift", "regex") + lauf("mac/Sources", "*.swift", "regex")
    else:
        quellen = lauf("windows/src", "*.cs", "regex")
    return [(p, a) for p, a in quellen if p.relative_to(wurzel).as_posix() not in erzeugt]


AUSNAHME_ANFANG = "texte-ausnahme-anfang"
AUSNAHME_ENDE = "texte-ausnahme-ende"


def _ausnahmezeilen(pfad: Path) -> set[int]:
    """Zeilen zwischen `texte-ausnahme-anfang: Grund` und `texte-ausnahme-ende` (in einem Kommentar). Gedacht für
    Stellen, an denen die Sprache oder das Gerüst nur Zeichenketten im Quelltext zulässt (zum Beispiel die
    App Intents von Apple, die ihre Titel zur Übersetzungszeit lesen). Ein Anfang braucht einen Grund."""
    aus: set[int] = set()
    offen = False
    for n, zeile in enumerate(pfad.read_text(encoding="utf-8").splitlines(), 1):
        if AUSNAHME_ANFANG in zeile:
            if not re.search(AUSNAHME_ANFANG + r":\s*\S", zeile):
                raise TexteFehler(f"{pfad}:{n}: {AUSNAHME_ANFANG} braucht einen Grund („{AUSNAHME_ANFANG}: Grund“)")
            offen = True
        elif AUSNAHME_ENDE in zeile:
            offen = False
        if offen:
            aus.add(n)
    return aus


def _muster(text: str):
    """Regex für einen Text mit Platzhaltern oder None, wenn er zu kurz ist, um eindeutig zu sein."""
    teile = _teile(text)
    if len("".join(t for a, t in teile if a == "t").strip()) < 4:
        return None
    return re.compile("".join(re.escape(t) if a == "t" else ".+?" for a, t in teile), re.S)


KENNUNG = re.compile(r"(#|//)\s*kennung\b")


def _kennung_zeilen(pfad: Path) -> set[int]:
    """Zeilen, die mit „# kennung“ (Python) oder „// kennung“ enden: dort steht ein gespeicherter Wert (Schlüssel,
    Kennung in config.json oder einer Datei), der zufällig wie ein Anzeigetext lautet („dunkel“, „rechts“) – kein Text."""
    try:
        zeilen = pfad.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return set()
    return {i for i, z in enumerate(zeilen, 1) if KENNUNG.search(z)}


BRUCHSTUECK = "Bruchstück"


def _ist_satzteil(s: str) -> bool:
    """Ob ein festes Stück (ohne Rand aus Leerraum) so viel Wortlaut trägt, dass es ein Teil eines Textes sein kann
    und nicht nur ein Trennzeichen, ein Schlüssel oder ein Dateiname ist: mehrere Wörter, ein Bildzeichen
    („⚠“, „✓“, Kategorie So) oder ein Wort mit Doppelpunkt oder Klammer auf am Ende („Fehler:“, „Antwort (“)."""
    if any(unicodedata.category(c) == "So" for c in s):
        return True
    if not any(c.isalpha() for c in s):
        return False
    if len(s) >= 5 and re.search(r"\s", s):
        return True
    return len(s) >= 6 and s[-1] in ":("


def _in_reihe(reihe: list[str], feste: list[str]) -> bool:
    """Ob alle festen Stücke eines Textes mit Platzhaltern der Reihe nach in den festen Stücken eines Literals stehen
    (`"+ {n} weitere"` in `"${color1}+ ${n} weitere"`)."""
    i = pos = 0
    for r in reihe:
        while i < len(feste):
            gef = feste[i].find(r, pos)
            if gef >= 0:
                pos = gef + len(r)
                break
            i, pos = i + 1, 0
        else:
            return False
    return True


def kopien(wurzel: Path | str, ziel: str, texte: dict | None = None) -> list[str]:
    """Texte der Zielplattform, die im Code noch als Zeichenkette stehen: ["pfad:zeile: Text", …].
    Ein Text zählt als kopiert, wenn eine Zeichenkette genau so lautet (Platzhalter beliebig) oder – bei
    Sätzen ab 12 Zeichen ohne Platzhalter – ihn enthält. Texte unter 4 Zeichen zählen nur, wenn ihr Schlüssel mit
    `symbol_` beginnt (die Zeichen der Symboltabellen); dann muss die Zeichenkette genau so lauten. Als Zusammensetzung („pfad:zeile: Schlüssel (Bruchstück) –
    …“) zählt ein festes Stück einer Zeichenkette (Teil zwischen Einsetzungen, ohne Leerraum am Rand), das ein
    Stück eines Textes ist und als Satzteil taugt (`_ist_satzteil`) – der Code baut den Text dann aus Teilen
    zusammen, statt `Texte.*` zu nehmen."""
    wurzel = Path(wurzel)
    ziel = ZIEL_NAMEN[ziel]
    texte = texte if texte is not None else lade(wurzel / TEXTE_JSON)
    eigene = ZIELE[ziel][0]
    kandidaten: list[tuple[str, re.Pattern, bool, str]] = []
    stuecke: list[tuple[str, str]] = []        # (Schlüssel, festes Stück eines Textes)
    reihen: list[tuple[str, list[str]]] = []   # Texte mit Platzhaltern: ihre festen Stücke der Reihe nach
    ganze: set[str] = set()                    # Texte ohne Platzhalter: ein Literal, das so lautet, ist keine Zusammensetzung
    for k, w in texte.items():
        gesehen: set[str] = set()
        for p in eigene:
            f = fassung(w, p)
            if f is None:
                continue
            for t in _alle_zeichenketten(f):
                if t in gesehen:
                    continue
                gesehen.add(t)
                m = _muster(t)
                if m is None and k.startswith("symbol_") and t.strip():
                    m = re.compile(re.escape(t.strip()))      # Zeichen für Symbole: kurz, aber ein eigener Text
                if m is not None:
                    kandidaten.append((k, m, "{" not in t and len(t) >= 12 and " " in t, t))
                teile = _teile(t)
                if len(teile) == 1 and teile[0][0] == "t":
                    ganze.add(t.strip())
                feste = [x.strip() for a, x in teile if a == "t" and x.strip()]
                stuecke += [(k, x) for x in feste]
                if any(a == "p" for a, _ in teile) and len(feste) >= 2 and sum(map(len, feste)) >= 8:
                    reihen.append((k, feste))
    treffer = []
    for pfad, art in _quelldateien(wurzel, ziel):
        literale = (_literale_python(pfad) if art == "py" else _literale_xml(pfad) if art == "xml"
                    else _literale_regex(pfad))
        kennungen = _kennung_zeilen(pfad)
        ausnahmen = _ausnahmezeilen(pfad)
        rel = pfad.relative_to(wurzel).as_posix()
        gemeldet: set[int] = set()
        datei: list[tuple[int, str]] = []
        je_zeile: dict[int, list[str]] = {}      # feste Stücke aller Literale einer Zeile, der Reihe nach (`"+ " + n + " weitere"`)
        for zeile, lit, feste in literale:
            if zeile in kennungen or zeile in ausnahmen:
                continue
            je_zeile.setdefault(zeile, []).extend(feste)
            s = lit.strip()
            for k, m, enthalten, t in kandidaten:
                if m.fullmatch(s) or (enthalten and t in lit):
                    datei.append((zeile, f"{rel}:{zeile}: {k} – „{s[:60]}“"))
                    gemeldet.add(zeile)
                    break
            else:
                for f in feste:
                    f = f.strip()
                    if not f or f in ganze or not _ist_satzteil(f):
                        continue
                    passend = [(x != f, len(k), k) for k, x in stuecke if f in x]   # lieber der Text, der genau so beginnt
                    if passend:
                        datei.append((zeile, f"{rel}:{zeile}: {min(passend)[2]} ({BRUCHSTUECK}) – „{f[:60]}“"))
                        gemeldet.add(zeile)
                        break
        for zeile, feste in je_zeile.items():
            k = None if zeile in gemeldet else next((k for k, r in reihen if _in_reihe(r, feste)), None)
            if k is not None:
                zeigt = " … ".join(x.strip() for x in feste if x.strip())[:60]
                datei.append((zeile, f"{rel}:{zeile}: {k} ({BRUCHSTUECK}) – „{zeigt}“"))
        treffer += [t for _, t in sorted(datei)]
    return treffer


def pruefen(wurzel: Path | str = WURZEL) -> list[str]:
    """Probleme: veraltete oder von Hand geänderte erzeugte Dateien, kopierte Texte auf Plattformen, die schon eine
    erzeugte Datei haben. Leere Liste = in Ordnung."""
    wurzel = Path(wurzel)
    try:
        texte = lade(wurzel / TEXTE_JSON)
    except TexteFehler as e:
        return [str(e)]
    probleme = []
    for pfad, inhalt in erzeuge(texte).items():
        datei = wurzel / pfad
        if datei.exists() and datei.read_bytes() != inhalt.encode("utf-8"):
            probleme.append(f"{pfad}: passt nicht zu {TEXTE_JSON} – neu erzeugen: python3 tools/gemeinsam_texte.py")
    for ziel in plattformen_mit_datei(wurzel):
        for t in kopien(wurzel, ziel, texte):
            if f"({BRUCHSTUECK})" in t:
                probleme.append(f"{t} ist ein Teil eines Textes aus {TEXTE_JSON}, den der Code zusammensetzt – den "
                                f"ganzen Text aus `Texte` nehmen (oder einen neuen Text anlegen)")
            else:
                probleme.append(f"{t} steht noch als Zeichenkette im Code – `Texte` aus der erzeugten Datei nehmen")
    return probleme


# --------------------------------------------------------------------------- Kommandozeile
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Texte aus gemeinsam/texte.json erzeugen und prüfen")
    ap.add_argument("--pruefen", action="store_true", help="nur prüfen, nichts schreiben (Exit 1 bei Befund)")
    ap.add_argument("--anlegen", metavar="PLATTFORM", choices=sorted(ZIEL_NAMEN),
                    help="Zieldatei(en) einer Plattform anlegen (linux, android, apple, windows)")
    ap.add_argument("--kopien", metavar="PLATTFORM", choices=sorted(ZIEL_NAMEN),
                    help="Texte zeigen, die auf der Plattform noch als Zeichenkette im Code stehen")
    ap.add_argument("--wurzel", default=str(WURZEL), help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    wurzel = Path(a.wurzel)
    try:
        if a.kopien:
            zeilen = kopien(wurzel, a.kopien)
            print("\n".join(zeilen) if zeilen else "keine kopierten Texte")
            print(f"{len(zeilen)} Treffer", file=sys.stderr)
            return 0
        if a.pruefen:
            probleme = pruefen(wurzel)
            for p in probleme:
                print(p, file=sys.stderr)
            if not probleme:
                print("texte: in Ordnung (erzeugte Dateien: " + (", ".join(plattformen_mit_datei(wurzel)) or "noch keine")
                      + ")")
            return 1 if probleme else 0
        geaendert = erzeugen(wurzel, a.anlegen)
        print("\n".join(f"geschrieben: {p}" for p in geaendert) if geaendert else "nichts zu ändern")
        return 0
    except TexteFehler as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
