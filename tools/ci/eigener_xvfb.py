"""Einen eigenen Xvfb auf einer freien Displaynummer starten (für tools/ci/linux_bilder.py).

Das Skript fotografiert den ganzen Bildschirm (ImageMagick `import -window root`). Damit es nie den Bildschirm eines Rechners mit
echten Fenstern erwischt (SI-7), ignoriert es ein geerbtes DISPLAY und arbeitet nur auf einem Xvfb, den es selbst gestartet hat;
die Nummer sucht Xvfb selbst aus (`-displayfd`).
"""
import os
import select
import subprocess
import time


def starten(xvfb: str = "Xvfb", groesse: str = "1280x1024x24", warten: float = 30.0):
    """(Prozess, DISPLAY) eines neuen Xvfb, sobald er bereit ist. Wirft RuntimeError, wenn er nicht startet."""
    lesen, schreiben = os.pipe()
    try:
        prozess = subprocess.Popen([xvfb, "-displayfd", str(schreiben), "-screen", "0", groesse, "-nolisten", "tcp"],
                                   pass_fds=(schreiben,), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    except OSError as fehler:
        os.close(lesen)
        os.close(schreiben)
        raise RuntimeError(f"Xvfb lässt sich nicht starten: {fehler}") from fehler
    os.close(schreiben)
    try:
        zeile = b""
        ende = time.monotonic() + warten
        while not zeile.endswith(b"\n"):
            uebrig = ende - time.monotonic()
            if uebrig <= 0 or not select.select([lesen], [], [], uebrig)[0]:
                raise RuntimeError("Xvfb meldet seine Displaynummer nicht")
            teil = os.read(lesen, 64)
            if not teil:
                raise RuntimeError("Xvfb endete, bevor er bereit war")
            zeile += teil
        nummer = zeile.strip().decode("ascii")
        if not nummer.isdigit():
            raise RuntimeError(f"Xvfb meldet keine Displaynummer: {nummer!r}")
        return prozess, ":" + nummer
    except BaseException:
        beenden(prozess)
        raise
    finally:
        os.close(lesen)


def beenden(prozess):
    if prozess is None or prozess.poll() is not None:
        return
    prozess.terminate()
    try:
        prozess.wait(timeout=10)
    except subprocess.TimeoutExpired:
        prozess.kill()
        prozess.wait()
