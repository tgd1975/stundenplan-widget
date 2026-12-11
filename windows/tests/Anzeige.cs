// Anzeige: was ein Widget zeigt (Present), die Farben (Palette gegen tokens.json) und wann neu geladen wird (Refresh).
// Present und Refresh rechnen ohne Fenster; die Tests geben feste Daten und feste Zeiten vor.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Text;
using StundenplanWidget;

partial class T
{
    // ------------------------------------------------------------ Palette gegen tokens.json (TD-21, RFB-32)
    static int Hex(string s) { return int.Parse(s.TrimStart('#'), NumberStyles.HexNumber, CultureInfo.InvariantCulture); }

    static string H(int rgb) { return "#" + rgb.ToString("x6"); }

    // TD-80: Die Faktoren der Zeilensymbole (Spalte Windows) stehen im README der Gestaltung wie im Code.
    static void SymbolFaktoren()
    {
        string file = FindInRepo(Path.Combine("docs", "gestaltung", "README.md"));
        if (file == null) { Check("README der Gestaltung gefunden (STUNDENPLAN_REPO setzen)", false, ""); return; }
        string[] lines = File.ReadAllLines(file, Encoding.UTF8);
        foreach (string symbol in new string[] { Texte.SymbolNachrichtDesTages, Texte.SymbolMitteilung, Texte.SymbolHausuebung, Texte.SymbolTest })
        {
            string row = null;
            foreach (string l in lines) if (l.StartsWith("| " + symbol + " |")) { row = l; break; }
            if (row == null) { Check("Zeilensymbol " + symbol + " im README", false, ""); continue; }
            var cells = new List<string>();
            foreach (string c in row.Split('|')) if (c.Trim().Length > 0) cells.Add(c.Trim());
            float doc = float.Parse(cells[4].Replace(',', '.'), CultureInfo.InvariantCulture);
            Check("Zeilensymbol " + symbol + ": Faktor wie im README", Math.Abs(Painter.SymbolFactor(symbol) - doc) < 0.0001f, Painter.SymbolFactor(symbol) + " / " + doc);
        }
    }

