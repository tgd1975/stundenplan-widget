"""stundenplan-widget für Linux (Conky).

Widgets: stundenplan, naechste (Nächste Stunde), hausuebungen, tests, klassenbuch (Klassenbucheinträge), abwesenheiten, mitteilungen,
sammel (Bereiche nach Wahl untereinander), uebersicht (das Wichtigste).
Mehrere Zugänge (Schüler- und Eltern-Konten) und mehrere Kinder.

Einstellungen im Fenster: einstellungen.py (im App-Menü „Stundenplan-Widget“).

Befehle:
  stundenplan.py setup                      Zugänge und Anzeige einrichten (im Terminal)
  stundenplan.py kinder                     gefundene Kinder auflisten
  stundenplan.py show [-w ART] [-k KIND]     Widget-Inhalt im Terminal ausgeben
  stundenplan.py refresh                    Daten sofort neu laden
  stundenplan.py add-widget ART [-k KIND] [--position top_left]   Conky-Widget anlegen (freier Platz) und starten
  stundenplan.py anordnen frei|zeile|spalte|block [--seite rechts|links|mitte] [--spalten N]   alle Widgets anordnen
  stundenplan.py list-widgets | remove-widget NAME
  stundenplan.py conky --name NAME           Ausgabe für Conky (${texeci …} in der Conky-Datei)
  stundenplan.py upgrade                    nach dem Installieren: Widget-Dateien übernehmen und anpassen (install.sh)
  stundenplan.py diagnose                   anonymisierte Serverantworten zur Fehlersuche speichern

Diese Datei ist der Einstieg (Conky-Dateien, einstellungen.py und install.sh rufen sie auf) und enthält nur die Befehle
und den Dialog im Terminal. Die Arbeit liegt in den Modulen daneben, jedes baut nur auf den vorigen auf:
  untis.py, feste.py   Kern: Abruf, Auslesen, Regeln, Feste (die Referenz für alle Plattformen)
  texte.py             Texte, erzeugt aus gemeinsam/texte.json (nie von Hand ändern)
  konfig.py            Pfade, Zugänge, Widgets, Datei-Rechte, Einstellungsdatei
  schluessel.py        Passwörter im Schlüsselbund
  abruf.py             Zwischenspeicher, Sperre, Wartezeiten, Kinder
  conky.py             Ausgabe für Conky: Inhalt, Vorlage der Conky-Datei
  widgets.py           Conky-Dateien, Anordnung, Fensterhöhe (X11), Prozesse
  diagnose.py          anonymisierte Diagnose, Angaben für den Fehlerbericht

Nur Python-Standardbibliothek (ab 3.10). Ein eigenes Projekt, nicht von Untis.
"""
import argparse
import dataclasses
import getpass
import os
import secrets
import sys
import threading
import traceback
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import konfig  # noqa: E402
import schluessel  # noqa: E402
import abruf  # noqa: E402
import conky  # noqa: E402
import widgets  # noqa: E402
import diagnose  # noqa: E402
import untis as u  # noqa: E402
import feste  # noqa: E402
import texte  # noqa: E402


# =========================================================================== Befehle
# Dialog nach CLI-Brauch: in eckigen Klammern steht, was Enter übernimmt; Pflichtfelder fragen nach.
def _ask(prompt: str, default: str = "", required: bool = False) -> str:
    while True:
        v = input(f"{prompt}{f' [{default}]' if default else ''}: ").strip()
        if v or default or not required:
            return v or default


def _yes(prompt: str, default: bool) -> bool:
    v = input(f"{prompt} [{texte.SETUP_JA_NEIN_STANDARD_JA if default else texte.SETUP_JA_NEIN_STANDARD_NEIN}]: ").strip().lower()
    return v.startswith("j") if v else default


def looks_like_address(text: str) -> bool:
    return "://" in text or "webuntis." in text.lower()


