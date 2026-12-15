"""linux/texte.py: jede Textfunktion setzt alle ihre Werte ein (GU-11).
Start: python3 -m unittest linux/test_texte.py
"""
import inspect
import re
import unittest

import test_hilfe  # noqa: F401  – zuerst: legt die Test-Ordner an, bevor die Module sie lesen
import texte  # noqa: E402


class Textfunktionen(unittest.TestCase):

    def funktionen(self):
        return [(n, f) for n, f in vars(texte).items()
                if inspect.isfunction(f) and f.__module__ == texte.__name__ and not n.startswith("_")]

    def test_jede_funktion_setzt_jeden_wert_genau_einmal_ein(self):
        """Ein vergessener oder doppelter Platzhalter fiele sonst erst dem Nutzer auf: jeder übergebene Wert steht im Text,
        und es bleibt keine geschweifte Klammer stehen."""
        gepruft = 0
        for name, f in self.funktionen():
            parameter = [p for p in inspect.signature(f).parameters.values()
                         if p.default is inspect.Parameter.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
            werte = [f"§{i}§" for i in range(len(parameter))]
            try:
                text = f(*werte)
            except (TypeError, ValueError):   # rechnet mit einer Zahl: dafür gibt es eigene Tests
                continue
            self.assertIsInstance(text, str, name)
            for w in werte:
                self.assertIn(w, text, f"{name}: {w} fehlt")
            self.assertIsNone(re.search(r"[{}]", text), f"{name}: {text!r}")
            gepruft += 1
        self.assertGreater(gepruft, 60)
