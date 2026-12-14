"""Erzeugt aus gemeinsam/texte.json – nicht von Hand ändern.
Neu erzeugen: python3 tools/gemeinsam_texte.py
"""

ABWESENHEIT_ABWESEND = "Abwesend"
ABWESENHEIT_ENTSCHULDIGT = "entschuldigt"
ABWESENHEIT_OFFEN = "offen"
ABWESENHEIT_VERSPAETUNG = "Verspätung"
ABWESENHEIT_VORGABE = "Abwesenheit"
ANORDNUNG_BLOCK = "Block (Raster)"
ANORDNUNG_FREI = "Frei (bleibt stehen)"
ANORDNUNG_SPALTE = "Spalte (untereinander)"
ANORDNUNG_ZEILE = "Zeile (nebeneinander)"
AUTOSTART_BESCHREIBUNG = "Conky-Widget aus WebUntis-Daten"
BEREICH_ABWESENHEITEN = "Abwesenheiten"
BEREICH_HAUSUEBUNGEN = "Hausübungen"
BEREICH_KLASSENBUCH = "Klassenbucheinträge"
BEREICH_MITTEILUNGEN = "Mitteilungen"
BEREICH_NAECHSTE_STUNDE = "Nächste Stunde"
BEREICH_STUNDENPLAN = "Stundenplan"
BEREICH_TESTS = "Tests"
BEREICH_UEBERSICHT = "Übersicht"
BILDSCHIRM_LAGE_LINKS = "links vom Hauptbildschirm"
BILDSCHIRM_LAGE_OBEN = "über dem Hauptbildschirm"
BILDSCHIRM_LAGE_RECHTS = "rechts vom Hauptbildschirm"
BILDSCHIRM_LAGE_UNTEN = "unter dem Hauptbildschirm"
CLI_GESTARTET = "Gestartet."
CLI_HILFE_HOEHE = "feste Fensterhöhe in px (sonst so hoch wie der Inhalt)"
CLI_HOEHE_DYNAMISCH = "dynamisch"
CLI_KEINE_KINDER = "Keine Kinder gefunden. Erst einrichten: stundenplan.py setup"
CLI_KEINE_WIDGETS = "Keine Widgets angelegt. Beispiel: stundenplan.py add-widget uebersicht"
CLI_KIND_HINWEIS = "Für --kind/-k: Vorname, Nachname, ID oder 'alle'."
CLI_NICHT_EINGERICHTET = "Noch nicht eingerichtet: stundenplan.py setup"
CLI_OK = "OK"
DESIGN_DSCHUNGEL = "Dschungel"
DESIGN_EINHORN = "Einhorn"
DESIGN_GOTH = "Goth"
DESIGN_LAVA = "Lava"
DESIGN_OZEAN = "Ozean"
DESIGN_SAISONAL = "Jahreszeiten"
DESIGN_STANDARD = "Standard"
DESIGN_WELTRAUM = "Weltraum"
DIAGNOSE_FEHLER = "Die Diagnose konnte nicht erstellt werden."
DIAGNOSE_LAEUFT = "Diagnose wird erstellt … (kann eine halbe Minute dauern)"
DIAGNOSE_NACHHER = "Enthalten sind Aufbau und Statuswerte der Serverantworten; Namen und Texte sind durch\nPlatzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen."
DIAGNOSE_OHNE_ZUGANG = "Bitte zuerst einen Zugang hinzufügen."
DIAGNOSE_VORHER = "Die Diagnose zeichnet auf, wie WebUntis auf deine Zugänge antwortet. Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein. Das Ergebnis lässt sich speichern und an eine Fehlermeldung anhängen."
EINST_ABBRECHEN = "Abbrechen"
EINST_AENDERN_TOOLTIP = "Ändern"
EINST_AKTUALISIERT = "Aktualisiert"
EINST_ALLE_STARTEN = "Alle starten"
EINST_ANMELDUNG_BESCHREIBUNG = "Schüler- oder Eltern-Zugang. Das Passwort liegt nur im Schlüsselbund des Systems."
EINST_ANMELDUNG_TITEL = "Anmeldung"
EINST_ANORDNUNG = "Anordnung"
EINST_ANORDNUNG_BESCHREIBUNG = "Gilt für alle Widgets; Zeile, Spalte und Block ordnen in der Reihenfolge unter „Widgets“ an."
EINST_ANORDNUNG_TITEL = "Anordnung der Widgets"
EINST_ANZEIGENAME = "Anzeigename"
EINST_AUSBLENDEN_NIE = "nie"
EINST_AUSRICHTUNG = "Ausrichtung"
EINST_BENUTZERNAME = "Benutzername"
EINST_BENUTZERNAME_FEHLT = "Bitte den Benutzernamen eingeben."
EINST_BEREICHE = "Bereiche"
EINST_BEREICHE_HINWEIS = "Im Widget untereinander: der Stundenplan ganz, sonst höchstens drei Einträge und „+ N weitere“. Mindestens einer."
EINST_BILDSCHIRM = "Bildschirm"
EINST_BILDSCHIRM_FEHLT_HINWEIS = "Solange er fehlt, ordnen die Widgets auf dem Hauptbildschirm an."
EINST_BILDSCHIRM_HAUPT = "Hauptbildschirm"
EINST_BILDSCHIRM_HINWEIS = "Zeile, Spalte und Block ordnen auf diesem Bildschirm an."
EINST_CONKY_FEHLT = "Conky fehlt"
EINST_CONKY_FEHLT_TOAST = "Conky fehlt oder keine grafische Sitzung"
EINST_CONKY_INSTALLIEREN = "Installieren, z. B. sudo apt install conky-all"
EINST_DATEI_EINSTELLUNGEN = "Einstellungen"
EINST_DATEI_WIDGETS = "Widget-Dateien (Conky)"
EINST_DATEIEN_TITEL = "Dateien"
EINST_DATEIFILTER_JSON = "JSON-Datei (*.json)"
EINST_DEBUG_FEHLT = "fehlt"
EINST_DEBUG_NICHT_GEFUNDEN = "nicht gefunden"
EINST_DEBUG_VORHANDEN = "vorhanden"
EINST_DESIGN = "Design"
EINST_DESIGN_HINWEIS = "Farben der Widgets"
EINST_DIAGNOSE_ERSTELLEN = "Diagnose erstellen …"
EINST_DIAGNOSE_SPEICHERN_TITEL = "Diagnose speichern"
EINST_ECKE = "Ecke"
EINST_ENTFERNEN = "Entfernen"
EINST_ENTSCHULDIGTE_AUSBLENDEN = "Entschuldigte ausblenden"
EINST_ERST_ZUGANG = "Erst einen Zugang hinzufügen"
EINST_FEHLERBEHANDLUNG_TITEL = "Fehlerbehandlung"
EINST_FEST = "Fest"
EINST_FEST_HINWEIS = "höchstens eines"
EINST_FEST_KEINES = "keines"
EINST_FESTE_BESCHREIBUNG = "Gelten zu jedem Design. Geburtstage sowie Silvester und Neujahr erscheinen immer."
EINST_FESTE_TITEL = "Feste"
EINST_GEBURTSTAG = "Geburtstag"
EINST_GEBURTSTAG_HINWEIS = "TT.MM. oder TT.MM.JJJJ, leer: keiner"
EINST_GEBURTSTAG_PLATZHALTER = "TT.MM.JJJJ"
EINST_GELESENE_AUSBLENDEN = "Gelesene ausblenden"
EINST_GROESSE = "Größe"
EINST_GROESSE_HINWEIS = "Schrift, Zeilen, Abstände und Breite wachsen gemeinsam; der Umbruch bleibt gleich."
EINST_GRUNDDESIGN = "Hintergrund"
EINST_HAUPTMENUE = "Hauptmenü"
EINST_HINTERGRUND = "Hintergrund"
EINST_HINTERGRUND_DUNKEL = "dunkel"
EINST_HINTERGRUND_HELL = "hell"
EINST_HINZUFUEGEN = "Hinzufügen"
EINST_HOEHE = "Höhe"
EINST_HOEHE_FEST = "fest"
EINST_HOEHE_FEST_HINWEIS = "Was nicht hineinpasst, wird gekürzt („+ 3 weitere“)."
EINST_HOEHE_FEST_PX = "Feste Höhe in px"
EINST_HOEHE_INHALT = "so hoch wie der Inhalt"
EINST_INFO_BESCHREIBUNG = "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Schreibtisch."
EINST_INFO_COPYRIGHT = "© 2026 tgd1975 · MIT-Lizenz"
EINST_INFO_INOFFIZIELL = "stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und WebUntis sind Marken der Untis GmbH."
EINST_INFO_LINKS_TITEL = "Links"
EINST_INFO_TITEL = "Info zu Stundenplan-Widget"
EINST_INFO_VERSIONEN = "Für Fehlermeldungen: Versionen, ohne Namen, Schulen oder Zugänge."
EINST_INFO_VERSPRECHEN = "Keine Werbung, kein Tracking, keine Server außer WebUntis."
EINST_INHALT = "Inhalt"
EINST_KIND = "Kind"
EINST_KIND_ALLE_KINDER = "Alle Kinder"
EINST_KIND_ALLE_KINDER_KLEIN = "alle Kinder"
EINST_KIND_ALLE_ZUSAMMEN = "Alle zusammen"
EINST_KIND_ALLE_ZUSAMMEN_KLEIN = "alle zusammen"
EINST_KIND_MITTEILUNGEN_HINWEIS = "Mitteilungen kommen vom Zugang des Kindes."
EINST_KINDER_BESCHREIBUNG = "Anzeigename im Widget und Geburtstag (für die Ballons)"
EINST_KINDER_KEINE = "Noch keine Kinder"
EINST_KINDER_KEINE_HINWEIS = "Erscheinen, sobald ein Zugang Daten geladen hat."
EINST_KLASSE = "Klasse"
EINST_KLASSE_GESPERRT = "Der Stundenplan ist für dieses Konto gesperrt. Mit der Klasse lässt sich stattdessen der Klassenplan zeigen – eintragen und nochmal speichern (oder leer lassen)."
EINST_KLASSE_HINWEIS = "Nur nötig, wenn der Stundenplan des Kontos gesperrt ist – dann zeigt das Widget den Klassenplan."
EINST_KLASSE_PLATZHALTER = "z. B. 8b"
EINST_KOMPAKT = "Kompakt – eine Zeile je Stunde"
EINST_KOPIEREN = "Kopieren"
EINST_KOPIERT = "Kopiert"
EINST_KUERZEL_HINWEIS = "Fach und Lehrkraft abgekürzt"
EINST_KUERZEL_STATT_NAMEN = "Kürzel statt Namen"
EINST_LADE_NEU = "Lade neu …"
EINST_LEHRKRAFT_ANZEIGEN = "Lehrkraft anzeigen"
EINST_LINK_ANLEITUNG = "Anleitung für Linux"
EINST_LINK_PROBLEM_MELDEN = "Problem melden"
EINST_LINK_QUELLTEXT = "Quelltext"
EINST_LINK_WEBSITE = "Website"
EINST_LIZENZ_ANZEIGEN = "Lizenztext anzeigen"
EINST_LIZENZ_TEXT = "MIT License\n\nCopyright (c) 2026 tgd1975\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the \"Software\"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n"
EINST_LIZENZ_TITEL = "Lizenz"
EINST_LOGIN_NAME = "Login-Name der Schule"
EINST_LOGIN_NAME_HINWEIS = "steht in der WebUntis-Adresse hinter „school=“"
EINST_NACH_HINTEN = "Weiter nach hinten"
EINST_NACH_VORN = "Weiter nach vorn"
EINST_NAME = "Stundenplan-Widget"
EINST_NEU_LADEN_MINUTEN = "Daten neu laden alle … Minuten"
EINST_NEU_LADEN_TOOLTIP = "Daten jetzt neu laden"
EINST_OHNE_PRUEFUNG_SPEICHERN = "Ohne erfolgreiche Prüfung speichern"
EINST_ORDNER_OEFFNEN = "Ordner öffnen"
EINST_PASSWORT_FEHLT = "Bitte das Passwort eingeben."
EINST_PASSWORT_UNVERAENDERT = "unverändert"
EINST_RAMADAN_HINWEIS = "Der Beginn hängt von der Mondsichtung ab und kann je nach Land oder Gemeinde um einen Tag abweichen."
EINST_RAMADAN_VERSCHIEBEN = "Ramadan verschieben (Tage)"
EINST_REIHENFOLGE_ZIEHEN = "Ziehen, um die Reihenfolge zu ändern"
EINST_REITER_ALLGEMEIN = "Allgemein"
EINST_REITER_ANORDNUNG = "Anordnung"
EINST_REITER_ANZEIGE = "Anzeige"
EINST_REITER_DARSTELLUNG = "Darstellung"
EINST_REITER_KINDER = "Kinder"
EINST_REITER_WIDGETS = "Widgets"
EINST_REITER_ZUGAENGE = "Zugänge"
EINST_SCHLUESSELBUND_NICHT_ERREICHBAR = "Schlüsselbund nicht erreichbar"
EINST_SCHULE_BESCHREIBUNG = "Name, Ort oder die Adresse der WebUntis-Seite der Schule"
EINST_SCHULE_FEHLT = "Bitte zuerst die Schule suchen und auswählen."
EINST_SCHULE_GEWAEHLT = "Gewählt"
EINST_SCHULE_KEINE = "noch keine"
EINST_SCHULE_SUCHE_PLATZHALTER = "z. B. Gymnasium Musterstadt"
EINST_SCHULE_TITEL = "Schule"
EINST_SPALTEN = "Spalten"
EINST_SPEICHERE_SCHLUESSELBUND = "Speichere im Schlüsselbund …"
EINST_SUCHE_LAEUFT = "Suche …"
EINST_SUCHEN = "Suchen"
EINST_UEBERFAELLIGE = "Überfällige Hausübungen zeigen (bis 7 Tage)"
EINST_UNLESBAR_BEISEITE = "Die Einstellungen waren nicht lesbar. Die Datei wurde zur Seite gelegt (config.unlesbar.json) und nichts überschrieben. Bitte die Zugänge neu eingeben."
EINST_UNLESBAR_JETZT = "Die Einstellungen lassen sich gerade nicht lesen (zum Beispiel vor dem ersten Entsperren des Geräts). Es wurde nichts gespeichert."
EINST_VERBINDE = "Verbinde …"
EINST_WIDGET_ENTFERNEN = "Widget entfernen"
EINST_WIDGET_ENTFERNEN_HINWEIS = "Fenster schließen und aus dem Autostart nehmen"
EINST_WIDGET_HOEHE_INHALT = "Höhe nach Inhalt"
EINST_WIDGET_KEINES = "Noch kein Widget"
EINST_WIDGET_KEINES_HINWEIS = "„Hinzufügen“ legt eine Übersicht oben rechts an."
EINST_WIDGETS_BESCHREIBUNG = "Jedes Widget ist ein eigenes Fenster, 24 px Abstand zum nächsten. Reihenfolge mit den Pfeilen oder durch Ziehen am Griff ändern; wie sie angeordnet werden, steht im Reiter „Anordnung“."
EINST_WIDGETS_GESTARTET = "Widgets gestartet"
EINST_WIDGETS_TITEL = "Widgets auf dem Schreibtisch"
EINST_ZUGAENGE_BESCHREIBUNG = "Schüler- und Eltern-Konten bei WebUntis"
EINST_ZUGANG_AENDERN_TITEL = "Zugang ändern"
EINST_ZUGANG_ENTFERNEN_DETAIL = "Das Passwort wird aus dem Schlüsselbund gelöscht."
EINST_ZUGANG_ENTFERNT = "Zugang entfernt"
EINST_ZUGANG_GESPEICHERT = "Zugang gespeichert"
EINST_ZUGANG_GESPEICHERT_WIDGET = "Gespeichert – Widget „Übersicht“ oben rechts angelegt"
EINST_ZUGANG_HINZUFUEGEN_TITEL = "Zugang hinzufügen"
EINST_ZUGANG_KEINER = "Noch kein Zugang"
EINST_ZUGANG_KEINER_HINWEIS = "„Hinzufügen“ sucht die Schule und meldet sich bei WebUntis an."
EINST_ZUGANG_PRUEFEN_SPEICHERN = "Prüfen und speichern"
FEHLER_ANMELDUNG = "Anmeldung fehlgeschlagen (keine Sitzung erhalten)."
FEHLER_DATEIRECHTE = "Die Rechte einer Datei im privaten Ordner konnten nicht gesetzt werden."
FEHLER_HTTP_403 = "Keine Berechtigung (von der Schule nicht freigegeben)."
FEHLER_HTTP_404 = "Von diesem WebUntis-Server nicht angeboten."
FEHLER_KEIN_BENUTZER = "Kein Benutzername eingetragen."
FEHLER_KEIN_JSON_KURZ = "Unerwartete Antwort – kein JSON."
FEHLER_KEIN_SCHULNAME = "Kein Schulname eingetragen."
FEHLER_KEIN_SERVER = "Kein Server eingetragen."
FEHLER_KEINE_SCHUELER = "Für dieses Konto wurden keine Schüler gefunden."
FEHLER_KLASSE_NICHT_GEFUNDEN_KURZ = "Klasse nicht gefunden."
FEHLER_KLASSENBUCH_NICHT_FREIGEGEBEN = "Klassenbucheinträge gibt die Schule für Apps nicht frei."
FEHLER_NUR_HTTPS = "Nur https:// ist erlaubt – über http:// ginge das Passwort unverschlüsselt durchs Netz. Server-Adresse ohne „http://“ eingeben."
FEHLER_PROGRAMM = "Unerwarteter Fehler im Programm."
FEHLER_REST_TOKEN = "REST-Zugang nicht möglich (kein Token)."
FEHLER_SERVER_ADRESSE_UNGUELTIG = "Ungültige Server-Adresse."
FEHLER_SUCHE_NICHT_ERREICHBAR = "Schulsuche nicht erreichbar."
FEHLER_SUCHE_ZU_KURZ = "Bitte mindestens 3 Zeichen eingeben."
FEHLER_UNERWARTET_KURZ = "Unerwartete Antwort."
FEHLER_WEBUNTIS_KURZ = "WebUntis-Fehler"
FEHLER_WEBUNTIS_MELDET_KURZ = "WebUntis meldet einen Fehler"
FEHLER_WEBUNTIS_STANDARD = "Fehler"
FEST_CHANUKKA = "Chanukka"
FEST_RAMADAN = "Ramadan und Zuckerfest (Eid al-Fitr)"
FEST_WEIHNACHTEN = "Weihnachten (Advent bis 6. Jänner)"
GERAET_LINK_TEXT = "Auf meinem Gerät geprüft"
HINWEIS_KIND = ""
HINWEIS_KLASSE_EINTRAGEN = "Ggf. beim Zugang eine Klasse eintragen."
HINWEIS_NICHT_EINGERICHTET = "im App-Menü „Stundenplan-Widget“ öffnen."
HINWEIS_SERVER_PRUEFEN = "Server-Adresse prüfen."
HINWEIS_ZUM_LADEN = ""
KLASSENBUCH_EINTRAG_STANDARD = "Eintrag"
LEER_ABWESENHEITEN = "Keine Abwesenheiten in den letzten 30 Tagen."
LEER_ABWESENHEITEN_AKTUELL = "Keine aktuellen Abwesenheiten."
LEER_HAUSUEBUNGEN = "Keine offenen Hausübungen."
LEER_KEIN_KIND = "Kein passendes Kind gefunden."
LEER_KEINE_DATEN = "Noch keine Daten."
LEER_KLASSENBUCH = "Keine Klassenbucheinträge in den letzten 30 Tagen."
LEER_MITTEILUNGEN = "Keine Mitteilungen in den letzten 30 Tagen."
LEER_MITTEILUNGEN_NEU = "Keine neuen Mitteilungen."
LEER_NICHT_EINGERICHTET = "Noch nicht eingerichtet:"
LEER_STUNDENPLAN = "Keine Stunden in den nächsten zwei Wochen."
LEER_TESTS = "Keine Tests in den nächsten Wochen."
LEER_UEBERSICHT = "Nichts Besonderes – keine Änderungen, Tests oder offenen Hausübungen."
MITTEILUNG_NACHRICHT_DES_TAGES = "Nachricht des Tages"
MITTEILUNG_STANDARD = "Mitteilung"
NAECHSTE_DANACH = "Danach"
NAECHSTE_DANN = "Dann"
NAECHSTE_JETZT = "Jetzt"
NAECHSTE_PAUSE = "Pause"
NAECHSTE_SCHLUSS = "Schluss für heute"
PASSWORT = "Passwort"
PLATTFORM_ANDROID = "Android"
PLATTFORM_IOS = "iPhone oder iPad"
PLATTFORM_LINUX = "Linux (Conky)"
PLATTFORM_MAC = "Mac"
PLATTFORM_WINDOWS = "Windows"
POSITION_MITTE = "Mitte"
POSITION_MITTE_LINKS = "Mitte links"
POSITION_MITTE_RECHTS = "Mitte rechts"
POSITION_OBEN_LINKS = "oben links"
POSITION_OBEN_MITTE = "oben Mitte"
POSITION_OBEN_RECHTS = "oben rechts"
POSITION_UNTEN_LINKS = "unten links"
POSITION_UNTEN_MITTE = "unten Mitte"
POSITION_UNTEN_RECHTS = "unten rechts"
RELATIV_GESTERN = "gestern"
RELATIV_HEUTE = "heute"
RELATIV_MORGEN = "morgen"
RPC_6003 = "Zu viele Treffer – bitte genauer suchen."
RPC_7004 = "Datum liegt außerhalb des Schuljahres."
RPC_8500 = "Schule nicht gefunden – Schulname prüfen."
RPC_8504 = "Benutzername oder Passwort falsch."
RPC_8507 = "Datum liegt außerhalb des Schuljahres."
RPC_8509 = "Keine Berechtigung."
RPC_8520 = "Nicht angemeldet (Sitzung abgelaufen)."
SCHLUESSEL_INSTALLIEREN_BEFEHL = "sudo apt install libsecret-tools (Fedora: sudo dnf install libsecret, Arch: sudo pacman -S libsecret)"
SCHLUESSEL_KEIN_PASSWORT = "Kein Passwort im Schlüsselbund – neu eingeben unter „Stundenplan-Widget“ → Zugänge"
SCHLUESSEL_KEIN_PASSWORT_KURZ = "Kein Passwort im Schlüsselbund"
SCHLUESSEL_VORGANG_LESEN = "Lesen"
SCHLUESSEL_VORGANG_LOESCHEN = "Löschen"
SCHLUESSEL_VORGANG_ZUGRIFF = "Zugriff"
SCHLUESSEL_WERKZEUG_FEHLT_KURZ = "Schlüsselbund-Werkzeug fehlt"
SCHULE_KEINE_GEFUNDEN = "Keine Schule gefunden – anders schreiben oder den Ort versuchen."
SEITE_LINKS = "links"
SEITE_MITTE = "mittig"
SEITE_RECHTS = "rechts"
SETUP_DESIGN_UEBERSCHRIFT = "Design:"
SETUP_FERTIG_ERSTES = "Fertig. Weitere Zugänge, Design, Feste, Geburtstage und Widgets: im App-Menü „Stundenplan-Widget“"
SETUP_FEST_FRAGE = "Welches Fest soll erscheinen? (höchstens eines, gilt zu jedem Design)"
SETUP_FEST_KEINES = "0) keines"
SETUP_FORMAT_UNBEKANNT = "Format nicht erkannt – unverändert."
SETUP_FRAGE_AUSWAHL = "Auswahl"
SETUP_FRAGE_BENUTZER = "Benutzername (Schüler- oder Eltern-Zugang)"
SETUP_FRAGE_KLASSE = "Klasse, z. B. 8b"
SETUP_FRAGE_KUERZEL = "Kürzel statt Namen (Fach, Lehrkraft)?"
SETUP_FRAGE_LEHRKRAFT = "Lehrkraft anzeigen?"
SETUP_FRAGE_LOGINNAME = "Login-Name der Schule (steht in der WebUntis-Adresse hinter „school=“)"
SETUP_FRAGE_MINUTEN = "Daten aktualisieren alle … Minuten"
SETUP_FRAGE_NUMMER = "Nummer"
SETUP_FRAGE_PASSWORT_UNVERAENDERT = "Passwort [unverändert]"
SETUP_FRAGE_SCHULE = "Schule (Name, Ort oder Adresse der WebUntis-Seite)"
SETUP_FRAGE_VERSCHIEBUNG = "Verschiebung in Tagen (−2 … +2)"
SETUP_FRAGE_ZUGANG_NUMMER = "Nummer des Zugangs"
SETUP_GEBURTSTAGE_UEBERSCHRIFT = "Geburtstage als TT.MM. oder TT.MM.JJJJ, „keiner“ löscht:"
SETUP_JA_NEIN_STANDARD_JA = "J/n"
SETUP_JA_NEIN_STANDARD_NEIN = "j/N"
SETUP_KEIN_SCHLUESSELBUND = "Ohne Schlüsselbund speichert stundenplan-widget kein Passwort."
SETUP_MENUE_AENDERN = "ä) Zugang ändern"
SETUP_MENUE_ANZEIGE = "a) Anzeige-Optionen"
SETUP_MENUE_DESIGN = "d) Design, Feste, Geburtstage"
SETUP_MENUE_ENTFERNEN = "e) Zugang entfernen"
SETUP_MENUE_FERTIG = "q) fertig"
SETUP_MENUE_HINZUFUEGEN = "n) Zugang hinzufügen"
SETUP_MENUE_KINDER = "k) Anzeigenamen der Kinder"
SETUP_NICHT_DABEI = "0) nicht dabei – neu suchen"
SETUP_NICHTS_GESPEICHERT = "Nichts gespeichert."
SETUP_NOCHMAL = "Nochmal eingeben?"
SETUP_PASSWORT_GESPEICHERT = "Passwort im Schlüsselbund gespeichert."
SETUP_PLAN_GESPERRT = "Der Stundenplan ist für dieses Konto gesperrt. Mit der Klasse lässt sich stattdessen der Klassenplan zeigen."
SETUP_RAMADAN_HINWEIS = "Ramadan und Zuckerfest richten sich nach der Mondsichtung; der Beginn kann je nach Land/Gemeinde um einen Tag abweichen."
SETUP_TESTE_VERBINDUNG = "Teste Verbindung …"
SETUP_TITEL = "Einrichtung stundenplan-widget (WebUntis)"
SETUP_TROTZDEM_SPEICHERN = "Trotzdem speichern?"
SETUP_WERT_KEINE = "keine"
SETUP_WERT_KEINER = "keiner"
SETUP_ZUGAENGE_UEBERSCHRIFT = "Zugänge:"
SPEICHERN = "Speichern"
STATUS_AKTUALISIERE = "Aktualisiere …"
STUNDE_MARKE_RAUM_KURZ = "Raum"
SYMBOL_ABWESENHEIT = "⚑"
SYMBOL_AENDERUNG = "⇄"
SYMBOL_EINTRAG = "☰"
SYMBOL_ENTFALL = "✗"
SYMBOL_HAUSUEBUNG = "☐"
SYMBOL_MITTEILUNG = "✉"
SYMBOL_NACHRICHT_DES_TAGES = "★"
SYMBOL_STANDARD = "•"
SYMBOL_TEST = "✎"
TAG_AENDERUNG = "Änderung"
TAG_ENTFALL = "Entfall"
TAG_PRUEFUNG = "Prüfung"
TAG_RAUMAENDERUNG = "Raumänderung"
TAG_VERTRETUNG = "Vertretung"
TAGTITEL_HEUTE = "Heute"
TAGTITEL_MORGEN = "Morgen"
TEST_KLASSE_UNBEKANNT = "Klasse ?"
TEST_VERBINDUNG_OK = "Verbindung OK."
TEST_WEBUNTIS_VERSION_UNBEKANNT = "WebUntis-Version: unbekannt"
UEBERSICHT_KLASSENBUCHEINTRAG = "Klassenbucheintrag"
UEBERSICHT_TEST_VORGABE = "Test"
UEBERSICHT_VERSPAETET = "Verspätet"
VERSION_ENTWICKLUNGSSTAND = "Entwicklungsstand"
WIDGET_AUS = "aus"
WIDGET_LAEUFT = "läuft"
WIDGET_SAMMEL = "Sammel"
WIDGETART_ABWESENHEITEN_INFO = "Abwesenheiten und Verspätungen der letzten 30 Tage, entschuldigte nur 7 Tage lang (einstellbar)."
WIDGETART_HAUSUEBUNGEN_INFO = "Offene Hausübungen nach Fälligkeit, danach erledigte."
WIDGETART_KLASSENBUCH_INFO = "Klassenbucheinträge der letzten 30 Tage."
WIDGETART_MITTEILUNGEN_INFO = "Nachrichten des Tages und Mitteilungen – ungelesene immer, gelesene 14 Tage lang (einstellbar)."
WIDGETART_NAECHSTE_STUNDE_INFO = "Was jetzt ist und was als Nächstes kommt: Stunde, Pause, dann."
WIDGETART_SAMMEL_INFO = "Mehrere Bereiche untereinander – du wählst, welche."
WIDGETART_STUNDENPLAN_INFO = "Heutiger Schultag – nach der letzten Stunde der nächste."
WIDGETART_TESTS_INFO = "Tests und Schularbeiten der nächsten sechs Wochen."
WIDGETART_UEBERSICHT_INFO = "Das Wichtigste: Nachrichten, Änderungen, Tests, fällige Hausübungen, Klassenbucheinträge, Abwesenheiten."
WOCHENTAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
WOCHENTAGE_KURZ = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
ZUGANG_KEINE_DATEN = "noch keine Daten"


