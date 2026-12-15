// Erzeugt aus gemeinsam/texte.json – nicht von Hand ändern.
// Neu erzeugen: python3 tools/gemeinsam_texte.py
// C# mit .NET 8 (net8.0-windows); schlichter Quelltext, Platzhalter mit +.

namespace StundenplanWidget
{
    public static class Texte
    {
        public const string AbwesenheitAbwesend = "Abwesend";
        public const string AbwesenheitEntschuldigt = "entschuldigt";
        public static string AbwesenheitMitTitel(string art, string titel)
        {
            return art + ": " + titel;
        }
        public const string AbwesenheitOffen = "offen";
        public const string AbwesenheitVerspaetung = "Verspätung";
        public const string AbwesenheitVorgabe = "Abwesenheit";
        public const string AnordnungBlock = "Block (Raster)";
        public const string AnordnungFrei = "Frei (bleibt stehen)";
        public const string AnordnungSpalte = "Spalte (untereinander)";
        public const string AnordnungZeile = "Zeile (nebeneinander)";
        public const string AppNameKurz = "Stundenplan";
        public const string BereichAbwesenheiten = "Abwesenheiten";
        public const string BereichHausuebungen = "Hausübungen";
        public const string BereichKlassenbuch = "Klassenbucheinträge";
        public const string BereichMitteilungen = "Mitteilungen";
        public const string BereichNaechsteStunde = "Nächste Stunde";
        public const string BereichStundenplan = "Stundenplan";
        public const string BereichTests = "Tests";
        public const string BereichUebersicht = "Übersicht";
        public const string BildschirmLageLinks = "links vom Hauptbildschirm";
        public const string BildschirmLageOben = "über dem Hauptbildschirm";
        public const string BildschirmLageRechts = "rechts vom Hauptbildschirm";
        public const string BildschirmLageUnten = "unter dem Hauptbildschirm";
        public const string DesignDschungel = "Dschungel";
        public const string DesignEinhorn = "Einhorn";
        public const string DesignGoth = "Goth";
        public const string DesignLava = "Lava";
        public const string DesignOzean = "Ozean";
        public const string DesignSaisonal = "Jahreszeiten";
        public const string DesignStandard = "Standard";
        public const string DesignWeltraum = "Weltraum";
        public const string DiagnoseFehler = "Die Diagnose konnte nicht erstellt werden.";
        public const string DiagnoseLaeuft = "Diagnose wird erstellt … (kann eine halbe Minute dauern)";
        public const string DiagnoseNachher = "Enthalten sind Aufbau und Statuswerte der Serverantworten; Namen und Texte sind durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen.";
        public const string DiagnoseOhneZugang = "Bitte zuerst einen Zugang hinzufügen.";
        public const string DiagnoseVorher = "Die Diagnose zeichnet auf, wie WebUntis auf deine Zugänge antwortet. Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein. Das Ergebnis lässt sich speichern und an eine Fehlermeldung anhängen.";
        public const string DialogLizenzTitel = "MIT-Lizenz";
        public const string DialogOk = "OK";
        public const string EinstAbbrechen = "Abbrechen";
        public const string EinstAendernTooltip = "Ändern";
        public const string EinstAngabenFehlen = "Bitte Server, Schulname und Benutzername ausfüllen.";
        public const string EinstAnmeldungBeschreibung = "Schüler- oder Eltern-Zugang. Das Passwort liegt nur verschlüsselt mit Windows (DPAPI) auf diesem Rechner.";
        public const string EinstAnmeldungTitel = "Anmeldung";
        public const string EinstAnordnung = "Anordnung";
        public const string EinstAnordnungBeschreibung = "Gilt für alle Widgets; Zeile, Spalte und Block ordnen in der Reihenfolge unter „Widgets“ an.";
        public const string EinstAnordnungTitel = "Anordnung der Widgets";
        public const string EinstAnordnungZiehenHinweis = "Zieht man ein Widget mit der Maus, steht die Anordnung danach auf „frei“.";
        public const string EinstAnzeigename = "Anzeigename";
        public static string EinstAnzeigenameHinweis(string name)
        {
            return "leer = aus WebUntis: " + name;
        }
        public static string EinstAusblendenNach(int n)
        {
            return "nach " + n.ToString() + " Tagen";
        }
        public const string EinstAusblendenNie = "nie";
        public const string EinstAusrichtung = "Ausrichtung";
        public const string EinstAutostart = "Mit Windows starten";
        public static string EinstAutostartFehler(string fehler)
        {
            return "Autostart konnte nicht gesetzt werden: " + fehler;
        }
        public const string EinstBenutzername = "Benutzername";
        public const string EinstBereiche = "Bereiche";
        public const string EinstBildschirm = "Bildschirm";
        public static string EinstBildschirmFehlt(int n)
        {
            return "Bildschirm " + n.ToString() + " (nicht angeschlossen)";
        }
        public const string EinstBildschirmFehltHinweis = "Solange er fehlt, ordnen die Widgets auf dem Hauptbildschirm an.";
        public const string EinstBildschirmHaupt = "Hauptbildschirm";
        public const string EinstBildschirmHinweis = "Zeile, Spalte und Block ordnen auf diesem Bildschirm an.";
        public static string EinstBildschirmZeile(int n, int n_breite, int n_hoehe, string lage)
        {
            return "Bildschirm " + n.ToString() + " · " + n_breite.ToString() + " × " + n_hoehe.ToString() + " · " + lage;
        }
        public const string EinstBreiteNeuerWidgets = "Breite neuer Widgets";
        public const string EinstDateifilterJson = "JSON-Datei (*.json)";
        public const string EinstDeckkraft = "Deckkraft";
        public const string EinstDesign = "Design";
        public const string EinstDiagnoseErstellen = "Diagnose erstellen …";
        public static string EinstDiagnoseGespeichert(string datei, string nachher)
        {
            return "Gespeichert: " + datei + ". " + nachher;
        }
        public const string EinstDiagnoseSpeichernTitel = "Diagnose speichern";
        public const string EinstEinheitPixel = "Pixel";
        public const string EinstEinheitProzent = "%";
        public const string EinstEntfernen = "Entfernen";
        public const string EinstEntschuldigteAusblenden = "Entschuldigte ausblenden";
        public const string EinstErstZugang = "Erst einen Zugang hinzufügen";
        public const string EinstFehlerbehandlungTitel = "Fehlerbehandlung";
        public const string EinstFenstertitel = "Stundenplan – Zugänge & Einstellungen";
        public const string EinstFertig = "Fertig";
        public const string EinstFest = "Fest";
        public const string EinstFestKeines = "keines";
        public const string EinstFesteBeschreibung = "Gelten zu jedem Design. Geburtstage sowie Silvester und Neujahr erscheinen immer.";
        public const string EinstFesteTitel = "Feste";
        public const string EinstGeburtstag = "Geburtstag";
        public const string EinstGeburtstagHinweis = "TT.MM. oder TT.MM.JJJJ, leer: keiner";
        public const string EinstGeburtstagPlatzhalter = "TT.MM.JJJJ";
        public const string EinstGeburtstagUngueltig = "Bitte als TT.MM. oder TT.MM.JJJJ eingeben.";
        public const string EinstGeleseneAusblenden = "Gelesene ausblenden";
        public const string EinstGroesse = "Größe";
        public const string EinstGroesseHinweis = "Schrift, Zeilen, Abstände und Breite wachsen gemeinsam; der Umbruch bleibt gleich.";
        public static string EinstGroesseProzent(int n)
        {
            return n.ToString() + " %";
        }
        public const string EinstGrunddesign = "Hintergrund";
        public const string EinstGrunddesignDunkel = "Dunkel";
        public const string EinstGrunddesignHell = "Hell";
        public const string EinstGrunddesignSystem = "Wie Windows";
        public const string EinstHinzufuegen = "Hinzufügen";
        public const string EinstHoehe = "Höhe";
        public const string EinstHoeheFest = "fest";
        public const string EinstHoeheFestHinweis = "Was nicht hineinpasst, wird gekürzt („+ 3 weitere“).";
        public const string EinstHoeheFestPx = "Feste Höhe in px";
        public const string EinstHoeheInhalt = "so hoch wie der Inhalt";
        public const string EinstInfo = "Info";
        public const string EinstInfoBeschreibung = "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Schreibtisch.";
        public const string EinstInfoCopyright = "© 2026 tgd1975 · MIT-Lizenz";
        public const string EinstInfoInoffiziell = "stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und WebUntis sind Marken der Untis GmbH.";
        public const string EinstInfoTitel = "Info zu Stundenplan-Widget";
        public static string EinstInfoVersion(string version)
        {
            return "Version " + version;
        }
        public const string EinstInfoVersionen = "Für Fehlermeldungen: Versionen, ohne Namen, Schulen oder Zugänge.";
        public const string EinstInfoVersprechen = "Keine Werbung, kein Tracking, keine Server außer WebUntis.";
        public const string EinstJetztAktualisieren = "Jetzt aktualisieren";
        public const string EinstKind = "Kind";
        public const string EinstKindAlleKinder = "Alle Kinder";
        public const string EinstKindAlleKinderKlein = "alle Kinder";
        public const string EinstKindAlleZusammen = "Alle zusammen";
        public const string EinstKindAlleZusammenKlein = "alle zusammen";
        public static string EinstKindDialogTitel(string name)
        {
            return "Kind – " + name;
        }
        public static string EinstKindGeburtstagZeile(string datum)
        {
            return "Geburtstag " + datum;
        }
        public const string EinstKindMitteilungenHinweis = "Mitteilungen kommen vom Zugang des Kindes.";
        public const string EinstKinderBeschreibung = "Anzeigename im Widget und Geburtstag (für die Ballons)";
        public const string EinstKinderKeine = "Noch keine Kinder";
        public const string EinstKlasse = "Klasse";
        public const string EinstKlasseHinweis = "Nur nötig, wenn der Stundenplan des Kontos gesperrt ist – dann zeigt das Widget den Klassenplan.";
        public const string EinstKnopfNachHinten = "↓";
        public const string EinstKnopfNachVorn = "↑";
        public const string EinstKompakt = "Kompakt – eine Zeile je Stunde";
        public const string EinstKopieren = "Kopieren";
        public static string EinstKopierenFehler(string fehler)
        {
            return "Kopieren nicht möglich: " + fehler;
        }
        public const string EinstKopiert = "Kopiert";
        public const string EinstKuerzelStattNamen = "Kürzel statt Namen";
        public const string EinstLadeNeu = "Lade neu …";
        public const string EinstLadenFehlgeschlagen = "Die Einstellungen (config.txt im Ordner %APPDATA%\\StundenplanWidget) lassen sich nicht lesen – die Datei ist gesperrt oder beschädigt. Es wurde nichts verändert. Bitte das Programm später noch einmal starten.";
        public const string EinstLehrkraftAnzeigen = "Lehrkraft anzeigen";
        public const string EinstLinkAnleitung = "Anleitung für Windows";
        public const string EinstLinkProblemMelden = "Problem melden";
        public const string EinstLinkQuelltext = "Quelltext";
        public const string EinstLinkWebsite = "Website";
        public const string EinstLizenzAnzeigen = "Lizenztext anzeigen";
        public const string EinstLizenzText = "MIT License\n\nCopyright (c) 2026 tgd1975\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the \"Software\"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.";
        public const string EinstLoginName = "Login-Name der Schule";
        public const string EinstNachHinten = "Weiter nach hinten";
        public const string EinstNachVorn = "Weiter nach vorn";
        public const string EinstName = "Stundenplan-Widget";
        public const string EinstNeuLadenMinuten = "Daten neu laden alle … Minuten";
        public const string EinstPasswortFehlt = "Bitte das Passwort eingeben.";
        public const string EinstRamadanHinweis = "Der Beginn hängt von der Mondsichtung ab und kann je nach Land oder Gemeinde um einen Tag abweichen.";
        public const string EinstRamadanVerschieben = "Ramadan verschieben (Tage)";
        public const string EinstReiterAllgemein = "Allgemein";
        public const string EinstReiterAnordnung = "Anordnung";
        public const string EinstReiterAnzeige = "Anzeige";
        public const string EinstReiterDarstellung = "Darstellung";
        public const string EinstReiterKinder = "Kinder";
        public const string EinstReiterWidgets = "Widgets";
        public const string EinstReiterZugaenge = "Zugänge";
        public const string EinstSchliessen = "Schließen";
        public static string EinstSchuleAusgewaehlt(string name)
        {
            return "Ausgewählt: " + name + ".";
        }
        public const string EinstSchuleBeschreibung = "Name, Ort oder die Adresse der WebUntis-Seite der Schule";
        public const string EinstSchuleSuchen = "Schule suchen";
        public const string EinstServer = "Server";
        public const string EinstServerHinweis = "z. B. nessa.webuntis.com – oder die komplette WebUntis-Adresse einfügen";
        public const string EinstSpalten = "Spalten";
        public const string EinstSpaltenEinheit = "bei Block";
        public const string EinstSucheLaeuft = "Suche …";
        public const string EinstSuchen = "Suchen";
        public const string EinstUeberfaellige = "Überfällige Hausübungen zeigen (bis 7 Tage)";
        public const string EinstUeberschriftZugaenge = "WebUntis-Zugänge";
        public const string EinstVerbinde = "Verbinde …";
        public const string EinstVerbindungTesten = "Verbindung testen";
        public const string EinstWidgetEntfernen = "Widget entfernen";
        public const string EinstWidgetHoeheInhalt = "Höhe nach Inhalt";
        public static string EinstWidgetHoehePx(int n)
        {
            return n.ToString() + " px hoch";
        }
        public static string EinstWidgetTitel(string titel, string kind)
        {
            return titel + " – " + kind;
        }
        public const string EinstWidgetsBeschreibung = "Reihenfolge mit den Pfeilen ändern. Zeile, Spalte und Block ordnen in dieser Reihenfolge an.";
        public const string EinstZugaengeBeschreibung = "Schüler- und Eltern-Konten bei WebUntis";
        public const string EinstZugangDialogTitel = "Stundenplan – WebUntis-Zugang";
        public const string EinstZugangEinrichten = "Zugang einrichten";
        public static string EinstZugangEntfernenFrage(string name)
        {
            return name + " entfernen?";
        }
        public const string EinstZugangKeiner = "Noch kein Zugang";
        public const string FehlerAnmeldung = "Anmeldung fehlgeschlagen (keine Sitzung erhalten).";
        public static string FehlerAutostartAendern(string fehler)
        {
            return "Autostart konnte nicht geändert werden: " + fehler;
        }
        public static string FehlerBereichZeile(string bereich, string fehler)
        {
            return "⚠ " + bereich + ": " + fehler;
        }
        public static string FehlerHttp(int n, string was)
        {
            return "HTTP-Fehler " + n.ToString() + " bei " + was;
        }
        public const string FehlerHttp403 = "Keine Berechtigung (von der Schule nicht freigegeben).";
        public const string FehlerHttp404 = "Von diesem WebUntis-Server nicht angeboten.";
        public static string FehlerHttpKurz(int n)
        {
            return "HTTP-Fehler " + n.ToString();
        }
        public static string FehlerHttpMitCode(int n, string was, string code)
        {
            return "HTTP-Fehler " + n.ToString() + " bei " + was + " (" + code + ")";
        }
        public static string FehlerHttpMitCodeKurz(int n, string code)
        {
            return "HTTP-Fehler " + n.ToString() + " (" + code + ")";
        }
        public static string FehlerHttpUmleitung(int n)
        {
            return "Server leitet um (HTTP " + n.ToString() + ") – Server und Schulname prüfen.";
        }
        public const string FehlerKeinBenutzer = "Kein Benutzername eingetragen.";
        public static string FehlerKeinJson(string was)
        {
            return "Unerwartete Antwort (" + was + ") – kein JSON.";
        }
        public const string FehlerKeinJsonKurz = "Unerwartete Antwort – kein JSON.";
        public const string FehlerKeinSchulname = "Kein Schulname eingetragen.";
        public const string FehlerKeinServer = "Kein Server eingetragen.";
        public const string FehlerKeineSchueler = "Für dieses Konto wurden keine Schüler gefunden.";
        public static string FehlerKeineVerbindung(string server, string grund)
        {
            return "Keine Verbindung zu " + server + " (" + grund + ")";
        }
        public static string FehlerKeineVerbindungKurz(string art)
        {
            return "Keine Verbindung (" + art + ")";
        }
        public static string FehlerKlasseNichtGefunden(string name)
        {
            return "Klasse \"" + name + "\" nicht gefunden.";
        }
        public const string FehlerKlasseNichtGefundenKurz = "Klasse nicht gefunden.";
        public const string FehlerKlassenbuchNichtFreigegeben = "Klassenbucheinträge gibt die Schule für Apps nicht frei.";
        public static string FehlerKontoZeile(string konto, string fehler)
        {
            return "⚠ " + konto + ": " + fehler;
        }
        public static string FehlerMitteilungenZeile(string fehler)
        {
            return "⚠ Mitteilungen: " + fehler;
        }
        public static string FehlerMitteilungenZeileKonto(string konto, string fehler)
        {
            return "⚠ Mitteilungen: " + konto + ": " + fehler;
        }
        public const string FehlerNurHttps = "Nur https:// ist erlaubt – über http:// ginge das Passwort unverschlüsselt durchs Netz. Server-Adresse ohne „http://“ eingeben.";
        public const string FehlerRestToken = "REST-Zugang nicht möglich (kein Token).";
        public const string FehlerServerAdresseUngueltig = "Ungültige Server-Adresse.";
        public const string FehlerSucheNichtErreichbar = "Schulsuche nicht erreichbar.";
        public const string FehlerSucheZuKurz = "Bitte mindestens 3 Zeichen eingeben.";
        public const string FehlerUnbekannt = "Unbekannter Fehler";
        public static string FehlerUnerwartet(string was)
        {
            return "Unerwartete Antwort (" + was + ").";
        }
        public const string FehlerUnerwartetKurz = "Unerwartete Antwort.";
        public static string FehlerUnerwartetVersion(string version)
        {
            return "Unerwartete Antwort – mit WebUntis " + version + " nicht geprüft.";
        }
        public static string FehlerWebuntisCode(string code, string meldung)
        {
            return "WebUntis-Fehler " + code + ": " + meldung;
        }
        public static string FehlerWebuntisCodeOhneMeldung(string code)
        {
            return "WebUntis-Fehler " + code;
        }
        public const string FehlerWebuntisKurz = "WebUntis-Fehler";
        public static string FehlerWebuntisMeldet(string meldung)
        {
            return "WebUntis meldet: " + meldung;
        }
        public const string FehlerWebuntisMeldetKurz = "WebUntis meldet einen Fehler";
        public static string FehlerWebuntisMeldetSchluesselKurz(string schluessel)
        {
            return "WebUntis meldet einen Fehler (" + schluessel + ")";
        }
        public static string FehlerZeile(string fehler)
        {
            return "⚠ " + fehler;
        }
        public static string FenstertitelWidget(string titel)
        {
            return "Stundenplan – " + titel;
        }
        public const string FestChanukka = "Chanukka";
        public const string FestRamadan = "Ramadan und Zuckerfest (Eid al-Fitr)";
        public const string FestWeihnachten = "Weihnachten (Advent bis 6. Jänner)";
        public const string GeraetLinkText = "Auf meinem Gerät geprüft";
        public static string HausuebungErledigt(string fach)
        {
            return "✓ " + fach;
        }
        public static string HausuebungTextMitBemerkung(string text, string bemerkung)
        {
            return text + " (" + bemerkung + ")";
        }
        public static string HausuebungenBisFreitag(int n)
        {
            return n.ToString() + " bis Freitag";
        }
        public const string HausuebungenNichtsBisMorgen = "Nichts bis morgen";
        public const string HinweisKind = "Rechtsklick → „Kind“.";
        public const string HinweisKlasseEintragen = "Ggf. beim Zugang eine Klasse eintragen.";
        public const string HinweisNichtEingerichtet = "per Rechtsklick → „Zugänge & Einstellungen …“ einen WebUntis-Zugang eintragen.";
        public const string HinweisServerPruefen = "Server-Adresse prüfen.";
        public const string HinweisTrefferWaehlen = "bitte auswählen.";
        public const string HinweisWidgetHinzufuegenSymbol = "Neue über dieses Symbol: „Widget hinzufügen“.";
        public const string HinweisZugangsdatenEintragen = "Jetzt Benutzername und Passwort eintragen.";
        public const string HinweisZumLaden = "";
        public const string KarteNichtEingerichtet = "Noch nicht eingerichtet: Zugang einrichten";
        public static string KindNameVorgabe(string kennung)
        {
            return "Kind " + kennung;
        }
        public const string KlassenbuchEintragStandard = "Eintrag";
        public static string KopfKindNummer(int n_aktuell, int n_gesamt)
        {
            return n_aktuell.ToString() + "/" + n_gesamt.ToString();
        }
        public static string KopfWochentagDatum(string wochentag, string datum)
        {
            return wochentag + ", " + datum;
        }
        public const string LeerAbwesenheiten = "Keine Abwesenheiten in den letzten 30 Tagen.";
        public const string LeerAbwesenheitenAktuell = "Keine aktuellen Abwesenheiten.";
        public const string LeerHausuebungen = "Keine offenen Hausübungen.";
        public const string LeerKeinKind = "Kein passendes Kind gefunden.";
        public const string LeerKeineDaten = "Noch keine Daten.";
        public const string LeerKlassenbuch = "Keine Klassenbucheinträge in den letzten 30 Tagen.";
        public const string LeerMitteilungen = "Keine Mitteilungen in den letzten 30 Tagen.";
        public const string LeerMitteilungenNeu = "Keine neuen Mitteilungen.";
        public const string LeerNichtEingerichtet = "Noch nicht eingerichtet:";
        public const string LeerStundenplan = "Keine Stunden in den nächsten zwei Wochen.";
        public const string LeerTests = "Keine Tests in den nächsten Wochen.";
        public const string LeerUebersicht = "Nichts Besonderes – keine Änderungen, Tests oder offenen Hausübungen.";
        public const string MeldungAlleWidgetsEntfernt = "Alle Widgets entfernt.";
        public const string MenueBeenden = "Beenden";
        public const string MenueEinstellungen = "Zugänge & Einstellungen …";
        public const string MenueGroesse100 = "100 %";
        public const string MenueGroesser = "Größer";
        public const string MenueImmerImVordergrund = "Immer im Vordergrund";
        public static string MenueKindMitKlasse(string name, string klasse)
        {
            return name + " (" + klasse + ")";
        }
        public const string MenueKleiner = "Kleiner";
        public const string MenueWebuntisOeffnen = "WebUntis im Browser öffnen";
        public const string MenueWidgetHinzufuegen = "Widget hinzufügen";
        public const string MitteilungNachrichtDesTages = "Nachricht des Tages";
        public const string MitteilungStandard = "Mitteilung";
        public static string NaechsteBis(string zeit)
        {
            return "bis " + zeit;
        }
        public const string NaechsteDanach = "Danach";
        public const string NaechsteDann = "Dann";
        public const string NaechsteJetzt = "Jetzt";
        public static string NaechsteKeineStundenBis(string tag)
        {
            return "Keine Stunden bis " + tag;
        }
        public const string NaechstePause = "Pause";
        public static string NaechsteRaumStatt(string raum, string alt)
        {
            return "Raum " + raum + " statt " + alt;
        }
        public const string NaechsteSchluss = "Schluss für heute";
        public static string NaechsteStundeBeginn(string nr, string zeit)
        {
            return nr + ". Stunde " + zeit;
        }
        public static string NaechsteStundeBis(string nr, string zeit)
        {
            return nr + ". Stunde, bis " + zeit;
        }
        public static string NaechsteTagBeginn(string tag, string zeit)
        {
            return tag + " " + zeit;
        }
        public static string NaechsteVertretungStatt(string name)
        {
            return "Vertretung statt " + name;
        }
        public const string Passwort = "Passwort";
        public const string PlattformWindows = "Windows";
        public const string RelativGestern = "gestern";
        public const string RelativHeute = "heute";
        public const string RelativMorgen = "morgen";
        public const string Rpc6003 = "Zu viele Treffer – bitte genauer suchen.";
        public const string Rpc7004 = "Datum liegt außerhalb des Schuljahres.";
        public const string Rpc8500 = "Schule nicht gefunden – Schulname prüfen.";
        public const string Rpc8504 = "Benutzername oder Passwort falsch.";
        public const string Rpc8507 = "Datum liegt außerhalb des Schuljahres.";
        public const string Rpc8509 = "Keine Berechtigung.";
        public const string Rpc8520 = "Nicht angemeldet (Sitzung abgelaufen).";
        public static string SammelStundenplanTitel(string titel, string datum)
        {
            return "Stundenplan – " + titel + " (" + datum + ")";
        }
        public const string SchluesselKeinPasswort = "Kein Passwort gespeichert – beim Zugang neu eingeben.";
        public const string SchuleKeineGefunden = "Keine Schule gefunden – anders schreiben oder den Ort versuchen.";
        public static string SchuleTreffer(int n)
        {
            return n.ToString() + " Treffer";
        }
        public static string SchuleTrefferZeile(string name, string adresse)
        {
            return name + "  –  " + adresse;
        }
        public const string SeiteLinks = "links";
        public const string SeiteMitte = "mittig";
        public const string SeiteRechts = "rechts";
        public static string SetupBereichsfehlerEintrag(string bereich, string fehler)
        {
            return bereich + ": " + fehler;
        }
        public const string Speichern = "Speichern";
        public const string SperrFehler = "Fehler – in der App öffnen";
        public const string StatusAktualisiere = "Aktualisiere …";
        public static string StatusStand(string zeit)
        {
            return "Stand " + zeit;
        }
        public static string StatusStandGestern(string zeit)
        {
            return "Stand gestern " + zeit;
        }
        public static string StundeLehrkraftStatt(string name)
        {
            return "statt " + name;
        }
        public const string StundeMarkeRaumKurz = "Raum";
        public static string StundeRaumStatt(string raum)
        {
            return "Raum statt " + raum;
        }
        public const string SymbolAbwesenheit = "⚑";
        public const string SymbolAenderung = "⇄";
        public const string SymbolEintrag = "☰";
        public const string SymbolEntfall = "✗";
        public const string SymbolHausuebung = "☐";
        public const string SymbolKindWeiter = "▶";
        public const string SymbolKindZurueck = "◀";
        public const string SymbolMitteilung = "✉";
        public const string SymbolNachrichtDesTages = "★";
        public const string SymbolStandard = "•";
        public const string SymbolTest = "✎";
        public const string TagAenderung = "Änderung";
        public const string TagEntfall = "Entfall";
        public const string TagPruefung = "Prüfung";
        public const string TagRaumaenderung = "Raumänderung";
        public const string TagVertretung = "Vertretung";
        public const string TagtitelHeute = "Heute";
        public const string TagtitelMorgen = "Morgen";
        public static string TestHaken(string text)
        {
            return "✓ " + text;
        }
        public static string TestKindZeile(string name, string klasse, string zaehlungen)
        {
            return name + " (" + klasse + "): " + zaehlungen;
        }
        public const string TestKlasseUnbekannt = "Klasse ?";
        public static string TestMitteilungenNichtVerfuegbar(string fehler)
        {
            return "Mitteilungen nicht verfügbar – " + fehler;
        }
        public static string TestNichtVerfuegbar(string fehler)
        {
            return "nicht verfügbar – " + fehler;
        }
        public const string TestVerbindungOk = "Verbindung OK.";
        public static string TestWebuntisVersion(string version)
        {
            return "WebUntis-Version: " + version;
        }
        public const string TestWebuntisVersionUnbekannt = "WebUntis-Version: unbekannt";
        public static string TestsDieseWoche(int n)
        {
            return n.ToString() + " diese Woche";
        }
        public static string UebersichtEintragDetail(string tag, string titel)
        {
            return tag + ": " + titel;
        }
        public static string UebersichtFachKlammer(string fach)
        {
            return "(" + fach + ")";
        }
        public static string UebersichtHausuebungDetail(string tag, string text)
        {
            return "bis " + tag + ": " + text;
        }
        public static string UebersichtHausuebungTitel(string fach)
        {
            return "HÜ " + fach;
        }
        public const string UebersichtKlassenbucheintrag = "Klassenbucheintrag";
        public static string UebersichtRaum(string raum)
        {
            return "(Raum " + raum + ")";
        }
        public static string UebersichtRaumStatt(string raum, string alt)
        {
            return "(Raum " + raum + " statt " + alt + ")";
        }
        public static string UebersichtStatus(string status)
        {
            return "– " + status;
        }
        public static string UebersichtStundeBereich(string von, string bis)
        {
            return von + ".–" + bis + ". Std";
        }
        public static string UebersichtStundeEine(string von)
        {
            return von + ". Std";
        }
        public const string UebersichtTestVorgabe = "Test";
        public const string UebersichtVerspaetet = "Verspätet";
        public static string UebersichtVertretungStatt(string neu, string alt)
        {
            return "(" + neu + " statt " + alt + ")";
        }
        public static string UebersichtVonAbsender(string absender)
        {
            return "von " + absender;
        }
        public static string VonBis(string von, string bis)
        {
            return von + "–" + bis;
        }
        public static string WeitereN(int n)
        {
            return "+ " + n.ToString() + " weitere";
        }
        public const string WidgetSammel = "Sammel";
        public const string WidgetartAbwesenheitenInfo = "Abwesenheiten und Verspätungen der letzten 30 Tage, entschuldigte nur 7 Tage lang (einstellbar).";
        public const string WidgetartHausuebungenInfo = "Offene Hausübungen nach Fälligkeit, danach erledigte.";
        public const string WidgetartKlassenbuchInfo = "Klassenbucheinträge der letzten 30 Tage.";
        public const string WidgetartMitteilungenInfo = "Nachrichten des Tages und Mitteilungen – ungelesene immer, gelesene 14 Tage lang (einstellbar).";
        public const string WidgetartNaechsteStundeInfo = "Was jetzt ist und was als Nächstes kommt: Stunde, Pause, dann.";
        public const string WidgetartSammelInfo = "Mehrere Bereiche an einem Platz, als Liste – du wählst, welche.";
        public const string WidgetartStundenplanInfo = "Heutiger Schultag – nach der letzten Stunde der nächste.";
        public const string WidgetartTestsInfo = "Tests und Schularbeiten der nächsten sechs Wochen.";
        public const string WidgetartUebersichtInfo = "Das Wichtigste: Nachrichten, Änderungen, Tests, fällige Hausübungen, Klassenbucheinträge, Abwesenheiten.";
        public const string WinBit32 = "32-Bit";
        public const string WinBit64 = "64-Bit";
        public static string WinDebugDotnet(string version)
        {
            return ".NET " + version;
        }
        public static string WinDebugWindows(string system, string build, string bit)
        {
            return system + ", Build " + build + ", " + bit;
        }
        public const string WinDebugWindowsUnlesbar = "Windows (Version nicht lesbar)";
        public const string WinDpapiLesenFehlgeschlagen = "Windows-Verschlüsselung (DPAPI): Lesen fehlgeschlagen";
        public static string WinDpapiNichtMoeglich(string fehler)
        {
            return "Windows kann das Passwort nicht verschlüsseln (DPAPI): " + fehler + " – nichts gespeichert.";
        }
        public const string WinLaeuftBereits = "Das Stundenplan-Widget läuft bereits (Symbol im Infobereich der Taskleiste).";
        public const string WinNameWindows10 = "Windows 10";
        public const string WinNameWindows11 = "Windows 11";
        public static readonly string[] Wochentage = new string[] { "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag" };
        public static readonly string[] WochentageKurz = new string[] { "Mo", "Di", "Mi", "Do", "Fr", "Sa", "So" };
        public static string ZaehlAbwesenheiten(int n)
        {
            return n == 1 ? n.ToString() + " Abwesenheit" : n.ToString() + " Abwesenheiten";
        }
        public static string ZaehlHausuebungen(int n)
        {
            return n == 1 ? n.ToString() + " Hausübung" : n.ToString() + " Hausübungen";
        }
        public static string ZaehlKlassenbucheintraege(int n)
        {
            return n == 1 ? n.ToString() + " Klassenbucheintrag" : n.ToString() + " Klassenbucheinträge";
        }
        public static string ZaehlMitteilungen(int n)
        {
            return n == 1 ? n.ToString() + " Mitteilung/Nachricht" : n.ToString() + " Mitteilungen/Nachrichten";
        }
        public static string ZaehlStunden(int n)
        {
            return n == 1 ? n.ToString() + " Stunde" : n.ToString() + " Stunden";
        }
        public static string ZaehlTests(int n)
        {
            return n == 1 ? n.ToString() + " Test" : n.ToString() + " Tests";
        }
        public const string ZugangKeineDaten = "noch keine Daten";
    }
}