def _pick_school(acc: konfig.Account) -> bool:
    """Schule suchen oder Adresse übernehmen. False: Enter beim Ändern – alles bleibt."""
    while True:
        q = _ask(texte.SETUP_FRAGE_SCHULE, acc.school, required=True)
        if acc.complete and q == acc.school:
            return False
        if looks_like_address(q):
            server = u.normalize_server(q)
            if server and not u.url_allowed(server):
                print(f"  {u.HTTPS_ONLY}")
                continue
            acc.server = server.replace("https://", "")
            acc.school = u.school_from_url(q) or _ask(texte.SETUP_FRAGE_LOGINNAME, required=True)
            return True
        try:
            schools = u.search_schools(q)
        except u.UntisError as e:
            print(f"  {e}")
            continue
        if not schools:
            print("  " + texte.SCHULE_KEINE_GEFUNDEN)
            continue
        for i, s in enumerate(schools[:20], 1):
            print("  " + texte.setup_schule_zeile(f"{i:2}", s.get("displayName", ""), s.get("address", "")))
        if len(schools) > 20:
            print("      " + texte.schulen_weitere(len(schools) - 20))
        print("   " + texte.SETUP_NICHT_DABEI)
        pick = _ask(texte.SETUP_FRAGE_NUMMER, "1")
        if pick.isdigit() and 1 <= int(pick) <= min(len(schools), 20):
            s = schools[int(pick) - 1]
            acc.server = (u.normalize_server(s.get("serverUrl") or "") or s.get("server", "")).replace("https://", "")
            acc.school = s.get("loginName", "")
            print("  " + texte.setup_schule_gewaehlt(s.get("displayName", "")))
            return True


def test_account(acc: konfig.Account, pw: str):
    print("\n" + texte.SETUP_TESTE_VERBINDUNG)
    with abruf.session_lock():   # nicht neben einem Abruf: sonst hat das Konto zwei Sitzungen (RFB-7)
        data = u.fetch_account(acc.server, acc.school, acc.user, pw, acc.className)
    for cd in data.children:
        err = ", ".join(texte.setup_bereichsfehler_eintrag(u.SECTION_TITLES[k], v) for k, v in cd.errors.items())
        print("  " + texte.test_haken(u.child_summary(cd)))
        if err:
            print("    " + texte.test_nicht_verfuegbar(err))
    if data.messagesError:
        print("  " + texte.test_mitteilungen_nicht_verfuegbar(data.messagesError))
    else:
        print("  " + texte.test_haken(u.messages_summary(len(data.messages))))
    print("  " + (texte.test_webuntis_version(data.serverVersion) if data.serverVersion else texte.TEST_WEBUNTIS_VERSION_UNBEKANNT))
    if data.error:
        print("  " + texte.fehler_zeile(data.error))
    return data


def setup_account(acc: konfig.Account) -> bool:
    _pick_school(acc)
    while True:
        acc.user = _ask(texte.SETUP_FRAGE_BENUTZER, acc.user, required=True)
        try:
            old = schluessel.load_password(acc) if acc.complete else ""
        except schluessel.KeyringError as e:
            print(f"  {e}")
            return False
        while True:
            pw = getpass.getpass((texte.SETUP_FRAGE_PASSWORT_UNVERAENDERT if old else texte.PASSWORT) + ": ") or old
            if pw:
                break
        try:
            data = test_account(acc, pw)
        except u.UntisError as e:
            print("  " + texte.fehler_mit_text(e))
            if _yes(texte.SETUP_NOCHMAL, True):
                continue
            if not _yes(texte.SETUP_TROTZDEM_SPEICHERN, False):
                return False
            data = None
        break
    # Klasse nur, wenn der Schülerplan gesperrt ist: dann zeigt das Widget den Klassenplan.
    if data is not None and any("timetable" in cd.errors for cd in data.children):
        print("\n" + texte.SETUP_PLAN_GESPERRT)
        k = _ask(texte.SETUP_FRAGE_KLASSE, acc.className or texte.SETUP_WERT_KEINE)
        acc.className = "" if k.lower() in (texte.SETUP_WERT_KEINE, "-") else k
        if acc.className:
            try:
                data = test_account(acc, pw)
            except u.UntisError as e:
                print("  " + texte.fehler_mit_text(e))
    try:
        schluessel.store_password(acc, pw)
    except schluessel.KeyringError as e:
        print(f"  {e}\n  {texte.SETUP_NICHTS_GESPEICHERT}")
        return False
    print(texte.SETUP_PASSWORT_GESPEICHERT)
    if data is not None:
        abruf.save_state(acc, data)
    return True