def abwesenheit_mit_titel(art: str, titel: str) -> str:
    return f"{art}: {titel}"


def autostart_name(name: str) -> str:
    return f"Stundenplan-Widget ({name})"


def cli_anordnung(anordnung: str) -> str:
    return f"Anordnung: {anordnung}"


def cli_anordnung_spalten(n: int) -> str:
    return f"{n} Spalten"


def cli_autostart(pfad: str) -> str:
    return f"Autostart: {pfad}"


def cli_entfernt(name: str) -> str:
    return f"Entfernt: {name}"


def cli_hoehe_px(n: int) -> str:
    return f"{n} px"


def cli_kein_widget(name: str) -> str:
    return f"Kein Widget '{name}' (siehe list-widgets)."


def cli_kind_zeile(name: str, klasse: str, id: str, konto: str) -> str:
    return f"{name} Klasse {klasse} ID {id} Zugang {konto}"


def cli_refresh_zeile(konto: str, ergebnis: str) -> str:
    return f"{konto}: {ergebnis}"


def cli_widget_angelegt(ziel: str) -> str:
    return f"Widget angelegt: {ziel}"


def diagnose_gespeichert(pfad: str) -> str:
    return f"Gespeichert: {pfad}"


def diagnose_zugang_zeile(n_zugang: int, n_anfragen: int) -> str:
    return f"Zugang {n_zugang}: {n_anfragen} Anfragen aufgezeichnet"