    static void PaletteTokens()
    {
        string file = FindInRepo(Path.Combine("docs", "gestaltung", "tokens.json"));
        if (file == null) { Check("tokens.json gefunden (STUNDENPLAN_REPO setzen)", false, ""); return; }
        var root = Json.Obj(Json.Parse(File.ReadAllText(file, Encoding.UTF8)));
        var tokens = new Dictionary<string, object>();
        foreach (object t in Json.Arr(Json.Get(Json.Obj(Json.Get(root, "color")), "tokens"))) tokens[Json.Str(Json.Obj(t), "name")] = Json.Get(Json.Obj(t), "value");
        Func<string, bool, int> token = delegate (string name, bool dark)
        {
            object v = tokens[name];
            var d = Json.Obj(v);
            return Hex(d != null ? Json.Str(d, dark ? "dark" : "light") : (string)v);
        };
        foreach (bool dark in new bool[] { false, true })
        {
            var p = Palette.For("standard", dark);
            string m = dark ? "dunkel" : "hell";
            Check("Palette " + m + ": Grundfarben wie tokens.json",
                  p.Bg == token("bg", dark) && p.Ink == token("ink", dark) && p.Muted == token("muted", dark) && p.Faded == token("faded", dark)
                  && p.Line == token("line", dark) && p.Accent == token("accent", dark) && p.Now == token("now", dark),
                  H(p.Bg) + " " + H(p.Ink) + " " + H(p.Muted) + " " + H(p.Faded) + " " + H(p.Line) + " " + H(p.Accent) + " " + H(p.Now));
            Check("Palette " + m + ": Statusfarben wie tokens.json",
                  p.Cancel == token("cancel", dark) && p.Change == token("change", dark) && p.Exam == token("exam", dark) && p.OnStatus == token("on-status", dark),
                  H(p.Cancel) + " " + H(p.Change) + " " + H(p.Exam) + " " + H(p.OnStatus));
        }
        Check("Marke wie tokens.json (tinte, on-tinte, marker)", Palette.Tinte == token("tinte", false) && Palette.OnTinte == token("on-tinte", false) && Palette.Marker == token("marker", false),
              H(Palette.Tinte) + " " + H(Palette.OnTinte) + " " + H(Palette.Marker));

        int count = 0;
        var seen = new List<string>();
        foreach (string group in new string[] { "seasonal", "templates" })
            foreach (var kv in Json.Obj(Json.Get(Json.Obj(Json.Get(root, group)), "palettes")))
            {
                count++; seen.Add(kv.Key);
                var d = Json.Obj(kv.Value);
                foreach (bool dark in new bool[] { false, true })
                {
                    var side = Json.Obj(Json.Get(d, dark ? "dark" : "light"));
                    var p = Palette.For(kv.Key, dark);
                    int now = Json.Obj(side).ContainsKey("now") ? Hex(Json.Str(side, "now")) : token("now", dark);   // ohne eigene Farbe: die des Grunddesigns
                    Check("Palette " + kv.Key + " " + (dark ? "dunkel" : "hell") + ": Hintergrund, Akzent, laufende Stunde wie tokens.json",
                          p.Bg == Hex(Json.Str(side, "bg")) && p.Accent == Hex(Json.Str(side, "accent")) && p.Now == now,
                          H(p.Bg) + " " + H(p.Accent) + " " + H(p.Now));
                    Check("Palette " + kv.Key + " " + (dark ? "dunkel" : "hell") + ": Text- und Statusfarben bleiben die des Grunddesigns",
                          p.Ink == token("ink", dark) && p.Muted == token("muted", dark) && p.Cancel == token("cancel", dark) && p.Line == token("line", dark), "");
                }
            }
        var keys = new List<string>(Palette.Keys);
        Check("Palette: genau die Designs aus tokens.json", keys.Count == count && seen.TrueForAll(delegate (string k) { return keys.Contains(k); }), keys.Count + " / " + count);
        // Schriftgrößen (px × 0,75 = pt), Radien und Maße (type.groups „Widget“, radius, spacing)
        var sizes = new Dictionary<string, float>();
        foreach (object grp in Json.Arr(Json.Get(Json.Obj(Json.Get(root, "type")), "groups")))
            if (Json.Str(Json.Obj(grp), "name") == "Widget")
                foreach (object st in Json.Arr(Json.Get(Json.Obj(grp), "styles")))
                    sizes[Json.Str(Json.Obj(st), "name")] = float.Parse(Json.Str(Json.Obj(st), "fontSize").Replace("px", ""), CultureInfo.InvariantCulture) * 0.75f;
        Check("Gestalt: Schriftgrößen wie tokens.json (px × 0,75)",
              sizes["titel"] == Gestalt.TitelPt && sizes["fach"] == Gestalt.FachPt && sizes["eintrag"] == Gestalt.EintragPt && sizes["text"] == Gestalt.TextPt
              && sizes["gruss"] == Gestalt.GrussPt && sizes["abschnitt"] == Gestalt.AbschnittPt && sizes["klein"] == Gestalt.KleinPt && sizes["stand"] == Gestalt.StandPt && sizes["pill"] == Gestalt.PillPt,
              sizes["titel"] + " " + sizes["fach"] + " " + sizes["text"] + " " + sizes["klein"] + " " + sizes["pill"]);
        var radii = new Dictionary<string, int>();
        foreach (object r in Json.Arr(Json.Get(Json.Obj(Json.Get(root, "radius")), "tokens")))
            radii[Json.Str(Json.Obj(r), "name")] = int.Parse(Json.Str(Json.Obj(r), "value").Replace("px", ""), CultureInfo.InvariantCulture);
        Check("Gestalt: Radien wie tokens.json (Balken, Zeile, Widget)", radii["radius-bar"] == Gestalt.BarRadius && radii["radius-row"] == Gestalt.RowRadius && radii["radius-widget"] == Gestalt.WidgetRadius,
              radii["radius-bar"] + " " + radii["radius-row"] + " " + radii["radius-widget"]);
        var space = new Dictionary<string, int>();
        foreach (object r in Json.Arr(Json.Get(Json.Obj(Json.Get(root, "spacing")), "tokens")))
            space[Json.Str(Json.Obj(r), "name")] = int.Parse(Json.Str(Json.Obj(r), "value").Replace("px", ""), CultureInfo.InvariantCulture);
        Check("Gestalt: Zeile oben und unten space-2, Balken 4 × 34 px (Gestaltung: Zeile)", Gestalt.RowMinHeight == Gestalt.BarHeight + 2 * space["space-2"] && Gestalt.BarWidth == 4 && Gestalt.BarHeight == 34, space["space-2"].ToString());
        Check("Palette: Mix", Palette.Mix(0x000000, 0xFFFFFF, 0.5f) == 0x7F7F7F && Palette.Mix(0x102030, 0x102030, 0.7f) == 0x102030, H(Palette.Mix(0x000000, 0xFFFFFF, 0.5f)));
        Check("Palette: Wochentage und Kurzformen aus Texte", Timetable.DayNames[1] == "Montag" && Timetable.DayNames[0] == "Sonntag" && Timetable.DayShort[5] == "Fr" && Timetable.DayShort[0] == "So",
              Timetable.DayNames[1] + " " + Timetable.DayShort[5]);
    }

    // ------------------------------------------------------------ Genau ein Kind: jedes Widget zeigt es
    static void SingleKid()
    {
        var board = BilderBoard("standard");   // zwei Kinder
        var w = BilderWidget("timetable");
        Check("Zwei Kinder: „alle“ zeigt beide", board.KidsFor(w).Count == 2, board.KidsFor(w).Count.ToString());
        string keep = board.AllKids()[0].Key;
        board.States[board.Cfg.Accounts[0].Id].Children.RemoveAt(1);
        w.ChildKey = "";
        Check("Ein Kind: Widget mit „alle“ zeigt es", board.KidsFor(w).Count == 1 && board.KidsFor(w)[0].Key == keep, "");
        w.ChildKey = "a9:9";
        Check("Ein Kind: Widget mit fremdem Kind zeigt es", board.KidsFor(w).Count == 1 && board.KidsFor(w)[0].Key == keep, "");
    }

