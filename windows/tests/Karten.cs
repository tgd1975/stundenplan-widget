// Karten: die echten Widgets im Widget-Board (GU-4) ohne Zeichnen und ohne Board – Arten und Größen, Zustand, Vorlagen und Daten,
// der Dienst mit einem Ersatz für das Zeichnen und für das Board. Daten: fiktive aus tools/mock_untis.py (Elternkonto, zwei Kinder).
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using StundenplanWidget;

partial class T
{
    /// Ein Ersatz für das Zeichnen: ein kleines „Bild“, das sich nach dem Thema unterscheidet.
    class KartenZeichnerErsatz : IKartenZeichner
    {
        public int Aufrufe;
        public bool Gleich;   // beide Themen gleich
        public byte[] Zeichne(Board board, WidgetDef def, KartenZustand z, bool systemHell, DateTime jetzt)
        {
            Aufrufe++;
            return new byte[] { 137, 80, 78, 71, (byte)(Gleich || systemHell ? 1 : 2) };
        }
    }

    /// Ein Ersatz für das Board: merkt sich, was gesendet wurde.
    class KartenSenkeErsatz : IKartenSenke
    {
        public readonly List<string[]> Gesendet = new List<string[]>();
        public void Sende(string widgetId, string vorlage, string daten, string zustand) { Gesendet.Add(new[] { widgetId, vorlage, daten, zustand }); }
        public string[] Letzte { get { return Gesendet[Gesendet.Count - 1]; } }
    }

    /// Ein Montag mit Entfall, Vertretung, Raumänderung und Prüfung im Mock (bilder=1), 9:50 Uhr: die dritte Stunde beginnt – wie in den Bildern.
    static readonly DateTime KartenZeit = new DateTime(2026, 11, 9, 9, 50, 0);

    static readonly string KartenPasswort = "Karten-Geheim-9x!";

    static Board KartenBoard(string design = "standard")
    {
        MockConfig("reset=1");
        MockConfig("bilder=1&ueberfaellig=1&heute=20261109");
        AccountData data = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", KartenZeit.Date);
        MockConfig("reset=1");
        data.FetchedAt = new DateTime(2026, 11, 9, 9, 50, 0);
        var cfg = new Config();
        var a = new Account(); a.Id = "a1"; a.Server = "bilder.example"; a.School = "gym-musterstadt"; a.User = "eltern"; a.Password = KartenPasswort;
        cfg.Accounts.Add(a);
        cfg.Design = design;
        var board = new Board(cfg);
        board.States[a.Id] = data;
        return board;
    }

    static KartenDienst KartenDienstFuer(Board board, KartenSenkeErsatz senke, KartenZeichnerErsatz zeichner, Func<DateTime> uhr, Action einstellungen)
    {
        return new KartenDienst(board, zeichner, senke, uhr, einstellungen);
    }

    static void KartenArtenUndMasse()
    {
        Check("Karten: neun Arten", Karten.Arten.Length == 9, Karten.Arten.Length.ToString());
        var kinds = new HashSet<string>();
        var ids = new HashSet<string>();
        foreach (var a in Karten.Arten) { kinds.Add(a.Kind); ids.Add(a.Id); }
        Check("Karten: jede Art des Schreibtischs genau einmal", kinds.Count == 9 && ids.Count == 9 && kinds.SetEquals(Config.Kinds), string.Join(",", kinds));
        // SBE-5: nur diese vier bieten „klein“ an und können deshalb auf den Sperrbildschirm
        var sperr = new List<string>();
        foreach (var a in Karten.Arten) if (a.Sperrbildschirm) sperr.Add(a.Kind);
        sperr.Sort();
        Check("Karten: Sperrbildschirm nur Nächste Stunde, Stundenplan, Tests, Hausübungen", string.Join(",", sperr) == "exams,homework,next,timetable", string.Join(",", sperr));
        foreach (string heikel in new[] { "classreg", "absences", "messages", "overview", "all" })
        {
            KartenArt art = null;
            foreach (var a in Karten.Arten) if (a.Kind == heikel) art = a;
            Check("Karten: " + heikel + " ohne „klein“ (SBE-5)", art != null && Array.IndexOf(art.Groessen, Karten.Klein) < 0 && Array.IndexOf(art.Groessen, Karten.Mittel) >= 0 && Array.IndexOf(art.Groessen, Karten.Gross) >= 0, "");
        }
        KartenArt next = Karten.Art("NaechsteStunde");
        Check("Karten: Nächste Stunde klein und mittel, kein groß", next.Groessen.Length == 2 && Array.IndexOf(next.Groessen, Karten.Gross) < 0, string.Join(",", next.Groessen));
        Check("Karten: Namen und Beschreibungen aus Texte", Karten.Art("Tests").Name == Texte.BereichTests && Karten.Art("Sammel").Name == Texte.WidgetSammel && Karten.Art("Uebersicht").Info == Texte.WidgetartUebersichtInfo, "");
        foreach (var a in Karten.Arten) Check("Karten: " + a.Id + " hat eine Beschreibung", a.Info.Length > 10 || a.Kind == "next", a.Info);
        Check("Karten: unbekannte Art", Karten.Art("Unsinn") == null, "");
        Check("Karten: Größe aus dem Board", Karten.Groesse("Small") == "small" && Karten.Groesse("LARGE") == "large" && Karten.Groesse("Medium") == "medium" && Karten.Groesse(null) == "medium" && Karten.Groesse("x") == "medium", "");

        // Maße (eine Tabelle, KartenMasse): mittel ist belegt (Auswahlbild 300 × 304), klein und groß sind abgeleitet
        Check("Karten: mittel 300 × 304", KartenMasse.KarteBreite("medium") == 300 && KartenMasse.KarteHoehe("medium") == 304, "");
        Check("Karten: klein kleiner, groß höher als mittel", KartenMasse.KarteBreite("small") < 300 && KartenMasse.KarteHoehe("small") < 304 && KartenMasse.KarteHoehe("large") > 2 * 300, "");
        Check("Karten: Fläche mittel 268 × 200 (Rand, Kopf, Knöpfe)", KartenMasse.Breite("medium") == 268 && KartenMasse.Hoehe("medium") == 304 - 48 - 16 - 40, KartenMasse.Breite("medium") + "x" + KartenMasse.Hoehe("medium"));
        Check("Karten: klein ohne Zeile für Knöpfe", KartenMasse.Hoehe("small") == KartenMasse.KarteHoehe("small") - 48 - 16, "");
        Check("Karten: Schrift klein 70 %, mittel und groß 80 %", KartenMasse.Schrift("small") == 70 && KartenMasse.Schrift("medium") == 80 && KartenMasse.Schrift("large") == 80, "");
        Check("Karten: doppelte Dichte", KartenMasse.Dichte == 2, "");
        foreach (string g in new[] { "small", "medium", "large" })
            Check("Karten: Fläche " + g + " nutzbar", KartenMasse.Breite(g) >= 100 && KartenMasse.Hoehe(g) >= 70, KartenMasse.Breite(g) + "x" + KartenMasse.Hoehe(g));
    }