def diagnose_zugang_zeile_fehler(n_zugang: int, n_anfragen: int, fehler: str) -> str:
    return f"Zugang {n_zugang}: {n_anfragen} Anfragen aufgezeichnet, Fehler: {fehler}"


def einst_ausblenden_nach(n: int) -> str:
    return f"nach {n} Tagen"


def einst_bildschirm_fehlt(n: int) -> str:
    return f"Bildschirm {n} (nicht angeschlossen)"


def einst_bildschirm_zeile(n: int, n_breite: int, n_hoehe: int, lage: str) -> str:
    return f"Bildschirm {n} · {n_breite} × {n_hoehe} · {lage}"


def einst_debug_conky(version: str) -> str:
    return f"Conky: {version}"


def einst_debug_gtk(gtk: str, adw: str) -> str:
    return f"GTK {gtk}, libadwaita {adw}"


def einst_debug_python(version: str) -> str:
    return f"Python {version}"


def einst_debug_secret_tool(status: str) -> str:
    return f"secret-tool: {status}"


def einst_debug_sitzung(desktop: str, sitzung: str) -> str:
    return f"Sitzung: {desktop} ({sitzung})"


def einst_debug_stundenplan(version: str) -> str:
    return f"Stundenplan-Widget {version}"


def einst_diagnose_gespeichert(datei: str, nachher: str) -> str:
    return f"Gespeichert: {datei}. {nachher}"