    // ------------------------------------------------------------ Kompakte Sicht, überfällige Hausübungen, laufende Stunde oben
    static void CompactAndOverdue()
    {
        var board = BilderBoard("standard");
        var def = BilderWidget("timetable");
        def.Compact = true;
        Block b = Build(board, def, 0).Blocks[0];
        bool all = b.Lessons != null && b.Lessons.Count == 7;
        foreach (var l in b.Lessons) all = all && l.Compact && l.End.Length == 0 && l.Detail.Length == 0 && l.Start.Length == 11 && l.Start[5] == '–';
        Check("Kompakt: eine Zeile je Stunde mit von–bis, ohne zweite Zeile", all, b.Lessons[1].Start);
        Check("Kompakt: laufende Stunde, Entfall, Vertretung, Raum, Prüfung wie ausführlich",
              b.Lessons[2].IsNow && b.Lessons[2].Bar == Tone.Accent && b.Lessons[2].Start == "09:50–10:35" && b.Lessons[3].Strike && b.Lessons[3].Pill == "Entfall"
              && b.Lessons[3].PillTone == Tone.Cancel && b.Lessons[3].SubjectTone == Tone.Cancel && b.Lessons[4].Pill == "Vertretung" && b.Lessons[5].Pill == "Raum"
              && b.Lessons[5].RoomTone == Tone.Change && b.Lessons[6].Pill == "Prüfung" && b.Lessons[0].Dim, b.Lessons[1].Start);
        Check("Kompakt: Stundennummer bleibt, Standard ist ausführlich",
              b.Lessons[0].Period == "1" && !Build(board, BilderWidget("timetable"), 0).Blocks[0].Lessons[0].Compact, b.Lessons[0].Period);
        var sammel = BilderWidget("all"); sammel.Compact = true;
        var sb = Build(board, sammel, 0).Blocks[0];
        Check("Kompakt: auch im Bereich Stundenplan des Sammelwidgets", sb.Lessons != null && sb.Lessons[0].Compact, "");
        Check("Laufende Stunde oben: Block.Focus", b.Focus == 2 && Build(board, BilderWidget("timetable"), 0).Blocks[0].Focus == 2, b.Focus.ToString());

        // Hausübungen: überfällige zuerst, rot; Standard wie bisher
        var kid = board.AllKids()[0];
        kid.Data.Homework.Clear();
        var h1 = new Homework(); h1.Id = 1; h1.Subject = "M"; h1.DueDate = 20261106; h1.Text = "alt";
        var h2 = new Homework(); h2.Id = 2; h2.Subject = "D"; h2.DueDate = 20261110; h2.Text = "morgen";
        var h3 = new Homework(); h3.Id = 3; h3.Subject = "E"; h3.DueDate = 20261101; h3.Text = "zu alt";
        kid.Data.Homework.Add(h1); kid.Data.Homework.Add(h2); kid.Data.Homework.Add(h3);
        var hd = BilderWidget("homework");
        Block off = Build(board, hd, 0).Blocks[0];
        Check("Hausübungen: Standard nur offene ab heute", off.Entries.Count == 1 && off.Entries[0].Title == "D", off.Entries.Count.ToString());
        hd.Overdue = true;
        Block on = Build(board, hd, 0).Blocks[0];
        Check("Hausübungen: überfällige zuerst und rot, älter als 7 Tage nicht",
              on.Entries.Count == 2 && on.Entries[0].Title == "M" && on.Entries[0].Bar == Tone.Cancel && on.Entries[0].LeftTone == Tone.Cancel && on.Entries[0].Left == "Fr 06.11."
              && on.Entries[1].Title == "D" && on.Entries[1].Bar == Tone.Change, on.Entries.Count.ToString());
        var sh = BilderWidget("all"); sh.Overdue = true; sh.Sections.Add("homework");
        Block sbh = Build(board, sh, 0).Blocks[0];
        Check("Hausübungen: auch im Sammelwidget", sbh.Entries != null && sbh.Entries.Count == 2 && sbh.Entries[0].Title == "M", "");

        // Painter: die kompakte Zeile ist niedriger; bei knapper fester Höhe steht die laufende Stunde (dritte Zeile) oben
        var plain = BilderWidget("timetable");
        int hPlain = PainterHeight(board, plain), hCompact = PainterHeight(board, def);
        Check("Kompakt: das Widget braucht weniger Höhe", hCompact < hPlain - 7 * 10, hCompact + " < " + hPlain);
        var tight = BilderWidget("timetable"); tight.Height = hPlain - 4 * 46;
        int skippedTight; PainterHeight(board, tight, out skippedTight);
        Check("Laufende Stunde oben: bei knapper Höhe fallen die ersten beiden Stunden oben weg", skippedTight == 2, skippedTight.ToString());
        int skippedAll; PainterHeight(board, plain, out skippedAll);
        Check("Laufende Stunde oben: passt alles, fällt nichts weg", skippedAll == 0, skippedAll.ToString());
        // Sammelwidget als Liste: die weggelassenen Stunden schaffen Platz für die späteren Bereiche
        var sammelEng = BilderWidget("all"); sammelEng.Height = PainterHeight(board, BilderWidget("all")) - 2 * 46;
        int skippedS; PainterHeight(board, sammelEng, out skippedS);
        Check("Laufende Stunde oben: im Sammelwidget fallen Stunden oben weg, damit die späteren Bereiche passen", skippedS == 2, skippedS.ToString());
        var tightCompact = BilderWidget("timetable"); tightCompact.Compact = true; tightCompact.Height = hCompact - 3 * 20;
        int skippedC; PainterHeight(board, tightCompact, out skippedC);
        Check("Laufende Stunde oben: auch in der kompakten Sicht", skippedC == 2, skippedC.ToString());
    }