    static void KartenZustandRegeln()
    {
        var z = KartenZustand.Neu("w1", "Sammel", "medium");
        Check("Zustand: Sammel ist neu kompakt wie am Schreibtisch", z.Compact && z.Kind == "all", "");
        Check("Zustand: Stundenplan ist neu nicht kompakt eingestellt", !KartenZustand.Neu("w2", "Stundenplan", "large").Compact, "");
        z.ChildKey = "a1:1234"; z.KidIndex = 1; z.Overdue = true; z.HideExcused = 3; z.HideRead = 0; z.Sections = new List<string> { "timetable", "exams" };
        string text = z.Speichern();
        var z2 = KartenZustand.Neu("w1", "Sammel", "medium");
        z2.Laden(text);
        Check("Zustand: Speichern und Laden", z2.ChildKey == "a1:1234" && z2.KidIndex == 1 && z2.Overdue && z2.HideExcused == 3 && z2.HideRead == 0 && z2.Compact
              && string.Join(",", z2.Sections.ToArray()) == "timetable,exams", text);
        // Der Text kommt vom Board und damit von außen: Fehlerhaftes bleibt bei der Vorgabe
        var z3 = KartenZustand.Neu("w3", "Tests", "small");
        z3.Laden("v=2;child=a1:1");
        Check("Zustand: andere Fassung wird nicht gelesen", z3.ChildKey == "", "");
        z3.Laden("v=1;child=a b;kid=x;excused=99;sections=unsinn");
        Check("Zustand: ungültige Werte ändern nichts", z3.ChildKey == "" && z3.KidIndex == 0 && z3.HideExcused == Views.HideExcusedDays && z3.Sections.Count == 0, "");
        z3.Laden("v=1;child=a1:../../x");
        Check("Zustand: ein Schlüssel mit Pfad wird abgelehnt", z3.ChildKey == "", "");
        z3.Laden(new string('x', 5000));
        z3.Laden(null);
        z3.Laden("");
        Check("Zustand: zu langer, leerer und fehlender Text", z3.ChildKey == "", "");
        Check("Zustand: der Text enthält kein Passwort, keinen Server, keine Sitzung", !text.Contains("geheim") && !text.Contains("http") && !text.ToLowerInvariant().Contains("password") && !text.Contains("JSESSIONID"), text);
        Check("Zustand: Schlüssel prüfen", Karten.KindKeyOk("a1:1234") && Karten.KindKeyOk("") && !Karten.KindKeyOk("a;b") && !Karten.KindKeyOk("a=b") && !Karten.KindKeyOk(new string('a', 81)) && !Karten.KindKeyOk(null), "");

        // Das Widget für den Painter
        var def = KartenZustand.Neu("w4", "Stundenplan", "medium").ZuWidget("medium");
        Check("Zustand: Stundenplan mittel kompakt", def.Compact && def.Width == (int)Math.Round(268 * 100.0 / 80) && def.Height == (int)Math.Round(200 * 100.0 / 80), def.Width + "x" + def.Height);   // 335 × 250 in Standardmaßen, bei 80 % 268 × 200 auf der Karte
        Check("Zustand: Stundenplan groß mit Hinweisen", !KartenZustand.Neu("w4", "Stundenplan", "large").ZuWidget("large").Compact, "");
        Check("Zustand: Stundenplan klein kompakt, Schrift 70 %: Maße größer gerechnet", KartenZustand.Neu("w4", "Stundenplan", "small").ZuWidget("small").Compact
              && KartenZustand.Neu("w4", "Stundenplan", "small").ZuWidget("small").Width == (int)Math.Round(KartenMasse.Breite("small") * 100.0 / 70), "");
        Check("Zustand: Hausübungen bleiben nicht kompakt", !KartenZustand.Neu("w5", "Hausuebungen", "medium").ZuWidget("medium").Compact, "");
        var eigen = KartenZustand.Neu("w6", "Stundenplan", "large"); eigen.Compact = true;
        Check("Zustand: eigene Wahl „Kompakt“ gilt auch in groß", eigen.ZuWidget("large").Compact, "");
    }