def setup_design(cfg: konfig.Config):
    names = {"standard": texte.DESIGN_STANDARD, "saisonal": texte.DESIGN_SAISONAL, **feste.COLOR_THEMES}
    print("\n" + texte.SETUP_DESIGN_UEBERSCHRIFT)
    for i, key in enumerate(feste.DESIGNS, 1):
        print(f"  {i}) {names[key]}")
    cur = feste.DESIGNS.index(cfg.theme) + 1 if cfg.theme in feste.DESIGNS else 1
    pick = _ask(texte.SETUP_FRAGE_AUSWAHL, str(cur)).strip()
    cfg.theme = feste.DESIGNS[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(feste.DESIGNS) else "standard"
    print("\n" + texte.SETUP_FEST_FRAGE)
    print("  " + texte.SETUP_FEST_KEINES)
    for i, f in enumerate(feste.FESTIVALS, 1):
        print(f"  {i}) {feste.FESTIVAL_NAMES[f]}")
    cur = str(feste.FESTIVALS.index(cfg.festival) + 1) if cfg.festival in feste.FESTIVALS else "0"
    pick = _ask(texte.SETUP_FRAGE_AUSWAHL, cur).strip()
    cfg.festival = feste.FESTIVALS[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(feste.FESTIVALS) else ""
    if cfg.festival == "ramadan":
        print(texte.SETUP_RAMADAN_HINWEIS)
        v = _ask(texte.SETUP_FRAGE_VERSCHIEBUNG, str(cfg.islamicOffset))
        try:
            cfg.islamicOffset = max(-2, min(2, int(v.replace("−", "-"))))
        except ValueError:
            pass
    print("\n" + texte.SETUP_GEBURTSTAGE_UEBERSCHRIFT)
    for a in cfg.accounts:
        for cd in abruf.load_state(a).children:
            key = f"{a.id}:{cd.child.id}"
            name = cfg.aliases.get(key, cd.child.name)
            v = _ask(f"  {name}", cfg.birthdays.get(key, texte.SETUP_WERT_KEINER))
            if v.lower() in (texte.SETUP_WERT_KEINER, "-"):
                cfg.birthdays.pop(key, None)
            elif feste.parse_birthday(v):
                cfg.birthdays[key] = v
            else:
                print("    " + texte.SETUP_FORMAT_UNBEKANNT)


def cmd_setup(_args):
    try:
        schluessel.check_keyring()
    except schluessel.KeyringError as e:
        print(f"{e}\n{texte.SETUP_KEIN_SCHLUESSELBUND}", file=sys.stderr)
        return 1
    cfg = konfig.load_config()
    if not cfg.accounts:
        print(texte.SETUP_TITEL + "\n")
        acc = konfig.Account(id=secrets.token_hex(3))
        if setup_account(acc):
            cfg.accounts.append(acc)
            widgets.save_and_reload(cfg)
            print("\n" + texte.SETUP_FERTIG_ERSTES)
        return 0
    while True:
        print("\n" + texte.SETUP_ZUGAENGE_UEBERSCHRIFT)
        for i, a in enumerate(cfg.accounts, 1):
            kids = ", ".join(c.child.name for c in abruf.load_state(a).children) or texte.ZUGANG_KEINE_DATEN
            print("  " + texte.setup_zugang_zeile(str(i), a.label, kids))
        print(f"\n  {texte.SETUP_MENUE_HINZUFUEGEN}   {texte.SETUP_MENUE_AENDERN}   {texte.SETUP_MENUE_ENTFERNEN}\n"
              f"  {texte.SETUP_MENUE_ANZEIGE}     {texte.SETUP_MENUE_KINDER}   {texte.SETUP_MENUE_DESIGN}\n"
              f"  {texte.SETUP_MENUE_FERTIG}")
        c = _ask(texte.SETUP_FRAGE_AUSWAHL, "q").lower()
        if c == "q":
            break
        if c == "n":
            acc = konfig.Account(id=secrets.token_hex(3))
            if setup_account(acc):
                cfg.accounts.append(acc)
        elif c in ("ä", "ae", "e") and cfg.accounts:
            n = _ask(texte.SETUP_FRAGE_ZUGANG_NUMMER, "1")
            if n.isdigit() and 1 <= int(n) <= len(cfg.accounts):
                acc = cfg.accounts[int(n) - 1]
                if c == "e":
                    if _yes(texte.setup_zugang_entfernen_frage(acc.label), False):
                        try:
                            abruf.remove_account(cfg, acc)
                        except schluessel.KeyringError as e:   # das Passwort bleibt, also bleibt der Zugang (RFB-13)
                            print("  " + texte.passwort_nicht_entfernt(e))
                else:
                    # auf einer Kopie: ohne gespeichertes Passwort bleibt der Zugang, wie er war (SI-2)
                    changed = dataclasses.replace(acc)
                    if setup_account(changed):
                        cfg.accounts[int(n) - 1] = changed
                        if changed.secret_key != acc.secret_key:   # anderer Benutzer oder Schule: altes Passwort weg
                            try:
                                schluessel.delete_password(acc)
                            except schluessel.KeyringError as e:
                                print("  " + texte.passwort_altes_nicht_entfernt(e))
        elif c == "a":
            cfg.shortNames = _yes(texte.SETUP_FRAGE_KUERZEL, cfg.shortNames)
            cfg.showTeacher = _yes(texte.SETUP_FRAGE_LEHRKRAFT, cfg.showTeacher)
            mins = _ask(texte.SETUP_FRAGE_MINUTEN, str(cfg.refreshMinutes))
            cfg.refreshMinutes = max(5, int(mins)) if mins.isdigit() else 30
        elif c == "d":
            setup_design(cfg)
        elif c == "k":
            for a in cfg.accounts:
                for cd in abruf.load_state(a).children:
                    key = f"{a.id}:{cd.child.id}"
                    v = _ask(texte.setup_frage_anzeigename(cd.child.name), cfg.aliases.get(key, cd.child.name))
                    if v and v != cd.child.name:
                        cfg.aliases[key] = v
                    else:
                        cfg.aliases.pop(key, None)
        widgets.save_and_reload(cfg)
    widgets.save_and_reload(cfg)
    print(texte.setup_einstellungen_datei(konfig.pfade.config_file))
    return 0


def cmd_kinder(_args):
    cfg = konfig.load_config()
    states = abruf.load_states(cfg, True)
    kids = abruf.all_kids(cfg, states)
    if not kids:
        print(texte.CLI_KEINE_KINDER)
        return 1
    for k in kids:
        print("  " + texte.cli_kind_zeile(f"{k.name:<24}", f"{k.data.child.className or '?':<6}",
                                         f"{k.data.child.id:<8}", k.acc.label))
    print("\n" + texte.CLI_KIND_HINWEIS)
    return 0


def cmd_show(args):
    cfg = konfig.load_config()
    print(conky.render_plain(cfg, abruf.load_states(cfg, True), konfig.WIDGETS[args.widget], args.kind, konfig.now(), args.bereiche, args.kompakt, args.ueberfaellig,
                            u.hide_days(args.entschuldigte_ausblenden, u.HIDE_EXCUSED_DAYS),
                            u.hide_days(args.gelesene_ausblenden, u.HIDE_READ_DAYS)))
    return 0


def cmd_refresh(args):
    cfg = konfig.load_config()
    if not cfg.complete:
        print(texte.CLI_NICHT_EINGERICHTET, file=sys.stderr)
        return 1
    abruf.refresh_all(cfg, force=True)
    widgets.redraw_widgets()
    bad = 0
    for a in cfg.accounts:
        s = abruf.load_state(a)
        if not args.quiet:
            print(texte.cli_refresh_zeile(a.label, s.error or texte.CLI_OK))
        bad += bool(s.error)
    return 1 if bad else 0


def cmd_conky(args):
    """Von Conky aufgerufen (`${texeci …}` in der Conky-Datei): die Ausgabe eines Widgets, siehe widgets.conky_output."""
    return widgets.conky_output(args)


def cmd_add_widget(args):
    cfg = widgets.load_config_with_widgets()
    if cfg.nicht_speichern:   # Einstellungen gerade nicht lesbar (Hinweis steht schon auf stderr): nichts tun
        return 1
    widget = konfig.WIDGET_NAMES[konfig.WIDGETS[args.widget]]
    opts = dict(width=args.width, scale=konfig.norm_scale(args.groesse), font=args.font, rotate=args.rotate, theme=args.theme, height=max(0, args.height),
                sections=konfig.parse_sections(args.bereiche), compact=args.kompakt or konfig.compact_default(widget), overdue=args.ueberfaellig,
                hideExcused=u.hide_days(args.entschuldigte_ausblenden, u.HIDE_EXCUSED_DAYS),
                hideRead=u.hide_days(args.gelesene_ausblenden, u.HIDE_READ_DAYS))
    if args.gap:
        opts.update(gapX=args.gap[0], gapY=args.gap[1])
    w = widgets.add_widget(cfg, widget, args.kind, args.position, args.name or "", **opts)
    print(f"{texte.cli_widget_angelegt(w.file)}\n{texte.cli_autostart(konfig.autostart_file(w.name))}")
    if widgets.start_widget(w):
        print(texte.CLI_GESTARTET)
    return 0


def cmd_layout(args):
    cfg = widgets.load_config_with_widgets()
    if cfg.nicht_speichern:   # Einstellungen gerade nicht lesbar (Hinweis steht schon auf stderr): nichts tun
        return 1
    widgets.set_layout(cfg, args.layout, args.seite, args.spalten)
    side = f", {widgets.SIDES[cfg.layoutSide]}" if cfg.layout != "frei" else ""
    cols = f", {texte.cli_anordnung_spalten(cfg.layoutColumns)}" if cfg.layout == "block" else ""
    print(texte.cli_anordnung(f"{widgets.LAYOUTS[cfg.layout]}{side}{cols}"))
    return 0


def cmd_list_widgets(_args):
    cfg = widgets.load_config_with_widgets()
    if cfg.nicht_speichern:   # Einstellungen gerade nicht lesbar (Hinweis steht schon auf stderr): nichts tun
        return 1
    if not cfg.widgets:
        print(texte.CLI_KEINE_WIDGETS)
    for w in cfg.widgets:
        running = texte.WIDGET_LAEUFT if widgets.conky_pids([w.file]) else texte.WIDGET_AUS
        height = texte.cli_hoehe_px(w.height) if w.height else texte.CLI_HOEHE_DYNAMISCH
        print(f"  {w.name:<24} {conky.widget_title(w):<14} {w.kind:<10} {widgets.POSITIONS.get(w.position, w.position):<13} "
              f"{height:<10} {running}")
    return 0


def cmd_remove_widget(args):
    cfg = widgets.load_config_with_widgets()
    if cfg.nicht_speichern:   # Einstellungen gerade nicht lesbar (Hinweis steht schon auf stderr): nichts tun
        return 1
    w = next((o for o in cfg.widgets if o.name == args.name), None)
    if not w:
        print(texte.cli_kein_widget(args.name), file=sys.stderr)
        return 1
    widgets.remove_widget(cfg, w)
    print(texte.cli_entfernt(args.name))
    return 0


def cmd_upgrade(args):
    """Nach dem Installieren: alte Widget-Dateien übernehmen, fehlende schreiben, laufende neu laden oder starten.
    Vorhandene Dateien bleiben, wie sie sind – sie können von Hand angepasst sein (z. B. out_to_wayland)."""
    cfg = widgets.load_config_with_widgets()
    if cfg.nicht_speichern:   # Einstellungen gerade nicht lesbar (Hinweis steht schon auf stderr): nichts anfassen, nichts schreiben
        return 0
    # Ein laufendes Conky lädt seine geänderte Datei selbst neu und kann dabei abstürzen: was lief, läuft danach wieder
    was_running = [w.file for w in cfg.widgets if widgets.conky_pids([w.file])]
    renamed, restart = widgets.kind_free_names(cfg)   # Name und Befehlszeile ohne Vornamen (SI-6)
    if renamed:
        konfig.save_config(cfg)
        was_running = [f for f in was_running if f.exists()] + restart
    moved = []
    if cfg.layout == "frei":   # bis 2.0.0-beta.6 ohne Rand gerechnet: Nachbarn überlappten um 8 px
        for w in cfg.widgets:
            before = (w.gapX, w.gapY)
            widgets.place(cfg.widgets, w)
            if (w.gapX, w.gapY) != before:
                moved.append(w)
        if moved:
            konfig.save_config(cfg)
    for w in cfg.widgets:
        if not w.file.exists() or w in moved:
            widgets.write_widget(w)
        else:
            conky.adopt_kind_free(w.file)
            conky.adopt_auto_reload(w.file)   # zuerst: danach lädt Conky bei den übrigen Änderungen nicht mehr selbst neu
            conky.adopt_window_type(w.file)
            conky.adopt_text_line(w.file)
            conky.adopt_buffer(w.file)
            conky.adopt_interval(w.file, conky.refresh_interval(w))   # RFB-19: Lauf und Wechsel der Kinder im selben Takt
            conky.adopt_min_height(w.file, w.height)   # RFB-21: Mindesthöhe mit WINDOW_EXTRA_H
            conky.adopt_short_command(w.file, w)   # zuletzt: ohne Optionen, Conky schneidet lange Befehle ab
    if args.first_widget and cfg.complete and not cfg.widgets:
        w = widgets.add_widget(cfg, "uebersicht")
        print(texte.cli_widget_angelegt(w.name))
    if args.start:
        for w in cfg.widgets:
            widgets.start_widget(w)
    else:
        widgets.render_all()
        widgets.restart_widgets(widgets.all_widget_files(), ensure=was_running)
    return 0


def cmd_diagnose(args):
    cfg = konfig.load_config()
    if not cfg.complete:
        print(texte.CLI_NICHT_EINGERICHTET, file=sys.stderr)
        return 1
    out = Path(args.out).expanduser()
    with abruf.session_lock():   # wartet auf einen laufenden Abruf (RFB-7)
        diagnose.write_diagnose(cfg, out)
    print(f"\n{texte.diagnose_gespeichert(out)}\n{diagnose.DIAGNOSE_NACHHER}")
    return 0


CRASH_FEHLER = texte.FEHLER_PROGRAMM


def crash_text(exc_type, tb=None) -> str:
    """Fester Text für einen unerwarteten Fehler auf stderr (Journal, .xsession-errors; SI-7): der Typ der Ausnahme und
    die Stelle im Programm (Dateiname ohne Ordner, Zeile, Funktion) – nie ihre Meldung (sie kann Namen, Server oder
    Pfade mit dem Benutzernamen enthalten) und keine Pfade."""
    where = ""
    frames = traceback.extract_tb(tb) if tb is not None else []
    if frames:
        f = frames[-1]
        where = f" in {os.path.basename(f.filename)}:{f.lineno} ({f.name})"
    return f"{CRASH_FEHLER} {exc_type.__name__}{where}"


def excepthook(exc_type, exc, tb):
    """sys.excepthook: statt des Tracebacks mit Meldung und Pfaden nur crash_text."""
    if issubclass(exc_type, KeyboardInterrupt):
        return
    try:
        print(crash_text(exc_type, tb), file=sys.stderr)
    except Exception:  # noqa: BLE001 – im Fehlerfall nichts mehr ausgeben, was Daten enthalten könnte
        pass


def thread_excepthook(args):
    """threading.excepthook: Fehler in Threads (zum Beispiel „widgets-tauschen“) gehen nicht über sys.excepthook."""
    if args.exc_type is SystemExit:
        return
    excepthook(args.exc_type, args.exc_value, args.exc_traceback)


def unraisablehook(unraisable):
    """sys.unraisablehook: Ausnahmen in __del__ und ähnlichen Stellen; nur Typ und Stelle, nie err_msg, Objekt oder Meldung."""
    exc_type = unraisable.exc_type
    if exc_type is None:
        return
    excepthook(exc_type, unraisable.exc_value, unraisable.exc_traceback)


def install_hooks():
    """Alle Wege, auf denen Python einen Traceback mit Meldung und Pfaden auf stderr schreibt (Journal; SI-7)."""
    sys.excepthook = excepthook
    threading.excepthook = thread_excepthook
    sys.unraisablehook = unraisablehook


def main(argv=None):
    p = argparse.ArgumentParser(description="WebUntis-Widgets: Stundenplan, Hausübungen, Tests, "
                                            "Klassenbucheinträge, Abwesenheiten, Mitteilungen.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="Zugänge und Anzeige einrichten").set_defaults(fn=cmd_setup)
    sub.add_parser("kinder", help="gefundene Kinder auflisten").set_defaults(fn=cmd_kinder)

    s = sub.add_parser("show", help="Widget-Inhalt im Terminal")
    widgets.widget_args(s)
    s.set_defaults(fn=cmd_show)
    r = sub.add_parser("refresh", help="Daten sofort neu laden")
    r.add_argument("--quiet", action="store_true")
    r.add_argument("--stale", action="store_true", help=argparse.SUPPRESS)
    r.set_defaults(fn=lambda a: (abruf.refresh_all(konfig.load_config(), only_stale=True), 0)[1] if a.stale else cmd_refresh(a))
    c = sub.add_parser("conky", help="Ausgabe für Conky")
    widgets.conky_args(c)   # was fehlt, kommt aus den Einstellungen des Widgets --name
    c.set_defaults(fn=cmd_conky)
    a = sub.add_parser("add-widget", help="Conky-Widget anlegen (mit Autostart) und starten")
    a.add_argument("widget", choices=sorted(konfig.WIDGETS), metavar="ART")
    a.add_argument("-k", "--kind", default="alle")
    a.add_argument("--bereiche", default="", help=widgets.BEREICHE_HELP)
    a.add_argument("--kompakt", action="store_true", help="stundenplan: kompakte Sicht (das Sammel-Widget ist beim Anlegen immer kompakt)")
    a.add_argument("--ueberfaellig", action="store_true", help="hausuebungen, sammel: auch überfällige Hausübungen zeigen")
    widgets.hide_options(a)
    a.add_argument("--position", default="top_right", choices=list(widgets.POSITIONS))
    a.add_argument("--gap", type=int, nargs=2, metavar=("X", "Y"), help="Abstand zum Rand (sonst erster freier Platz)")
    a.add_argument("--width", type=int, default=320)
    a.add_argument("--groesse", type=int, default=konfig.SCALE_DEFAULT, help="Größe in Prozent (70 bis 130 in 5er-Schritten)")
    a.add_argument("--font", default="DejaVu Sans")
    a.add_argument("--rotate", type=int, default=20)
    a.add_argument("--theme", default=konfig.THEME_DUNKEL, choices=sorted(conky.THEMES))
    a.add_argument("--name")
    a.add_argument("--height", type=int, default=0, help=texte.CLI_HILFE_HOEHE)
    a.set_defaults(fn=cmd_add_widget)
    an = sub.add_parser("anordnen", help="alle Widgets anordnen: frei, zeile, spalte, block")
    an.add_argument("layout", choices=list(widgets.LAYOUTS))
    an.add_argument("--seite", choices=list(widgets.SIDES), default="")
    an.add_argument("--spalten", type=int, default=0, help="Spalten bei block")
    an.set_defaults(fn=cmd_layout)
    sub.add_parser("list-widgets", help="angelegte Widgets").set_defaults(fn=cmd_list_widgets)
    rm = sub.add_parser("remove-widget", help=texte.EINST_WIDGET_ENTFERNEN)
    rm.add_argument("name")
    rm.set_defaults(fn=cmd_remove_widget)
    up = sub.add_parser("upgrade", help=argparse.SUPPRESS)   # von install.sh
    up.add_argument("--first-widget", action="store_true")
    up.add_argument("--start", action="store_true")
    up.set_defaults(fn=cmd_upgrade)
    dg = sub.add_parser("diagnose", help="anonymisierte Serverantworten speichern")
    dg.add_argument("--out", default="~/" + diagnose.DIAGNOSE_DATEI)
    dg.set_defaults(fn=cmd_diagnose)
    args = p.parse_args(argv)
    konfig.secure_existing()
    try:
        return args.fn(args)
    except (KeyboardInterrupt, EOFError):
        print()
        return 130
    except Exception as e:  # noqa: BLE001 – kein Traceback mit Meldung und Pfaden in Journal oder Terminal (SI-7)
        print(crash_text(type(e), e.__traceback__), file=sys.stderr)
        return 1


if __name__ == "__main__":
    install_hooks()
    sys.exit(main())