    static int PainterHeight(Board board, WidgetDef def) { int skipped; return PainterHeight(board, def, out skipped); }

    static int PainterHeight(Board board, WidgetDef def, out int skipped)
    {
        using (var painter = new Painter(board, def, 1f))
        {
            painter.Now = BilderZeit;
            painter.UpdateTheme(BilderZeit, false);
            int ph;
            using (var probe = new Bitmap(1, 1)) using (var g0 = Graphics.FromImage(probe)) ph = painter.Measure(g0, 300);
            using (var bmp = new Bitmap(300, ph)) using (var g = Graphics.FromImage(bmp)) painter.Paint(g, 300, ph);
            skipped = painter.LessonsSkipped;
            return ph;
        }
    }

    // ------------------------------------------------------------ Present
    static Shown Build(Board board, WidgetDef def, int kid)
    {
        return Present.Build(board, def, kid, BilderZeit, Feste.ThemeFor(BilderZeit, board.Cfg.ThemeSettings(), null));
    }

    static void PresentRules()
    {
        var board = BilderBoard("standard");
        // Stundenplan eines Kindes: Kopf, Kinderzeile, Stunden mit Farben nach Zweck
        var tt = BilderWidget("timetable");
        Shown s = Build(board, tt, 0);
        Block b = s.Blocks[0];
        Check("Stundenplan: Kopf", s.Title == "Heute" && s.Right == "Mo, 09.11." && s.ShowKid && s.Switchable && s.KidPos == 1 && s.KidCount == 2 && s.KidName.Length > 0, s.Title + " " + s.Right + " " + s.KidName);
        Check("Stundenplan: Stunden mit laufender, entfallener, vertretener, Prüfung", b.Lessons != null && b.Lessons.Count == 7 && b.Grid, b.Lessons == null ? "-" : b.Lessons.Count.ToString());
        if (b.Lessons != null && b.Lessons.Count == 7)
        {
            var now = b.Lessons[2]; var cancel = b.Lessons[3]; var sub = b.Lessons[4]; var room = b.Lessons[5]; var exam = b.Lessons[6];
            Check("Stundenplan: laufende Stunde", now.IsNow && now.Bar == Tone.Accent && now.Start == "09:50" && now.End == "10:35" && !now.Dim && now.Pill == "", now.Start + " " + now.Bar);
            Check("Stundenplan: vergangene Stunde zurückgenommen", b.Lessons[0].Dim && !b.Lessons[0].IsNow && b.Lessons[0].Bar == Tone.None, "");
            Check("Stundenplan: Entfall", cancel.Strike && cancel.Dim && cancel.Pill == "Entfall" && cancel.PillTone == Tone.Cancel && cancel.Bar == Tone.Cancel, cancel.Pill);
            Check("Stundenplan: Entfall – das Fach in cancel, sonst ink", cancel.SubjectTone == Tone.Cancel && sub.SubjectTone == Tone.Ink && now.SubjectTone == Tone.Ink && b.Lessons[0].SubjectTone == Tone.Ink,
                  cancel.SubjectTone + " " + sub.SubjectTone);
            Check("Stundenplan: Vertretung", sub.Pill == "Vertretung" && sub.PillTone == Tone.Change && sub.Bar == Tone.Change && sub.DetailTone == Tone.Change && sub.Detail.EndsWith("statt WEB"), sub.Detail);
            Check("Stundenplan: Raumänderung", room.Pill == "Raum" && room.RoomTone == Tone.Change && room.Detail.Contains("Raum statt 101"), room.Detail);
            Check("Stundenplan: Prüfung", exam.Pill == "Prüfung" && exam.PillTone == Tone.Exam && exam.Bar == Tone.Exam, exam.Pill);
        }
        Check("Stundenplan: Stand im Fuß", s.Status == "Stand 09:50" && s.Errors.Count == 0, s.Status);
        // Nächste Stunde: Jetzt (laufend), Dann (entfällt), Danach (nächste stattfindende, vertreten); Änderungen mit Zeichen und Wort
        Shown nx = Build(board, BilderWidget("next"), 0);
        Block nb = nx.Blocks[0];
        Check("Nächste Stunde: Kopf, Kinderzeile, Stand", nx.Title == "Nächste Stunde" && nx.Right == "Mo, 09.11." && nx.ShowKid && nx.Switchable && nx.Status == "Stand 09:50" && nx.Errors.Count == 0,
              nx.Title + " " + nx.Right + " " + nx.Status);
        if (nb.Next != null && nb.Next.Count == 3)
        {
            NextLine jetzt = nb.Next[0], dann = nb.Next[1], danach = nb.Next[2];
            Check("Nächste Stunde: Jetzt läuft, mit Zeit bis zum Ende", jetzt.Label == "Jetzt" && jetzt.IsNow && jetzt.Bar == Tone.Accent && jetzt.When == "3. Stunde, bis 10:35" && jetzt.Change == "" && !jetzt.Strike,
                  jetzt.Label + " " + jetzt.When);
            Check("Nächste Stunde: Dann entfällt – durchgestrichen rot, rechts „✗ Entfall“ statt Raum, keine Unterzeile", dann.Label == "Dann" && dann.Strike && dann.SubjectTone == Tone.Cancel && dann.Room == "✗ Entfall" && dann.RoomTone == Tone.Cancel
                  && dann.Change == "" && dann.When == "" && dann.Bar == Tone.Cancel && dann.Teacher == "", dann.Room + " " + dann.Change + " " + dann.Teacher);
            Check("Nächste Stunde: Danach ist die nächste stattfindende, ⇄ mit Wort in Orange", danach.Label == "Danach" && !danach.Strike && danach.Change == "⇄ Vertretung statt WEB" && danach.ChangeTone == Tone.Change
                  && danach.Bar == Tone.Change && danach.Teacher.Length > 0, danach.Change + " " + danach.Teacher);
        }
        else Check("Nächste Stunde: drei Zeilen", false, nb.Next == null ? "-" : nb.Next.Count.ToString());
        bool allMuted = nb.Next != null;
        if (nb.Next != null) foreach (var nl in nb.Next) if (nl.LabelTone != Tone.Muted) allMuted = false;
        Check("Nächste Stunde: „Jetzt“, „Dann“ und „Danach“ gedämpft", allMuted, "");
        // Nichts steht mehr an: nur die fette Überschrift, kein gedämpfter Hinweis (wie auf allen Plattformen)
        var spaet = Present.Build(board, BilderWidget("next"), 0, new DateTime(2027, 3, 1, 10, 0, 0), Feste.ThemeFor(BilderZeit, board.Cfg.ThemeSettings(), null));
        Block sb = spaet.Blocks[0];
        Check("Nächste Stunde: ohne Zeilen die Überschrift allein", sb.Next != null && sb.Next.Count == 0 && sb.NextHead.Length > 0 && sb.Empty == "", sb.NextHead + " | " + sb.Empty);
        board.Cfg.ShowTeacher = false;
        Check("Nächste Stunde: ohne Lehrkraft nach Einstellung", Build(board, BilderWidget("next"), 0).Blocks[0].Next[2].Teacher == "", "");
        board.Cfg.ShowTeacher = true;
        // „Stand gestern“ in allen Widgets
        var stand0 = board.States[board.Cfg.Accounts[0].Id];
        DateTime fetched0 = stand0.FetchedAt;
        stand0.FetchedAt = new DateTime(2026, 11, 8, 16, 30, 0);
        Check("Stand gestern 16:30 in Stundenplan, Nächste Stunde und Übersicht", Build(board, tt, 0).Status == "Stand gestern 16:30" && Build(board, BilderWidget("next"), 0).Status == "Stand gestern 16:30"
              && Build(board, BilderWidget("overview"), 0).Status == "Stand gestern 16:30", Build(board, tt, 0).Status);
        stand0.FetchedAt = new DateTime(2026, 11, 5, 7, 5, 0);
        Check("Stand älter als gestern mit Datum", Build(board, tt, 0).Status == "Stand 05.11. 07:05", Build(board, tt, 0).Status);
        stand0.FetchedAt = fetched0;
        Check("Kind 2 des Elternkontos", Build(board, tt, 1).KidPos == 2 && Build(board, tt, 2).KidPos == 1 && Build(board, tt, -1).KidPos == 2, "Wechsel läuft im Kreis");

        // Listen: Sammelwidget kürzt jeden Bereich außer dem Stundenplan auf drei Einträge
        Shown all = Build(board, BilderWidget("all"), 0);
        var heads = new List<string>();
        foreach (var x in all.Blocks) heads.Add(x.Heading);
        Check("Sammelwidget: Bereiche mit Überschrift", all.ListMode && heads.Count == 6 && heads[0] == "Stundenplan – Heute (Mo, 09.11.)" && heads[1] == "Hausübungen", string.Join("|", heads.ToArray()));
        int hw = 0; foreach (var x in all.Blocks) if (x.Heading == "Hausübungen") hw = x.Entries.Count + x.More;
        Check("Sammelwidget: höchstens drei Einträge, der Rest gezählt", all.Blocks[1].Entries.Count <= 3 && all.Blocks[1].Entries.Count + all.Blocks[1].More == hw && all.Blocks[1].Total == hw, hw.ToString());

        // Übersicht und Mitteilungen: alle Kinder zusammen, Vornamen statt Kinderzeile
        Shown ov = Build(board, BilderWidget("overview"), 0);
        Check("Übersicht: Titel, Vornamen, Einträge mit Zweckfarben", ov.Title == "Übersicht" && ov.NamesLine == "Max, Mia" && !ov.ShowKid && !ov.Switchable && ov.Blocks[0].Entries.Count > 5
              && ov.Blocks[0].Entries[0].Bar == Tone.Accent && ov.Blocks[0].Entries[0].Symbol == "★", ov.Title + " " + ov.NamesLine);
        bool kidLeft = false, rightEmpty = true;
        foreach (var en in ov.Blocks[0].Entries)
        {
            if (en.Left.Length > 0) { kidLeft = true; if (en.LeftTone != en.Bar || en.Left.Length > 7) kidLeft = false; }
            if (en.Right.Length > 0) rightEmpty = false;
        }
        Check("Übersicht: Kindname links in der Statusfarbe, rechts kein Text, auf 7 Zeichen gekürzt", kidLeft && rightEmpty && Views.Cut("Maximiliane", 7) == "Maximi…", "");
        Shown msg = Build(board, BilderWidget("messages"), 0);
        Check("Mitteilungen: Titel und Einträge", msg.Title == "Mitteilungen" && msg.Blocks[0].Entries != null && msg.Blocks[0].Entries.Count > 0, msg.Title);

        // Hinweise statt Inhalt, ohne „Lade Daten …“ (RFE-2)
        var empty = new Board(new Config());
        Shown none = Build(empty, tt, 0);
        Check("Nicht eingerichtet: Hinweis wie Linux, kein Datum", none.Blocks[0].Empty == "Noch nicht eingerichtet: per Rechtsklick → „Zugänge & Einstellungen …“ einen WebUntis-Zugang eintragen." && none.Right == "", none.Blocks[0].Empty);
        var loading = new Board(board.Cfg); loading.Loading = true;
        Shown wait = Build(loading, tt, 0);
        Check("Noch keine Daten, während geladen wird: kein „Lade Daten …“", wait.Blocks[0].Empty == "Noch keine Daten." && wait.Status == "Aktualisiere …", wait.Blocks[0].Empty + " / " + wait.Status);
        var notFound = BilderWidget("timetable"); notFound.ChildKey = "a1:99999";
        Check("Gewähltes Kind fehlt: Hinweis mit Rechtsklick → „Kind“", Build(board, notFound, 0).Blocks[0].Empty == "Kein passendes Kind gefunden. Rechtsklick → „Kind“.", Build(board, notFound, 0).Blocks[0].Empty);

        // Titel ohne Vorgabe: ein leerer Titel bleibt leer (wie Linux)
        var kid = board.AllKids()[0];
        var h = new Homework(); h.Id = 77; h.DueDate = UntisClient.ToUntisDate(BilderZeit.Date.AddDays(2)); h.Text = "Seite 1";
        kid.Data.Homework.Add(h);
        var e = new Exam(); e.Id = 78; e.Date = UntisClient.ToUntisDate(BilderZeit.Date.AddDays(2)); kid.Data.Exams.Add(e);
        var hwEntries = Present.HomeworkEntries(kid, BilderZeit.Date, 50);
        var exEntries = Present.ExamEntries(kid, BilderZeit.Date, 50);
        Check("Hausübung ohne Fach: Titel leer, nicht „Hausübung“", hwEntries.Exists(delegate (Entry x) { return x.Detail == "Seite 1" && x.Title == ""; }), "");
        Check("Test ohne Fach: Titel leer, nicht „Test“", exEntries.Exists(delegate (Entry x) { return x.Title == "" && x.Bar == Tone.Exam; }), "");
        Check("Erledigte Hausübung mit Haken, zurückgenommen", Present.HomeworkEntries(kid, BilderZeit.Date, 50).Exists(delegate (Entry x) { return x.Faded && x.Title.StartsWith("✓ "); }), "");

        // Fehler: Zugang und Bereich
        board.State(board.Cfg.Accounts[0]).Error = "Keine Verbindung.";
        Shown err = Build(board, tt, 0);
        Check("Fehler des Zugangs im Fuß", err.Errors.Count == 1 && err.Errors[0] == "⚠ Keine Verbindung.", string.Join("|", err.Errors.ToArray()));
        board.State(board.Cfg.Accounts[0]).Error = "";
        kid.Data.Errors["homework"] = "Keine Berechtigung.";
        Check("Fehler eines Bereichs unter dem Bereich", Build(board, BilderWidget("homework"), 0).Blocks[0].Error == "⚠ Hausübungen: Keine Berechtigung.", Build(board, BilderWidget("homework"), 0).Blocks[0].Error);
        kid.Data.Errors.Clear();

        // TD-54: Bereich mit Fehler – der Hinweis bleibt, die rote Zeile steht darunter (Block.Empty, dann Block.Error)
        var savedHw = kid.Data.Homework;
        kid.Data.Homework = new List<Homework>();
        kid.Data.Errors["homework"] = "Keine Berechtigung.";
        Block hb = Build(board, BilderWidget("homework"), 0).Blocks[0];
        Check("Bereich mit Fehler: Hinweis und darunter die Fehlerzeile", hb.Empty == "Keine offenen Hausübungen." && hb.Error == "⚠ Hausübungen: Keine Berechtigung.", hb.Empty + " | " + hb.Error);
        Shown hall = Build(board, BilderWidget("all"), 0);
        Block hs = hall.Blocks.Find(delegate (Block x) { return x.Heading == "Hausübungen"; });
        Check("Sammelwidget: dieselbe Regel je Abschnitt, nichts gesammelt am Ende", hs != null && hs.Empty == "Keine offenen Hausübungen." && hs.Error == "⚠ Hausübungen: Keine Berechtigung."
              && hall.Errors.Count == 0, hs == null ? "-" : hs.Empty + " | " + hs.Error);
        kid.Data.Errors.Clear();
        kid.Data.Homework = savedHw;
        // Mitteilungen: Hinweis (oder Liste), darunter die Fehlerzeile
        var acc0 = board.Cfg.Accounts[0];
        var savedMsgs = board.State(acc0).Messages;
        board.State(acc0).MessagesError = "Keine Berechtigung.";
        Block mb = Build(board, BilderWidget("messages"), 0).Blocks[0];
        Check("Mitteilungen mit Fehler und Einträgen: Zeile unter der Liste", mb.Entries != null && mb.Entries.Count > 0 && mb.Error == "⚠ Mitteilungen: Keine Berechtigung.", mb.Error);
        board.State(acc0).Messages = new List<MessageItem>();
        mb = Build(board, BilderWidget("messages"), 0).Blocks[0];
        Check("Mitteilungen mit Fehler ohne Einträge: Hinweis und darunter die Fehlerzeile", mb.Entries.Count == 0 && mb.Empty == "Keine neuen Mitteilungen." && mb.Error == "⚠ Mitteilungen: Keine Berechtigung.", mb.Empty + " | " + mb.Error);
        var never = BilderWidget("messages"); never.HideRead = 0;
        Check("Mitteilungen ohne Ausblenden: der bisherige Leertext", Build(board, never, 0).Blocks[0].Empty == "Keine Mitteilungen in den letzten 30 Tagen.", "");
        var absNone = BilderWidget("absences");
        var kid0 = board.AllKids()[0];
        var savedClassreg = new List<ClassregItem>(kid0.Data.Classreg);
        kid0.Data.Classreg.Clear();
        string shortText = Build(board, absNone, 0).Blocks[0].Empty;
        absNone.HideExcused = 0;
        Check("Abwesenheiten leer: mit Ausblenden „Keine aktuellen“, ohne der bisherige Text",
              shortText == "Keine aktuellen Abwesenheiten." && Build(board, absNone, 0).Blocks[0].Empty == "Keine Abwesenheiten in den letzten 30 Tagen.", shortText);
        kid0.Data.Classreg.AddRange(savedClassreg);
        board.State(acc0).Messages = savedMsgs; board.State(acc0).MessagesError = "";

        // A8: Stundenplan ohne Stunden mit Fehler = nur die rote Zeile (kein „Keine Stunden“ daneben)
        var savedLessons = kid.Data.Lessons;
        kid.Data.Lessons = new List<Lesson>();
        kid.Data.Errors["timetable"] = "Keine Berechtigung.";
        Block tb = Build(board, BilderWidget("timetable"), 0).Blocks[0];
        Check("Stundenplan ohne Stunden mit Fehler: nur die rote Zeile", tb.Empty == "" && tb.Error == "⚠ Stundenplan: Keine Berechtigung.", "[" + tb.Empty + "] [" + tb.Error + "]");
        kid.Data.Errors.Clear();
        kid.Data.Lessons = savedLessons;
        // A8: ein gesperrter Bereich (Klassenbuch nicht freigegeben) ist kein Fehler: der Hinweis steht, keine rote Zeile
        kid.Data.Errors["classreg"] = Views.ClassregNotOffered;
        Shown locked = Build(board, BilderWidget("all"), 0);
        Block lb = locked.Blocks.Find(delegate (Block x) { return x.Heading == "Klassenbucheinträge"; });
        Check("Gesperrter Bereich: Hinweis, keine Fehlerzeile, nichts im Fuß", lb != null && lb.Empty == Views.ClassregNotOffered && lb.Error == "" && locked.Errors.Count == 0,
              lb == null ? "-" : lb.Empty + " | " + lb.Error);
        kid.Data.Errors.Clear();

        // A5: bei fester Höhe fällt die Fehlerzeile eines weggekürzten Abschnitts nicht weg, sie wandert in den Fuß
        kid.Data.Errors["absences"] = "Keine Berechtigung.";
        var small = BilderWidget("all"); small.Height = 220;
        var big = BilderWidget("all");
        foreach (var variant in new WidgetDef[] { small, big })
            using (var painter = new Painter(board, variant, 1f))
            {
                painter.Now = BilderZeit;
                painter.UpdateTheme(BilderZeit, false);
                int ph;
                using (var probe = new Bitmap(1, 1)) using (var g0 = Graphics.FromImage(probe)) ph = painter.Measure(g0, 300);
                using (var bmp = new Bitmap(300, ph)) using (var g = Graphics.FromImage(bmp)) painter.Paint(g, 300, ph);
                bool cut = variant.Height > 0;
                Check("Fehlerzeilen weggekürzter Abschnitte: " + (cut ? "stehen im Fuß" : "ohne Kürzung am Abschnitt"),
                      cut ? painter.DroppedErrorLines.Contains("⚠ Abwesenheiten: Keine Berechtigung.") : painter.DroppedErrorLines.Count == 0,
                      string.Join("|", new List<string>(painter.DroppedErrorLines).ToArray()));
            }
        kid.Data.Errors.Clear();

        // TD-54: Fuß mit den Fehlern aller Zugänge, auch wenn das Widget das Kind eines anderen Zugangs zeigt
        var a2 = new Account(); a2.Id = "a2"; a2.Server = "bilder.example"; a2.School = "gym-musterstadt"; a2.User = "mutter"; a2.Password = "x";
        board.Cfg.Accounts.Add(a2);
        var broken = new AccountData(); broken.Error = "Keine Verbindung.";
        board.States[a2.Id] = broken;
        var fixedKid = BilderWidget("homework"); fixedKid.ChildKey = "a1:" + kid.Data.Child.Id;
        Shown fk = Build(board, fixedKid, 0);
        Check("Fuß: Fehler aller Zugänge, nicht nur des gewählten Kindes", fk.Errors.Count == 1 && fk.Errors[0] == "⚠ mutter: Keine Verbindung.", string.Join("|", fk.Errors.ToArray()));
        board.Cfg.Accounts.Remove(a2); board.States.Remove(a2.Id);
    }