    static void KartenDienstRegeln()
    {
        var board = KartenBoard();
        var senke = new KartenSenkeErsatz();
        var zeichner = new KartenZeichnerErsatz();
        DateTime jetzt = KartenZeit;
        int einstellungen = 0;
        var dienst = KartenDienstFuer(board, senke, zeichner, () => jetzt, () => einstellungen++);

        Check("Dienst: unbekannte Art wird nicht angenommen", dienst.Anlegen("x", "Unsinn", "small", null) == null && dienst.Anzahl == 0 && senke.Gesendet.Count == 0, "");
        Check("Dienst: ohne Kennung wird nichts angelegt", dienst.Anlegen("", "Tests", "small", null) == null, "");

        var z = dienst.Anlegen("w1", "NaechsteStunde", "small", null);
        Check("Dienst: anlegen sendet eine Karte", z != null && senke.Gesendet.Count == 1 && senke.Letzte[0] == "w1" && dienst.Anzahl == 1 && dienst.HatArt("next") && !dienst.HatArt("exams"), senke.Gesendet.Count.ToString());
        Check("Dienst: Karte hell und dunkel gezeichnet", zeichner.Aufrufe == 2, zeichner.Aufrufe.ToString());
        var vorlage = Json.Obj(Json.Parse(senke.Letzte[1]));
        var daten = Json.Obj(Json.Parse(senke.Letzte[2]));
        Check("Dienst: Vorlage ist eine Adaptive Card", Json.Str(vorlage, "type") == "AdaptiveCard" && Json.Str(vorlage, "version") == "1.5", "");
        Check("Dienst: zwei Bilder als data:-PNG", Json.Str(daten, "bildHell").StartsWith("data:image/png;base64,") && Json.Str(daten, "bildDunkel").StartsWith("data:image/png;base64,") && !(bool)Json.Get(daten, "gleich"), "");
        Check("Dienst: Text für die Sprachausgabe", Json.Str(daten, "alt").Length > 10 && Json.Str(daten, "alt").Contains("Jetzt"), Json.Str(daten, "alt"));
        Check("Dienst: tippen öffnet WebUntis über https", Json.Str(daten, "url").StartsWith("https://bilder.example/WebUntis/"), Json.Str(daten, "url"));
        Check("Dienst: mit Zugang kein „einrichten“, mit zwei Kindern wechselbar", !(bool)Json.Get(daten, "einrichten") && (bool)Json.Get(daten, "wechsel"), "");
        Check("Dienst: Knopf zu den Einstellungen mit dem Text der App", Json.Str(daten, "einstellungen") == Texte.MenueEinstellungen, "");
        Check("Dienst: weder Daten noch Zustand verraten das Passwort (SI-1, SI-3)", !senke.Letzte[1].Contains(KartenPasswort) && !senke.Letzte[2].Contains(KartenPasswort) && !senke.Letzte[3].Contains(KartenPasswort), "");
        Check("Dienst: Zustand für das Board ist der gespeicherte", senke.Letzte[3] == z.Speichern(), senke.Letzte[3]);

        // nichts geändert: nichts senden
        int vorher = senke.Gesendet.Count;
        dienst.Aktualisiere();
        Check("Dienst: unverändert wird nichts gesendet", senke.Gesendet.Count == vorher, "");

        // die Uhr läuft: um 10:40 ist Pause (der Text ändert sich) – die Karte wird neu gesendet, ohne Abruf
        jetzt = new DateTime(2026, 11, 9, 10, 40, 0);
        dienst.Aktualisiere();
        Check("Dienst: Stundenwechsel aus dem Speicher ohne Abruf", senke.Gesendet.Count == vorher + 1, senke.Gesendet.Count + " / " + vorher);
        var alt = Json.Str(Json.Obj(Json.Parse(senke.Letzte[2])), "alt");
        Check("Dienst: nach dem Wechsel steht die Pause im Text", alt.Contains("Pause"), alt);
        jetzt = KartenZeit;

        // Kinder wechseln
        var wahl = dienst.Anlegen("w2", "Stundenplan", "medium", null);
        string vorKind = senke.Letzte[2];
        dienst.Aktion("w2", "kind+", null);
        Check("Dienst: nächstes Kind", wahl.KidIndex == 1 && senke.Letzte[2] != vorKind, wahl.KidIndex.ToString());
        dienst.Aktion("w2", "kind-", null);
        dienst.Aktion("w2", "kind-", null);
        Check("Dienst: vorheriges Kind, rund herum", wahl.KidIndex == 1, wahl.KidIndex.ToString());

        // Knopf „Einstellungen“ und Aktionen, die es nicht gibt
        int n = senke.Gesendet.Count;
        dienst.Aktion("w2", "einstellungen", null);
        dienst.Aktion("w2", "gibtsnicht", null);
        dienst.Aktion("unbekannt", "kind+", null);
        Check("Dienst: Knopf öffnet das Einstellungsfenster, Unbekanntes ändert nichts", einstellungen == 1 && senke.Gesendet.Count == n, einstellungen + " / " + senke.Gesendet.Count);

        // Widget anpassen
        dienst.Anpassen("unbekannt");
        dienst.Anpassen("w2");
        var anpass = Json.Obj(Json.Parse(senke.Letzte[2]));
        var anVorlage = senke.Letzte[1];
        Check("Anpassen: eigene Vorlage mit Kind und „Fertig“", anVorlage == Karten.AnpassenVorlage && Json.Str(anpass, "fertig") == Texte.EinstFertig && Json.Str(anpass, "kindTitel") == Texte.EinstKind, "");
        Check("Anpassen: Kinder und „Alle Kinder“ zur Wahl", Json.Arr(Json.Get(anpass, "kinder")).Count == 3 && (bool)Json.Get(anpass, "zeigeKind"), "");
        Check("Anpassen: Stundenplan zeigt Kompakt, sonst keine Optionen", (bool)Json.Get(anpass, "zeigeCompact") && !(bool)Json.Get(anpass, "zeigeOverdue") && !(bool)Json.Get(anpass, "zeigeExcused") && !(bool)Json.Get(anpass, "zeigeRead") && !(bool)Json.Get(anpass, "zeigeBereiche"), "");
        Check("Anpassen: Zugänge, Passwort und Server gibt es dort nicht", !senke.Letzte[1].ToLowerInvariant().Contains("passwort") && !senke.Letzte[2].Contains(KartenPasswort) && !senke.Letzte[2].Contains("bilder.example"), "");
        dienst.Aktion("w2", "fertig", "{\"kind\":\"a1:1235\",\"compact\":\"1\"}");
        Check("Anpassen: „Fertig“ übernimmt das Kind und kehrt zur Karte zurück", wahl.ChildKey == "a1:1235" && wahl.Compact && !wahl.Anpassen && senke.Letzte[1] == Karten.Vorlage, wahl.ChildKey);
        Check("Anpassen: der Zustand merkt sich die Wahl für den Neustart", senke.Letzte[3].Contains("child=a1:1235"), senke.Letzte[3]);

        // neu anlegen mit aufbewahrtem Zustand (Neustart des Programms)
        var dienst2 = KartenDienstFuer(board, senke, zeichner, () => jetzt, null);
        var wieder = dienst2.Anlegen("w2", "Stundenplan", "large", senke.Letzte[3]);
        Check("Dienst: nach dem Neustart wieder mit der Wahl, in der neuen Größe", wieder.ChildKey == "a1:1235" && wieder.Groesse == "large", wieder.Groesse);
        dienst2.Aktion("w2", "einstellungen", null);   // ohne Rückruf kein Absturz
        dienst2.Aktion("w2", "einstellungen", null);

        dienst.Entfernen("w1"); dienst.Entfernen("w2"); dienst.Entfernen("gibtsnicht");
        Check("Dienst: entfernen", dienst.Anzahl == 0 && !dienst.HatArt("next") && dienst.Zustand("w1") == null, "");

        // Hell und Dunkel fest gewählt: ein Bild für beide Themen
        board.Cfg.Theme = "dark";
        var fest = new KartenSenkeErsatz();
        var d3 = KartenDienstFuer(board, fest, zeichner, () => jetzt, null);
        int aufrufe = zeichner.Aufrufe;
        d3.Anlegen("w3", "Tests", "medium", null);
        var daten3 = Json.Obj(Json.Parse(fest.Letzte[2]));
        Check("Dienst: Dunkel fest gewählt: ein Bild für beide Themen", (bool)Json.Get(daten3, "gleich") && Json.Str(daten3, "bildDunkel") == "" && zeichner.Aufrufe == aufrufe + 1, "");
        board.Cfg.Theme = "auto";

        // gleiche Bilder in „auto“ (zum Beispiel Goth): auch dann nur eines in der Karte
        zeichner.Gleich = true;
        var d4 = KartenDienstFuer(board, fest, zeichner, () => jetzt, null);
        d4.Anlegen("w4", "Tests", "medium", null);
        Check("Dienst: gleiche Bilder werden einmal gesendet", (bool)Json.Get(Json.Obj(Json.Parse(fest.Letzte[2])), "gleich"), "");
    }

