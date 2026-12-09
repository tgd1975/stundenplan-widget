# /// script
# requires-python = ">=3.10"
# dependencies = ["pyoxipng==9.1.1", "pillow==11.3.0"]
# ///
"""docs/gestaltung/muster.png aus docs/gestaltung/muster.html rendern.

Die Quelle ist muster.html. Ihr Block „tokens“ (Farben, Abstände, Radien) kommt aus tokens.json;
dieses Werkzeug schreibt ihn bei jedem Lauf neu, damit Bild und Farben nicht auseinanderlaufen.
Gerendert wird mit dem Chrome oder Chromium dieses Rechners (ohne Fenster, Skalierung 2). Die Schrift
lädt das Werkzeug wie tools/make_logo.py nur hier, beim Erzeugen, von Google Fonts (SIL Open Font
License) und bettet sie in eine Kopie der Seite ein; das fertige Bild und die Website laden nichts.

    uv run tools/muster_bild.py                      Block „tokens“ erneuern, muster.png rendern
    uv run tools/muster_bild.py --pruefen            nur prüfen, ob der Block zu tokens.json passt
    uv run tools/muster_bild.py --schrift Lexend     andere Schrift (Voreinstellung: Inter)

Nur fiktive Daten (gemeinsam/fiktiv.json). Das Bild wird nicht von Hand retuschiert.
"""
import argparse
import base64
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GESTALTUNG = ROOT / "docs" / "gestaltung"
QUELLE = GESTALTUNG / "muster.html"
ZIEL = GESTALTUNG / "muster.png"
TOKENS = GESTALTUNG / "tokens.json"

FARBEN = ["bg", "surface", "ink", "muted", "faded", "line", "accent", "now", "cancel", "change", "exam", "on-status"]
MASSE = ["space-1", "space-2", "space-3", "space-4", "space-5",
         "radius-bar", "radius-row", "radius-card", "radius-widget", "radius-pill"]
BLOCK = re.compile(r"/\* tokens:start \*/\n.*?/\* tokens:end \*/", re.S)
BREITE, HOEHE, SKALIERUNG = 1464, 376, 2
BROWSER = ["google-chrome", "chromium", "chromium-browser", "chrome"]


def tokens_block(tokens: dict) -> str:
    """Der CSS-Block der Seite aus tokens.json: Farben je Design, Abstände und Radien."""
    farben = {t["name"]: t["value"] for t in tokens["color"]["tokens"]}
    zeilen = ["/* tokens:start */"]
    for klasse, design in (("hell", "light"), ("dunkel", "dark")):
        werte = " ".join(f"--{n}: {farben[n][design]};" for n in FARBEN)
        zeilen.append(f".{klasse} {{ {werte} }}")
    masse = {t["name"]: t["value"] for g in ("spacing", "radius") for t in tokens[g]["tokens"]}
    zeilen.append(":root { " + " ".join(f"--{n}: {masse[n]};" for n in MASSE) + " }")
    zeilen.append("/* tokens:end */")
    return "\n".join(zeilen)


def quelle_erneuern(html: str, tokens: dict) -> str:
    if not BLOCK.search(html):
        raise SystemExit("muster.html: Block „tokens:start … tokens:end“ fehlt")
    return BLOCK.sub(lambda _: tokens_block(tokens), html, count=1)


def schrift_css(familie: str) -> str:
    """@font-face-Regeln mit eingebetteter Schrift (Regular, Semibold, Bold); nur beim Erzeugen aus dem Netz."""
    api = f"https://fonts.googleapis.com/css2?family={familie}:wght@400;600;700"
    anfrage = urllib.request.Request(api, headers={"User-Agent": "muster_bild"})
    css = urllib.request.urlopen(anfrage, timeout=30).read().decode()

    def einbetten(m: re.Match) -> str:
        daten = urllib.request.urlopen(m.group(1), timeout=30).read()
        return f"url(data:font/ttf;base64,{base64.b64encode(daten).decode()})"

    css = re.sub(r"url\((https://[^)]+\.ttf)\)", einbetten, css)
    return css + f"\n:root {{ --schrift: '{familie}', sans-serif; }}"


def browser_finden() -> str:
    for name in BROWSER:
        pfad = shutil.which(name)
        if pfad:
            return pfad
    raise SystemExit("Kein Chrome oder Chromium gefunden")


def rendern(html: str, familie: str, ziel: Path) -> None:
    seite = html.replace("</style>", schrift_css(familie) + "\n</style>", 1)
    with tempfile.TemporaryDirectory(prefix="muster-") as tmp:
        datei = Path(tmp) / "muster.html"
        rohbild = Path(tmp) / "muster.png"
        datei.write_text(seite, encoding="utf-8")
        cmd = [browser_finden(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
               f"--user-data-dir={tmp}/profil", "--font-render-hinting=none",
               f"--force-device-scale-factor={SKALIERUNG}", f"--window-size={BREITE},{HOEHE}",
               "--virtual-time-budget=3000", f"--screenshot={rohbild}", datei.as_uri()]
        erg = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if not rohbild.exists():
            raise SystemExit(f"Chrome hat kein Bild erzeugt:\n{erg.stderr}")
        optimieren(rohbild, ziel)


def optimieren(quelle: Path, ziel: Path) -> None:
    import io

    import oxipng
    from PIL import Image

    bild = Image.open(quelle).convert("RGB")
    if bild.size != (BREITE * SKALIERUNG, HOEHE * SKALIERUNG):
        raise SystemExit(f"Unerwartete Größe {bild.size}")
    puffer = io.BytesIO()
    bild.save(puffer, "PNG")
    ziel.write_bytes(oxipng.optimize_from_memory(puffer.getvalue(), level=6, strip=oxipng.StripChunks.safe()))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pruefen", action="store_true", help="nur prüfen, ob muster.html zu tokens.json passt")
    ap.add_argument("--schrift", default="Inter", help="Google-Fonts-Familie (Voreinstellung: Inter)")
    args = ap.parse_args(argv)
    tokens = json.loads(TOKENS.read_text(encoding="utf-8"))
    html = QUELLE.read_text(encoding="utf-8")
    neu = quelle_erneuern(html, tokens)
    if args.pruefen:
        if neu != html:
            print("muster.html passt nicht zu tokens.json – uv run tools/muster_bild.py")
            return 1
        print("muster.html passt zu tokens.json")
        return 0
    if neu != html:
        QUELLE.write_text(neu, encoding="utf-8")
        print("Block „tokens“ in muster.html erneuert")
    rendern(neu, args.schrift, ZIEL)
    print(f"{ZIEL.relative_to(ROOT)} geschrieben ({ZIEL.stat().st_size} Bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