    // ------------------------------------------------------------ Refresh: wann geladen wird, was bei Fehlern bleibt
    static void RefreshRules()
    {
        DateTime now = new DateTime(2026, 12, 7, 10, 0, 0), never = DateTime.MinValue;
        var fresh = new AccountData(); fresh.FetchedAt = now.AddMinutes(-10);
        Check("Frische Daten: nicht fällig", !Refresh.Due(true, fresh, now, never, false, 30), "");
        Check("Nach RefreshMinutes: fällig", Refresh.Due(true, fresh, now.AddMinutes(21), never, false, 30), "");
        var yesterday = new AccountData(); yesterday.FetchedAt = new DateTime(2026, 12, 6, 23, 55, 0);
        Check("Neuer Tag: fällig", Refresh.Due(true, yesterday, new DateTime(2026, 12, 7, 0, 5, 0), never, false, 30), "");
        Check("Nach dem Aufwachen: sofort fällig", Refresh.Due(true, fresh, now, never, true, 30), "");
        Check("Unvollständiger Zugang: nie", !Refresh.Due(false, fresh, now.AddHours(5), never, true, 30), "");
        Check("Mindestens eine Minute zwischen zwei Versuchen", !Refresh.Due(true, fresh, now.AddMinutes(30), now.AddMinutes(30).AddSeconds(-30), false, 30)
              && Refresh.Due(true, fresh, now.AddMinutes(30), now.AddMinutes(30).AddSeconds(-61), false, 30), "");
        var failed = new AccountData(); failed.FetchedAt = now.AddMinutes(-40); failed.Error = "Keine Verbindung."; failed.ErrorCode = 0;
        Check("Nach einem Fehler erst nach fünf Minuten wieder", !Refresh.Due(true, failed, now, now.AddMinutes(-4), false, 30) && Refresh.Due(true, failed, now, now.AddMinutes(-5), false, 30), "");
        // gescheiterter manueller Abruf bei Datenalter 10 min: die Pause rechnet ab dem Versuch, nicht ab dem Datenalter
        var failedFresh = new AccountData(); failedFresh.FetchedAt = now.AddMinutes(-10); failedFresh.Error = "Keine Verbindung."; failedFresh.ErrorCode = 0;
        Check("Fehler bei jungen Daten: nach 4 min seit dem Versuch nicht, nach 5 min fällig",
              !Refresh.Due(true, failedFresh, now, now.AddMinutes(-4), false, 30) && Refresh.Due(true, failedFresh, now, now.AddMinutes(-5), false, 30), "");
        Check("Fehler ohne bekannten Versuch (Neustart): ab Datenalter fünf Minuten", Refresh.Due(true, failedFresh, now, never, false, 30), "");

        // Passwort falsch, Schule nicht gefunden: nie automatisch (Kontosperre), auch nicht nach Neustart oder Aufwachen
        foreach (int code in new int[] { -8504, -8500 })
        {
            var denied = new AccountData(); denied.FetchedAt = now.AddDays(-3); denied.Error = "Benutzername oder Passwort falsch."; denied.ErrorCode = code;
            Check("Fehlercode " + code + ": abgewiesen", Refresh.Rejected(denied) && !Refresh.RetryAfterNetwork(denied), "");
            Check("Fehlercode " + code + ": nie fällig, auch nach Tagen, Neuanmeldung des Netzes und Aufwachen", !Refresh.Due(true, denied, now, never, true, 5) && !Refresh.Due(true, denied, now.AddDays(30), never, false, 5), "");
        }
        var other = new AccountData(); other.Error = "Keine Berechtigung."; other.ErrorCode = -8509;
        Check("Anderer Fehlercode: nicht abgewiesen, Netz zurück löst Abruf aus", !Refresh.Rejected(other) && Refresh.RetryAfterNetwork(other) && !Refresh.RetryAfterNetwork(fresh), "");

        // Fehler des Zugangs: die letzten Daten bleiben, nur Fehlertext und -code ändern sich (RFE-1)
        var kept = new AccountData(); kept.FetchedAt = now.AddMinutes(-40);
        kept.Children.Add(new ChildData(new Child(1, "Max Muster")));
        kept.Children[0].Lessons.Add(new Lesson());
        AccountData after = Refresh.Failed(kept, "Keine Verbindung.", 0);
        Check("Fehler: Daten bleiben, Fehlertext steht", object.ReferenceEquals(after, kept) && after.Children.Count == 1 && after.Children[0].Lessons.Count == 1 && after.HasData
              && after.Error == "Keine Verbindung." && after.FetchedAt == now.AddMinutes(-40), after.Error);
        Check("Fehler ohne Text: „Unbekannter Fehler“", Refresh.Failed(new AccountData(), null, 7).Error == "Unbekannter Fehler" && Refresh.Failed(new AccountData(), "", 7).ErrorCode == 7, "");
        var rejected = Refresh.Failed(kept, "Benutzername oder Passwort falsch.", -8504);
        Check("Nach -8504 mit alten Daten: Daten bleiben, kein automatischer Abruf mehr", rejected.Children.Count == 1 && Refresh.Rejected(rejected) && !Refresh.Due(true, rejected, now.AddDays(1), never, true, 30), "");
    }
}