def einst_groesse_prozent(n: int) -> str:
    return f"{n} %"


def einst_info_version(version: str) -> str:
    return f"Version {version}"


def einst_kind_klasse(klasse: str) -> str:
    return f"Klasse {klasse}"


def einst_nichts_gespeichert(fehler: str) -> str:
    return f"{fehler}\nNichts gespeichert."


def einst_schule_mit_server(schule: str, server: str) -> str:
    return f"{schule} – {server}"


def einst_terminal_fehlt(befehl: str) -> str:
    return f"GTK 4 und libadwaita fehlen, und kein Terminal gefunden. Einrichtung: {befehl}"


def einst_widget_angelegt(titel: str) -> str:
    return f"Widget „{titel}“ angelegt"


def einst_widget_angelegt_spaeter(titel: str) -> str:
    return f"Widget „{titel}“ angelegt (startet bei der Anmeldung)"


def einst_widget_entfernt(titel: str) -> str:
    return f"Widget „{titel}“ entfernt"


def einst_widget_hoehe_px(n: int) -> str:
    return f"{n} px hoch"


def einst_widget_platz(n: int) -> str:
    return f"Platz {n}"


def einst_widget_titel(titel: str, kind: str) -> str:
    return f"{titel} – {kind}"


def einst_zugang_entfernen_frage(name: str) -> str:
    return f"{name} entfernen?"


