# /// script
# requires-python = ">=3.10"
# dependencies = ["pyoxipng==9.1.1", "pillow==11.3.0"]
# ///
"""Die Mockups zum Konzept sperrbildschirm.md rendern: jede <section id="sb-n"> aus mockups.html wird sb-n.png.

Farben, Abstände und Schrift wie docs/gestaltung/muster.png (tools/muster_bild.py): Der Block „tokens“
kommt aus docs/gestaltung/tokens.json, die Schrift wird nur beim Erzeugen eingebettet. Das Bild wird
auf den Inhalt zugeschnitten.

    uv run konzepte/erledigt/sperrbildschirm/bilder.py            alle Tafeln
    uv run konzepte/erledigt/sperrbildschirm/bilder.py sb-1 sb-2  nur diese
"""
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import muster_bild  # noqa: E402

QUELLE = HIER / "mockups.html"
BREITE, HOEHE, SKALIERUNG, RAND = 1200, 900, 2, 24
GRUND = (0xD9, 0xDB, 0xE4)


def zuschneiden(roh: Path, ziel: Path) -> None:
    import oxipng
    from PIL import Image, ImageChops

    bild = Image.open(roh).convert("RGB")
    box = ImageChops.difference(bild, Image.new("RGB", bild.size, GRUND)).point(lambda v: 255 if v > 6 else 0).getbbox()
    if not box:
        raise SystemExit(f"{ziel.name}: leeres Bild")
    r = RAND * SKALIERUNG
    box = (max(box[0] - r, 0), max(box[1] - r, 0), min(box[2] + r, bild.width), min(box[3] + r, bild.height))
    puffer = io.BytesIO()
    bild.crop(box).save(puffer, "PNG")
    ziel.write_bytes(oxipng.optimize_from_memory(puffer.getvalue(), level=6, strip=oxipng.StripChunks.safe()))


def main(argv: list[str]) -> int:
    tokens = json.loads(muster_bild.TOKENS.read_text(encoding="utf-8"))
    html = muster_bild.quelle_erneuern(QUELLE.read_text(encoding="utf-8"), tokens)
    QUELLE.write_text(html, encoding="utf-8")
    tafeln = argv or re.findall(r'<section class="tafel" id="([^"]+)"', html)
    seite = html.replace("</style>", muster_bild.schrift_css("Inter") + "\n</style>", 1)
    with tempfile.TemporaryDirectory(prefix="sperrbildschirm-") as tmp:
        datei = Path(tmp) / "mockups.html"
        datei.write_text(seite, encoding="utf-8")
        for name in tafeln:
            roh = Path(tmp) / f"{name}.png"
            cmd = [muster_bild.browser_finden(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
                   f"--user-data-dir={tmp}/profil", "--font-render-hinting=none",
                   f"--force-device-scale-factor={SKALIERUNG}", f"--window-size={BREITE},{HOEHE}",
                   "--virtual-time-budget=3000", f"--screenshot={roh}", f"{datei.as_uri()}#{name}"]
            erg = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if not roh.exists():
                raise SystemExit(f"{name}: Chrome hat kein Bild erzeugt:\n{erg.stderr}")
            ziel = HIER / f"{name}.png"
            zuschneiden(roh, ziel)
            print(f"{ziel.relative_to(ROOT)} ({ziel.stat().st_size} Bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