    static void KartenOhneZugangUndDaten()
    {
        var senke = new KartenSenkeErsatz();
        var board = new Board(new Config());
        var dienst = KartenDienstFuer(board, senke, new KartenZeichnerErsatz(), () => KartenZeit, null);
        dienst.Anlegen("w1", "Stundenplan", "medium", null);
        var daten = Json.Obj(Json.Parse(senke.Letzte[2]));
        Check("Ohne Zugang: die Karte sagt „Zugang einrichten“ und öffnet die Einstellungen", (bool)Json.Get(daten, "einrichten") && Json.Str(daten, "alt").Contains(Texte.EinstZugangEinrichten), Json.Str(daten, "alt"));
        Check("Ohne Zugang: eigener Text der Karte", Json.Str(daten, "alt").Contains(Texte.KarteNichtEingerichtet), Json.Str(daten, "alt"));
        Check("Ohne Zugang: kein Hinweis auf einen Rechtsklick", !Json.Str(daten, "alt").Contains("Rechtsklick"), Json.Str(daten, "alt"));
        Check("Ohne Zugang: tippen führt nicht ins Netz, sondern zu den Einstellungen", senke.Letzte[1].Contains("\"verb\":\"einstellungen\"") && Json.Str(daten, "url").StartsWith("https://"), Json.Str(daten, "url"));
        Check("Ohne Zugang: keine Kinder zum Wechseln", !(bool)Json.Get(daten, "wechsel"), "");

        // ein Zugang ohne Daten: Fehler und Hinweis stehen wie am Schreibtisch
        var cfg = new Config();
        var a = new Account(); a.Id = "a2"; a.Server = "x.example"; a.School = "s"; a.User = "u"; a.Password = "p";
        cfg.Accounts.Add(a);
        var leer = new Board(cfg);
        var s2 = new KartenSenkeErsatz();
        KartenDienstFuer(leer, s2, new KartenZeichnerErsatz(), () => KartenZeit, null).Anlegen("w2", "Tests", "small", null);
        Check("Ohne Daten: „Noch keine Daten“", Json.Str(Json.Obj(Json.Parse(s2.Letzte[2])), "alt").Contains(Texte.LeerKeineDaten), Json.Str(Json.Obj(Json.Parse(s2.Letzte[2])), "alt"));
        Check("Adresse: ohne Kinder die Seite von WebUntis, immer https", KartenDienst.Adresse(new List<Kid>()).StartsWith("https://"), "");
        var kaputt = new Kid(); kaputt.Acc = new Account(); kaputt.Acc.Server = "http://unsicher.example"; kaputt.Acc.School = "s"; kaputt.Acc.User = "u";
        Check("Adresse: ein Zugang mit http:// führt nicht zu http (SI-5)", KartenDienst.Adresse(new List<Kid> { kaputt }).StartsWith("https://") && !KartenDienst.Adresse(new List<Kid> { kaputt }).Contains("unsicher"), KartenDienst.Adresse(new List<Kid> { kaputt }));
    }

