"""linux/get.sh und linux/install.sh.
Start: python3 -m unittest linux/test_install.py
"""
import hashlib
import json
import shutil
import subprocess
import tempfile
import sys
import unittest
from pathlib import Path

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
from test_hilfe import (HERE, OLD_CONKYRC)  # noqa: E402


FAKE_CURL = """#!/bin/sh
out="" proto="" tls=""
while [ $# -gt 0 ]; do
  case "$1" in -o) out=$2; shift 2;; --proto) proto=$2; shift 2;; --tlsv1.2) tls=1; shift;; -*) shift;; *) url=$1; shift;; esac
done
# ohne diese Optionen folgte curl auch einer Weiterleitung auf http:// (SI-5)
[ "$proto" = "=https" ] && [ -n "$tls" ] || exit 2
case "$url" in *api.github.com*) f=$FAKE_SITE/release.json;; *) f=$FAKE_SITE/${url##*/};; esac
[ -f "$f" ] || exit 22
if [ -n "$out" ]; then cat "$f" > "$out"; else cat "$f"; fi
"""


class Installer(unittest.TestCase):
    """SI-9: get.sh installiert nur mit bestandener Prüfsumme."""

    def run_get(self, sums="richtig", sha256sum=True, curl=True, apt=False):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            bin_dir, site = d / "bin", d / "site"
            bin_dir.mkdir()
            site.mkdir()
            tools = ["sh", "cat", "grep", "head", "sed", "mktemp", "rm", "tar", "gzip", "id"]
            for t in tools + (["sha256sum"] if sha256sum else []):
                (bin_dir / t).symlink_to(shutil.which(t))
            (bin_dir / "python3").symlink_to(sys.executable)
            scripts = [("conky", "#!/bin/sh\n"), ("secret-tool", "#!/bin/sh\n"),
                       ("wget", f"#!/bin/sh\necho \"$@\" >> '{d}/wget'\n")]
            if curl:
                scripts.append(("curl", FAKE_CURL))
            if apt:
                # apt-get legt curl an, wenn es verlangt wird
                (d / "curl").write_text(FAKE_CURL)
                (d / "curl").chmod(0o755)
                scripts += [("sudo", '#!/bin/sh\nexec "$@"\n'),
                            ("apt-get", f"#!/bin/sh\ncase \" $* \" in *' curl '*) "
                                        f"{shutil.which('cp')} '{d}/curl' '{bin_dir}/curl';; esac\n")]
            for name, body in scripts:
                (bin_dir / name).write_text(body)
                (bin_dir / name).chmod(0o755)
            pkg = "stundenplan-widget-linux-9.9.9"
            (d / pkg / "linux").mkdir(parents=True)
            (d / pkg / "linux" / "install.sh").write_text(f"echo installiert > '{d}/installiert'\n")
            subprocess.run(["tar", "-C", d, "-czf", site / f"{pkg}.tar.gz", pkg], check=True)
            (site / "release.json").write_text(
                f'{{"browser_download_url": "https://example.invalid/dl/{pkg}.tar.gz"}}\n')
            if sums:
                digest = hashlib.sha256((site / f"{pkg}.tar.gz").read_bytes()).hexdigest()
                (site / "SHA256SUMS.txt").write_text(f"{digest if sums == 'richtig' else '0' * 64}  {pkg}.tar.gz\n")
            r = subprocess.run([shutil.which("sh"), HERE / "get.sh"], capture_output=True, text=True,
                               env={"PATH": str(bin_dir), "FAKE_SITE": str(site), "HOME": str(d)},
                               start_new_session=True, stdin=subprocess.DEVNULL)
            self.assertFalse((d / "wget").exists(), "get.sh darf nie mit wget laden (SI-5)")
            return r.returncode, r.stdout + r.stderr, (d / "installiert").exists()

    def test_with_matching_checksum(self):
        code, out, installed = self.run_get()
        self.assertEqual((0, True), (code, installed), out)

    def test_aborts_without_checksum(self):
        for kwargs, message in ((dict(sums=None), "ließ sich nicht laden"), (dict(sums="falsch"), "stimmt nicht"),
                                (dict(sha256sum=False), "sha256sum fehlt")):
            code, out, installed = self.run_get(**kwargs)
            self.assertEqual((1, False), (code, installed), out)
            self.assertIn(message, out)

    def test_installs_curl_instead_of_loading_with_wget(self):
        code, out, installed = self.run_get(curl=False, apt=True)
        self.assertEqual((0, True), (code, installed), out)
        code, out, installed = self.run_get(curl=False)
        self.assertEqual((1, False), (code, installed), out)
        self.assertIn("curl", out)