def fehler_bereich_zeile(bereich: str, fehler: str) -> str:
    return f"⚠ {bereich}: {fehler}"


def fehler_http(n: int, was: str) -> str:
    return f"HTTP-Fehler {n} bei {was}"


def fehler_http_kurz(n: int) -> str:
    return f"HTTP-Fehler {n}"


def fehler_http_mit_code(n: int, was: str, code: str) -> str:
    return f"HTTP-Fehler {n} bei {was} ({code})"


def fehler_http_mit_code_kurz(n: int, code: str) -> str:
    return f"HTTP-Fehler {n} ({code})"


def fehler_http_umleitung(n: int) -> str:
    return f"Server leitet um (HTTP {n}) – Server und Schulname prüfen."


def fehler_kein_json(was: str) -> str:
    return f"Unerwartete Antwort ({was}) – kein JSON."


def fehler_keine_verbindung(server: str, grund: str) -> str:
    return f"Keine Verbindung zu {server} ({grund})"


def fehler_keine_verbindung_kurz(art: str) -> str:
    return f"Keine Verbindung ({art})"


def fehler_klasse_nicht_gefunden(name: str) -> str:
    return f"Klasse \"{name}\" nicht gefunden."


def fehler_konto_zeile(konto: str, fehler: str) -> str:
    return f"⚠ {konto}: {fehler}"


