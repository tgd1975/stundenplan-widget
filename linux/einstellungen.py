#!/usr/bin/env python3
"""Einstellungen für stundenplan-widget unter Linux – Fenster mit GTK 4 und libadwaita.

Fünf Reiter in dieser Reihenfolge (auf Linux, Mac und Windows gleich): Zugänge (mit Kindern), Widgets (anlegen, Größe, Höhe,
entfernen), Anordnung (mit Bildschirm), Darstellung (Design und Feste), Allgemein (Inhalt, Neu laden, Info, Dateien).
Jede Änderung wird sofort gespeichert; laufende Widgets laden dabei neu.
Ohne GTK 4/libadwaita öffnet sich die Einrichtung im Terminal (stundenplan.py setup).

Für Bildschirmfotos: einstellungen.py --bild DATEI.png [--seite zugaenge|widgets|anordnung|darstellung|allgemein] [--dunkel|--hell]
"""
import argparse
import copy
import os
import secrets
import shutil
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abruf  # noqa: E402
import bildschirm  # noqa: E402
import conky  # noqa: E402
import diagnose  # noqa: E402
import feste  # noqa: E402
import konfig  # noqa: E402
import schluessel  # noqa: E402
import stundenplan  # noqa: E402  – nur für den Terminal-Dialog und die Absturz-Haken
import texte  # noqa: E402
import untis as u  # noqa: E402
import widgets  # noqa: E402

APP_ID = "de.stundenplanwidget.Einstellungen"
WIDGET_ARTEN = [b.name for b in konfig.BEREICHE]   # Auswahl „Inhalt“, alles dazu steht in konfig.BEREICHE
WIDGET_ARTEN_TEXT = [b.titel for b in konfig.BEREICHE]
WIDGET_ARTEN_INFO = {b.name: b.info for b in konfig.BEREICHE}   # Untertitel der Auswahl „Inhalt“
SEITEN = (("zugaenge", texte.EINST_REITER_ZUGAENGE, "system-users-symbolic"),   # Reiter in dieser Reihenfolge (auf allen Plattformen)
          ("widgets", texte.EINST_REITER_WIDGETS, "view-grid-symbolic"),
          ("anordnung", texte.EINST_REITER_ANORDNUNG, "video-display-symbolic"),
          ("darstellung", texte.EINST_REITER_DARSTELLUNG, "preferences-desktop-appearance-symbolic"),
          ("allgemein", texte.EINST_REITER_ALLGEMEIN, "preferences-system-symbolic"))
INFO_NAME = texte.EINST_NAME
INFO_BESCHREIBUNG = texte.EINST_INFO_BESCHREIBUNG
INFO_INOFFIZIELL = texte.EINST_INFO_INOFFIZIELL
INFO_VERSPRECHEN = texte.EINST_INFO_VERSPRECHEN
INFO_COPYRIGHT = texte.EINST_INFO_COPYRIGHT
INFO_VERSIONEN = texte.EINST_INFO_VERSIONEN


def info_links() -> tuple:
    """Links der Info; „Auf meinem Gerät geprüft“ öffnet die Vorlage schon mit Plattform, Gerät, System und Version."""
    return ((texte.EINST_LINK_WEBSITE, diagnose.WEBSITE), (texte.EINST_LINK_ANLEITUNG, diagnose.WEBSITE + "anleitung/linux/"),
            (texte.EINST_LINK_QUELLTEXT, "https://github.com/tgd1975/stundenplan-widget"),
            (texte.EINST_LINK_PROBLEM_MELDEN, diagnose.ISSUES), (diagnose.GERAET_LINK_TEXT, diagnose.geraet_link_hier()))


# Text der Datei LICENSE (sie liegt nicht im Paket; ein Test vergleicht beide)
LIZENZ = texte.EINST_LIZENZ_TEXT
ALLE_ZUSAMMEN = tuple(b.name for b in konfig.BEREICHE if b.zusammen)   # zeigen alle Kinder bzw. Zugänge zugleich statt im Wechsel


def open_terminal_setup() -> int:
    """Ohne GTK 4/libadwaita: die Einrichtung im Terminal öffnen."""
    cmd = [sys.executable, str(Path(konfig.SKRIPT).resolve()), "setup"]
    for term, flag in (("x-terminal-emulator", "-e"), ("gnome-terminal", "--"), ("konsole", "-e"),
                       ("xfce4-terminal", "-x"), ("kgx", "--"), ("xterm", "-e")):
        if shutil.which(term):
            subprocess.Popen([term, flag, *cmd], start_new_session=True)
            return 0
    print(texte.einst_terminal_fehlt(" ".join(cmd)), file=sys.stderr)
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
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t


def diagnose_schreiben(path) -> str:
    """Die Diagnose in path speichern; gibt den Dateinamen zurück. Das Fenster gibt keine Zeile je Zugang aus (SI-7)."""
    with abruf.session_lock():   # wartet auf einen laufenden Abruf: nur eine Sitzung je Konto (RFB-7)
        diagnose.write_diagnose(konfig.load_config(), Path(path), say=lambda _zeile: None)
    return Path(path).name


def diagnose_meldung(name, err) -> tuple:
    """(Text, ist_Fehler) für das Fenster. Nie der Text einer Ausnahme: er kann Pfade, Namen oder Adressen enthalten
    (SI-7). Bei Erfolg nur der Dateiname, ohne Pfad."""
    if err is not None:
        return diagnose.DIAGNOSE_FEHLER, True
    return texte.einst_diagnose_gespeichert(Path(str(name)).name, diagnose.DIAGNOSE_NACHHER.replace(chr(10), " ")), False


