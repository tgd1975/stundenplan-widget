// Erzeugt aus gemeinsam/texte.json – nicht von Hand ändern.
// Neu erzeugen: python3 tools/gemeinsam_texte.py

enum Texte {
    #if !os(macOS)
    static let a11yAktualisieren = "Aktualisieren"
    #endif
    static let a11yNaechstesKind = "Nächstes Kind"
    static let a11yVorherigesKind = "Vorheriges Kind"
    static let abwesenheitAbwesend = "Abwesend"
    static let abwesenheitEntschuldigt = "entschuldigt"
    static func abwesenheitMitTitel(_ art: String, _ titel: String) -> String {
        "\(art): \(titel)"
    }
    static let abwesenheitOffen = "offen"
    static let abwesenheitVerspaetung = "Verspätung"
    static let abwesenheitVorgabe = "Abwesenheit"
    #if !os(iOS)
    static let anordnungBlock = "Block (Raster)"
    #endif
    #if !os(iOS)
    static let anordnungFrei = "Frei (bleibt stehen)"
    #endif
    #if !os(iOS)
    static let anordnungSpalte = "Spalte (untereinander)"
    #endif
    #if !os(iOS)
    static let anordnungZeile = "Zeile (nebeneinander)"
    #endif
    static let appNameKurz = "Stundenplan"
    static let bereichAbwesenheiten = "Abwesenheiten"
    static let bereichHausuebungen = "Hausübungen"
    static let bereichKlassenbuch = "Klassenbucheinträge"
    static let bereichMitteilungen = "Mitteilungen"
    static let bereichNaechsteStunde = "Nächste Stunde"
    static let bereichStundenplan = "Stundenplan"
    static let bereichTests = "Tests"
    static let bereichUebersicht = "Übersicht"
    #if !os(iOS)
    static let bildschirmLageLinks = "links vom Hauptbildschirm"
    #endif
    #if !os(iOS)
    static let bildschirmLageOben = "über dem Hauptbildschirm"
    #endif
    #if !os(iOS)
    static let bildschirmLageRechts = "rechts vom Hauptbildschirm"
    #endif
    #if !os(iOS)
    static let bildschirmLageUnten = "unter dem Hauptbildschirm"
    #endif
    static let designDschungel = "Dschungel"
    static let designEinhorn = "Einhorn"
    static let designGoth = "Goth"
    static let designLava = "Lava"
    static let designOzean = "Ozean"
    static let designSaisonal = "Jahreszeiten"
    static let designStandard = "Standard"
    static let designWeltraum = "Weltraum"
    static let diagnoseFehler = "Die Diagnose konnte nicht erstellt werden."
    static let diagnoseLaeuft = "Diagnose wird erstellt … (kann eine halbe Minute dauern)"
    static let diagnoseNachher = "Enthalten sind Aufbau und Statuswerte der Serverantworten; Namen und Texte sind durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen."
    static let diagnoseOhneZugang = "Bitte zuerst einen Zugang hinzufügen."
    #if os(macOS)
    static let diagnoseVorher = "Die Diagnose zeichnet auf, wie WebUntis auf deine Zugänge antwortet. Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein. Das Ergebnis lässt sich speichern und an eine Fehlermeldung anhängen."
    #else
    static let diagnoseVorher = "Die Diagnose zeichnet auf, wie WebUntis auf deine Zugänge antwortet. Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein. Das Ergebnis lässt sich teilen, zum Beispiel an eine Fehlermeldung anhängen."
    #endif
    #if !os(iOS)
    static let einstAbbrechen = "Abbrechen"
    #endif
    #if !os(iOS)
    static let einstAdresseEinfuegenHinweis = "Die Adresse aus dem Browser (…/WebUntis/?school=…) kann komplett unter „Server“ eingefügt werden."
    #endif
    #if !os(iOS)
    static let einstAendernTooltip = "Ändern"
    #endif
    static let einstAngabenFehlen = "Bitte Server, Schulname und Benutzername ausfüllen."
    #if !os(iOS)
    static let einstAnmeldungBeschreibung = "Schüler- oder Eltern-Zugang. Das Passwort liegt nur im Schlüsselbund des Systems."
    #endif
    static let einstAnmeldungTitel = "Anmeldung"
    #if !os(iOS)
    static let einstAnordnung = "Anordnung"
    #endif
    #if !os(iOS)
    static let einstAnordnungBeschreibung = "Gilt für alle Widgets; Zeile, Spalte und Block ordnen in der Reihenfolge unter „Widgets“ an."
    #endif
    #if !os(iOS)
    static let einstAnordnungTitel = "Anordnung der Widgets"
    #endif
    static let einstAnzeigename = "Anzeigename"
    #if !os(macOS)
    static func einstAnzeigenameHinweis(_ name: String) -> String {
        "leer = aus WebUntis: \(name)"
    }
    #endif
    #if !os(macOS)
    static let einstAnzeigenamePlatzhalter = "Name"
    #endif
    #if !os(macOS)
    static let einstAusblenden = "Ausblenden"
    #endif
    static func einstAusblendenNach(_ n: Int) -> String {
        "nach \(n) Tagen"
    }
    static let einstAusblendenNie = "nie"
    #if !os(iOS)
    static let einstAusrichtung = "Ausrichtung"
    #endif
    #if !os(iOS)
    static let einstAutostart = "Beim Anmelden starten"
    #endif
    static let einstBenutzername = "Benutzername"
    #if !os(macOS)
    static let einstBereich = "Bereich"
    #endif
    static let einstBereiche = "Bereiche"
    #if !os(iOS)
    static let einstBildschirm = "Bildschirm"
    #endif
    #if !os(iOS)
    static func einstBildschirmFehlt(_ n: Int) -> String {
        "Bildschirm \(n) (nicht angeschlossen)"
    }
    #endif
    #if !os(iOS)
    static let einstBildschirmFehltHinweis = "Solange er fehlt, ordnen die Widgets auf dem Hauptbildschirm an."
    #endif
    #if !os(iOS)
    static let einstBildschirmHaupt = "Hauptbildschirm"
    #endif
    #if !os(iOS)
    static let einstBildschirmHinweis = "Zeile, Spalte und Block ordnen auf diesem Bildschirm an."
    #endif
    #if !os(iOS)
    static func einstBildschirmZeile(_ n: Int, _ n_breite: Int, _ n_hoehe: Int, _ lage: String) -> String {
        "Bildschirm \(n) · \(n_breite) × \(n_hoehe) · \(lage)"
    }
    #endif
    #if !os(iOS)
    static let einstBreiteNeuerWidgets = "Breite neuer Widgets"
    #endif
    static func einstDebugStundenplan(_ version: String) -> String {
        "Stundenplan-Widget \(version)"
    }
    static func einstDebugSystem(_ system: String, _ os_version: String) -> String {
        "\(system) \(os_version)"
    }
    #if !os(iOS)
    static let einstDeckkraft = "Deckkraft"
    #endif
    static let einstDesign = "Design"
    static let einstDesignHinweis = "Farben der Widgets"
    static let einstDiagnoseErstellen = "Diagnose erstellen …"
    #if !os(iOS)
    static func einstDiagnoseGespeichert(_ datei: String, _ nachher: String) -> String {
        "Gespeichert: \(datei). \(nachher)"
    }
    #endif
    static let einstEntfernen = "Entfernen"
    static let einstEntschuldigteAusblenden = "Entschuldigte ausblenden"
    static let einstErstZugang = "Erst einen Zugang hinzufügen"
    static let einstFehlerbehandlungTitel = "Fehlerbehandlung"
    #if !os(iOS)
    static let einstFenstertitel = "Stundenplan – Zugänge & Einstellungen"
    #endif
    static let einstFest = "Fest"
    static let einstFestKeines = "keines"
    static let einstFesteBeschreibung = "Gelten zu jedem Design. Geburtstage sowie Silvester und Neujahr erscheinen immer."
    static let einstFesteTitel = "Feste"
    static let einstGeburtstag = "Geburtstag"
    #if !os(macOS)
    static let einstGeburtstagBeschreibung = "Am Geburtstag zeigt das Widget Ballons. Das Jahr ist freiwillig und wird nicht angezeigt."
    #endif
    static let einstGeburtstagPlatzhalter = "TT.MM. oder TT.MM.JJJJ"
    static let einstGeburtstagUngueltig = "Bitte als TT.MM. oder TT.MM.JJJJ eingeben."
    static let einstGeleseneAusblenden = "Gelesene ausblenden"
    #if !os(iOS)
    static let einstGroesse = "Größe"
    #endif
    #if !os(iOS)
    static let einstGroesseHinweis = "Schrift, Zeilen, Abstände und Breite wachsen gemeinsam; der Umbruch bleibt gleich."
    #endif
    #if !os(iOS)
    static func einstGroesseProzent(_ n: Int) -> String {
        "\(n) %"
    }
    #endif
    static let einstGrunddesign = "Hintergrund"
    #if !os(iOS)
    static let einstGrunddesignDunkel = "Dunkel"
    #endif
    #if !os(iOS)
    static let einstGrunddesignHell = "Hell"
    #endif
    #if !os(iOS)
    static let einstGrunddesignSystem = "Wie macOS"
    #endif
    #if !os(iOS)
    static let einstHinzufuegen = "Hinzufügen"
    #endif
    #if !os(iOS)
    static let einstHoehe = "Höhe"
    #endif
    #if !os(iOS)
    static let einstHoeheFest = "fest"
    #endif
    #if !os(iOS)
    static let einstHoeheFestHinweis = "Was nicht hineinpasst, wird gekürzt („+ 3 weitere“)."
    #endif
    #if !os(iOS)
    static let einstHoeheInhalt = "so hoch wie der Inhalt"
    #endif
    #if !os(macOS)
    static let einstInfo = "Info"
    #endif
    #if os(macOS)
    static let einstInfoBeschreibung = "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Schreibtisch."
    #else
    static let einstInfoBeschreibung = "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Home-Bildschirm."
    #endif
    static let einstInfoCopyright = "© 2026 tgd1975 · MIT-Lizenz"
    static let einstInfoInoffiziell = "stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und WebUntis sind Marken der Untis GmbH."
    #if !os(iOS)
    static let einstInfoTitel = "Info"
    #endif
    static func einstInfoVersion(_ version: String) -> String {
        "Version \(version)"
    }
    static let einstInfoVersionen = "Für Fehlermeldungen: Versionen, ohne Namen, Schulen oder Zugänge."
    static let einstInfoVersprechen = "Keine Werbung, kein Tracking, keine Server außer WebUntis."
    static let einstJetztAktualisieren = "Jetzt aktualisieren"
    static let einstKind = "Kind"
    #if !os(macOS)
    static let einstKindAlle = "Alle"
    #endif
    static let einstKindAlleKinder = "Alle Kinder"
    #if !os(iOS)
    static let einstKindAlleKinderKlein = "alle Kinder"
    #endif
    #if !os(iOS)
    static let einstKindAlleZusammen = "Alle zusammen"
    #endif
    #if !os(iOS)
    static let einstKindAlleZusammenKlein = "alle zusammen"
    #endif
    static func einstKindGeburtstagZeile(_ datum: String) -> String {
        "Geburtstag \(datum)"
    }
    #if !os(iOS)
    static let einstKindHinweis = "Anzeigename leer = Name aus WebUntis. Am Geburtstag zeigt das Widget Ballons. Das Jahr ist freiwillig und wird nicht angezeigt."
    #endif
    static let einstKindMitteilungenHinweis = "Mitteilungen kommen vom Zugang des Kindes."
    #if !os(macOS)
    static let einstKindUnbekannt = "Unbekanntes Kind"
    #endif
    static let einstKinderBeschreibung = "Anzeigename im Widget und Geburtstag (für die Ballons)"
    static let einstKinderKeine = "Noch keine Kinder"
    #if !os(iOS)
    static let einstKlasse = "Klasse"
    #endif
    static let einstKlasseHinweis = "Nur nötig, wenn der Stundenplan des Kontos gesperrt ist – dann zeigt das Widget den Klassenplan."
    #if os(macOS)
    static let einstKlassePlatzhalter = "z. B. 8b"
    #else
    static let einstKlassePlatzhalter = "Klasse (optional, z. B. 8b)"
    #endif
    static let einstKompakt = "Kompakt – eine Zeile je Stunde"
    static let einstKopieren = "Kopieren"
    static let einstKopiert = "Kopiert"
    static let einstKuerzelStattNamen = "Kürzel statt Namen"
    static let einstLadeNeu = "Lade neu …"
    static let einstLehrkraftAnzeigen = "Lehrkraft anzeigen"
    #if os(macOS)
    static let einstLinkAnleitung = "Anleitung für Mac"
    #else
    static let einstLinkAnleitung = "Anleitung für iPhone"
    #endif
    static let einstLinkProblemMelden = "Problem melden"
    static let einstLinkQuelltext = "Quelltext"
    static let einstLinkWebsite = "Website"
    static let einstLizenzAnzeigen = "Lizenztext anzeigen"
    static let einstLizenzText = "MIT License\n\nCopyright (c) 2026 tgd1975\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the \"Software\"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE."
    static let einstLoginName = "Login-Name der Schule"
    #if !os(iOS)
    static let einstNachHinten = "Weiter nach hinten"
    #endif
    #if !os(iOS)
    static let einstNachVorn = "Weiter nach vorn"
    #endif
    static let einstName = "Stundenplan-Widget"
    #if os(macOS)
    static let einstNeuLadenMinuten = "Daten neu laden alle … Minuten"
    #else
    static let einstNeuLadenMinuten = "Aktualisieren"
    #endif
    static let einstPasswortFehlt = "Bitte das Passwort eingeben."
    static let einstPasswortUnveraendert = "unverändert"
    #if !os(iOS)
    static func einstProzent(_ n: Int) -> String {
        "\(n) %"
    }
    #endif
    #if !os(iOS)
    static func einstPunkte(_ n: Int) -> String {
        "\(n) Punkte"
    }
    #endif
    #if !os(macOS)
    static func einstRamadanStepper(_ verschiebung: String) -> String {
        "Ramadan und Zuckerfest: \(verschiebung)"
    }
    #endif
    static func einstRamadanTage(_ n: Int, _ wert: String) -> String {
        n == 1 ? "\(wert) Tag" : "\(wert) Tage"
    }
    static let einstRamadanVerschieben = "Ramadan verschieben (Tage)"
    static let einstRamadanWieBerechnet = "wie berechnet"
    #if !os(iOS)
    static let einstReiterAllgemein = "Allgemein"
    #endif
    #if !os(iOS)
    static let einstReiterAnordnung = "Anordnung"
    #endif
    static let einstReiterAnzeige = "Anzeige"
    #if !os(iOS)
    static let einstReiterDarstellung = "Darstellung"
    #endif
    static let einstReiterKinder = "Kinder"
    static let einstReiterWidgets = "Widgets"
    static let einstReiterZugaenge = "Zugänge"
    static func einstSchuleAusgewaehlt(_ name: String) -> String {
        "Ausgewählt: \(name)."
    }
    static let einstSchuleBeschreibung = "Name, Ort oder die Adresse der WebUntis-Seite der Schule"
    static let einstSchuleSuchePlatzhalter = "z. B. Gymnasium Musterstadt"
    static let einstSchuleTitel = "Schule"
    #if !os(iOS)
    static let einstServer = "Server"
    #endif
    static let einstServerPlatzhalter = "Server, z. B. nessa.webuntis.com"
    #if !os(macOS)
    static let einstServerSchuleHinweis = "Wird bei der Suche ausgefüllt. Die Adresse aus dem Browser (…/WebUntis/?school=…) kann auch komplett unter „Server“ eingefügt werden."
    #endif
    #if !os(macOS)
    static let einstServerSchuleTitel = "Server und Schule"
    #endif
    #if !os(iOS)
    static let einstSpalten = "Spalten"
    #endif
    #if os(macOS)
    static let einstSpeicherNichtVerfuegbar = "Der Speicher des Programms lässt sich nicht öffnen – es wird nichts gespeichert. Mac neu starten und StundenplanWidget noch einmal öffnen."
    #else
    static let einstSpeicherNichtVerfuegbar = "Der Speicher der App lässt sich nicht öffnen – es wird nichts gespeichert. iPhone neu starten und die App noch einmal öffnen."
    #endif
    static let einstSpeichernFehlgeschlagen = "Die Einstellungen konnten nicht gespeichert werden (Speicher voll oder gesperrt)."
    static let einstSsoHinweis = "Schulen mit reiner SSO-Anmeldung (Microsoft, Google, IServ) werden nicht unterstützt."
    static let einstSucheLaeuft = "Suche …"
    static let einstSuchen = "Suchen"
    static let einstUeberfaellige = "Überfällige Hausübungen zeigen (bis 7 Tage)"
    static let einstUnlesbarBeiseite = "Die Einstellungen waren nicht lesbar. Die Datei wurde zur Seite gelegt (config.unlesbar.json) und nichts überschrieben. Bitte die Zugänge neu eingeben."
    static let einstUnlesbarJetzt = "Die Einstellungen lassen sich gerade nicht lesen (zum Beispiel vor dem ersten Entsperren des Geräts). Es wurde nichts gespeichert."
    static let einstVerbinde = "Verbinde …"
    static let einstVerbindungTesten = "Verbindung testen"
    #if !os(iOS)
    static let einstWidgetEntfernen = "Widget entfernen"
    #endif
    #if !os(iOS)
    static let einstWidgetKeines = "Noch kein Widget"
    #endif
    #if !os(iOS)
    static let einstWidgetKeinesHinweis = "in der Menüleiste unter „Widget hinzufügen“ eines anlegen."
    #endif
    #if !os(iOS)
    static func einstWidgetTitel(_ titel: String, _ kind: String) -> String {
        "\(titel) – \(kind)"
    }
    #endif
    #if !os(iOS)
    static let einstWidgetsBeschreibung = "Reihenfolge mit den Pfeilen ändern."
    #endif
    static let einstZugaengeBeschreibung = "Schüler- und Eltern-Konten bei WebUntis"
    #if !os(macOS)
    static let einstZugangAendernTitel = "Zugang ändern"
    #endif
    static let einstZugangEntfernen = "Zugang entfernen"
    #if !os(iOS)
    static let einstZugangEntfernenDetail = "Zugang, Passwort und gespeicherte Daten werden von diesem Mac gelöscht."
    #endif
    #if !os(iOS)
    static func einstZugangEntfernenFrage(_ name: String) -> String {
        "\(name) entfernen?"
    }
    #endif
    #if !os(macOS)
    static let einstZugangEntfernenHinweis = "Der Zugang wird von diesem Gerät entfernt. Widgets mit einem Kind dieses Zugangs zeigen danach einen Hinweis."
    #endif
    #if !os(macOS)
    static let einstZugangEntfernenTitel = "Zugang entfernen?"
    #endif
    #if !os(macOS)
    static let einstZugangHinzufuegenTitel = "Zugang hinzufügen"
    #endif
    static let einstZugangKeiner = "Noch kein Zugang"
    static func einstZugangStatus(_ zeit: String, _ namen: String) -> String {
        "\(zeit) · \(namen)"
    }
    #if !os(macOS)
    static let einstZugangsdatenLokal = "Die Zugangsdaten bleiben auf diesem Gerät."
    #endif
    static let fehlerAnmeldung = "Anmeldung fehlgeschlagen (keine Sitzung erhalten)."
    static func fehlerBereichZeile(_ bereich: String, _ fehler: String) -> String {
        "⚠ \(bereich): \(fehler)"
    }
    static func fehlerHttp(_ n: Int, _ was: String) -> String {
        "HTTP-Fehler \(n) bei \(was)"
    }
    static let fehlerHttp403 = "Keine Berechtigung (von der Schule nicht freigegeben)."
    static let fehlerHttp404 = "Von diesem WebUntis-Server nicht angeboten."
    static func fehlerHttpKurz(_ n: Int) -> String {
        "HTTP-Fehler \(n)"
    }
    static func fehlerHttpMitCode(_ n: Int, _ was: String, _ code: String) -> String {
        "HTTP-Fehler \(n) bei \(was) (\(code))"
    }
    static func fehlerHttpMitCodeKurz(_ n: Int, _ code: String) -> String {
        "HTTP-Fehler \(n) (\(code))"
    }
    static func fehlerHttpUmleitung(_ n: Int) -> String {
        "Server leitet um (HTTP \(n)) – Server und Schulname prüfen."
    }
    #if !os(macOS)
    static func fehlerIntern(_ typ: String, _ meldung: String) -> String {
        "Interner Fehler: \(typ): \(meldung)"
    }
    #endif
    static let fehlerKeinBenutzer = "Kein Benutzername eingetragen."
    static func fehlerKeinJson(_ was: String) -> String {
        "Unerwartete Antwort (\(was)) – kein JSON."
    }
    static let fehlerKeinJsonKurz = "Unerwartete Antwort – kein JSON."
    static let fehlerKeinSchulname = "Kein Schulname eingetragen."
    static let fehlerKeinServer = "Kein Server eingetragen."
    static let fehlerKeineSchueler = "Für dieses Konto wurden keine Schüler gefunden."
    static func fehlerKeineVerbindung(_ server: String, _ grund: String) -> String {
        "Keine Verbindung zu \(server) (\(grund))"
    }
    static func fehlerKeineVerbindungKurz(_ art: String) -> String {
        "Keine Verbindung (\(art))"
    }
    static func fehlerKeineVerbindungOhneGrund(_ server: String) -> String {
        "Keine Verbindung zu \(server)."
    }
    static func fehlerKlasseNichtGefunden(_ name: String) -> String {
        "Klasse \"\(name)\" nicht gefunden."
    }
    static let fehlerKlasseNichtGefundenKurz = "Klasse nicht gefunden."
    static let fehlerKlassenbuchNichtFreigegeben = "Klassenbucheinträge gibt die Schule für Apps nicht frei."
    static func fehlerKontoZeile(_ konto: String, _ fehler: String) -> String {
        "⚠ \(konto): \(fehler)"
    }
    static func fehlerMitteilungenZeile(_ fehler: String) -> String {
        "⚠ Mitteilungen: \(fehler)"
    }
    static func fehlerMitteilungenZeileKonto(_ konto: String, _ fehler: String) -> String {
        "⚠ Mitteilungen: \(konto): \(fehler)"
    }
    static let fehlerNurHttps = "Nur https:// ist erlaubt – über http:// ginge das Passwort unverschlüsselt durchs Netz. Server-Adresse ohne „http://“ eingeben."
    static let fehlerProgramm = "Unerwarteter Fehler im Programm."
    static let fehlerRestToken = "REST-Zugang nicht möglich (kein Token)."
    static let fehlerServerAdresseUngueltig = "Ungültige Server-Adresse."
    static let fehlerSperrdatei = "Interner Fehler: Die Sperrdatei lässt sich nicht öffnen."
    static let fehlerSucheNichtErreichbar = "Schulsuche nicht erreichbar."
    static let fehlerSucheZuKurz = "Bitte mindestens 3 Zeichen eingeben."
    static func fehlerUnerwartet(_ was: String) -> String {
        "Unerwartete Antwort (\(was))."
    }
    static let fehlerUnerwartetKurz = "Unerwartete Antwort."
    static func fehlerUnerwartetVersion(_ version: String) -> String {
        "Unerwartete Antwort – mit WebUntis \(version) nicht geprüft."
    }
    static func fehlerWebuntisCode(_ code: String, _ meldung: String) -> String {
        "WebUntis-Fehler \(code): \(meldung)"
    }
    static func fehlerWebuntisCodeOhneMeldung(_ code: String) -> String {
        "WebUntis-Fehler \(code)"
    }
    static let fehlerWebuntisKurz = "WebUntis-Fehler"
    static func fehlerWebuntisMeldet(_ meldung: String) -> String {
        "WebUntis meldet: \(meldung)"
    }
    static let fehlerWebuntisMeldetKurz = "WebUntis meldet einen Fehler"
    static func fehlerWebuntisMeldetSchluesselKurz(_ schluessel: String) -> String {
        "WebUntis meldet einen Fehler (\(schluessel))"
    }
    static let fehlerWebuntisStandard = "Fehler"
    static func fehlerZeile(_ fehler: String) -> String {
        "⚠ \(fehler)"
    }
    static let festChanukka = "Chanukka"
    static let festRamadan = "Ramadan und Zuckerfest (Eid al-Fitr)"
    static let festWeihnachten = "Weihnachten (Advent bis 6. Jänner)"
    static let geraetLinkText = "Auf meinem Gerät geprüft"
    static func hausuebungErledigt(_ fach: String) -> String {
        "✓ \(fach)"
    }
    static func hausuebungTextMitBemerkung(_ text: String, _ bemerkung: String) -> String {
        "\(text) (\(bemerkung))"
    }
    #if !os(macOS)
    static func hausuebungenBisFreitag(_ n: Int) -> String {
        "\(n) bis Freitag"
    }
    #endif
    #if !os(macOS)
    static let hausuebungenNichtsBisMorgen = "Nichts bis morgen"
    #endif
    #if !os(iOS)
    static let hinweisAnordnungZiehen = "Zieht man ein Widget mit der Maus, steht die Anordnung danach auf „frei“."
    #endif
    #if os(macOS)
    static let hinweisKind = "Zum Einrichten klicken."
    #else
    static let hinweisKind = "Zum Einrichten tippen."
    #endif
    static let hinweisKlasseEintragen = "Ggf. beim Zugang eine Klasse eintragen."
    #if os(macOS)
    static let hinweisNichtEingerichtet = "klicken, um einen WebUntis-Zugang einzurichten."
    #else
    static let hinweisNichtEingerichtet = "tippen, um einen WebUntis-Zugang einzurichten."
    #endif
    static let hinweisServerPruefen = "Server-Adresse prüfen."
    #if os(macOS)
    static let hinweisTrefferWaehlen = "bitte anklicken."
    #else
    static let hinweisTrefferWaehlen = "bitte antippen."
    #endif
    #if !os(macOS)
    static let hinweisWidgetHinzufuegen = "Hinzufügen: auf dem Home-Bildschirm lange auf eine freie Stelle drücken → „Bearbeiten“ → „Widget hinzufügen“ → „Stundenplan“. Kind (beim Sammelwidget auch Bereiche) wählen: lange auf das Widget drücken → „Widget bearbeiten“."
    #endif
    static let hinweisZugangsdatenEintragen = "Jetzt Benutzername und Passwort eintragen."
    #if os(macOS)
    static let hinweisZumLaden = "Klicken zum Laden."
    #else
    static let hinweisZumLaden = "Tippen zum Laden."
    #endif
    #if !os(macOS)
    static func intervallMinuten(_ n: Int) -> String {
        "alle \(n) Minuten"
    }
    #endif
    #if !os(macOS)
    static let intervallStuendlich = "stündlich"
    #endif
    #if !os(macOS)
    static func intervallStunden(_ n: Int) -> String {
        "alle \(n) Stunden"
    }
    #endif
    #if !os(macOS)
    static let iosAppGroupFehlt = "Die Widgets können die Daten der App nicht lesen (App Group fehlt). Bitte die App mit AltStore installieren – siehe Anleitung."
    #endif
    #if !os(macOS)
    static let iosDatenaustauschNichtVerfuegbar = "nicht verfügbar"
    #endif
    #if !os(macOS)
    static let iosDatenaustauschOk = "OK"
    #endif
    #if !os(macOS)
    static let iosDatenaustauschWidgets = "Datenaustausch mit Widgets"
    #endif
    #if !os(macOS)
    static let iosIntentAbwesenheitenEinrichtenBeschreibung = "Welches Kind das Widget zeigt und wann entschuldigte Abwesenheiten verschwinden."
    #endif
    #if !os(macOS)
    static let iosIntentAbwesenheitenEinrichtenTitel = "Abwesenheiten einrichten"
    #endif
    #if !os(macOS)
    static let iosIntentAktualisierenBeschreibung = "Lädt Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten und Mitteilungen aller Zugänge neu."
    #endif
    #if !os(macOS)
    static let iosIntentAktualisierenTitel = "Stundenplan aktualisieren"
    #endif
    #if !os(macOS)
    static let iosIntentBereichWaehlenTitel = "Bereich wählen"
    #endif
    #if !os(macOS)
    static let iosIntentHausuebungenEinrichtenBeschreibung = "Welches Kind das Widget zeigt und ob überfällige Hausübungen dazugehören."
    #endif
    #if !os(macOS)
    static let iosIntentHausuebungenEinrichtenTitel = "Hausübungen einrichten"
    #endif
    #if !os(macOS)
    static let iosIntentKindWechselnTitel = "Kind wechseln"
    #endif
    #if !os(macOS)
    static let iosIntentMitteilungenEinrichtenBeschreibung = "Welches Kind das Widget zeigt und wann gelesene Mitteilungen verschwinden."
    #endif
    #if !os(macOS)
    static let iosIntentMitteilungenEinrichtenTitel = "Mitteilungen einrichten"
    #endif
    #if !os(macOS)
    static let iosIntentParameterRichtung = "Richtung"
    #endif
    #if !os(macOS)
    static let iosIntentParameterWidget = "Widget"
    #endif
    #if !os(macOS)
    static let iosIntentSammelEinrichtenBeschreibung = "Kind und Bereiche des Sammelwidgets – ohne Auswahl zeigt es alle Bereiche."
    #endif
    #if !os(macOS)
    static let iosIntentSammelEinrichtenTitel = "Sammelwidget einrichten"
    #endif
    #if !os(macOS)
    static let iosIntentStundenplanEinrichtenBeschreibung = "Welches Kind das Widget zeigt und ob jede Stunde nur eine Zeile braucht."
    #endif
    #if !os(macOS)
    static let iosIntentStundenplanEinrichtenTitel = "Stundenplan einrichten"
    #endif
    #if !os(macOS)
    static let iosIntentWidgetEinrichtenBeschreibung = "Welches Kind das Widget zeigt – „Alle“ wechselt mit ◀ ▶ zwischen den Kindern."
    #endif
    #if !os(macOS)
    static let iosIntentWidgetEinrichtenTitel = "Widget einrichten"
    #endif
    #if !os(macOS)
    static func iosSchluesselNichtAngenommen(_ status: String) -> String {
        "Der Schlüsselbund hat das Passwort nicht angenommen (Fehler \(status)). iPhone neu starten und den Zugang noch einmal speichern."
    }
    #endif
    #if !os(macOS)
    static let iosVorschauBeispieldaten = "Beispieldaten – nach dem Einrichten eines Zugangs erscheinen hier die eigenen."
    #endif
    #if !os(macOS)
    static let iosVorschauGroesse = "Größe"
    #endif
    #if !os(macOS)
    static let iosVorschauGroesseGross = "Groß"
    #endif
    #if !os(macOS)
    static let iosVorschauGroesseMittel = "Mittel"
    #endif
    #if !os(macOS)
    static let iosVorschauTitel = "Vorschau"
    #endif
    #if !os(macOS)
    static let iosVorschauWidgets = "Vorschau der Widgets"
    #endif
    static func kindNameVorgabe(_ kennung: String) -> String {
        "Kind \(kennung)"
    }
    static let klassenbuchEintragStandard = "Eintrag"
    static func kopfKindNummer(_ n_aktuell: Int, _ n_gesamt: Int) -> String {
        "\(n_aktuell)/\(n_gesamt)"
    }
    static func kopfWochentagDatum(_ wochentag: String, _ datum: String) -> String {
        "\(wochentag), \(datum)"
    }
    static let leerAbwesenheiten = "Keine Abwesenheiten in den letzten 30 Tagen."
    static let leerAbwesenheitenAktuell = "Keine aktuellen Abwesenheiten."
    static let leerHausuebungen = "Keine offenen Hausübungen."
    static let leerKeinKind = "Kein passendes Kind gefunden."
    static let leerKeineDaten = "Noch keine Daten."
    static let leerKlassenbuch = "Keine Klassenbucheinträge in den letzten 30 Tagen."
    static let leerMitteilungen = "Keine Mitteilungen in den letzten 30 Tagen."
    static let leerMitteilungenNeu = "Keine neuen Mitteilungen."
    static let leerNichtEingerichtet = "Noch nicht eingerichtet:"
    static let leerStundenplan = "Keine Stunden in den nächsten zwei Wochen."
    static let leerTests = "Keine Tests in den nächsten Wochen."
    static let leerUebersicht = "Nichts Besonderes – keine Änderungen, Tests oder offenen Hausübungen."
    #if !os(iOS)
    static let macAutostartVerschieben = "Bitte StundenplanWidget zuerst in den Ordner „Programme“ ziehen und von dort öffnen."
    #endif
    static let macDemoKeinSchluesselbund = "Im Demo-Betrieb gibt es keinen Schlüsselbund."
    #if !os(iOS)
    static let macDemoNichtMoeglich = "Im Demo-Betrieb nicht möglich."
    #endif
    #if !os(iOS)
    static let menueAllesAuswaehlen = "Alles auswählen"
    #endif
    #if !os(iOS)
    static let menueAusschneiden = "Ausschneiden"
    #endif
    #if !os(iOS)
    static let menueBearbeiten = "Bearbeiten"
    #endif
    #if !os(iOS)
    static let menueBeenden = "Beenden"
    #endif
    #if !os(iOS)
    static let menueEinsetzen = "Einsetzen"
    #endif
    #if !os(iOS)
    static let menueEinstellungen = "Zugänge & Einstellungen …"
    #endif
    #if !os(iOS)
    static let menueFenster = "Fenster"
    #endif
    #if !os(iOS)
    static let menueGroesse100 = "100 %"
    #endif
    #if !os(iOS)
    static let menueGroesser = "Größer"
    #endif
    #if !os(iOS)
    static let menueImmerImVordergrund = "Immer im Vordergrund"
    #endif
    #if !os(iOS)
    static func menueKindMitKlasse(_ name: String, _ klasse: String) -> String {
        "\(name) (\(klasse))"
    }
    #endif
    #if !os(iOS)
    static let menueKleiner = "Kleiner"
    #endif
    #if !os(iOS)
    static let menueSchliessen = "Schließen"
    #endif
    #if !os(iOS)
    static let menueWebuntisOeffnen = "WebUntis im Browser öffnen"
    #endif
    #if !os(iOS)
    static let menueWiderrufen = "Widerrufen"
    #endif
    #if !os(iOS)
    static let menueWidgetHinzufuegen = "Widget hinzufügen"
    #endif
    #if !os(iOS)
    static let menueWiederholen = "Wiederholen"
    #endif
    static let mitteilungNachrichtDesTages = "Nachricht des Tages"
    static let mitteilungStandard = "Mitteilung"
    static func naechsteBis(_ zeit: String) -> String {
        "bis \(zeit)"
    }
    static let naechsteDanach = "Danach"
    static let naechsteDann = "Dann"
    static let naechsteJetzt = "Jetzt"
    static func naechsteKeineStundenBis(_ tag: String) -> String {
        "Keine Stunden bis \(tag)"
    }
    static let naechstePause = "Pause"
    static func naechsteRaumStatt(_ raum: String, _ alt: String) -> String {
        "Raum \(raum) statt \(alt)"
    }
    static let naechsteSchluss = "Schluss für heute"
    static func naechsteStundeBeginn(_ nr: String, _ zeit: String) -> String {
        "\(nr). Stunde \(zeit)"
    }
    static func naechsteStundeBis(_ nr: String, _ zeit: String) -> String {
        "\(nr). Stunde, bis \(zeit)"
    }
    static func naechsteTagBeginn(_ tag: String, _ zeit: String) -> String {
        "\(tag) \(zeit)"
    }
    static func naechsteVertretungStatt(_ name: String) -> String {
        "Vertretung statt \(name)"
    }
    static let passwort = "Passwort"
    static let plattformIos = "iPhone oder iPad"
    static let plattformMac = "Mac"
    static let relativGestern = "gestern"
    static let relativHeute = "heute"
    static let relativMorgen = "morgen"
    static func relativWochentagDatum(_ wochentag: String, _ datum: String) -> String {
        "\(wochentag) \(datum)"
    }
    static let rpc6003 = "Zu viele Treffer – bitte genauer suchen."
    static let rpc7004 = "Datum liegt außerhalb des Schuljahres."
    static let rpc8500 = "Schule nicht gefunden – Schulname prüfen."
    static let rpc8504 = "Benutzername oder Passwort falsch."
    static let rpc8507 = "Datum liegt außerhalb des Schuljahres."
    static let rpc8509 = "Keine Berechtigung."
    static let rpc8520 = "Nicht angemeldet (Sitzung abgelaufen)."
    static func sammelStundenplanTitel(_ titel: String, _ datum: String) -> String {
        "Stundenplan – \(titel) (\(datum))"
    }
    #if !os(iOS)
    static let schluesselEintragName = "StundenplanWidget (WebUntis)"
    #endif
    static func schluesselFehlgeschlagenKurz(_ vorgang: String) -> String {
        "Schlüsselbund: \(vorgang) fehlgeschlagen"
    }
    #if !os(iOS)
    static let schluesselHilfeAbgelehnt = "Zugriff abgelehnt. „Jetzt aktualisieren“ wählen und „Immer erlauben“."
    #endif
    #if !os(iOS)
    static let schluesselHilfeGesperrt = "Schlüsselbund entsperren (Programm „Schlüsselbundverwaltung“) und „Jetzt aktualisieren“."
    #endif
    static let schluesselKeinPasswort = "Kein Passwort gespeichert – beim Zugang neu eingeben."
    static let schluesselKeinPasswortKurz = "Kein Passwort im Schlüsselbund"
    #if !os(iOS)
    static func schluesselNichtVerfuegbar(_ hilfe: String, _ fehler: String) -> String {
        "Schlüsselbund nicht verfügbar – \(hilfe) (\(fehler))"
    }
    #endif
    static let schluesselVorgangLesen = "Lesen"
    static let schluesselVorgangSpeichern = "Speichern"
    static let schluesselVorgangZugriff = "Zugriff"
    static let schuleKeineGefunden = "Keine Schule gefunden – anders schreiben oder den Ort versuchen."
    static func schuleTreffer(_ n: Int) -> String {
        "\(n) Treffer"
    }
    #if !os(iOS)
    static let seiteLinks = "links"
    #endif
    #if !os(iOS)
    static let seiteMitte = "mittig"
    #endif
    #if !os(iOS)
    static let seiteRechts = "rechts"
    #endif
    static func setupBereichsfehlerEintrag(_ bereich: String, _ fehler: String) -> String {
        "\(bereich): \(fehler)"
    }
    static let speichern = "Speichern"
    #if !os(macOS)
    static func sperrBisDann(_ zeit: String) -> String {
        "bis \(zeit), dann"
    }
    #endif
    #if !os(macOS)
    static let sperrDann = "dann"
    #endif
    #if !os(macOS)
    static let sperrFehler = "Fehler – in der App öffnen"
    #endif
    #if !os(macOS)
    static let sperrHausuebungenBisMorgen = "Hausübungen bis morgen"
    #endif
    #if !os(macOS)
    static let sperrKeineStunden = "Keine Stunden"
    #endif
    #if !os(macOS)
    static let sperrKreisHausuebungen = "HÜ"
    #endif
    #if !os(macOS)
    static let sperrKreisWoche = "Woche"
    #endif
    #if !os(macOS)
    static func sperrStundenplanAb(_ nr: String) -> String {
        "Stundenplan ab \(nr)."
    }
    #endif
    #if !os(macOS)
    static func sperrStundenplanTagAb(_ tag: String, _ nr: String) -> String {
        "Stundenplan \(tag) ab \(nr)."
    }
    #endif
    #if !os(macOS)
    static func sperrTestTag(_ tag: String) -> String {
        "Test \(tag)"
    }
    #endif
    #if !os(macOS)
    static func sperrUeberfaellig(_ n: Int) -> String {
        "\(n) überfällig"
    }
    #endif
    static let statusAktualisiere = "Aktualisiere …"
    static func statusStand(_ zeit: String) -> String {
        "Stand \(zeit)"
    }
    static func statusStandGestern(_ zeit: String) -> String {
        "Stand gestern \(zeit)"
    }
    static func stundeLehrkraftStatt(_ name: String) -> String {
        "statt \(name)"
    }
    static let stundeMarkeRaumKurz = "Raum"
    static func stundeRaumStatt(_ raum: String) -> String {
        "Raum statt \(raum)"
    }
    static let symbolAbwesenheit = "⚑"
    static let symbolAenderung = "⇄"
    static let symbolEintrag = "☰"
    static let symbolEntfall = "✗"
    static let symbolHausuebung = "☐"
    static let symbolMitteilung = "✉"
    static let symbolNachrichtDesTages = "★"
    static let symbolStandard = "•"
    static let symbolTest = "✎"
    static let tagAenderung = "Änderung"
    static let tagEntfall = "Entfall"
    static let tagPruefung = "Prüfung"
    static let tagRaumaenderung = "Raumänderung"
    static let tagVertretung = "Vertretung"
    static let tagtitelHeute = "Heute"
    static let tagtitelMorgen = "Morgen"
    static func testHaken(_ text: String) -> String {
        "✓ \(text)"
    }
    static func testKindZeile(_ name: String, _ klasse: String, _ zaehlungen: String) -> String {
        "\(name) (\(klasse)): \(zaehlungen)"
    }
    static let testKlasseUnbekannt = "Klasse ?"
    static func testMitteilungenNichtVerfuegbar(_ fehler: String) -> String {
        "Mitteilungen nicht verfügbar – \(fehler)"
    }
    static func testNichtVerfuegbar(_ fehler: String) -> String {
        "nicht verfügbar – \(fehler)"
    }
    static let testVerbindungOk = "Verbindung OK."
    static func testWebuntisVersion(_ version: String) -> String {
        "WebUntis-Version: \(version)"
    }
    static let testWebuntisVersionUnbekannt = "WebUntis-Version: unbekannt"
    #if !os(macOS)
    static func testsDieseWoche(_ n: Int) -> String {
        "\(n) diese Woche"
    }
    #endif
    static func uebersichtEintragDetail(_ tag: String, _ titel: String) -> String {
        "\(tag): \(titel)"
    }
    static func uebersichtFachKlammer(_ fach: String) -> String {
        "(\(fach))"
    }
    static func uebersichtHausuebungDetail(_ tag: String, _ text: String) -> String {
        "bis \(tag): \(text)"
    }
    static func uebersichtHausuebungTitel(_ fach: String) -> String {
        "HÜ \(fach)"
    }
    static let uebersichtKlassenbucheintrag = "Klassenbucheintrag"
    static func uebersichtRaum(_ raum: String) -> String {
        "(Raum \(raum))"
    }
    static func uebersichtRaumStatt(_ raum: String, _ alt: String) -> String {
        "(Raum \(raum) statt \(alt))"
    }
    static func uebersichtStatus(_ status: String) -> String {
        "– \(status)"
    }
    static func uebersichtStundeBereich(_ von: String, _ bis: String) -> String {
        "\(von).–\(bis). Std"
    }
    static func uebersichtStundeEine(_ von: String) -> String {
        "\(von). Std"
    }
    static let uebersichtTestVorgabe = "Test"
    static let uebersichtVerspaetet = "Verspätet"
    static func uebersichtVertretungStatt(_ neu: String, _ alt: String) -> String {
        "(\(neu) statt \(alt))"
    }
    static func uebersichtVonAbsender(_ absender: String) -> String {
        "von \(absender)"
    }
    static func vonBis(_ von: String, _ bis: String) -> String {
        "\(von)–\(bis)"
    }
    static func weitereN(_ n: Int) -> String {
        "+ \(n) weitere"
    }
    static let widgetSammel = "Sammel"
    #if !os(macOS)
    static let widgetartAbwesenheitenInfo = "Abwesenheiten und Verspätungen der letzten 30 Tage, entschuldigte nur 7 Tage lang (einstellbar)."
    #endif
    #if !os(macOS)
    static let widgetartHausuebungenInfo = "Offene Hausübungen nach Fälligkeit, danach erledigte."
    #endif
    #if !os(macOS)
    static let widgetartKlassenbuchInfo = "Klassenbucheinträge der letzten 30 Tage."
    #endif
    #if !os(macOS)
    static let widgetartMitteilungenInfo = "Nachrichten des Tages und Mitteilungen – ungelesene immer, gelesene 14 Tage lang (einstellbar)."
    #endif
    static let widgetartNaechsteStundeInfo = "Was jetzt ist und was als Nächstes kommt: Stunde, Pause, dann."
    #if !os(macOS)
    static let widgetartSammelInfo = "Mehrere Bereiche an einem Platz, als Liste – du wählst, welche."
    #endif
    #if !os(macOS)
    static let widgetartStundenplanInfo = "Heutiger Schultag – nach der letzten Stunde der nächste."
    #endif
    #if !os(macOS)
    static let widgetartTestsInfo = "Tests und Schularbeiten der nächsten sechs Wochen."
    #endif
    #if !os(macOS)
    static let widgetartUebersichtInfo = "Das Wichtigste: Nachrichten, Änderungen, Tests, fällige Hausübungen, Klassenbucheinträge, Abwesenheiten."
    #endif
    static let wochentage = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
    static let wochentageKurz = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
    static func zaehlAbwesenheiten(_ n: Int) -> String {
        n == 1 ? "\(n) Abwesenheit" : "\(n) Abwesenheiten"
    }
    static func zaehlHausuebungen(_ n: Int) -> String {
        n == 1 ? "\(n) Hausübung" : "\(n) Hausübungen"
    }
    static func zaehlKlassenbucheintraege(_ n: Int) -> String {
        n == 1 ? "\(n) Klassenbucheintrag" : "\(n) Klassenbucheinträge"
    }
    static func zaehlMitteilungen(_ n: Int) -> String {
        n == 1 ? "\(n) Mitteilung/Nachricht" : "\(n) Mitteilungen/Nachrichten"
    }
    static func zaehlStunden(_ n: Int) -> String {
        n == 1 ? "\(n) Stunde" : "\(n) Stunden"
    }
    static func zaehlTests(_ n: Int) -> String {
        n == 1 ? "\(n) Test" : "\(n) Tests"
    }
    #if !os(macOS)
    static func zugangBezeichnung(_ benutzer: String, _ schule: String) -> String {
        "\(benutzer) @ \(schule)"
    }
    #endif
    static let zugangKeineDaten = "noch keine Daten"
}
