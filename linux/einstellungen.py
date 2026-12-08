#!/usr/bin/env python3
"""Einstellungen für stundenplan-widget unter Linux – Fenster mit GTK 4 und libadwaita.

Zugänge, Kinder (Anzeigename, Geburtstag), Anzeige und Design, Widgets (anlegen, Ecke, entfernen).
Jede Änderung wird sofort gespeichert; laufende Widgets laden dabei neu.
Ohne GTK 4/libadwaita öffnet sich die Einrichtung im Terminal (stundenplan.py setup).

Für Bildschirmfotos: einstellungen.py --bild DATEI.png [--seite zugaenge|kinder|anzeige|widgets] [--dunkel|--hell]
"""
import argparse
import os
import secrets
import shutil
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feste  # noqa: E402
import stundenplan as sp  # noqa: E402
import untis as u  # noqa: E402

APP_ID = "de.stundenplanwidget.Einstellungen"
WIDGET_ARTEN = ["uebersicht", "stundenplan", "hausuebungen", "tests", "klassenbuch", "abwesenheiten",
                "mitteilungen", "sammel"]
WIDGET_ARTEN_TEXT = ["Übersicht", "Stundenplan", "Hausübungen", "Tests", "Klassenbucheinträge", "Abwesenheiten",
                     "Mitteilungen", "Sammel"]
WIDGET_ARTEN_INFO = {   # Untertitel der Auswahl „Inhalt“
    "uebersicht": "Das Wichtigste: Nachrichten, Änderungen, Tests, fällige Hausübungen, Klassenbucheinträge, "
                  "Abwesenheiten.",
    "stundenplan": "Heutiger Schultag – nach der letzten Stunde der nächste.",
    "hausuebungen": "Offene Hausübungen nach Fälligkeit, danach erledigte.",
    "tests": "Tests und Schularbeiten der nächsten sechs Wochen.",
    "klassenbuch": "Klassenbucheinträge der letzten 30 Tage.",
    "abwesenheiten": "Abwesenheiten und Verspätungen der letzten 30 Tage.",
    "mitteilungen": "Nachrichten des Tages und Mitteilungen – ungelesene immer, gelesene der letzten 30 Tage.",
    "sammel": "Mehrere Bereiche untereinander – du wählst, welche.",
}
INFO_NAME = "Stundenplan-Widget"
INFO_BESCHREIBUNG = "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Schreibtisch."
INFO_INOFFIZIELL = "Inoffizielles Projekt, nicht mit der Untis GmbH verbunden."
INFO_VERSPRECHEN = "Keine Werbung, kein Tracking, keine Server außer WebUntis."
INFO_COPYRIGHT = "© 2026 tgd1975 · MIT-Lizenz"
INFO_VERSIONEN = "Für Fehlermeldungen: Versionen, ohne Namen, Schulen oder Zugänge."


def info_links() -> tuple:
    """Links der Info; „Auf meinem Gerät geprüft“ öffnet die Vorlage schon mit Plattform, Gerät, System und Version."""
    return (("Website", sp.WEBSITE), ("Anleitung für Linux", sp.WEBSITE + "anleitung/linux/"),
            ("Quelltext", "https://github.com/tgd1975/stundenplan-widget"), ("Problem melden", sp.ISSUES),
            (sp.GERAET_LINK_TEXT, sp.geraet_link_hier()))