def debug_info() -> str:
    """Für Fehlermeldungen: Versionen und Sitzung – keine Namen, Schulen oder Zugänge."""
    def run(*cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.splitlines()[0].strip()
        except (OSError, subprocess.SubprocessError, IndexError):
            return texte.EINST_DEBUG_NICHT_GEFUNDEN
    lines = [texte.einst_debug_stundenplan(konfig.app_version()),
             texte.einst_debug_python(sys.version.split()[0]),
             texte.einst_debug_sitzung(os.environ.get("XDG_CURRENT_DESKTOP", "?"), os.environ.get("XDG_SESSION_TYPE", "?")),
             texte.einst_debug_conky(run("conky", "--version")),
             texte.einst_debug_secret_tool(texte.EINST_DEBUG_VORHANDEN if shutil.which("secret-tool")
                                           else texte.EINST_DEBUG_FEHLT)]
    if Gtk:
        lines.insert(2, texte.einst_debug_gtk(f"{Gtk.get_major_version()}.{Gtk.get_minor_version()}.{Gtk.get_micro_version()}",
                                              f"{Adw.get_major_version()}.{Adw.get_minor_version()}.{Adw.get_micro_version()}"))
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

    def hide_combo(title: str, days: int, on_change) -> "Adw.ComboRow":
        """„Entschuldigte ausblenden“ bzw. „Gelesene ausblenden“: nach 3, 7 oder 14 Tagen oder nie (u.HIDE_CHOICES)."""
        return combo(title, [texte.einst_ausblenden_nach(n) if n else texte.EINST_AUSBLENDEN_NIE for n in u.HIDE_CHOICES],
                     u.HIDE_CHOICES.index(days), lambda i: on_change(u.HIDE_CHOICES[i]))

    def entry_row(title: str, text: str, on_change, placeholder: str = "", subtitle: str = "") -> "Adw.ActionRow":
        e = Gtk.Entry(text=text, placeholder_text=placeholder, width_chars=18)
        e.connect("changed", lambda *_: on_change(e))
        return row(title, subtitle, e)

    # ------------------------------------------------------------------ Zugang anlegen oder ändern
    class AccountDialog(Adw.Window):
        def __init__(self, parent: "MainWindow", acc: "konfig.Account | None"):
            super().__init__(transient_for=parent, modal=True, default_width=520, default_height=640,
                             title=texte.EINST_ZUGANG_AENDERN_TITEL if acc else texte.EINST_ZUGANG_HINZUFUEGEN_TITEL)
            self.main = parent
            self.new = acc is None
            self.acc = konfig.Account(**vars(acc)) if acc else konfig.Account(id=secrets.token_hex(3))
            self.original = acc
            self.class_asked = bool(self.acc.className)
            self.busy = False

            self.cancel_btn = button(texte.EINST_ABBRECHEN, on_click=self.close)
            self.save_btn = button(texte.EINST_ZUGANG_PRUEFEN_SPEICHERN, style="suggested-action", on_click=self.on_save)
            header = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
            header.pack_start(self.cancel_btn)
            header.pack_end(self.save_btn)

            page = Adw.PreferencesPage()
            # Schule
            g = Adw.PreferencesGroup(title=texte.EINST_SCHULE_TITEL, description=texte.EINST_SCHULE_BESCHREIBUNG)
            self.search = Gtk.SearchEntry(placeholder_text=texte.EINST_SCHULE_SUCHE_PLATZHALTER, hexpand=True)
            self.search.connect("activate", lambda *_: self.on_search())
            box = Gtk.Box(spacing=6)
            box.append(self.search)
            box.append(button(texte.EINST_SUCHEN, on_click=self.on_search))
            g.add(box)
            page.add(g)
            g = Adw.PreferencesGroup()   # Zeilen stellt libadwaita vor andere Kinder – darum eigene Gruppe
            self.school_row = row(texte.EINST_SCHULE_GEWAEHLT, self.school_text())
            g.add(self.school_row)
            self.login_row = entry_row(texte.EINST_LOGIN_NAME, self.acc.school, self.on_login_name,
                                       subtitle=texte.EINST_LOGIN_NAME_HINWEIS)
            self.login_row.set_visible(False)
            g.add(self.login_row)
            self.results = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
            self.results.add_css_class("boxed-list")
            self.results.set_visible(False)
            self.results.connect("row-activated", self.on_pick)
            g.add(self.results)
            page.add(g)
            # Anmeldung
            g = Adw.PreferencesGroup(title=texte.EINST_ANMELDUNG_TITEL, description=texte.EINST_ANMELDUNG_BESCHREIBUNG)
            self.user = Gtk.Entry(text=self.acc.user, width_chars=22)
            g.add(row(texte.EINST_BENUTZERNAME, "", self.user))
            self.password = Gtk.PasswordEntry(show_peek_icon=True, width_chars=22)
            if not self.new:
                self.password.set_property("placeholder-text", texte.EINST_PASSWORT_UNVERAENDERT)
            self.password.connect("activate", lambda *_: self.on_save())
            g.add(row(texte.PASSWORT, "", self.password))
            self.klasse = Gtk.Entry(text=self.acc.className, placeholder_text=texte.EINST_KLASSE_PLATZHALTER, width_chars=10)
            self.klasse_row = row(texte.EINST_KLASSE, texte.EINST_KLASSE_HINWEIS, self.klasse)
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
            self.anyway_btn = button(texte.EINST_OHNE_PRUEFUNG_SPEICHERN, on_click=lambda: self.store(None))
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
                return texte.EINST_SCHULE_KEINE
            return texte.einst_schule_mit_server(self.acc.school, self.acc.server) if self.acc.server else self.acc.school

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
            if stundenplan.looks_like_address(q):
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
            self.say(texte.EINST_SUCHE_LAEUFT, busy=True)
            in_thread(lambda: u.search_schools(q), self.show_results)

        def show_results(self, schools, err):
            self.say("")
            while (child := self.results.get_first_child()) is not None:
                self.results.remove(child)
            if err:
                self.say(str(err), error=True)
                return True
            if not schools:
                self.say(texte.SCHULE_KEINE_GEFUNDEN, error=True)
                return True
            for s in schools[:20]:
                r = Adw.ActionRow(title=esc(s.get("displayName", "")),
                                  subtitle=esc(s.get("address", "")), activatable=True)
                r.school = s
                self.results.append(r)
            if len(schools) > 20:
                self.say(texte.schulen_weitere(len(schools) - 20))
            self.results.set_visible(True)
            return True

        def on_pick(self, _box, r):
            s = r.school
            self.acc.server = (u.normalize_server(s.get("serverUrl") or "") or s.get("server", "")).replace("https://", "")
            self.acc.school = s.get("loginName", "")
            self.school_row.set_subtitle(texte.einst_schule_mit_server(s.get("displayName", ""), self.acc.server))
            self.results.set_visible(False)
            self.login_row.set_visible(False)
            self.user.grab_focus()

        def on_save(self):
            if self.busy:
                return
            self.acc.user = self.user.get_text().strip()
            self.acc.className = self.klasse.get_text().strip() if self.klasse_row.get_visible() else ""
            if not (self.acc.server and self.acc.school):
                self.say(texte.EINST_SCHULE_FEHLT, error=True)
                return
            if not self.acc.user:
                self.say(texte.EINST_BENUTZERNAME_FEHLT, error=True)
                return
            pw = self.password.get_text()
            self.anyway_btn.set_visible(False)
            self.say(texte.EINST_VERBINDE, busy=True)

            def work():
                old = schluessel.load_password(self.original) if (not pw and self.original) else ""
                password = pw or old
                if not password:
                    raise u.UntisError(0, texte.EINST_PASSWORT_FEHLT)
                with abruf.session_lock():   # nicht neben einem Abruf (RFB-7)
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
                self.say(texte.EINST_KLASSE_GESPERRT)
                return True
            self.say(u.connection_report(data), error=bool(data.error))
            self.store(data)
            return True

        def store(self, data):
            pw = getattr(self, "password_ok", "") or self.password.get_text()
            if not pw:
                self.say(texte.EINST_PASSWORT_FEHLT, error=True)
                return
            self.say(texte.EINST_SPEICHERE_SCHLUESSELBUND, busy=True)
            acc = self.acc

            def work():
                schluessel.store_password(acc, pw)
                left = ""
                if self.original and self.original.secret_key != acc.secret_key:
                    try:
                        schluessel.delete_password(self.original)   # erst nach dem Speichern des neuen
                    except schluessel.KeyringError as e:
                        left = str(e)   # das neue Passwort ist gespeichert: nicht als „nichts gespeichert“ melden
                if data is not None:
                    abruf.save_state(acc, data)
                return left
            in_thread(work, lambda left, err: self.stored(err, left))

        def stored(self, err, left=""):
            if err:
                self.say(texte.einst_nichts_gespeichert(err), error=True)
                return True
            self.main.account_saved(self.acc, self.original)
            if left:
                self.main.toast(texte.passwort_altes_nicht_entfernt(left))
            self.close()
            return True

    # ------------------------------------------------------------------ Info
    class AboutWindow(Adw.Window):
        """Symbol, Version, Beschreibung, Links, Lizenz und „Fehlerbehandlung“ (Versionen kopieren, Diagnose)."""

        def __init__(self, parent: "MainWindow"):
            super().__init__(transient_for=parent, modal=True, default_width=480, default_height=760,
                             title=texte.EINST_INFO_TITEL)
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
            version = Gtk.Label(label=texte.einst_info_version(konfig.app_version()), css_classes=["dim-label"])
            head.append(icon)
            head.append(name)
            head.append(version)
            for text in (INFO_BESCHREIBUNG, INFO_INOFFIZIELL, INFO_VERSPRECHEN):
                head.append(Gtk.Label(label=text, wrap=True, justify=Gtk.Justification.CENTER, margin_top=6))
            g.add(head)
            return g

        def build_links(self):
            g = Adw.PreferencesGroup(title=texte.EINST_INFO_LINKS_TITEL)
            for title, url in info_links():
                r = Adw.ActionRow(title=esc(title), activatable=True)
                r.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
                r.connect("activated", lambda _r, url=url: Gio.AppInfo.launch_default_for_uri(url, None))
                g.add(r)
            return g

        def build_license(self):
            g = Adw.PreferencesGroup(title=texte.EINST_LIZENZ_TITEL)
            g.add(Adw.ActionRow(title=esc(INFO_COPYRIGHT)))
            ex = Adw.ExpanderRow(title=texte.EINST_LIZENZ_ANZEIGEN)
            text = Gtk.Label(label=LIZENZ.strip(), wrap=True, selectable=True, xalign=0, css_classes=["caption"],
                             margin_top=8, margin_bottom=8, margin_start=12, margin_end=12)
            holder = Gtk.ListBoxRow(activatable=False, selectable=False, child=text)
            ex.add_row(holder)
            g.add(ex)
            return g

        def build_troubleshooting(self):
            g = Adw.PreferencesGroup(title=texte.EINST_FEHLERBEHANDLUNG_TITEL, description=esc(INFO_VERSIONEN))
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            versions = Gtk.Label(label=self.debug, wrap=True, selectable=True, xalign=0, css_classes=["monospace"],
                                 margin_start=12, margin_end=12, margin_top=10, margin_bottom=10)
            frame = Gtk.Box(css_classes=["card"])
            frame.append(versions)
            box.append(frame)
            self.copy_btn = button(texte.EINST_KOPIEREN, on_click=self.on_copy)
            self.copy_btn.set_halign(Gtk.Align.END)
            box.append(self.copy_btn)
            box.append(Gtk.Label(label=diagnose.DIAGNOSE_VORHER, wrap=True, xalign=0, css_classes=["dim-label"]))
            self.status = Gtk.Label(wrap=True, xalign=0, selectable=True, visible=False)
            box.append(self.status)
            run = Gtk.Box(spacing=12, halign=Gtk.Align.END)
            self.spinner = Gtk.Spinner(visible=False)
            self.diag_btn = button(texte.EINST_DIAGNOSE_ERSTELLEN, on_click=self.on_diagnose)
            run.append(self.spinner)
            run.append(self.diag_btn)
            box.append(run)
            g.add(box)
            return g

        def on_copy(self):
            self.get_clipboard().set(self.debug)
            self.copy_btn.set_label(texte.EINST_KOPIERT)
            GLib.timeout_add_seconds(2, lambda: self.copy_btn.set_label(texte.EINST_KOPIEREN) and False)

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
            if not konfig.load_config().complete:
                self.say(diagnose.DIAGNOSE_OHNE_ZUGANG, error=True)
                return
            self.say("")
            self.ask_file(self.run_diagnose)

        def ask_file(self, then):
            """Speichern-Dialog (Vorgabe stundenplan-diagnose.json); then(Pfad) nur, wenn eine Datei gewählt wurde."""
            title = texte.EINST_DIAGNOSE_SPEICHERN_TITEL
            if hasattr(Gtk, "FileDialog"):   # GTK ≥ 4.10
                dlg = Gtk.FileDialog(title=title, initial_name=diagnose.DIAGNOSE_DATEI)
                json_filter = Gtk.FileFilter(name=texte.EINST_DATEIFILTER_JSON)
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
                self.chooser = Gtk.FileChooserNative.new(title, self, Gtk.FileChooserAction.SAVE,
                                                         texte.SPEICHERN, texte.EINST_ABBRECHEN)
                self.chooser.set_current_name(diagnose.DIAGNOSE_DATEI)

                def response(c, r):
                    f = c.get_file() if r == Gtk.ResponseType.ACCEPT else None
                    self.chooser = None
                    if f is not None:
                        then(f.get_path())
                self.chooser.connect("response", response)
                self.chooser.show()

        def run_diagnose(self, path):
            if not path:   # ein Ort ohne Pfad (Portal): lieber ablehnen als raten
                self.say(diagnose.DIAGNOSE_FEHLER, error=True)
                return
            self.busy = True
            self.diag_btn.set_sensitive(False)
            self.spinner.set_visible(True)
            self.spinner.start()
            self.say(diagnose.DIAGNOSE_LAEUFT)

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
            super().__init__(application=app, title=texte.EINST_NAME, default_width=680, default_height=760)
            self.cfg = widgets.load_config_with_widgets()
            self.save_timer = 0
            self.saving = self.save_again = False   # Speichern läuft im Thread (flush)
            self.save_thread = None
            self.keyring_error = ""                 # Ergebnis der letzten Schlüsselbund-Prüfung (im Thread, RFB-20)
            self.keyring_busy = False
            self.toasts = Adw.ToastOverlay()
            self.stack = Adw.ViewStack(vexpand=True)
            header = Adw.HeaderBar()
            header.set_title_widget(Adw.WindowTitle(title=texte.EINST_NAME))
            switcher = Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE, halign=Gtk.Align.CENTER,
                                        margin_top=4, margin_bottom=4)   # fünf Reiter: in der Kopfzeile wäre zu wenig Platz
            self.refresh_btn = button(icon="view-refresh-symbolic", tooltip=texte.EINST_NEU_LADEN_TOOLTIP,
                                      on_click=self.on_refresh)
            header.pack_start(self.refresh_btn)
            menu = Gio.Menu()
            menu.append(texte.EINST_INFO_TITEL, "win.about")
            header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, primary=True,
                                           tooltip_text=texte.EINST_HAUPTMENUE))
            about = Gio.SimpleAction.new("about", None)
            about.connect("activate", lambda *_: self.show_about())
            self.add_action(about)
            self.pages = {}
            for key, title, icon in SEITEN:
                page = Adw.PreferencesPage()
                self.pages[key] = (page, [])
                self.stack.add_titled(page, key, title).set_icon_name(icon)   # libadwaita 1.1
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.append(header)
            box.append(switcher)
            box.append(Gtk.Separator())
            box.append(self.stack)
            self.toasts.set_child(box)
            self.set_content(self.toasts)
            self.rebuild()
            self.stack.set_visible_child_name(start_page if self.cfg.accounts else "zugaenge")
            if self.cfg.meldung:   # die Einstellungen waren kaputt und liegen zur Seite, oder nicht lesbar (nichts überschreiben)
                self.toasts.add_toast(Adw.Toast(title=esc(self.cfg.meldung), timeout=0))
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

        def flush(self, sync=False):
            """Einstellungen speichern und die Widgets anpassen – im Thread (Zeichnen, xwininfo, xrandr dauern). sync: beim
            Schließen, wo kein Thread mehr zu Ende laufen kann: erst auf den laufenden warten, dann hier speichern."""
            if self.save_timer:
                GLib.source_remove(self.save_timer)
                self.save_timer = 0
            if sync:
                if self.save_thread:
                    self.save_thread.join()
                widgets.save_and_reload(self.cfg)
                return False
            if self.saving:   # ein Lauf ist noch unterwegs: danach noch einmal mit dem neuesten Stand
                self.save_again = True
                return False
            self.saving = True
            snapshot = copy.deepcopy(self.cfg)   # RFB-20: der Thread rechnet auf einer Kopie, nie auf dem Stand der Oberfläche
            before = {w.name: (w.position, w.gapX, w.gapY) for w in snapshot.widgets or []}
            self.save_thread = in_thread(lambda: widgets.save_and_reload(snapshot),
                                         lambda _r, err: self.saved(snapshot, before, err))
            return False

        def saved(self, snapshot, before, err):
            """Nach dem Speichern im Thread: die Plätze, die das Anordnen vergeben hat (nur die, die sich geändert haben),
            in den Stand der Oberfläche übernehmen – sonst überschriebe das nächste Speichern sie mit alten Werten."""
            self.saving = False
            mine = {w.name: w for w in self.cfg.widgets or []}
            for w in snapshot.widgets or []:
                if w.name in mine and (w.position, w.gapX, w.gapY) != before.get(w.name):
                    mine[w.name].position, mine[w.name].gapX, mine[w.name].gapY = w.position, w.gapX, w.gapY
            if err:
                self.toast(texte.fehler_mit_text(err))
            if self.save_again:
                self.save_again = False
                self.flush()
            return True

        def save_pending(self):
            """Beim Schließen nur noch Offenes speichern. Alles andere ist schon gespeichert und die Widgets zeigen es –
            ein erneutes Speichern startete sie ohne Grund alle neu."""
            if getattr(self, "soon_timer", 0):
                GLib.source_remove(self.soon_timer)
                self.apply_soon()
            if self.save_timer or self.saving:
                self.flush(sync=True)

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

        def check_keyring_async(self):
            """Den Schlüsselbund im Thread prüfen; ändert sich das Ergebnis, wird die Seite Zugänge neu gebaut (RFB-20)."""
            if self.keyring_busy:
                return
            self.keyring_busy = True

            def done(_r, err):
                self.keyring_busy = False
                text = str(err) if isinstance(err, schluessel.KeyringError) else ""
                if text != self.keyring_error:
                    self.keyring_error = text
                    self.set_groups("zugaenge", self.build_accounts() + self.build_kids())
                return True
            in_thread(schluessel.check_keyring, done)

        def rebuild(self):
            self.states = {a.id: abruf.load_state(a) for a in self.cfg.accounts}
            self.kids = [(a, cd) for a in self.cfg.accounts for cd in self.states[a.id].children]
            self.set_groups("zugaenge", self.build_accounts() + self.build_kids())
            self.set_groups("widgets", self.build_widgets())
            self.set_groups("anordnung", self.build_layout())
            self.set_groups("darstellung", self.build_appearance())
            self.set_groups("allgemein", self.build_general())
            self.check_keyring_async()

        def kid_name(self, a, cd) -> str:
            return self.cfg.aliases.get(f"{a.id}:{cd.child.id}") or cd.child.name

        def build_accounts(self):
            g = Adw.PreferencesGroup(title=texte.EINST_REITER_ZUGAENGE, description=texte.EINST_ZUGAENGE_BESCHREIBUNG)
            g.set_header_suffix(button(texte.EINST_HINZUFUEGEN, on_click=lambda: AccountDialog(self, None).present()))
            if self.keyring_error:   # geprüft wird im Thread (check_keyring wartet bis zu 15 s), siehe check_keyring_async
                g.add(row(texte.EINST_SCHLUESSELBUND_NICHT_ERREICHBAR, self.keyring_error,
                          Gtk.Image(icon_name="dialog-warning-symbolic")))
            if not self.cfg.accounts:
                g.add(row(texte.EINST_ZUGANG_KEINER, texte.EINST_ZUGANG_KEINER_HINWEIS))
            for a in self.cfg.accounts:
                st = self.states[a.id]
                kids = ", ".join(self.kid_name(a, cd) for cd in st.children) or texte.ZUGANG_KEINE_DATEN
                sub = texte.fehler_zeile(st.error) if st.error else kids
                r = row(a.label, sub)
                r.add_suffix(button(icon="document-edit-symbolic", tooltip=texte.EINST_AENDERN_TOOLTIP,
                                    on_click=lambda a=a: AccountDialog(self, a).present()))
                r.add_suffix(button(icon="user-trash-symbolic", tooltip=texte.EINST_ENTFERNEN,
                                    on_click=lambda a=a: self.confirm_remove_account(a)))
                g.add(r)
            return [g]

        def build_kids(self):
            g = Adw.PreferencesGroup(title=texte.EINST_REITER_KINDER, description=esc(texte.EINST_KINDER_BESCHREIBUNG))
            if not self.kids:
                g.add(row(texte.EINST_KINDER_KEINE, texte.EINST_KINDER_KEINE_HINWEIS))
            for a, cd in self.kids:
                key = f"{a.id}:{cd.child.id}"
                ex = Adw.ExpanderRow(title=esc(self.kid_name(a, cd)),
                                     subtitle=esc(
                                         f"{cd.child.name} · {texte.einst_kind_klasse(cd.child.className or '?')}"))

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
                ex.add_row(entry_row(texte.EINST_ANZEIGENAME, self.kid_name(a, cd), on_alias, placeholder=cd.child.name))
                ex.add_row(entry_row(texte.EINST_GEBURTSTAG, self.cfg.birthdays.get(key, ""), on_birthday,
                                     placeholder=texte.EINST_GEBURTSTAG_PLATZHALTER, subtitle=texte.EINST_GEBURTSTAG_HINWEIS))
                g.add(ex)
            return [g]

        def switch(self, title, value, setter, subtitle=""):
            sw = Gtk.Switch(active=value)
            sw.connect("notify::active", lambda *_: (setter(sw.get_active()), self.save_now()))
            r = row(title, subtitle, sw)
            r.set_activatable_widget(sw)
            return r

        def build_general(self):
            """Reiter Allgemein: Inhalt (Kürzel, Lehrkraft, Neu laden), Info, Dateien."""
            c = self.cfg
            g1 = Adw.PreferencesGroup(title=texte.EINST_INHALT)
            g1.add(self.switch(texte.EINST_KUERZEL_STATT_NAMEN, c.shortNames, lambda v: setattr(c, "shortNames", v),
                               texte.EINST_KUERZEL_HINWEIS))
            g1.add(self.switch(texte.EINST_LEHRKRAFT_ANZEIGEN, c.showTeacher, lambda v: setattr(c, "showTeacher", v)))
            spin = Gtk.SpinButton.new_with_range(5, 240, 5)
            spin.set_value(c.refreshMinutes)
            spin.connect("value-changed", lambda s: (setattr(c, "refreshMinutes", int(s.get_value())), self.save_soon()))
            g1.add(row(texte.EINST_NEU_LADEN_MINUTEN, "", spin))

            g_info = Adw.PreferencesGroup()
            info = Adw.ActionRow(title=esc(texte.EINST_INFO_TITEL), activatable=True)
            info.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            info.connect("activated", lambda *_: self.show_about())
            g_info.add(info)

            g3 = Adw.PreferencesGroup(title=texte.EINST_DATEIEN_TITEL)
            g3.add(row(texte.EINST_DATEI_EINSTELLUNGEN, str(konfig.pfade.config_file).replace(str(Path.home()), "~"),
                       button(texte.EINST_ORDNER_OEFFNEN, on_click=lambda: self.open_dir(konfig.pfade.config_dir))))
            g3.add(row(texte.EINST_DATEI_WIDGETS, str(konfig.widgets_dir()).replace(str(Path.home()), "~"),
                       button(texte.EINST_ORDNER_OEFFNEN, on_click=lambda: self.open_dir(konfig.widgets_dir()))))
            return [g1, g_info, g3]

        def build_appearance(self):
            """Reiter Darstellung: Design, Feste (und die Verschiebung des Ramadan)."""
            c = self.cfg
            g2 = Adw.PreferencesGroup(title=texte.EINST_DESIGN)
            fest_row = combo(texte.EINST_FEST, [texte.EINST_FEST_KEINES] + [feste.FESTIVAL_NAMES[f] for f in feste.FESTIVALS],
                             feste.FESTIVALS.index(c.festival) + 1 if c.festival in feste.FESTIVALS else 0,
                             lambda i: on_fest(i))
            fest_row.set_subtitle(texte.EINST_FEST_HINWEIS)
            offset = Gtk.SpinButton.new_with_range(-2, 2, 1)
            offset.set_value(c.islamicOffset)
            offset.connect("value-changed", lambda s: (setattr(c, "islamicOffset", int(s.get_value())), self.save_soon()))
            offset_row = row(texte.EINST_RAMADAN_VERSCHIEBEN, texte.EINST_RAMADAN_HINWEIS, offset)

            def visibility():
                offset_row.set_visible(c.festival == "ramadan")

            def on_theme(i):
                c.theme = feste.DESIGNS[i]
                self.save_now()

            def on_fest(i):
                c.festival = feste.FESTIVALS[i - 1] if i else ""
                visibility()
                self.save_now()
            theme_row = combo(texte.EINST_DESIGN, [texte.DESIGN_STANDARD, texte.DESIGN_SAISONAL, *feste.COLOR_THEMES.values()],
                              feste.DESIGNS.index(c.theme), on_theme)
            theme_row.set_subtitle(texte.EINST_DESIGN_HINWEIS)
            g2.add(theme_row)
            g_fest = Adw.PreferencesGroup(title=texte.EINST_FESTE_TITEL, description=texte.EINST_FESTE_BESCHREIBUNG)
            g_fest.add(fest_row)
            g_fest.add(offset_row)
            visibility()
            return [g2, g_fest]

        def kid_choices(self, widget: str = ""):
            keys = ["alle"] + [f"{a.id}:{cd.child.id}" for a, cd in self.kids]
            names = [texte.EINST_KIND_ALLE_ZUSAMMEN if widget in ALLE_ZUSAMMEN else texte.EINST_KIND_ALLE_KINDER] + \
                [self.kid_name(a, cd) for a, cd in self.kids]
            return keys, names

        def kid_keys(self) -> list:
            return [f"{a.id}:{cd.child.id}" for a, cd in self.kids]

        def kind_text(self, w) -> str:
            keys, names = self.kid_choices(w.widget)
            if w.kind in keys:
                return (texte.EINST_KIND_ALLE_ZUSAMMEN_KLEIN if w.widget in ALLE_ZUSAMMEN
                        else texte.EINST_KIND_ALLE_KINDER_KLEIN) if w.kind == "alle" else names[keys.index(w.kind)]
            return w.kind

        def build_widgets(self):
            groups = []
            g = Adw.PreferencesGroup(title=texte.EINST_WIDGETS_TITEL, description=texte.EINST_WIDGETS_BESCHREIBUNG)
            hb = Gtk.Box(spacing=6)
            if self.cfg.widgets:
                hb.append(button(texte.EINST_ALLE_STARTEN, on_click=self.start_all))
            hb.append(button(texte.EINST_HINZUFUEGEN, on_click=self.add_widget))
            g.set_header_suffix(hb)
            if not shutil.which("conky"):
                g.add(row(texte.EINST_CONKY_FEHLT, texte.EINST_CONKY_INSTALLIEREN,
                          Gtk.Image(icon_name="dialog-warning-symbolic")))
            if not self.cfg.widgets:
                g.add(row(texte.EINST_WIDGET_KEINES, texte.EINST_WIDGET_KEINES_HINWEIS))
            pos_keys = list(widgets.POSITIONS)
            for w in self.cfg.widgets or []:
                running = bool(widgets.conky_pids([w.file]))
                where = (widgets.POSITIONS.get(w.position, w.position) if self.cfg.layout == "frei"
                         else texte.einst_widget_platz(self.cfg.widgets.index(w) + 1))
                ex = Adw.ExpanderRow(title=esc(texte.einst_widget_titel(conky.widget_title(w), self.kind_text(w))),
                                     subtitle=f"{where} · "
                                              f"{texte.einst_widget_hoehe_px(w.height) if w.height else texte.EINST_WIDGET_HOEHE_INHALT}"
                                              f"{' · ' + texte.einst_groesse_prozent(w.scale) if w.scale != konfig.SCALE_DEFAULT else ''}"
                                              f" · {texte.WIDGET_LAEUFT if running else texte.WIDGET_AUS}")
                self.add_order_controls(ex, w)
                art = WIDGET_ARTEN.index(w.widget) if w.widget in WIDGET_ARTEN else 0
                inhalt = combo(texte.EINST_INHALT, WIDGET_ARTEN_TEXT, art,
                               lambda i, w=w: self.change_widget(w, widget=WIDGET_ARTEN[i]))
                inhalt.set_subtitle(esc(WIDGET_ARTEN_INFO.get(w.widget, "")))
                ex.add_row(inhalt)
                keys, names = self.kid_choices(w.widget)
                kinds = keys if w.kind in keys else keys + [w.kind]
                if u.kid_choice_shown(self.kid_keys()):   # bei genau einem Kind gibt es nichts zu wählen
                    kid_row = combo(texte.EINST_KIND, names + ([] if w.kind in keys else [w.kind]), kinds.index(w.kind),
                                    lambda i, w=w, kinds=kinds: self.change_widget(w, kind=kinds[i]))
                    if w.widget == "mitteilungen":
                        kid_row.set_subtitle(esc(texte.EINST_KIND_MITTEILUNGEN_HINWEIS))
                    ex.add_row(kid_row)
                if w.widget in ("stundenplan", "sammel"):
                    ex.add_row(self.widget_switch(texte.EINST_KOMPAKT, w.compact, lambda v, w=w: self.change_widget(w, compact=v)))
                if w.widget in ("hausuebungen", "sammel"):
                    ex.add_row(self.widget_switch(texte.EINST_UEBERFAELLIGE, w.overdue,
                                                  lambda v, w=w: self.change_widget(w, overdue=v)))
                if w.widget in ("abwesenheiten", "sammel"):
                    ex.add_row(hide_combo(texte.EINST_ENTSCHULDIGTE_AUSBLENDEN, w.hideExcused,
                                          lambda v, w=w: self.change_widget(w, hideExcused=v)))
                if w.widget in ("mitteilungen", "sammel"):
                    ex.add_row(hide_combo(texte.EINST_GELESENE_AUSBLENDEN, w.hideRead,
                                          lambda v, w=w: self.change_widget(w, hideRead=v)))
                if w.widget == "sammel":
                    self.add_section_rows(ex, w)
                if self.cfg.layout == "frei":
                    ex.add_row(combo(texte.EINST_ECKE, [widgets.POSITIONS[p] for p in pos_keys],
                                     pos_keys.index(w.position) if w.position in pos_keys else 0,
                                     lambda i, w=w: self.change_widget(w, position=pos_keys[i])))
                ex.add_row(combo(texte.EINST_HOEHE, [texte.EINST_HOEHE_INHALT, texte.EINST_HOEHE_FEST], 1 if w.height else 0,
                                 lambda i, w=w: self.change_widget(w, height=(w.height or 420) if i else 0)))
                if w.height:
                    spin = Gtk.SpinButton.new_with_range(120, 1600, 10)
                    spin.set_value(w.height)
                    spin.connect("value-changed", lambda s, w=w: self.change_soon(w, height=int(s.get_value())))
                    ex.add_row(row(texte.EINST_HOEHE_FEST_PX, texte.EINST_HOEHE_FEST_HINWEIS, spin))
                scale = Gtk.SpinButton.new_with_range(konfig.SCALE_MIN, konfig.SCALE_MAX, konfig.SCALE_STEP)
                scale.connect("output", lambda s: s.set_text(texte.einst_groesse_prozent(int(s.get_value()))) or True)   # „85 %“
                scale.set_numeric(False)   # sonst weist das Feld „85 %“ zurück (new_with_range lässt nur Ziffern zu)
                scale.set_width_chars(6)
                scale.set_value(w.scale)   # nach „output“, sonst bleibt das Feld bis zur ersten Änderung leer
                scale.connect("value-changed", lambda s, w=w: self.change_soon(w, scale=int(s.get_value())))
                ex.add_row(row(texte.EINST_GROESSE, texte.EINST_GROESSE_HINWEIS, scale))
                ex.add_row(combo(texte.EINST_HINTERGRUND, [texte.EINST_HINTERGRUND_DUNKEL, texte.EINST_HINTERGRUND_HELL],
                                 1 if w.theme == konfig.THEME_HELL else 0,
                                 lambda i, w=w: self.change_widget(w, theme=[konfig.THEME_DUNKEL, konfig.THEME_HELL][i])))
                rm = row(texte.EINST_WIDGET_ENTFERNEN, texte.EINST_WIDGET_ENTFERNEN_HINWEIS,
                         button(texte.EINST_ENTFERNEN, style="destructive-action", on_click=lambda w=w: self.remove_widget(w)))
                ex.add_row(rm)
                g.add(ex)
            groups.append(g)
            return groups

        def widget_switch(self, title: str, value: bool, setter):
            sw = Gtk.Switch(active=value, valign=Gtk.Align.CENTER)
            sw.connect("notify::active", lambda *_: setter(sw.get_active()))
            r = row(title, "", sw)
            r.set_activatable_widget(sw)
            return r

        def add_order_controls(self, ex, w):
            """Pfeile rauf/runter und ein Griff zum Ziehen; Ablegen auf einem anderen Widget setzt es an dessen Platz."""
            i, n = self.cfg.widgets.index(w), len(self.cfg.widgets)
            handle = Gtk.Image(icon_name="list-drag-handle-symbolic", tooltip_text=texte.EINST_REIHENFOLGE_ZIEHEN)
            handle.set_cursor(Gdk.Cursor.new_from_name("grab", None))
            ex.add_prefix(handle)
            arrows = Gtk.Box(valign=Gtk.Align.CENTER)
            for label, tip, delta, ok in (("↑", texte.EINST_NACH_VORN, -1, i > 0), ("↓", texte.EINST_NACH_HINTEN, 1, i < n - 1)):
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

        def add_section_rows(self, ex, w):
            """Bereiche des Sammel-Widgets: Mehrfachwahl, mindestens einer; alle gewählt wird als leer gespeichert."""
            ex.add_row(row(texte.EINST_BEREICHE, texte.EINST_BEREICHE_HINWEIS))
            chosen = set(konfig.shown_sections(w.sections))
            for section in u.SECTIONS:
                cb = Gtk.CheckButton(active=section in chosen)
                r = row(u.SECTION_TITLES[section], "", cb)
                r.set_activatable_widget(cb)
                cb.connect("toggled", lambda b, s=section, w=w, chosen=chosen: self.toggle_section(w, chosen, s, b))
                ex.add_row(r)

        def toggle_section(self, w, chosen, section, cb):
            if cb.get_active():
                chosen.add(section)
            elif len(chosen) > 1:
                chosen.discard(section)
            else:
                cb.set_active(True)   # mindestens ein Bereich
                return
            sections = konfig.norm_sections(chosen)
            if sections != w.sections:   # ohne Neuaufbau der Liste: die Zeile bleibt aufgeklappt
                widgets.update_widget(self.cfg, w, sections=sections)

        def build_layout(self):
            """Reiter Anordnung: Anordnung, Ausrichtung, Spalten und der Bildschirm, auf dem angeordnet wird."""
            c = self.cfg
            g = Adw.PreferencesGroup(title=texte.EINST_ANORDNUNG_TITEL, description=texte.EINST_ANORDNUNG_BESCHREIBUNG)
            keys, sides = list(widgets.LAYOUTS), list(widgets.SIDES)
            g.add(combo(texte.EINST_ANORDNUNG, list(widgets.LAYOUTS.values()), keys.index(c.layout) if c.layout in keys else 0,
                        lambda i: self.change_layout(layout=keys[i])))
            if c.layout != "frei":
                g.add(combo(texte.EINST_AUSRICHTUNG, list(widgets.SIDES.values()), sides.index(c.layoutSide)
                            if c.layoutSide in sides else 0, lambda i: self.change_layout(side=sides[i])))
            if c.layout == "block":
                spin = Gtk.SpinButton.new_with_range(1, 6, 1)
                spin.set_value(c.layoutColumns)
                spin.connect("value-changed", lambda s: self.change_layout(columns=int(s.get_value())))
                g.add(row(texte.EINST_SPALTEN, "", spin))
            return [g, self.build_screens()]

        def screen_choices(self) -> tuple:
            """([(Schlüssel, Nummer, Text)], fehlt): die wählbaren Bildschirme – der Hauptbildschirm, dann jeder weitere –, und ob
            der gespeicherte nicht angeschlossen ist. Er bleibt dann als Auswahl stehen (es gilt der Hauptbildschirm, bis er
            wieder da ist)."""
            mons = bildschirm.monitors()
            main = bildschirm.main_monitor(mons)
            choices = [("", 0, texte.EINST_BILDSCHIRM_HAUPT)]
            for m in bildschirm.ordered(mons)[1:]:
                choices.append((bildschirm.key(m, main), bildschirm.number(mons, m), bildschirm.describe(mons, m)))
            missing = bool(self.cfg.screen) and self.cfg.screen not in [k for k, _, _ in choices]
            if missing:
                nr = self.cfg.screenNr or len(choices) + 1
                choices.append((self.cfg.screen, nr, texte.einst_bildschirm_fehlt(nr)))
            return choices, missing

        def build_screens(self):
            choices, missing = self.screen_choices()
            keys = [k for k, _, _ in choices]
            g = Adw.PreferencesGroup(description=texte.EINST_BILDSCHIRM_HINWEIS)
            r = combo(texte.EINST_BILDSCHIRM, [t for _, _, t in choices], keys.index(self.cfg.screen) if self.cfg.screen in keys else 0,
                      lambda i: self.change_screen(keys[i], choices[i][1]))
            if missing:
                r.set_subtitle(esc(texte.EINST_BILDSCHIRM_FEHLT_HINWEIS))
            g.add(r)
            return g

        # -------------------------------------------------------- Aktionen
        def redraw_widgets(self):
            GLib.idle_add(lambda: self.set_groups("widgets", self.build_widgets()) and False)

        def change_layout(self, layout="", side="", columns=0):
            c = self.cfg
            if (layout or c.layout, side or c.layoutSide, columns or c.layoutColumns) == \
                    (c.layout, c.layoutSide, c.layoutColumns):
                return
            widgets.set_layout(c, layout or c.layout, side, columns)
            self.redraw_widgets()
            GLib.idle_add(lambda: self.set_groups("anordnung", self.build_layout()) and False)   # Ausrichtung, Spalten

        def change_screen(self, key: str, number: int):
            """Bildschirm der Anordnung wählen (leer: der Hauptbildschirm); gespeichert wird der Schlüssel, nicht die Nummer."""
            if key == self.cfg.screen:
                return
            self.cfg.screen, self.cfg.screenNr = key, number
            self.save_now()

        def move_widget(self, w, delta):
            widgets.move_widget(self.cfg, w, delta)
            self.redraw_widgets()

        def change_soon(self, w, **changes):
            """Höhe oder Größe erst übernehmen, wenn sich der Wert eine halbe Sekunde nicht mehr ändert. Ändern sich beide
            hintereinander, gelten beide."""
            self.soon = getattr(self, "soon", {})
            self.soon.setdefault(w.name, (w, {}))[1].update(changes)
            if getattr(self, "soon_timer", 0):
                GLib.source_remove(self.soon_timer)
            self.soon_timer = GLib.timeout_add(500, self.apply_soon)

        def apply_soon(self):
            self.soon_timer = 0
            pending, self.soon = getattr(self, "soon", {}), {}
            for w, changes in pending.values():
                widgets.update_widget(self.cfg, w, **changes)
            return False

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
                w = widgets.add_widget(self.cfg, "uebersicht", kind=u.kid_for_widget(self.kid_keys()))   # ein Kind: dieses fest
                widgets.start_widget(w)
                self.toast(texte.EINST_ZUGANG_GESPEICHERT_WIDGET)
            else:
                self.toast(texte.EINST_ZUGANG_GESPEICHERT)
            self.rebuild()

        def confirm_remove_account(self, a):
            message, detail = texte.einst_zugang_entfernen_frage(a.label), texte.EINST_ZUGANG_ENTFERNEN_DETAIL
            if hasattr(Gtk, "AlertDialog"):   # GTK ≥ 4.10
                d = Gtk.AlertDialog(message=message, detail=detail, buttons=[texte.EINST_ABBRECHEN, texte.EINST_ENTFERNEN],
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
            d.add_button(texte.EINST_ABBRECHEN, Gtk.ResponseType.CANCEL)
            d.add_button(texte.EINST_ENTFERNEN, Gtk.ResponseType.ACCEPT)

            def response(dlg, r):
                dlg.destroy()
                if r == Gtk.ResponseType.ACCEPT:
                    self.remove_account(a)
            d.connect("response", response)
            d.present()

        def remove_account(self, a):
            try:
                abruf.remove_account(self.cfg, a)   # erst das Passwort; bleibt es, bleibt auch der Zugang (RFB-13)
            except schluessel.KeyringError as e:
                self.toast(texte.passwort_nicht_entfernt(e))
                return
            self.save_now(texte.EINST_ZUGANG_ENTFERNT)
            self.rebuild()

        def on_refresh(self):
            if not self.cfg.complete:
                self.toast(texte.EINST_ERST_ZUGANG)
                return
            self.refresh_btn.set_sensitive(False)
            self.toast(texte.EINST_LADE_NEU)

            def done(_r, err):
                self.refresh_btn.set_sensitive(True)
                self.rebuild()
                errors = [s.error for s in self.states.values() if s.error]
                self.toast(texte.fehler_mit_text(errors[0]) if errors
                           else (texte.fehler_mit_text(err) if err else texte.EINST_AKTUALISIERT))
                return True
            snapshot = copy.deepcopy(self.cfg)   # RFB-20: der Thread liest nur die Kopie
            in_thread(lambda: (abruf.refresh_all(snapshot, force=True), widgets.redraw_widgets()), done)   # ohne Neustart

        def add_widget(self):
            w = widgets.add_widget(self.cfg, "uebersicht", kind=u.kid_for_widget(self.kid_keys()))   # ein Kind: dieses fest
            started = widgets.start_widget(w)
            self.toast(texte.einst_widget_angelegt(conky.widget_title(w)) if started
                       else texte.einst_widget_angelegt_spaeter(conky.widget_title(w)))
            self.set_groups("widgets", self.build_widgets())

        def change_widget(self, w, **changes):
            if all(getattr(w, k) == v for k, v in changes.items()):
                return
            widgets.update_widget(self.cfg, w, **changes)
            self.redraw_widgets()

        def remove_widget(self, w):
            widgets.remove_widget(self.cfg, w)
            self.toast(texte.einst_widget_entfernt(conky.widget_title(w)))
            GLib.idle_add(lambda: self.set_groups("widgets", self.build_widgets()) and False)

        def start_all(self):
            if not widgets.can_start_conky():
                self.toast(texte.EINST_CONKY_FEHLT_TOAST)
                return
            for w in self.cfg.widgets or []:
                widgets.write_widget(w)
                widgets.start_widget(w)
            self.toast(texte.EINST_WIDGETS_GESTARTET)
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
               for d in (konfig.pfade.config_dir, konfig.pfade.cache_dir, konfig.pfade.data_dir, konfig.pfade.autostart_dir))


def main(argv=None) -> int:
    stundenplan.install_hooks()   # auch Fehler in GTK-Rückrufen und Threads: fester Text statt Traceback mit Meldung (SI-7)
    p = argparse.ArgumentParser(description="Einstellungen für stundenplan-widget")
    p.add_argument("--seite", default="zugaenge", choices=[k for k, _, _ in SEITEN])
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
    konfig.secure_existing()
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