class InstallSkript(unittest.TestCase):
    """install.sh kopiert alle Module (außer den Tests), legt den Menüeintrag an und übernimmt alte Widgets."""

    @staticmethod
    def installieren(d: Path):
        """install.sh mit einem eigenen HOME und nur den nötigen Werkzeugen; gibt (Ergebnis, Datenordner) zurück."""
        bin_dir = d / "bin"
        bin_dir.mkdir()
        for t in ("sh", "mkdir", "cp", "chmod", "cat", "dirname", "rm"):
            (bin_dir / t).symlink_to(shutil.which(t))
        (bin_dir / "python3").symlink_to(sys.executable)
        (bin_dir / "git").write_text("#!/bin/sh\necho linux-v2.1.0-3-gabc1234\n")   # Installation aus git
        (bin_dir / "git").chmod(0o755)
        (bin_dir / "secret-tool").write_text("#!/bin/sh\nexit 1\n")
        (bin_dir / "secret-tool").chmod(0o755)
        r = subprocess.run([shutil.which("sh"), HERE / "install.sh"], capture_output=True, text=True,
                           env={"PATH": str(bin_dir), "HOME": str(d)}, stdin=subprocess.DEVNULL)
        return r, d / ".local" / "share" / "stundenplan-widget"

    def test_install_creates_menu_entry_and_adopts_widgets(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            data = d / ".local" / "share" / "stundenplan-widget"
            data.mkdir(parents=True)
            (data / "stundenplan.conkyrc").write_text(OLD_CONKYRC)
            (d / ".config" / "stundenplan-widget").mkdir(parents=True)
            (d / ".config" / "stundenplan-widget" / "config.json").write_text('{"accounts": []}')
            r, data = self.installieren(d)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            desktop = (d / ".local/share/applications/de.stundenplanwidget.Einstellungen.desktop").read_text()
            self.assertIn(f'Exec=python3 "{data}/einstellungen.py"', desktop)
            self.assertEqual("2.1.0-3-gabc1234", (data / "VERSION").read_text().strip())   # für „Info zu …“
            self.assertTrue((d / ".local/share/icons/hicolor/scalable/apps/stundenplan-widget.svg").exists())
            self.assertTrue((data / "einstellungen.py").exists())
            self.assertFalse((data / "stundenplan.conkyrc").exists())
            self.assertTrue((data / "widgets" / "stundenplan.conkyrc").exists())
            cfg = json.loads((d / ".config" / "stundenplan-widget" / "config.json").read_text())
            self.assertEqual(["stundenplan"], [w["name"] for w in cfg["widgets"]])

    def test_empty_folder_gets_every_module_and_each_one_imports(self):
        """Neue Installation: jedes Modul von linux/ (nicht die Tests) liegt im Datenordner, und jedes lässt sich dort laden –
        ein vergessenes Modul fiele sonst erst beim ersten Conky-Lauf auf."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / ".config" / "stundenplan-widget").mkdir(parents=True)   # eingerichtet: sonst fragt install.sh im Terminal
            (d / ".config" / "stundenplan-widget" / "config.json").write_text('{"accounts": []}')
            r, data = self.installieren(d)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            quellen = sorted(p.stem for p in HERE.glob("*.py") if not p.name.startswith("test_"))
            self.assertIn("konfig", quellen)
            self.assertEqual(quellen, sorted(p.stem for p in data.glob("*.py")))
            self.assertEqual([], sorted(p.name for p in data.glob("test_*")))
            code = "import sys; sys.path.insert(0, sys.argv[1]); " + "; ".join(f"import {m}" for m in quellen)
            r = subprocess.run([sys.executable, "-c", code, str(data)], capture_output=True, text=True, cwd=d,
                               env={"HOME": str(d), "PATH": "/nonexistent"})   # eigener HOME: nichts an der echten Installation
            self.assertEqual(0, r.returncode, r.stderr)