    /// Die kleine Karte steht auch am Sperrbildschirm (SBE-5), wo sie jeder sieht, der das Gerät in die Hand nimmt: Fehler nur als kurzer Satz
    /// ohne Einzelheiten, bei mehreren Kindern immer der Vorname, der Stand erst ab dem Vortag (wie Lock.swift am iPhone, GU-5).
    static void KartenKleinSperrbildschirm()
    {
        var board = KartenBoard();
        // ein zweiter Zugang mit einem Fehler, dessen Text Benutzername und Einzelheiten enthält, und ein Bereichsfehler beim ersten
        var zweit = new Account(); zweit.Id = "a2"; zweit.Server = "zwei.example"; zweit.School = "s"; zweit.User = "zweitkonto-benutzer"; zweit.Password = "p";
        board.Cfg.Accounts.Add(zweit);
        var dz = new AccountData(); dz.FetchedAt = KartenZeit; dz.Error = "Anmeldung gescheitert: HTTP 401 Einzelheit-vom-Server";
        board.States[zweit.Id] = dz;
        board.States["a1"].Children[0].Errors["timetable"] = "Server antwortet 500 Bereichs-Einzelheit";
        board.States["a1"].Children[0].Errors["exams"] = "Server antwortet 500 Bereichs-Einzelheit";
        board.States["a1"].Children[0].Errors["homework"] = "Server antwortet 500 Bereichs-Einzelheit";
        Func<string, string, Shown> bauen = delegate (string artId, string groesse)
        {
            var z = KartenZustand.Neu("w", artId, groesse);
            var def = z.ZuWidget(groesse);
            var shown = Present.Build(board, def, 0, KartenZeit, board.ThemeFor(Present.ShownKids(board, def, 0), KartenZeit));
            Karten.Reduziere(shown, def, groesse);
            return shown;
        };
        foreach (string art in new[] { "NaechsteStunde", "Stundenplan", "Tests", "Hausuebungen" })
        {
            var k = bauen(art, "small");
            string alles = Karten.AltText(k);
            bool ohneEinzelheiten = !alles.Contains("zweitkonto-benutzer") && !alles.Contains("Einzelheit") && !alles.Contains("HTTP") && !alles.Contains("500") && !alles.Contains("⚠");
            Check("Karte klein " + art + ": Fehler nur als kurzer Satz ohne Benutzername und Einzelheiten", k.Errors.Count == 1 && k.Errors[0] == Texte.SperrFehler && ohneEinzelheiten
                  && !k.Blocks.Exists(b => b.Error.Length > 0), string.Join("|", k.Errors.ToArray()));
            Check("Karte klein " + art + ": Fehlersatz im Text für die Sprachausgabe", alles.Contains(Texte.SperrFehler), "");
        }
#if !NUR_KERN   // zeichnet (System.Drawing): im Kern-Lauf ohne Windows entfällt es
        // Bilder der kleinen Karte mit Fehler und zwei Kindern (hell und dunkel) für die Durchsicht: Artefakt „windows-karten-klein“ des Ablaufs Windows-Paket
        string bilderDir = Environment.GetEnvironmentVariable("STUNDENPLAN_KLEINBILDER");
        if (!string.IsNullOrEmpty(bilderDir)) System.IO.Directory.CreateDirectory(bilderDir);
        Action<string, string, string> kleinBild = delegate (string artId, string zusatz, string beschreibung)
        {
            foreach (bool dunkel in new[] { false, true })
            {
                byte[] png = KartenPng(board, Karten.Art(artId), Karten.Klein, dunkel, KartenZeit);
                Check("Bild Karte klein " + artId + " " + beschreibung + ", " + (dunkel ? "dunkel" : "hell") + ": gezeichnet", png.Length > 1000, png.Length + " Byte");
                if (!string.IsNullOrEmpty(bilderDir))
                    System.IO.File.WriteAllBytes(System.IO.Path.Combine(bilderDir, "windows-karte-klein-" + artId.ToLowerInvariant() + "-" + zusatz + "-" + (dunkel ? "dunkel" : "hell") + ".png"), png);
            }
        };
        foreach (string art in new[] { "NaechsteStunde", "Stundenplan", "Tests", "Hausuebungen" })
        {
            kleinBild(art, "fehler", "mit Fehler und zwei Kindern");
            // zuerst der Inhalt, dann die Fehlerzeile (wie am iPhone, Lock.swift): bei „Nächste Stunde“ haben Jetzt und Dann Vorrang, sonst ein Eintrag
            // (kleinBild zeichnet zuletzt das dunkle Bild; Gezeigt und Fehlen sind in beiden gleich)
            if (art == "NaechsteStunde")
                Check("Bild Karte klein NaechsteStunde mit Fehler und zwei Kindern: zeigt Jetzt und Dann, die Fehlerzeile erst danach (sie entfällt, wenn der Platz fehlt)", KartenGezeigt == 2 && KartenFehlen == 0, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen, Fehlerzeile weg: " + KartenFehlerWeg);
            else
                Check("Bild Karte klein " + art + " mit Fehler und zwei Kindern: mindestens ein Eintrag vor der Fehlerzeile", KartenGezeigt >= 1, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen, Fehlerzeile weg: " + KartenFehlerWeg);
        }
        // Reicht die Höhe nicht für Jetzt und Dann samt Fehlerzeile, hat der Inhalt Vorrang: die Fehlerzeile bleibt weg (die Karte steht am Sperrbildschirm)
        {
            var z = KartenZustand.Neu("w", "NaechsteStunde", "small");
            var def = z.ZuWidget("small");
            def.Height = def.Height / 2;
            var bild = new KartenBild();
            byte[] png = bild.Zeichne(board, def, z, true, KartenZeit);
            Check("Bild Karte klein NaechsteStunde mit Fehler bei zu wenig Höhe: die Fehlerzeile bleibt weg, der Inhalt hat Vorrang", png.Length > 1000 && bild.FehlerWeg, bild.Gezeigt + " gezeigt, " + bild.Fehlen + " fehlen, Fehlerzeile weg: " + bild.FehlerWeg);
        }
#endif
        var mittel = bauen("Tests", "medium");
        Check("Karte mittel: Fehler weiter mit Einzelheiten (nur klein ist knapp)", mittel.Errors.Exists(e => e.Contains("zweitkonto-benutzer")) || Karten.AltText(mittel).Contains("Einzelheit"), string.Join("|", mittel.Errors.ToArray()));
        // ohne Fehler kein Satz
        board.States["a2"].Error = ""; foreach (var k in board.States["a1"].Children) k.Errors.Clear();
        Check("Karte klein: ohne Fehler kein Fehlersatz", bauen("Tests", "small").Errors.Count == 0, "");

        // Bei mehreren Kindern immer der Vorname (SBE-6), nie der ganze Name
        var zwei = bauen("NaechsteStunde", "small");
        Check("Karte klein: Nächste Stunde zeigt bei mehreren Kindern den Vornamen", zwei.ShowKid && zwei.KidName.Length > 0 && zwei.KidName == Views.FirstName(zwei.KidName) && !zwei.KidName.Contains(" "), zwei.KidName);
        foreach (string art in new[] { "Tests", "Hausuebungen" })
        {
            var k = bauen(art, "small");
            Check("Karte klein: " + art + " zeigt bei mehreren Kindern den Vornamen", k.ShowKid && k.KidName == Views.FirstName(k.KidName) && !k.KidName.Contains(" "), k.KidName);
        }
        var plan = bauen("Stundenplan", "small");
        Check("Karte klein: Stundenplan zeigt bei mehreren Kindern den Vornamen statt des Datums", !plan.ShowKid && plan.Right.Length > 0 && !plan.Right.Contains(" ") && plan.Title.Length > 0, plan.Right);
        var mittelKind = bauen("NaechsteStunde", "medium");
        Check("Karte mittel: der ganze Name bleibt", mittelKind.KidName.Contains(" "), mittelKind.KidName);

        // Der Stand erst ab dem Vortag, mit denselben Texten wie am iPhone („Stand gestern 16:30“, früher „Stand 07.11. 16:30“)
        Check("Stand klein: heute fällt weg", bauen("NaechsteStunde", "small").Status == "", bauen("NaechsteStunde", "small").Status);
        board.States["a1"].FetchedAt = new DateTime(2026, 11, 8, 16, 30, 0); board.States["a2"].FetchedAt = KartenZeit;
        Check("Stand klein: von gestern „Stand gestern 16:30“", bauen("NaechsteStunde", "small").Status == Texte.StatusStandGestern("16:30"), bauen("NaechsteStunde", "small").Status);
#if !NUR_KERN
        kleinBild("NaechsteStunde", "stand-gestern", "mit Stand von gestern");
#endif
        board.States["a1"].FetchedAt = new DateTime(2026, 11, 6, 8, 5, 0);
        Check("Stand klein: früher mit Datum und Zeit", bauen("Tests", "small").Status == Texte.StatusStand("06.11. 08:05"), bauen("Tests", "small").Status);
        Check("Stand klein: der älteste Abruf zählt, der Stand steht auch in Stundenplan und Hausübungen", bauen("Stundenplan", "small").Status.Length > 0 && bauen("Hausuebungen", "small").Status.Length > 0, "");
        Check("Stand mittel: wie bisher immer", bauen("NaechsteStunde", "medium").Status == Texte.StatusStand("06.11. 08:05"), bauen("NaechsteStunde", "medium").Status);
    }

    static void KartenInhalt()
    {
        var board = KartenBoard();
        DateTime jetzt = KartenZeit;
        Func<string, string, Shown> bauen = delegate (string artId, string groesse)
        {
            var z = KartenZustand.Neu("w", artId, groesse);
            var def = z.ZuWidget(groesse);
            var shown = Present.Build(board, def, 0, jetzt, board.ThemeFor(Present.ShownKids(board, def, 0), jetzt));
            Karten.Reduziere(shown, def, groesse);
            return shown;
        };
        var klein = bauen("NaechsteStunde", "small");
        var mittel = bauen("NaechsteStunde", "medium");
        Check("Inhalt: Nächste Stunde klein zeigt Jetzt und Dann", klein.Blocks[0].Next.Count == 2 && mittel.Blocks[0].Next.Count > 2, klein.Blocks[0].Next.Count + " / " + mittel.Blocks[0].Next.Count);
        Check("Inhalt: Nächste Stunde klein beginnt mit Jetzt", klein.Blocks[0].Next[0].IsNow, "");

        var plan = bauen("Stundenplan", "small").Blocks[0];
        var planGross = bauen("Stundenplan", "large").Blocks[0];
        Check("Inhalt: Stundenplan klein beginnt bei der laufenden Stunde", plan.Lessons.Count < planGross.Lessons.Count && plan.Lessons[0].IsNow, plan.Lessons.Count + " / " + planGross.Lessons.Count);
        Check("Inhalt: Stundenplan groß mit Hinweisen, mittel ohne", HatHinweis(planGross.Lessons) && !HatHinweis(bauen("Stundenplan", "medium").Blocks[0].Lessons), "");

        Func<string, string, bool> stoff = delegate (string art, string g)
        {
            foreach (var e in bauen(art, g).Blocks[0].Entries) if (e.Detail.Length > 0) return true;
            return false;
        };
        // Tests: in klein und mittel steht die Art („Schularbeit“) in der zweiten Zeile, Stoff und Räume nur in groß
        var testsMittel = bauen("Tests", "medium").Blocks[0].Entries;
        var testsGross = bauen("Tests", "large").Blocks[0].Entries;
        bool artNurInMittel = testsMittel.Count > 0 && testsMittel.Count == testsGross.Count, stoffInGross = false;
        for (int i = 0; artNurInMittel && i < testsMittel.Count; i++)
        {
            artNurInMittel = testsMittel[i].Detail.Length > 0 && testsGross[i].Detail.StartsWith(testsMittel[i].Detail, StringComparison.Ordinal);
            if (testsGross[i].Detail.Length > testsMittel[i].Detail.Length) stoffInGross = true;
        }
        Check("Inhalt: Tests mittel zeigen die Art, Stoff nur in groß", artNurInMittel && stoffInGross, testsMittel.Count + " Einträge");
        Check("Inhalt: Hausübungen mit Text nur in groß", stoff("Hausuebungen", "large") && !stoff("Hausuebungen", "medium") && !stoff("Hausuebungen", "small"), "");

        // klein: kein Kopf mit Titel und Datum (steht im Rahmen von Windows), kein Stand, kein Wechsel; der Stundenplan behält „Heute“/„Morgen“
        var nextKlein = bauen("NaechsteStunde", "small");
        var testsKopf = bauen("Tests", "small");
        var planKopf = bauen("Stundenplan", "small");
        Check("Inhalt: kleine Karte ohne Titel, Datum, Stand und Wechsel", nextKlein.Title == "" && nextKlein.Right == "" && nextKlein.Status == "" && !nextKlein.Switchable
              && testsKopf.Title == "" && testsKopf.Ornament == "" && mittel.Status.Length > 0, nextKlein.Title + "|" + nextKlein.Status);
        // keine doppelte Überschrift und keine Pfeile im Bild (den Namen zeigt der Rahmen von Windows, die Pfeile sind Knöpfe der Karte)
        var planMittel = bauen("Stundenplan", "medium");
        Check("Inhalt: kein zweiter Name der Art im Bild, Stundenplan behält „Heute“", mittel.Title == "" && bauen("Tests", "large").Title == "" && planMittel.Title.Length > 0, mittel.Title + "|" + planMittel.Title);
        Check("Inhalt: keine Pfeile zum Wechseln im Bild (mittel, groß), „1/2“ bleibt", !mittel.Switchable && !bauen("Tests", "large").Switchable && mittel.KidCount == 2 && mittel.ShowKid, "");
        Check("Inhalt: kleiner Stundenplan behält den Tag und zeigt statt des Datums den Vornamen", planKopf.Title.Length > 0 && !planKopf.ShowKid && planKopf.Right == Views.FirstName(planKopf.KidName) && planKopf.Right.Length > 0, planKopf.Title + "|" + planKopf.Right);

        // klein: Tests „der nächste, Zahl der Woche“, Hausübungen „bis morgen, Zahl bis Freitag“ (docs/DESIGN.md, gemeinsam/faelle/regeln.json)
        var defTests = KartenZustand.Neu("w", "Tests", "small").ZuWidget("small");
        var kid = Present.ShownKids(board, defTests, 0)[0];
        int woche, bisFreitag;
        var naechster = Views.ExamsWeek(kid.Data.Exams, jetzt.Date, out woche);
        var testsBlock = bauen("Tests", "small").Blocks[0];
        var testsKlein = testsBlock.Entries;
        // wie am iPhone (Lock.exams): Tag, Fach (ungekürzt, in jeder Zeile), die Art, keine Uhrzeit, darunter die Zahl der Woche
        Check("Inhalt: Tests klein zeigen den nächsten mit Tag, Fach und Art, ohne Uhrzeit, und darunter die Zahl der Woche", naechster != null && woche > 0 && testsKlein.Count == 1
              && testsKlein[0].Left == Views.DayLabel(naechster.Date, jetzt.Date) && testsKlein[0].Title == naechster.Subject && testsKlein[0].Detail == naechster.Kind
              && naechster.Kind.Length > 0 && testsKlein[0].Right == "" && testsKlein[0].Stacked && testsBlock.Footer == Texte.TestsDieseWoche(woche), woche + " / " + testsKlein.Count);
        Check("Inhalt: Tests klein: das Fach steht ganz da, nirgends gekürzt (Modell)", testsKlein[0].Title.Length > 0 && !testsKlein[0].Title.Contains("\u2026") && !testsKlein[0].Title.EndsWith("..."), testsKlein[0].Title);
        Check("Inhalt: Tests mittel und groß bleiben einzeilig mit Uhrzeit", !bauen("Tests", "medium").Blocks[0].Entries.Exists(e => e.Stacked) && !bauen("Tests", "large").Blocks[0].Entries.Exists(e => e.Stacked), "");
        Check("Inhalt: Tests mittel zeigen alle ohne Zahl der Woche", bauen("Tests", "medium").Blocks[0].Entries.Count == Views.ExamsView(kid.Data.Exams, jetzt.Date).Count && bauen("Tests", "medium").Blocks[0].Footer == "", "");
        var bisMorgen = Views.HomeworkSoon(kid.Data.Homework, jetzt.Date, false, out bisFreitag);
        var hausBlock = bauen("Hausuebungen", "small").Blocks[0];
        Check("Inhalt: Hausübungen klein zeigen, was bis morgen fällig ist, und darunter die Zahl bis Freitag", hausBlock.Entries.Count == bisMorgen.Count && bisMorgen.Count > 0
              && hausBlock.Footer == (bisFreitag > 0 ? Texte.HausuebungenBisFreitag(bisFreitag) : ""), bisMorgen.Count + " bis morgen, " + bisFreitag + " bis Freitag");
        Check("Inhalt: Hausübungen klein ohne Stofftext", !hausBlock.Entries.Exists(e => e.Detail.Length > 0) && hausBlock.Empty == Texte.HausuebungenNichtsBisMorgen, "");
        Func<string, string, bool> detailIn = delegate (string art, string g)
        {
            foreach (var bl in bauen(art, g).Blocks) if (bl.Entries != null) foreach (var e in bl.Entries) if (e.Detail.Length > 0) return true;
            return false;
        };
        Check("Inhalt: Klassenbuch, Abwesenheiten, Mitteilungen und Übersicht zeigen in mittel nur die Titelzeile, in groß mit Detail", bauen("Klassenbuch", "medium").Blocks[0].Entries.Count > 0
              && !detailIn("Klassenbuch", "medium") && !detailIn("Abwesenheiten", "medium") && !detailIn("Mitteilungen", "medium") && !detailIn("Uebersicht", "medium") && detailIn("Klassenbuch", "large"), "");
        // klein: Nächste Stunde mit „bis“ in Kürze, Stundenplan mit Beginn statt von–bis und ohne Detail; mittel: das Kind in der Titelzeile
        Check("Inhalt: Nächste Stunde klein: „Jetzt“ mit „bis 10:35“, „Dann“ mit der Zeit des Beginns in Kürze", klein.Blocks[0].Next[0].WhenShort == Texte.NaechsteBis("10:35") && klein.Blocks[0].Next[1].WhenShort == klein.Blocks[0].Next[1].When,
              klein.Blocks[0].Next[0].WhenShort + " | " + klein.Blocks[0].Next[1].WhenShort);
        // das Fach darf nie fehlen: in jeder Zeile steht es, auch bei Entfall (dort durchgestrichen und rot, mit Zeichen statt der Marke gezeichnet)
        Check("Inhalt: Stundenplan klein: in jeder Zeile steht das Fach, ein Entfall behält es", plan.Lessons.Count > 0 && plan.Lessons.TrueForAll(l => l.Subject.Length > 0) && plan.Lessons.Exists(l => l.Strike && l.SubjectTone == Tone.Cancel), plan.Lessons.Count + " Stunden");
        Check("Inhalt: Stundenplan klein: ein Entfall behält im Modell seine Marke (Sprachausgabe), der Painter zeichnet das Zeichen", plan.Lessons.Exists(l => l.Strike && l.Pill.Length > 0) && Karten.AltText(bauen("Stundenplan", "small")).Contains(plan.Lessons.Find(l => l.Strike).Pill), "");
        Check("Inhalt: Stundenplan klein: Beginn statt von–bis, ohne zweite Zeile", plan.Lessons.Count > 0 && plan.Lessons.TrueForAll(l => l.Start.Length > 0 && !l.Start.Contains(Texte.VonBis("", "")) && l.End == "" && l.Detail == ""),
              plan.Lessons.Count > 0 ? plan.Lessons[0].Start : "");
        Check("Inhalt: Stundenplan mittel: das Kind steht rechts in der Titelzeile statt in einer eigenen Zeile", planMittel.Right == planMittel.KidName && planMittel.Right.Length > 0 && !planMittel.ShowKid && planMittel.Title.Length > 0, planMittel.Title + "|" + planMittel.Right);

        // Text für die Sprachausgabe: alles, was das Bild zeigt
        string text = Karten.AltText(bauen("Stundenplan", "large"));
        Check("Text: Kopf, Stunden und Stand", text.Contains("\n") && text.Contains("Stand"), text.Length.ToString());
        string tests = Karten.AltText(bauen("Tests", "large"));
        Check("Text: Tests mit Zeilen", tests.Split('\n').Length >= 3, tests);
        Check("Text: eine Nachricht des Tages in der Übersicht", Karten.AltText(bauen("Uebersicht", "medium")).Length > 20, "");

        // Alle neun Arten in jeder angebotenen Größe liefern einen Inhalt
        foreach (var art in Karten.Arten)
            foreach (string g in art.Groessen)
            {
                var s = bauen(art.Id, g);
                Check("Inhalt: " + art.Id + " " + g + " zeigt etwas", s.Blocks.Count > 0 && Karten.AltText(s).Length > 5, "");
            }
    }

    static bool HatHinweis(List<LessonLine> lines)
    {
        foreach (var l in lines) if (l.Detail.Length > 0) return true;
        return false;
    }

    static void KartenEinstellungen()
    {
        var board = KartenBoard();
        // Sammel: Bereiche
        var z = KartenZustand.Neu("w", "Sammel", "large");
        string d = Karten.AnpassenDaten(z, board);
        var daten = Json.Obj(Json.Parse(d));
        Check("Anpassen: Sammel zeigt die Bereiche, alle gewählt", (bool)Json.Get(daten, "zeigeBereiche") && Json.Arr(Json.Get(daten, "bereiche")).Count == 6, "");
        foreach (object b in Json.Arr(Json.Get(daten, "bereiche"))) Check("Anpassen: Bereich ist gewählt", Json.Str(Json.Obj(b), "wert") == "1", "");
        Karten.Uebernimm(z, "{\"sec_timetable\":\"1\",\"sec_homework\":\"0\",\"sec_exams\":\"0\",\"sec_classreg\":\"0\",\"sec_absences\":\"0\",\"sec_messages\":\"0\",\"overdue\":\"1\",\"excused\":\"3\",\"read\":\"0\",\"compact\":\"0\",\"kind\":\"alle\"}", board);
        Check("Anpassen: ein Bereich, überfällige, ausblenden, nicht kompakt", string.Join(",", z.Sections.ToArray()) == "timetable" && z.Overdue && z.HideExcused == 3 && z.HideRead == 0 && !z.Compact && z.ChildKey == "", z.Speichern());
        Karten.Uebernimm(z, "{\"sec_timetable\":\"0\",\"sec_homework\":\"0\",\"sec_exams\":\"0\",\"sec_classreg\":\"0\",\"sec_absences\":\"0\",\"sec_messages\":\"0\"}", board);
        Check("Anpassen: mindestens ein Bereich bleibt", string.Join(",", z.Sections.ToArray()) == "timetable", "");
        Karten.Uebernimm(z, "{\"sec_timetable\":\"1\",\"sec_homework\":\"1\",\"sec_exams\":\"1\",\"sec_classreg\":\"1\",\"sec_absences\":\"1\",\"sec_messages\":\"1\"}", board);
        Check("Anpassen: alle Bereiche = leer (alle)", z.Sections.Count == 0, "");
        // Eingaben von außen
        z.ChildKey = "a1:1234";
        Karten.Uebernimm(z, "{\"kind\":\"a1:9999\",\"excused\":\"77\",\"read\":\"abc\"}", board);
        Check("Anpassen: ein Kind, das es nicht gibt, ändert nichts", z.ChildKey == "a1:1234" && z.HideExcused == 3 && z.HideRead == 0, z.ChildKey);
        Karten.Uebernimm(z, "kein json", board);
        Karten.Uebernimm(z, "[1,2]", board);
        Karten.Uebernimm(z, null, board);
        Karten.Uebernimm(z, "{\"kind\":\"alle\"}", board);
        Check("Anpassen: kaputte Eingaben werden übergangen, „alle“ wählt alle Kinder", z.ChildKey == "", "");
        // Andere Arten
        var h = Json.Obj(Json.Parse(Karten.AnpassenDaten(KartenZustand.Neu("w", "Hausuebungen", "medium"), board)));
        var a = Json.Obj(Json.Parse(Karten.AnpassenDaten(KartenZustand.Neu("w", "Abwesenheiten", "medium"), board)));
        var m = Json.Obj(Json.Parse(Karten.AnpassenDaten(KartenZustand.Neu("w", "Mitteilungen", "medium"), board)));
        Check("Anpassen: Hausübungen mit Überfälligen, Abwesenheiten und Mitteilungen mit Ausblenden", (bool)Json.Get(h, "zeigeOverdue") && (bool)Json.Get(a, "zeigeExcused") && (bool)Json.Get(m, "zeigeRead") && !(bool)Json.Get(a, "zeigeRead"), "");
        Check("Anpassen: Ausblenden nach 3, 7, 14 Tagen oder nie", Json.Arr(Json.Get(a, "tage")).Count == 4, "");
        // Genau ein Kind: keine Auswahl
        var einKind = KartenBoard();
        einKind.States["a1"].Children.RemoveAt(1);
        Check("Anpassen: bei genau einem Kind keine Auswahl", !(bool)Json.Get(Json.Obj(Json.Parse(Karten.AnpassenDaten(KartenZustand.Neu("w", "Tests", "medium"), einKind))), "zeigeKind"), "");

        // Vorlagen: gültiges JSON, Aktionen nur mit erlaubtem Benutzerkontext
        foreach (string vorlage in new[] { Karten.Vorlage, Karten.AnpassenVorlage })
        {
            var v = Json.Obj(Json.Parse(vorlage));
            Check("Vorlage: gültig, Adaptive Card 1.5", Json.Str(v, "type") == "AdaptiveCard" && Json.Str(v, "version") == "1.5", "");
        }
        var karte = Json.Obj(Json.Parse(Karten.Vorlage));
        foreach (object akt in Json.Arr(Json.Get(karte, "actions")))
            Check("Vorlage: Knopf nur wo das Board Aktionen erlaubt (nicht am Sperrbildschirm, nicht in klein)",
                  Json.Str(Json.Obj(akt), "$when").Contains("isUserContextAuthenticated") && Json.Str(Json.Obj(akt), "$when").Contains("small"), Json.Str(Json.Obj(akt), "$when"));
        // Tippen auf die Karte (WebUntis öffnen, Einstellungsfenster) nur bei angemeldetem Benutzer; am Sperrbildschirm steht das Bild ohne Aktion
        int mitAktion = 0, ohneAktion = 0;
        foreach (object teil in Json.Arr(Json.Get(karte, "body")))
        {
            var c = Json.Obj(teil);
            bool hatAktion = Json.Get(c, "selectAction") != null;
            string when = Json.Str(c, "$when");
            if (hatAktion) { mitAktion++; Check("Vorlage: Tippen nur bei angemeldetem Benutzer", when.Contains("$host.isUserContextAuthenticated") && !when.Contains("!$host.isUser"), when); }
            else { ohneAktion++; Check("Vorlage: ohne angemeldeten Benutzer ein Bild ohne Aktion", when.Contains("!$host.isUserContextAuthenticated"), when); }
        }
        Check("Vorlage: zwei Bilder mit Aktion (WebUntis, Einstellungen), eines ohne", mitAktion == 2 && ohneAktion == 1, mitAktion + "/" + ohneAktion);
        Check("Vorlage: die Adresse kommt aus den Daten, nie fest (SI-5)", Karten.Vorlage.Contains("${url}") && !Karten.Vorlage.Replace("http://adaptivecards.io/schemas/adaptive-card.json", "").Contains("http://"), "");
        Check("Vorlage: Eingaben der Anpassung ohne Passwortfeld (Zugänge nie in einer Karte)", !Karten.AnpassenVorlage.Contains("Input.Text") && !Karten.AnpassenVorlage.Contains("isMultiline") && !Karten.AnpassenVorlage.ToLowerInvariant().Contains("password"), "");
        Check("Daten: data:-Adresse", Karten.DataUri(new byte[] { 1, 2, 3 }) == "data:image/png;base64,AQID", "");
    }
}