def fehler_mit_text(fehler: str) -> str:
    return f"Fehler: {fehler}"


def fehler_mitteilungen_zeile(fehler: str) -> str:
    return f"⚠ Mitteilungen: {fehler}"


def fehler_mitteilungen_zeile_konto(konto: str, fehler: str) -> str:
    return f"⚠ Mitteilungen: {konto}: {fehler}"


def fehler_unerwartet(was: str) -> str:
    return f"Unerwartete Antwort ({was})."


def fehler_unerwartet_version(version: str) -> str:
    return f"Unerwartete Antwort – mit WebUntis {version} nicht geprüft."


def fehler_webuntis_code(code: str, meldung: str) -> str:
    return f"WebUntis-Fehler {code}: {meldung}"


def fehler_webuntis_code_ohne_meldung(code: str) -> str:
    return f"WebUntis-Fehler {code}"


def fehler_webuntis_meldet(meldung: str) -> str:
    return f"WebUntis meldet: {meldung}"


def fehler_webuntis_meldet_schluessel_kurz(schluessel: str) -> str:
    return f"WebUntis meldet einen Fehler ({schluessel})"


def fehler_zeile(fehler: str) -> str:
    return f"⚠ {fehler}"


def hausuebung_erledigt(fach: str) -> str:
    return f"✓ {fach}"


