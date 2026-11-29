// Tests gegen tools/mock_untis.py (muss auf Port 8765 laufen). Bauen und starten siehe windows/README.md.
using System;
using System.Collections.Generic;
using StundenplanWidget;
class T {
    static int fails = 0;
    static void Check(string name, bool ok, string info) { Console.WriteLine((ok ? "PASS " : "FAIL ") + name + "  " + info); if (!ok) fails++; }
    static void Main() {
        var c = new UntisClient("http://127.0.0.1:8765", "gym-musterstadt");
        c.Login("max", "geheim");
        var all = c.GetTimetable(c.PersonId, c.PersonType, new DateTime(2026,11,30), new DateTime(2026,12,13));
        Timetable.ApplyTimegrid(all, c.GetTimegrid());
        c.Logout();
        Func<DateTime, DayView> pick = delegate(DateTime now) { return Timetable.PickDay(all, now); };
        DayView v;
        v = pick(new DateTime(2026,11,30,7,0,0)); Check("Mo 07:00 heute", v.IsToday && v.Title=="Heute" && v.Lessons.Count==5, v.Title+" "+v.DateText+" n="+v.Lessons.Count);
        v = pick(new DateTime(2026,11,30,15,29,0)); Check("Mo 15:29 heute", v.IsToday, v.Title);
        v = pick(new DateTime(2026,11,30,15,30,0)); Check("Mo 15:30 morgen", v.Title=="Morgen" && v.Date==new DateTime(2026,12,1), v.Title+" "+v.DateText);
        v = pick(new DateTime(2026,12,3,11,19,0)); Check("Do 11:19 heute (Sport entfällt)", v.IsToday, v.Title);
        v = pick(new DateTime(2026,12,3,11,20,0)); Check("Do 11:20 morgen", v.Title=="Morgen", v.Title+" "+v.DateText);
        v = pick(new DateTime(2026,12,4,12,25,0)); Check("Fr 12:25 -> Montag", v.Title=="Montag" && v.Date==new DateTime(2026,12,7), v.Title+" "+v.DateText);
        v = pick(new DateTime(2026,12,5,9,0,0)); Check("Sa -> Montag", v.Title=="Montag", v.Title);
        v = pick(new DateTime(2026,12,13,9,0,0)); Check("ausserhalb -> leer", !v.HasDay, v.HasDay.ToString());
        v = pick(new DateTime(2026,11,30,7,0,0));
        var l0 = v.Lessons[0]; Check("Doppelstunde 1-2", l0.PeriodFrom=="1" && l0.PeriodTo=="2" && l0.Start==800 && l0.End==930, l0.PeriodFrom+"-"+l0.PeriodTo+" "+l0.Start+"-"+l0.End);
        Check("Entfall", v.Lessons[1].Cancelled && v.Lessons[1].Info.Contains("Fortbildung"), v.Lessons[1].Info);
        Check("Raumänderung", v.Lessons[2].RoomChanged && v.Lessons[2].RoomOrg=="101", v.Lessons[2].RoomOrg);
        v = pick(new DateTime(2026,12,1,7,0,0));
        Check("Vertretung", v.Lessons[1].TeacherChanged && v.Lessons[1].TeacherOrg=="WEB" && v.Lessons[1].Irregular, v.Lessons[1].TeacherOrg);
        // Fehlerfälle
        try { var x = new UntisClient("127.0.0.1:8765", "gym-musterstadt"); Check("Normalize ohne Schema -> https", x.BaseUrl=="https://127.0.0.1:8765", x.BaseUrl); } catch (Exception e) { Check("Normalize", false, e.Message); }
        Check("SchoolFromUrl", UntisClient.SchoolFromUrl("https://nessa.webuntis.com/WebUntis/?school=gym+abc%2Dx#/basic/login")=="gym abc-x", UntisClient.SchoolFromUrl("https://nessa.webuntis.com/WebUntis/?school=gym+abc%2Dx#/basic/login"));
        Check("NormalizeServer URL", UntisClient.NormalizeServer("https://nessa.webuntis.com/WebUntis/?school=x#/a")=="https://nessa.webuntis.com", UntisClient.NormalizeServer("https://nessa.webuntis.com/WebUntis/?school=x#/a"));
        try { var x = new UntisClient("http://127.0.0.1:8765", "gym-musterstadt"); x.Login("max", "falsch"); Check("bad pw", false, ""); } catch (UntisException e) { Check("bad pw", e.Code==-8504, e.Message); }
        try { var x = new UntisClient("http://127.0.0.1:8765", "falsch"); x.Login("max", "geheim"); Check("bad school", false, ""); } catch (UntisException e) { Check("bad school", e.Code==-8500, e.Message); }
        try { var x = new UntisClient("http://127.0.0.1:1", "x"); x.Login("max", "geheim"); Check("no conn", false, ""); } catch (UntisException e) { Check("no conn", e.Code==0, e.Message); }
        Environment.SetEnvironmentVariable("STUNDENPLAN_WIDGET_SEARCH_URL", "http://127.0.0.1:8765/schoolquery2");
        var s = UntisClient.SearchSchools("Muster"); Check("Schulsuche", s.Count==1 && s[0].LoginName=="gym-musterstadt", s.Count > 0 ? s[0].ToString() : "");
        try { UntisClient.SearchSchools("ab"); Check("Suche zu kurz", false, ""); } catch (UntisException e) { Check("Suche zu kurz", true, e.Message); }
        Console.WriteLine(fails == 0 ? "ALL OK" : fails + " FAILED");
    }
}