# Text der Datei LICENSE (sie liegt nicht im Paket; ein Test vergleicht beide)
LIZENZ = """MIT License

Copyright (c) 2026 tgd1975

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
ALLE_ZUSAMMEN = ("uebersicht", "mitteilungen")   # zeigen alle Kinder bzw. Zugänge zugleich statt im Wechsel


def open_terminal_setup() -> int:
    """Ohne GTK 4/libadwaita: die Einrichtung im Terminal öffnen."""
    cmd = [sys.executable, str(Path(sp.__file__).resolve()), "setup"]
    for term, flag in (("x-terminal-emulator", "-e"), ("gnome-terminal", "--"), ("konsole", "-e"),
                       ("xfce4-terminal", "-x"), ("kgx", "--"), ("xterm", "-e")):
        if shutil.which(term):
            subprocess.Popen([term, flag, *cmd], start_new_session=True)
            return 0
    print("GTK 4 und libadwaita fehlen, und kein Terminal gefunden. Einrichtung: " + " ".join(cmd), file=sys.stderr)
    return 1


try:
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk, Gio, GLib, GObject, Graphene, Gtk
except (ImportError, ValueError):
    Gtk = None


def in_thread(work, done):
    """work() im Hintergrund (Netz, Schlüsselbund), done(ergebnis, fehler) danach im GTK-Thread."""
    def run():
        try:
            res, err = work(), None
        except Exception as e:  # noqa: BLE001 – im Fenster anzeigen
            res, err = None, e
        GLib.idle_add(lambda: done(res, err) and False)
    threading.Thread(target=run, daemon=True).start()


def diagnose_schreiben(path) -> str:
    """Die Diagnose in path speichern; gibt den Dateinamen zurück. Das Fenster gibt keine Zeile je Zugang aus (SI-7)."""
    with sp.session_lock():   # wartet auf einen laufenden Abruf: nur eine Sitzung je Konto (RFB-7)
        sp.write_diagnose(sp.load_config(), Path(path), say=lambda _zeile: None)
    return Path(path).name


def diagnose_meldung(name, err) -> tuple:
    """(Text, ist_Fehler) für das Fenster. Nie der Text einer Ausnahme: er kann Pfade, Namen oder Adressen enthalten
    (SI-7). Bei Erfolg nur der Dateiname, ohne Pfad."""
    if err is not None:
        return sp.DIAGNOSE_FEHLER, True
    return f"Gespeichert: {Path(str(name)).name}. {sp.DIAGNOSE_NACHHER.replace(chr(10), ' ')}", False


def debug_info() -> str:
    """Für Fehlermeldungen: Versionen und Sitzung – keine Namen, Schulen oder Zugänge."""
    def run(*cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.splitlines()[0].strip()
        except (OSError, subprocess.SubprocessError, IndexError):
            return "nicht gefunden"
    lines = [f"Stundenplan-Widget {sp.app_version()}",
             f"Python {sys.version.split()[0]}",
             f"Sitzung: {os.environ.get('XDG_CURRENT_DESKTOP', '?')} ({os.environ.get('XDG_SESSION_TYPE', '?')})",
             f"Conky: {run('conky', '--version')}",
             f"secret-tool: {'vorhanden' if shutil.which('secret-tool') else 'fehlt'}"]
    if Gtk:
        lines.insert(2, f"GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}.{Gtk.get_micro_version()}, "
                        f"libadwaita {Adw.get_major_version()}.{Adw.get_minor_version()}.{Adw.get_micro_version()}")
    return "\n".join(lines)


if Gtk:
    def esc(text: str) -> str:
        return GLib.markup_escape_text(text)   # Titel und Beschreibungen in libadwaita sind Markup

    def row(title: str, subtitle: str = "", suffix=None) -> "Adw.ActionRow":
        r = Adw.ActionRow(title=esc(title))
        if subtitle:
            r.set_subtitle(esc(subtitle))
        if suffix is not None:
            suffix.set_valign(Gtk.Align.CENTER)
            r.add_suffix(suffix)
        return r

    def button(label: str = "", icon: str = "", tooltip: str = "", style: str = "", on_click=None) -> "Gtk.Button":
        b = Gtk.Button(label=label) if label else Gtk.Button(icon_name=icon)
        if tooltip:
            b.set_tooltip_text(tooltip)
        if icon and not label:
            b.add_css_class("flat")
        if style:
            b.add_css_class(style)
        if on_click:
            b.connect("clicked", lambda *_: on_click())
        b.set_valign(Gtk.Align.CENTER)
        return b

    def combo(title: str, items, selected: int, on_change) -> "Adw.ComboRow":
        c = Adw.ComboRow(title=title, model=Gtk.StringList.new(list(items)))
        c.set_selected(max(0, selected))
        c.connect("notify::selected", lambda *_: on_change(c.get_selected()))
        return c

    def entry_row(title: str, text: str, on_change, placeholder: str = "", subtitle: str = "") -> "Adw.ActionRow":
        e = Gtk.Entry(text=text, placeholder_text=placeholder, width_chars=18)
        e.connect("changed", lambda *_: on_change(e))
        return row(title, subtitle, e)

    # ------------------------------------------------------------------ Zugang anlegen oder ändern
    class AccountDialog(Adw.Window):
        def __init__(self, parent: "MainWindow", acc: "sp.Account | None"):
            super().__init__(transient_for=parent, modal=True, default_width=520, default_height=640,
                             title="Zugang ändern" if acc else "Zugang hinzufügen")
            self.main = parent
            self.new = acc is None
            self.acc = sp.Account(**vars(acc)) if acc else sp.Account(id=secrets.token_hex(3))
            self.original = acc
            self.class_asked = bool(self.acc.className)
            self.busy = False

            self.cancel_btn = button("Abbrechen", on_click=self.close)
            self.save_btn = button("Prüfen und speichern", style="suggested-action", on_click=self.on_save)
            header = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
            header.pack_start(self.cancel_btn)
            header.pack_end(self.save_btn)

            page = Adw.PreferencesPage()
            # Schule
            g = Adw.PreferencesGroup(title="Schule",
                                     description="Name, Ort oder die Adresse der WebUntis-Seite der Schule")
            self.search = Gtk.SearchEntry(placeholder_text="z. B. Gymnasium Musterstadt", hexpand=True)
            self.search.connect("activate", lambda *_: self.on_search())
            box = Gtk.Box(spacing=6)
            box.append(self.search)
            box.append(button("Suchen", on_click=self.on_search))
            g.add(box)
            page.add(g)
            g = Adw.PreferencesGroup()   # Zeilen stellt libadwaita vor andere Kinder – darum eigene Gruppe
            self.school_row = row("Gewählt", self.school_text())
            g.add(self.school_row)
            self.login_row = entry_row("Login-Name der Schule", self.acc.school, self.on_login_name,
                                       subtitle="steht in der WebUntis-Adresse hinter „school=“")
            self.login_row.set_visible(False)
            g.add(self.login_row)
            self.results = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
            self.results.add_css_class("boxed-list")
            self.results.set_visible(False)
            self.results.connect("row-activated", self.on_pick)
            g.add(self.results)
            page.add(g)
            # Anmeldung
            g = Adw.PreferencesGroup(title="Anmeldung", description="Schüler- oder Eltern-Zugang. Das Passwort "
                                     "liegt nur im Schlüsselbund des Systems.")
            self.user = Gtk.Entry(text=self.acc.user, width_chars=22)
            g.add(row("Benutzername", "", self.user))
            self.password = Gtk.PasswordEntry(show_peek_icon=True, width_chars=22)
            if not self.new:
                self.password.set_property("placeholder-text", "unverändert")
            self.password.connect("activate", lambda *_: self.on_save())
            g.add(row("Passwort", "", self.password))
            self.klasse = Gtk.Entry(text=self.acc.className, placeholder_text="z. B. 8b", width_chars=10)
            self.klasse_row = row("Klasse", "Nur nötig, wenn der Stundenplan des Kontos gesperrt ist – dann zeigt "
                                  "das Widget den Klassenplan.", self.klasse)
            self.klasse_row.set_visible(self.class_asked)
            g.add(self.klasse_row)
            page.add(g)
            # Rückmeldung
            g = Adw.PreferencesGroup()
            self.spinner = Gtk.Spinner()
            self.status = Gtk.Label(wrap=True, xalign=0, selectable=True)
            sbox = Gtk.Box(spacing=8)
            sbox.append(self.spinner)
            sbox.append(self.status)
            g.add(sbox)
            self.anyway_btn = button("Ohne erfolgreiche Prüfung speichern", on_click=lambda: self.store(None))
            self.anyway_btn.set_visible(False)
            self.anyway_btn.set_halign(Gtk.Align.START)
            g.add(self.anyway_btn)
            page.add(g)

            tv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            tv.append(header)
            page.set_vexpand(True)
            tv.append(page)
            self.set_content(tv)
            (self.user if self.acc.school else self.search).grab_focus()

        def school_text(self) -> str:
            if not self.acc.school:
                return "noch keine"
            return f"{self.acc.school} – {self.acc.server}" if self.acc.server else self.acc.school

        def say(self, text: str, error=False, busy=False):
            self.status.set_text(text)
            (self.status.add_css_class if error else self.status.remove_css_class)("error")
            self.spinner.set_spinning(busy)
            self.busy = busy
            self.save_btn.set_sensitive(not busy)

        def on_login_name(self, e):
            self.acc.school = e.get_text().strip()
            self.school_row.set_subtitle(self.school_text())

        def on_search(self):
            q = self.search.get_text().strip()
            if not q or self.busy:
                return
            if sp._looks_like_address(q):
                server = u.normalize_server(q)
                if server and not u.url_allowed(server):
                    self.say(u.HTTPS_ONLY, error=True)
                    return
                self.acc.server = server.replace("https://", "")
                self.acc.school = u.school_from_url(q)
                self.login_row.set_visible(not self.acc.school)
                self.school_row.set_subtitle(self.school_text())
                self.results.set_visible(False)
                self.say("")
                return
            self.say("Suche …", busy=True)
            in_thread(lambda: u.search_schools(q), self.show_results)

        def show_results(self, schools, err):
            self.say("")
            while (child := self.results.get_first_child()) is not None:
                self.results.remove(child)
            if err:
                self.say(str(err), error=True)
                return True
            if not schools:
                self.say("Keine Schule gefunden – anders schreiben oder den Ort versuchen.", error=True)
                return True
            for s in schools[:20]:
                r = Adw.ActionRow(title=esc(s.get("displayName", "")),
                                  subtitle=esc(s.get("address", "")), activatable=True)
                r.school = s
                self.results.append(r)
            if len(schools) > 20:
                self.say(f"… und {len(schools) - 20} weitere – genauer suchen")
            self.results.set_visible(True)
            return True

        def on_pick(self, _box, r):
            s = r.school
            self.acc.server = (u.normalize_server(s.get("serverUrl") or "") or s.get("server", "")).replace("https://", "")
            self.acc.school = s.get("loginName", "")
            self.school_row.set_subtitle(f"{s.get('displayName', '')} – {self.acc.server}")
            self.results.set_visible(False)
            self.login_row.set_visible(False)
            self.user.grab_focus()

        def on_save(self):
            if self.busy:
                return
            self.acc.user = self.user.get_text().strip()
            self.acc.className = self.klasse.get_text().strip() if self.klasse_row.get_visible() else ""
            if not (self.acc.server and self.acc.school):
                self.say("Bitte zuerst die Schule suchen und auswählen.", error=True)
                return
            if not self.acc.user:
                self.say("Bitte den Benutzernamen eingeben.", error=True)
                return
            pw = self.password.get_text()
            self.anyway_btn.set_visible(False)
            self.say("Verbinde …", busy=True)

            def work():
                old = sp.load_password(self.original) if (not pw and self.original) else ""
                password = pw or old
                if not password:
                    raise u.UntisError(0, "Bitte das Passwort eingeben.")
                with sp.session_lock():   # nicht neben einem Abruf (RFB-7)
                    return password, u.fetch_account(self.acc.server, self.acc.school, self.acc.user, password,
                                                     self.acc.className)
            in_thread(work, self.tested)

        def tested(self, res, err):
            self.say("")
            if err:
                self.say(str(err), error=True)
                if isinstance(err, u.UntisError) and err.code != 0 and self.password.get_text():
                    self.anyway_btn.set_visible(True)
                return True
            password, data = res
            self.password_ok = password
            if any("timetable" in cd.errors for cd in data.children) and not self.class_asked:
                self.class_asked = True
                self.klasse_row.set_visible(True)
                self.klasse.grab_focus()
                self.say("Der Stundenplan ist für dieses Konto gesperrt. Mit der Klasse lässt sich stattdessen der "
                         "Klassenplan zeigen – eintragen und nochmal speichern (oder leer lassen).")
                return True
            self.say(u.connection_report(data), error=bool(data.error))
            self.store(data)
            return True

        def store(self, data):
            pw = getattr(self, "password_ok", "") or self.password.get_text()
            if not pw:
                self.say("Bitte das Passwort eingeben.", error=True)
                return
            self.say("Speichere im Schlüsselbund …", busy=True)
            acc = self.acc

            def work():
                sp.store_password(acc, pw)
                left = ""
                if self.original and self.original.secret_key != acc.secret_key:
                    try:
                        sp.delete_password(self.original)   # erst nach dem Speichern des neuen
                    except sp.KeyringError as e:
                        left = str(e)   # das neue Passwort ist gespeichert: nicht als „nichts gespeichert“ melden
                if data is not None:
                    sp.save_state(acc, data)
                return left
            in_thread(work, lambda left, err: self.stored(err, left))

        def stored(self, err, left=""):
            if err:
                self.say(f"{err}\nNichts gespeichert.", error=True)
                return True
            self.main.account_saved(self.acc, self.original)
            if left:
                self.main.toast(f"Altes Passwort nicht entfernt: {left}")
            self.close()
            return True

    # ------------------------------------------------------------------ Info
    class AboutWindow(Adw.Window):
        """Symbol, Version, Beschreibung, Links, Lizenz und „Fehlerbehandlung“ (Versionen kopieren, Diagnose)."""

        def __init__(self, parent: "MainWindow"):
            super().__init__(transient_for=parent, modal=True, default_width=480, default_height=760,
                             title="Info zu Stundenplan-Widget")
            self.main = parent
            self.busy = False
            self.debug = debug_info()
            self.chooser = None   # hält den Dateidialog alter GTK-Versionen am Leben

            header = Adw.HeaderBar()
            page = Adw.PreferencesPage()
            page.add(self.build_head())
            page.add(self.build_links())
            page.add(self.build_license())
            page.add(self.build_troubleshooting())
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.append(header)
            box.append(page)
            page.set_vexpand(True)
            self.set_content(box)

        def build_head(self):
            g = Adw.PreferencesGroup()
            head = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=6, margin_bottom=6)
            icon = Gtk.Image(icon_name="stundenplan-widget", pixel_size=96)
            icon.set_margin_bottom(6)
            name = Gtk.Label(label=INFO_NAME, css_classes=["title-1"])
            version = Gtk.Label(label=f"Version {sp.app_version()}", css_classes=["dim-label"])
            head.append(icon)
            head.append(name)
            head.append(version)
            for text in (INFO_BESCHREIBUNG, INFO_INOFFIZIELL, INFO_VERSPRECHEN):
                head.append(Gtk.Label(label=text, wrap=True, justify=Gtk.Justification.CENTER, margin_top=6))
            g.add(head)
            return g

        def build_links(self):
            g = Adw.PreferencesGroup(title="Links")
            for title, url in info_links():
                r = Adw.ActionRow(title=esc(title), activatable=True)
                r.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
                r.connect("activated", lambda _r, url=url: Gio.AppInfo.launch_default_for_uri(url, None))
                g.add(r)
            return g

        def build_license(self):
            g = Adw.PreferencesGroup(title="Lizenz")
            g.add(Adw.ActionRow(title=esc(INFO_COPYRIGHT)))
            ex = Adw.ExpanderRow(title="Lizenztext anzeigen")
            text = Gtk.Label(label=LIZENZ.strip(), wrap=True, selectable=True, xalign=0, css_classes=["caption"],
                             margin_top=8, margin_bottom=8, margin_start=12, margin_end=12)
            holder = Gtk.ListBoxRow(activatable=False, selectable=False, child=text)
            ex.add_row(holder)
            g.add(ex)
            return g

        def build_troubleshooting(self):
            g = Adw.PreferencesGroup(title="Fehlerbehandlung", description=esc(INFO_VERSIONEN))
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            versions = Gtk.Label(label=self.debug, wrap=True, selectable=True, xalign=0, css_classes=["monospace"],
                                 margin_start=12, margin_end=12, margin_top=10, margin_bottom=10)
            frame = Gtk.Box(css_classes=["card"])
            frame.append(versions)
            box.append(frame)
            self.copy_btn = button("Kopieren", on_click=self.on_copy)
            self.copy_btn.set_halign(Gtk.Align.END)
            box.append(self.copy_btn)
            box.append(Gtk.Label(label=sp.DIAGNOSE_VORHER, wrap=True, xalign=0, css_classes=["dim-label"]))
            self.status = Gtk.Label(wrap=True, xalign=0, selectable=True, visible=False)
            box.append(self.status)
            run = Gtk.Box(spacing=12, halign=Gtk.Align.END)
            self.spinner = Gtk.Spinner(visible=False)
            self.diag_btn = button("Diagnose erstellen …", on_click=self.on_diagnose)
            run.append(self.spinner)
            run.append(self.diag_btn)
            box.append(run)
            g.add(box)
            return g

        def on_copy(self):
            self.get_clipboard().set(self.debug)
            self.copy_btn.set_label("Kopiert")
            GLib.timeout_add_seconds(2, lambda: self.copy_btn.set_label("Kopieren") and False)

        def say(self, text: str, error=False):
            self.status.set_text(text)
            self.status.set_visible(bool(text))
            for css in ("error", "dim-label"):
                self.status.remove_css_class(css)
            if error:
                self.status.add_css_class("error")

        def on_diagnose(self):
            if self.busy:
                return
            self.main.save_pending()   # die Diagnose liest die Einstellungen von der Platte
            if not sp.load_config().complete:
                self.say(sp.DIAGNOSE_OHNE_ZUGANG, error=True)
                return
            self.say("")
            self.ask_file(self.run_diagnose)

        def ask_file(self, then):
            """Speichern-Dialog (Vorgabe stundenplan-diagnose.json); then(Pfad) nur, wenn eine Datei gewählt wurde."""
            title = "Diagnose speichern"
            if hasattr(Gtk, "FileDialog"):   # GTK ≥ 4.10
                dlg = Gtk.FileDialog(title=title, initial_name=sp.DIAGNOSE_DATEI)
                json_filter = Gtk.FileFilter(name="JSON-Datei (*.json)")
                json_filter.add_pattern("*.json")
                filters = Gio.ListStore.new(Gtk.FileFilter)
                filters.append(json_filter)
                dlg.set_filters(filters)
                dlg.set_initial_folder(Gio.File.new_for_path(str(Path.home())))

                def saved(d, res):
                    try:
                        f = d.save_finish(res)
                    except GLib.Error:
                        return   # abgebrochen: nichts abrufen
                    then(f.get_path() if f else None)
                dlg.save(self, None, saved)
            else:
                self.chooser = Gtk.FileChooserNative.new(title, self, Gtk.FileChooserAction.SAVE, "Speichern",
                                                         "Abbrechen")
                self.chooser.set_current_name(sp.DIAGNOSE_DATEI)

                def response(c, r):
                    f = c.get_file() if r == Gtk.ResponseType.ACCEPT else None
                    self.chooser = None
                    if f is not None:
                        then(f.get_path())
                self.chooser.connect("response", response)
                self.chooser.show()

        def run_diagnose(self, path):
            if not path:   # ein Ort ohne Pfad (Portal): lieber ablehnen als raten
                self.say(sp.DIAGNOSE_FEHLER, error=True)
                return
            self.busy = True
            self.diag_btn.set_sensitive(False)
            self.spinner.set_visible(True)
            self.spinner.start()
            self.say(sp.DIAGNOSE_LAEUFT)

            def done(name, err):
                self.busy = False
                self.diag_btn.set_sensitive(True)
                self.spinner.stop()
                self.spinner.set_visible(False)
                text, fehler = diagnose_meldung(name, err)
                self.say(text, error=fehler)
            in_thread(lambda: diagnose_schreiben(path), done)

    # ------------------------------------------------------------------ Hauptfenster
    class MainWindow(Adw.ApplicationWindow):
        def __init__(self, app, start_page="zugaenge"):
            super().__init__(application=app, title="Stundenplan-Widget", default_width=680, default_height=760)
            self.cfg = sp.load_config_with_widgets()
            self.save_timer = 0
            self.toasts = Adw.ToastOverlay()
            self.stack = Adw.ViewStack(vexpand=True)
            header = Adw.HeaderBar()
            switcher = Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE)
            header.set_title_widget(switcher)
            self.refresh_btn = button(icon="view-refresh-symbolic", tooltip="Daten jetzt neu laden",
                                      on_click=self.on_refresh)
            header.pack_start(self.refresh_btn)
            menu = Gio.Menu()
            menu.append("Info zu Stundenplan-Widget", "win.about")
            header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, primary=True,
                                           tooltip_text="Hauptmenü"))
            about = Gio.SimpleAction.new("about", None)
            about.connect("activate", lambda *_: self.show_about())
            self.add_action(about)
            self.pages = {}
            for key, title, icon in (("zugaenge", "Zugänge", "system-users-symbolic"),
                                     ("kinder", "Kinder", "avatar-default-symbolic"),
                                     ("anzeige", "Anzeige", "preferences-desktop-appearance-symbolic"),
                                     ("widgets", "Widgets", "view-grid-symbolic")):
                page = Adw.PreferencesPage()
                self.pages[key] = (page, [])
                self.stack.add_titled(page, key, title).set_icon_name(icon)   # libadwaita 1.1
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.append(header)
            box.append(self.stack)
            self.toasts.set_child(box)
            self.set_content(self.toasts)
            self.rebuild()
            self.stack.set_visible_child_name(start_page if self.cfg.accounts else "zugaenge")
            self.connect("close-request", lambda *_: self.save_pending() or False)

        # -------------------------------------------------------- Info
        def show_about(self):
            """Info mit Fehlerbehandlung und Diagnose. Ein eigenes Fenster: der AdwAboutDialog kennt keine Knöpfe."""
            d = AboutWindow(self)
            d.present()
            return d

        # -------------------------------------------------------- Speichern
        def toast(self, text: str):
            self.toasts.add_toast(Adw.Toast(title=esc(text), timeout=3))

        def save_soon(self):
            """Eingaben gesammelt nach einer halben Sekunde speichern (nicht bei jedem Tastendruck neu laden)."""
            if self.save_timer:
                GLib.source_remove(self.save_timer)
            self.save_timer = GLib.timeout_add(500, self.flush)

        def flush(self):
            if self.save_timer:
                GLib.source_remove(self.save_timer)
                self.save_timer = 0
            sp.save_config(self.cfg)
            return False

        def save_pending(self):
            """Beim Schließen nur noch Offenes speichern. Alles andere ist schon gespeichert und die Widgets zeigen es –
            ein erneutes Speichern startete sie ohne Grund alle neu."""
            if getattr(self, "height_timer", 0):
                GLib.source_remove(self.height_timer)
                self.height_timer = 0
                self.height_apply()
            if self.save_timer:
                self.flush()

        def save_now(self, toast=""):
            self.flush()
            if toast:
                self.toast(toast)

        # -------------------------------------------------------- Seiten
        def set_groups(self, key: str, groups):
            page, old = self.pages[key]
            for g in old:
                page.remove(g)
            for g in groups:
                page.add(g)
            self.pages[key] = (page, groups)

        def rebuild(self):
            self.states = {a.id: sp.load_state(a) for a in self.cfg.accounts}
            self.kids = [(a, cd) for a in self.cfg.accounts for cd in self.states[a.id].children]
            self.set_groups("zugaenge", self.build_accounts())
            self.set_groups("kinder", self.build_kids())
            self.set_groups("anzeige", self.build_display())
            self.set_groups("widgets", self.build_widgets())

        def kid_name(self, a, cd) -> str:
            return self.cfg.aliases.get(f"{a.id}:{cd.child.id}") or cd.child.name

        def build_accounts(self):
            g = Adw.PreferencesGroup(title="Zugänge", description="Schüler- und Eltern-Konten bei WebUntis")
            g.set_header_suffix(button("Hinzufügen", on_click=lambda: AccountDialog(self, None).present()))
            try:
                sp.check_keyring()
            except sp.KeyringError as e:
                g.add(row("Schlüsselbund nicht erreichbar", str(e),
                          Gtk.Image(icon_name="dialog-warning-symbolic")))
            if not self.cfg.accounts:
                g.add(row("Noch kein Zugang", "„Hinzufügen“ sucht die Schule und meldet sich bei WebUntis an."))
            for a in self.cfg.accounts:
                st = self.states[a.id]
                kids = ", ".join(self.kid_name(a, cd) for cd in st.children) or "noch keine Daten"
                sub = f"⚠ {st.error}" if st.error else kids
                r = row(a.label, sub)
                r.add_suffix(button(icon="document-edit-symbolic", tooltip="Ändern",
                                    on_click=lambda a=a: AccountDialog(self, a).present()))
                r.add_suffix(button(icon="user-trash-symbolic", tooltip="Entfernen",
                                    on_click=lambda a=a: self.confirm_remove_account(a)))
                g.add(r)
            return [g]

        def build_kids(self):
            g = Adw.PreferencesGroup(title="Kinder", description=esc("Anzeigename im Widget und Geburtstag (für die Ballons)"))
            if not self.kids:
                g.add(row("Noch keine Kinder", "Erscheinen, sobald ein Zugang Daten geladen hat."))
            for a, cd in self.kids:
                key = f"{a.id}:{cd.child.id}"
                ex = Adw.ExpanderRow(title=esc(self.kid_name(a, cd)),
                                     subtitle=esc(
                                         f"{cd.child.name} · Klasse {cd.child.className or '?'}"))

                def on_alias(e, key=key, cd=cd, ex=ex):
                    v = e.get_text().strip()
                    if v and v != cd.child.name:
                        self.cfg.aliases[key] = v
                    else:
                        self.cfg.aliases.pop(key, None)
                    ex.set_title(esc(v or cd.child.name))
                    self.save_soon()

                def on_birthday(e, key=key):
                    v = e.get_text().strip()
                    if not v:
                        self.cfg.birthdays.pop(key, None)
                    elif feste.parse_birthday(v):
                        self.cfg.birthdays[key] = v
                    else:
                        e.add_css_class("error")
                        return
                    e.remove_css_class("error")
                    self.save_soon()
                ex.add_row(entry_row("Anzeigename", self.kid_name(a, cd), on_alias, placeholder=cd.child.name))
                ex.add_row(entry_row("Geburtstag", self.cfg.birthdays.get(key, ""), on_birthday,
                                     placeholder="TT.MM.JJJJ", subtitle="TT.MM. oder TT.MM.JJJJ, leer: keiner"))
                g.add(ex)
            return [g]

        def build_display(self):
            c = self.cfg
            g1 = Adw.PreferencesGroup(title="Inhalt")

            def switch(title, value, setter, subtitle=""):
                sw = Gtk.Switch(active=value)
                sw.connect("notify::active", lambda *_: (setter(sw.get_active()), self.save_now()))
                r = row(title, subtitle, sw)
                r.set_activatable_widget(sw)
                return r
            g1.add(switch("Kürzel statt Namen", c.shortNames, lambda v: setattr(c, "shortNames", v),
                          "Fach und Lehrkraft abgekürzt"))
            g1.add(switch("Lehrkraft anzeigen", c.showTeacher, lambda v: setattr(c, "showTeacher", v)))
            spin = Gtk.SpinButton.new_with_range(5, 240, 5)
            spin.set_value(c.refreshMinutes)
            spin.connect("value-changed", lambda s: (setattr(c, "refreshMinutes", int(s.get_value())), self.save_soon()))
            g1.add(row("Daten neu laden alle … Minuten", "", spin))

            g2 = Adw.PreferencesGroup(title="Design")
            fest_row = combo("Fest", ["keines"] + [feste.FESTIVAL_NAMES[f] for f in feste.FESTIVALS],
                             feste.FESTIVALS.index(c.festival) + 1 if c.festival in feste.FESTIVALS else 0,
                             lambda i: on_fest(i))
            fest_row.set_subtitle("höchstens eines")
            offset = Gtk.SpinButton.new_with_range(-2, 2, 1)
            offset.set_value(c.islamicOffset)
            offset.connect("value-changed", lambda s: (setattr(c, "islamicOffset", int(s.get_value())), self.save_soon()))
            offset_row = row("Ramadan verschieben (Tage)", "Der Beginn hängt von der Mondsichtung ab und kann je nach "
                             "Land oder Gemeinde um einen Tag abweichen.", offset)

            def visibility():
                offset_row.set_visible(c.festival == "ramadan")

            def on_theme(i):
                c.theme = feste.DESIGNS[i]
                self.save_now()

            def on_fest(i):
                c.festival = feste.FESTIVALS[i - 1] if i else ""
                visibility()
                self.save_now()
            theme_row = combo("Design", ["Standard", "Jahreszeiten", *feste.COLOR_THEMES.values()],
                              feste.DESIGNS.index(c.theme), on_theme)
            theme_row.set_subtitle("Farben der Widgets")
            g2.add(theme_row)
            g_fest = Adw.PreferencesGroup(title="Feste", description="Gelten zu jedem Design. Geburtstage sowie "
                                          "Silvester und Neujahr erscheinen immer.")
            g_fest.add(fest_row)
            g_fest.add(offset_row)
            visibility()

            g3 = Adw.PreferencesGroup(title="Dateien")
            g3.add(row("Einstellungen", str(sp.CONFIG_FILE).replace(str(Path.home()), "~"),
                       button("Ordner öffnen", on_click=lambda: self.open_dir(sp.CONFIG_DIR))))
            g3.add(row("Widget-Dateien (Conky)", str(sp.widgets_dir()).replace(str(Path.home()), "~"),
                       button("Ordner öffnen", on_click=lambda: self.open_dir(sp.widgets_dir()))))
            return [g1, g2, g_fest, self.build_layout(), g3]

        def kid_choices(self, widget: str = ""):
            keys = ["alle"] + [f"{a.id}:{cd.child.id}" for a, cd in self.kids]
            names = ["Alle zusammen" if widget in ALLE_ZUSAMMEN else "Alle Kinder"] + \
                [self.kid_name(a, cd) for a, cd in self.kids]
            return keys, names

        def kind_text(self, w) -> str:
            keys, names = self.kid_choices(w.widget)
            if w.kind in keys:
                return "alle " + names[0].split()[1] if w.kind == "alle" else names[keys.index(w.kind)]
            return w.kind

        def build_widgets(self):
            groups = []
            g = Adw.PreferencesGroup(title="Widgets auf dem Schreibtisch",
                                     description="Jedes Widget ist ein eigenes Fenster, 24 px Abstand zum nächsten. "
                                                 "Reihenfolge mit den Pfeilen oder durch Ziehen am Griff ändern; "
                                                 "die Anordnung steht unter „Anzeige“.")
            hb = Gtk.Box(spacing=6)
            if self.cfg.widgets:
                hb.append(button("Alle starten", on_click=self.start_all))
            hb.append(button("Hinzufügen", on_click=self.add_widget))
            g.set_header_suffix(hb)
            if not shutil.which("conky"):
                g.add(row("Conky fehlt", "Installieren, z. B. sudo apt install conky-all",
                          Gtk.Image(icon_name="dialog-warning-symbolic")))
            if not self.cfg.widgets:
                g.add(row("Noch kein Widget", "„Hinzufügen“ legt eine Übersicht oben rechts an."))
            pos_keys = list(sp.POSITIONS)
            for w in self.cfg.widgets or []:
                running = bool(sp._conky_pids([w.file]))
                where = (sp.POSITIONS.get(w.position, w.position) if self.cfg.layout == "frei"
                         else f"Platz {self.cfg.widgets.index(w) + 1}")
                ex = Adw.ExpanderRow(title=esc(f"{sp.widget_title(w)} – {self.kind_text(w)}"),
                                     subtitle=f"{where} · {f'{w.height} px hoch' if w.height else 'Höhe nach Inhalt'}"
                                              f" · {'läuft' if running else 'aus'}")
                self.add_order_controls(ex, w)
                art = WIDGET_ARTEN.index(w.widget) if w.widget in WIDGET_ARTEN else 0
                inhalt = combo("Inhalt", WIDGET_ARTEN_TEXT, art,
                               lambda i, w=w: self.change_widget(w, widget=WIDGET_ARTEN[i]))
                inhalt.set_subtitle(esc(WIDGET_ARTEN_INFO.get(w.widget, "")))
                ex.add_row(inhalt)
                keys, names = self.kid_choices(w.widget)
                kinds = keys if w.kind in keys else keys + [w.kind]
                kid_row = combo("Kind", names + ([] if w.kind in keys else [w.kind]), kinds.index(w.kind),
                                lambda i, w=w, kinds=kinds: self.change_widget(w, kind=kinds[i]))
                if w.widget == "mitteilungen":
                    kid_row.set_subtitle(esc("Mitteilungen kommen vom Zugang des Kindes."))
                ex.add_row(kid_row)
                if w.widget == "sammel":
                    self.add_tab_rows(ex, w)
                if self.cfg.layout == "frei":
                    ex.add_row(combo("Ecke", [sp.POSITIONS[p] for p in pos_keys],
                                     pos_keys.index(w.position) if w.position in pos_keys else 0,
                                     lambda i, w=w: self.change_widget(w, position=pos_keys[i])))
                ex.add_row(combo("Höhe", ["so hoch wie der Inhalt", "fest"], 1 if w.height else 0,
                                 lambda i, w=w: self.change_widget(w, height=(w.height or 420) if i else 0)))
                if w.height:
                    spin = Gtk.SpinButton.new_with_range(120, 1600, 10)
                    spin.set_value(w.height)
                    spin.connect("value-changed", lambda s, w=w: self.height_soon(w, int(s.get_value())))
                    ex.add_row(row("Feste Höhe in px", "Was nicht hineinpasst, wird gekürzt („+ 3 weitere“).",
                                   spin))
                ex.add_row(combo("Hintergrund", ["dunkel", "hell"], 1 if w.theme == "hell" else 0,
                                 lambda i, w=w: self.change_widget(w, theme=["dunkel", "hell"][i])))
                rm = row("Widget entfernen", "Fenster schließen und aus dem Autostart nehmen",
                         button("Entfernen", style="destructive-action", on_click=lambda w=w: self.remove_widget(w)))
                ex.add_row(rm)
                g.add(ex)
            groups.append(g)
            return groups

        def add_order_controls(self, ex, w):
            """Pfeile rauf/runter und ein Griff zum Ziehen; Ablegen auf einem anderen Widget setzt es an dessen Platz."""
            i, n = self.cfg.widgets.index(w), len(self.cfg.widgets)
            handle = Gtk.Image(icon_name="list-drag-handle-symbolic", tooltip_text="Ziehen, um die Reihenfolge zu ändern")
            handle.set_cursor(Gdk.Cursor.new_from_name("grab", None))
            ex.add_prefix(handle)
            arrows = Gtk.Box(valign=Gtk.Align.CENTER)
            for label, tip, delta, ok in (("↑", "Weiter nach vorn", -1, i > 0), ("↓", "Weiter nach hinten", 1, i < n - 1)):
                b = button(label=label, tooltip=tip, style="flat", on_click=lambda w=w, d=delta: self.move_widget(w, d))
                b.set_sensitive(ok)
                arrows.append(b)   # Pfeilzeichen: go-up-symbolic sieht in Yaru aus wie der Pfeil zum Aufklappen
            ex.add_suffix(arrows) if hasattr(ex, "add_suffix") else ex.add_action(arrows)   # libadwaita < 1.4

            src = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
            src.connect("prepare", lambda *_: Gdk.ContentProvider.new_for_value(GObject.Value(str, w.name)))
            src.connect("drag-begin", lambda s, _drag: s.set_icon(Gtk.WidgetPaintable.new(ex), 24, 24))
            handle.add_controller(src)
            target = Gtk.DropTarget.new(GObject.TYPE_STRING, Gdk.DragAction.MOVE)
            target.connect("drop", lambda _t, name, *_: self.drop_widget(name, w))
            ex.add_controller(target)

        def drop_widget(self, name: str, onto) -> bool:
            src = next((x for x in self.cfg.widgets if x.name == name), None)
            if src is None or src is onto:
                return False
            self.move_widget(src, self.cfg.widgets.index(onto) - self.cfg.widgets.index(src))
            return True

        def add_tab_rows(self, ex, w):
            """Bereiche des Sammel-Widgets: Mehrfachwahl, mindestens einer; alle gewählt wird als leer gespeichert."""
            ex.add_row(row("Bereiche", "Im Widget untereinander: der Stundenplan ganz, sonst höchstens drei Einträge und „+ N weitere“. Mindestens einer."))
            chosen = set(sp.shown_tabs(w.tabs))
            for section in u.SECTIONS:
                cb = Gtk.CheckButton(active=section in chosen)
                r = row(u.SECTION_TITLES[section], "", cb)
                r.set_activatable_widget(cb)
                cb.connect("toggled", lambda b, s=section, w=w, chosen=chosen: self.toggle_tab(w, chosen, s, b))
                ex.add_row(r)

        def toggle_tab(self, w, chosen, section, cb):
            if cb.get_active():
                chosen.add(section)
            elif len(chosen) > 1:
                chosen.discard(section)
            else:
                cb.set_active(True)   # mindestens ein Bereich
                return
            tabs = sp.norm_tabs(chosen)
            if tabs != w.tabs:   # ohne Neuaufbau der Liste: die Zeile bleibt aufgeklappt
                sp.update_widget(self.cfg, w, tabs=tabs)

        def build_layout(self):
            c = self.cfg
            g = Adw.PreferencesGroup(title="Anordnung der Widgets", description="Gilt für alle Widgets; Zeile, "
                                     "Spalte und Block ordnen in der Reihenfolge unter „Widgets“ an.")
            keys, sides = list(sp.LAYOUTS), list(sp.SIDES)
            g.add(combo("Anordnung", list(sp.LAYOUTS.values()), keys.index(c.layout) if c.layout in keys else 0,
                        lambda i: self.change_layout(layout=keys[i])))
            if c.layout != "frei":
                g.add(combo("Ausrichtung", list(sp.SIDES.values()), sides.index(c.layoutSide)
                            if c.layoutSide in sides else 0, lambda i: self.change_layout(side=sides[i])))
            if c.layout == "block":
                spin = Gtk.SpinButton.new_with_range(1, 6, 1)
                spin.set_value(c.layoutColumns)
                spin.connect("value-changed", lambda s: self.change_layout(columns=int(s.get_value())))
                g.add(row("Spalten", "", spin))
            return g

        # -------------------------------------------------------- Aktionen
        def redraw_widgets(self):
            GLib.idle_add(lambda: self.set_groups("widgets", self.build_widgets()) and False)

        def change_layout(self, layout="", side="", columns=0):
            c = self.cfg
            if (layout or c.layout, side or c.layoutSide, columns or c.layoutColumns) == \
                    (c.layout, c.layoutSide, c.layoutColumns):
                return
            sp.set_layout(c, layout or c.layout, side, columns)
            self.redraw_widgets()
            GLib.idle_add(lambda: self.set_groups("anzeige", self.build_display()) and False)   # Ausrichtung, Spalten

        def move_widget(self, w, delta):
            sp.move_widget(self.cfg, w, delta)
            self.redraw_widgets()

        def height_soon(self, w, value):
            """Höhe erst übernehmen, wenn sich der Wert eine halbe Sekunde nicht mehr ändert."""
            if getattr(self, "height_timer", 0):
                GLib.source_remove(self.height_timer)

            def apply():
                self.height_timer = 0
                sp.update_widget(self.cfg, w, height=value)
                return False
            self.height_apply = apply
            self.height_timer = GLib.timeout_add(500, apply)

        def open_dir(self, d: Path):
            d.mkdir(parents=True, exist_ok=True)
            Gio.AppInfo.launch_default_for_uri(d.as_uri(), None)

        def account_saved(self, acc, original):
            if original:
                self.cfg.accounts[self.cfg.accounts.index(original)] = acc
            else:
                self.cfg.accounts.append(acc)
            first = not self.cfg.widgets
            self.save_now()
            if first and self.cfg.complete:
                w = sp.add_widget(self.cfg, "uebersicht")
                sp.start_widget(w)
                self.toast("Gespeichert – Widget „Übersicht“ oben rechts angelegt")
            else:
                self.toast("Zugang gespeichert")
            self.rebuild()

        def confirm_remove_account(self, a):
            message, detail = f"{a.label} entfernen?", "Das Passwort wird aus dem Schlüsselbund gelöscht."
            if hasattr(Gtk, "AlertDialog"):   # GTK ≥ 4.10
                d = Gtk.AlertDialog(message=message, detail=detail, buttons=["Abbrechen", "Entfernen"],
                                    cancel_button=0, default_button=0)

                def done(dlg, res):
                    try:
                        if dlg.choose_finish(res) == 1:
                            self.remove_account(a)
                    except GLib.Error:
                        pass
                d.choose(self, None, done)
                return
            d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                  buttons=Gtk.ButtonsType.NONE, text=message, secondary_text=detail)
            d.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
            d.add_button("Entfernen", Gtk.ResponseType.ACCEPT)

            def response(dlg, r):
                dlg.destroy()
                if r == Gtk.ResponseType.ACCEPT:
                    self.remove_account(a)
            d.connect("response", response)
            d.present()

        def remove_account(self, a):
            try:
                sp.remove_account(self.cfg, a)   # erst das Passwort; bleibt es, bleibt auch der Zugang (RFB-13)
            except sp.KeyringError as e:
                self.toast(f"Passwort nicht entfernt, Zugang bleibt: {e}")
                return
            self.save_now("Zugang entfernt")
            self.rebuild()

        def on_refresh(self):
            if not self.cfg.complete:
                self.toast("Erst einen Zugang hinzufügen")
                return
            self.refresh_btn.set_sensitive(False)
            self.toast("Lade neu …")

            def done(_r, err):
                self.refresh_btn.set_sensitive(True)
                self.rebuild()
                errors = [s.error for s in self.states.values() if s.error]
                self.toast(f"Fehler: {errors[0]}" if errors else (f"Fehler: {err}" if err else "Aktualisiert"))
                return True
            in_thread(lambda: (sp.refresh_all(self.cfg, force=True), sp.redraw_widgets()), done)   # ohne Neustart

        def add_widget(self):
            w = sp.add_widget(self.cfg, "uebersicht")
            started = sp.start_widget(w)
            self.toast(f"Widget „{sp.widget_title(w)}“ angelegt" + ("" if started else " (startet bei der Anmeldung)"))
            self.set_groups("widgets", self.build_widgets())

        def change_widget(self, w, **changes):
            if all(getattr(w, k) == v for k, v in changes.items()):
                return
            sp.update_widget(self.cfg, w, **changes)
            self.redraw_widgets()

        def remove_widget(self, w):
            sp.remove_widget(self.cfg, w)
            self.toast(f"Widget „{sp.widget_title(w)}“ entfernt")
            GLib.idle_add(lambda: self.set_groups("widgets", self.build_widgets()) and False)

        def start_all(self):
            if not sp.can_start_conky():
                self.toast("Conky fehlt oder keine grafische Sitzung")
                return
            for w in self.cfg.widgets or []:
                sp.write_widget(w)
                sp.start_widget(w)
            self.toast("Widgets gestartet")
            GLib.timeout_add(800, lambda: self.set_groups("widgets", self.build_widgets()) and False)

    # ------------------------------------------------------------------ Projektfarben (docs/gestaltung, „Einstellungen“)
    # Bedienelemente und Hintergründe vom System; die Projektfarbe nur als Akzent (docs/gestaltung/tokens.json):
    # gefüllte Flächen (Schalter, Häkchen, Auswahlpunkte, Hauptknopf) hell in tinte, dunkel in accent, Text und Links
    # in accent, Fehler im Rotstift. Überschriften der Gruppen bleiben in der Systemfarbe.
    BRAND = {False: dict(accent="#2b45d4", fill="#2b45d4", on_fill="#ffffff", cancel="#c42a22"),
             True: dict(accent="#8ea0ff", fill="#8ea0ff", on_fill="#151931", cancel="#ff7b72")}

    def brand_css(dark: bool) -> str:
        c = BRAND[dark]
        names = dict(accent_bg_color=c["fill"], accent_fg_color=c["on_fill"], accent_color=c["accent"],
                     error_color=c["cancel"])
        old = "".join(f"@define-color {k} {v};\n" for k, v in names.items())          # libadwaita < 1.6
        new = ":root {" + "".join(f" --{k.replace('_', '-')}: {v};" for k, v in names.items()) + " }\n"
        return old + new

    def apply_brand_colors():
        from gi.repository import Gdk
        display = Gdk.Display.get_default()
        manager = Adw.StyleManager.get_default()
        provider = Gtk.CssProvider()

        def load(*_):
            css = brand_css(manager.get_dark())
            try:
                provider.load_from_string(css)                 # GTK ≥ 4.12
            except AttributeError:
                provider.load_from_data(css, -1)
        load()
        manager.connect("notify::dark", load)
        Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    # ------------------------------------------------------------------ Bildschirmfoto (Doku, Prüfung hell/dunkel)
    def save_png(win, path: str):
        content = win.get_content()
        w, h = content.get_width(), content.get_height()
        snap = Gtk.Snapshot()
        rect = Graphene.Rect().init(0, 0, w, h)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)   # nur für Bildschirmfotos
            ok, bg = content.get_style_context().lookup_color("window_bg_color")
        if ok:
            snap.append_color(bg, rect)   # der Fensterhintergrund gehört zum Fenster, nicht zum Inhalt
        Gtk.WidgetPaintable.new(content).snapshot(snap, w, h)
        node = snap.to_node()
        win.get_renderer().render_texture(node, rect).save_to_png(path)


def echte_ordner() -> bool:
    """Zeigen Konfiguration, Zwischenspeicher oder Daten auf die echten Ordner des Benutzers?"""
    home = Path.home()
    echt = (home / ".config", home / ".cache", home / ".local" / "share")
    return any(any(d.resolve().is_relative_to(e) for e in echt)
               for d in (sp.CONFIG_DIR, sp.CACHE_DIR, sp.DATA_DIR, sp.AUTOSTART_DIR))


def main(argv=None) -> int:
    sp.install_hooks()   # auch Fehler in GTK-Rückrufen und Threads: fester Text statt Traceback mit Meldung (SI-7)
    p = argparse.ArgumentParser(description="Einstellungen für stundenplan-widget")
    p.add_argument("--seite", default="zugaenge", choices=["zugaenge", "kinder", "anzeige", "widgets"])
    p.add_argument("--bild", help=argparse.SUPPRESS)
    p.add_argument("--dunkel", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--hell", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--aufklappen", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--info", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if args.bild and echte_ordner():
        print("Bildschirmfotos nur mit eigenen Ordnern: XDG_CONFIG_HOME, XDG_CACHE_HOME und XDG_DATA_HOME "
              "auf einen Testordner setzen.", file=sys.stderr)
        return 2
    if Gtk is None:
        return open_terminal_setup()
    sp.secure_existing()
    app = Adw.Application(application_id=None if args.bild else APP_ID)

    def activate(app):
        if args.dunkel or args.hell:
            Adw.StyleManager.get_default().set_color_scheme(
                Adw.ColorScheme.FORCE_DARK if args.dunkel else Adw.ColorScheme.FORCE_LIGHT)
        apply_brand_colors()
        Gtk.Window.set_default_icon_name("stundenplan-widget")   # X11; unter Wayland gilt das Symbol der .desktop-Datei
        existing = app.get_active_window()
        if existing:
            existing.present()
            return
        win = MainWindow(app, args.seite)
        win.present()
        if args.bild:
            def shoot():
                if args.aufklappen:
                    any(_expand_first(g) for g in win.pages[args.seite][1])
                shown = win.show_about() if args.info else win   # die Info ist ein eigenes Fenster
                if args.info:
                    shown.set_default_size(480, 1300)   # ganz, ohne Scrollen
                GLib.timeout_add(1200, lambda: (save_png(shown, args.bild), app.quit()) and False)
                return False
            GLib.timeout_add(700, shoot)
    app.connect("activate", activate)
    return app.run([sys.argv[0]])


def _expand_first(widget):
    """Erste aufklappbare Zeile öffnen (nur für Bildschirmfotos)."""
    stack = [widget]
    while stack:
        w = stack.pop(0)
        if isinstance(w, Adw.ExpanderRow):
            w.set_expanded(True)
            return True
        c = w.get_first_child()
        while c is not None:
            stack.append(c)
            c = c.get_next_sibling()
    return False


if __name__ == "__main__":
    sys.exit(main())