def hausuebung_text_mit_bemerkung(text: str, bemerkung: str) -> str:
    return f"{text} ({bemerkung})"


def kind_name_vorgabe(kennung: str) -> str:
    return f"Kind {kennung}"


def kopf_kind_nummer(n_aktuell: int, n_gesamt: int) -> str:
    return f"{n_aktuell}/{n_gesamt}"


def kopf_wochentag_datum(wochentag: str, datum: str) -> str:
    return f"{wochentag}, {datum}"


def naechste_bis(zeit: str) -> str:
    return f"bis {zeit}"


def naechste_keine_stunden_bis(tag: str) -> str:
    return f"Keine Stunden bis {tag}"


def naechste_raum_statt(raum: str, alt: str) -> str:
    return f"Raum {raum} statt {alt}"


def naechste_stunde_beginn(nr: str, zeit: str) -> str:
    return f"{nr}. Stunde {zeit}"


def naechste_stunde_bis(nr: str, zeit: str) -> str:
    return f"{nr}. Stunde, bis {zeit}"


def naechste_tag_beginn(tag: str, zeit: str) -> str:
    return f"{tag} {zeit}"


def naechste_vertretung_statt(name: str) -> str:
    return f"Vertretung statt {name}"


def passwort_altes_nicht_entfernt(fehler: str) -> str:
    return f"Altes Passwort nicht entfernt: {fehler}"


def passwort_nicht_entfernt(fehler: str) -> str:
    return f"Passwort nicht entfernt, Zugang bleibt: {fehler}"


def sammel_stundenplan_titel(titel: str, datum: str) -> str:
    return f"Stundenplan – {titel} ({datum})"


def schluessel_eintrag_name(benutzer: str) -> str:
    return f"Stundenplan-Widget ({benutzer})"


def schluessel_fehlgeschlagen_kurz(vorgang: str) -> str:
    return f"Schlüsselbund: {vorgang} fehlgeschlagen"


def schluessel_fehlgeschlagen_voll(vorgang: str) -> str:
    return f"Schlüsselbund: {vorgang} fehlgeschlagen – läuft GNOME-Schlüsselbund, KWallet oder KeePassXC, und ist er entsperrt?"


def schluessel_fehlgeschlagen_voll_detail(vorgang: str, detail: str) -> str:
    return f"Schlüsselbund: {vorgang} fehlgeschlagen ({detail}) – läuft GNOME-Schlüsselbund, KWallet oder KeePassXC, und ist er entsperrt?"


def schluessel_nicht_erreichbar(fehler: str) -> str:
    return f"Schlüsselbund nicht erreichbar: {fehler}"


def schluessel_nicht_erreichbar_kurz(typ: str) -> str:
    return f"Schlüsselbund nicht erreichbar ({typ})"


def schluessel_werkzeug_fehlt(befehl: str) -> str:
    return f"secret-tool fehlt – installieren: {befehl}"


def schulen_weitere(n: int) -> str:
    return f"… und {n} weitere – genauer suchen"


def setup_bereichsfehler_eintrag(bereich: str, fehler: str) -> str:
    return f"{bereich}: {fehler}"


def setup_einstellungen_datei(pfad: str) -> str:
    return f"Einstellungen: {pfad}"


def setup_frage_anzeigename(name: str) -> str:
    return f"Anzeigename für {name}"


def setup_schule_gewaehlt(name: str) -> str:
    return f"→ {name}"


def setup_schule_zeile(nr: str, name: str, adresse: str) -> str:
    return f"{nr}) {name} – {adresse}"


def setup_zugang_entfernen_frage(konto: str) -> str:
    return f"{konto} wirklich entfernen?"


def setup_zugang_zeile(nr: str, konto: str, kinder: str) -> str:
    return f"{nr}) {konto} – {kinder}"


def status_stand(zeit: str) -> str:
    return f"Stand {zeit}"


def status_stand_gestern(zeit: str) -> str:
    return f"Stand gestern {zeit}"


def stunde_entfall_fach(fach: str) -> str:
    return f"✗ {fach}"


def stunde_lehrkraft_statt(name: str) -> str:
    return f"statt {name}"


def stunde_raum_statt(raum: str) -> str:
    return f"Raum statt {raum}"


def systemd_beschreibung(name: str) -> str:
    return f"Stundenplan-Widget {name}"


def test_haken(text: str) -> str:
    return f"✓ {text}"


def test_kind_zeile(name: str, klasse: str, zaehlungen: str) -> str:
    return f"{name} ({klasse}): {zaehlungen}"


def test_mitteilungen_nicht_verfuegbar(fehler: str) -> str:
    return f"Mitteilungen nicht verfügbar – {fehler}"


def test_nicht_verfuegbar(fehler: str) -> str:
    return f"nicht verfügbar – {fehler}"


def test_webuntis_version(version: str) -> str:
    return f"WebUntis-Version: {version}"


def uebersicht_eintrag_detail(tag: str, titel: str) -> str:
    return f"{tag}: {titel}"


def uebersicht_fach_klammer(fach: str) -> str:
    return f"({fach})"


def uebersicht_hausuebung_detail(tag: str, text: str) -> str:
    return f"bis {tag}: {text}"


def uebersicht_hausuebung_titel(fach: str) -> str:
    return f"HÜ {fach}"


def uebersicht_raum(raum: str) -> str:
    return f"(Raum {raum})"


def uebersicht_raum_statt(raum: str, alt: str) -> str:
    return f"(Raum {raum} statt {alt})"


def uebersicht_status(status: str) -> str:
    return f"– {status}"


def uebersicht_stunde_bereich(von: str, bis: str) -> str:
    return f"{von}.–{bis}. Std"


def uebersicht_stunde_eine(von: str) -> str:
    return f"{von}. Std"


def uebersicht_vertretung_statt(neu: str, alt: str) -> str:
    return f"({neu} statt {alt})"


def uebersicht_von_absender(absender: str) -> str:
    return f"von {absender}"


def von_bis(von: str, bis: str) -> str:
    return f"{von}–{bis}"


def weitere_n(n: int) -> str:
    return f"+ {n} weitere"


def zaehl_abwesenheiten(n: int) -> str:
    return f"{n} Abwesenheit" if n == 1 else f"{n} Abwesenheiten"


def zaehl_hausuebungen(n: int) -> str:
    return f"{n} Hausübung" if n == 1 else f"{n} Hausübungen"


def zaehl_klassenbucheintraege(n: int) -> str:
    return f"{n} Klassenbucheintrag" if n == 1 else f"{n} Klassenbucheinträge"


def zaehl_mitteilungen(n: int) -> str:
    return f"{n} Mitteilung/Nachricht" if n == 1 else f"{n} Mitteilungen/Nachrichten"


def zaehl_stunden(n: int) -> str:
    return f"{n} Stunde" if n == 1 else f"{n} Stunden"


def zaehl_tests(n: int) -> str:
    return f"{n} Test" if n == 1 else f"{n} Tests"
