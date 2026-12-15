// Stundenplan-Widget für Windows – echte Widgets im Widget-Board (Win+W) und am Sperrbildschirm (GU-4).
// Was eine Karte ist, wie groß sie ist, was sie zeigt und wie sie sich einstellen lässt – ohne Oberfläche, ohne Zeichnen und
// ohne Windows App SDK (Karten.cs liegt im Kern; das Zeichnen steht in KartenBild.cs, das Board in anbieter/).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace StundenplanWidget
{
    /// Eine Art von Widget im Board: Kennung in der Paketbeschreibung, Art des Fensters am Schreibtisch, angebotene Größen.
    public class KartenArt
    {
        public readonly string Id, Kind;
        public readonly string[] Groessen;

        public KartenArt(string id, string kind, params string[] groessen) { Id = id; Kind = kind; Groessen = groessen; }

        public string Name { get { return Config.KindTitle(Kind); } }

        /// Der Satz in der Widget-Auswahl des Systems.
        public string Info
        {
            get
            {
                switch (Kind)
                {
                    case "next": return Texte.WidgetartNaechsteStundeInfo;
                    case "timetable": return Texte.WidgetartStundenplanInfo;
                    case "homework": return Texte.WidgetartHausuebungenInfo;
                    case "exams": return Texte.WidgetartTestsInfo;
                    case "classreg": return Texte.WidgetartKlassenbuchInfo;
                    case "absences": return Texte.WidgetartAbwesenheitenInfo;
                    case "messages": return Texte.WidgetartMitteilungenInfo;
                    case "overview": return Texte.WidgetartUebersichtInfo;
                    case "all": return Texte.WidgetartSammelInfo;
                }
                return Name;
            }
        }

        /// Windows bietet ein Widget am Sperrbildschirm an, wenn es die Größe „klein“ hat (SBE-5): wer nichts Heikles zeigen
        /// darf, bietet „klein“ nicht an.
        public bool Sperrbildschirm { get { return Array.IndexOf(Groessen, Karten.Klein) >= 0; } }
    }

    /// Maße der Karten an einer einzigen Stelle. Microsoft nennt für das Board keine Pixelmaße der Karte. Belegt (Windows-App-Doku
    /// „Integrate with the widget picker“) ist nur die Größe des Auswahlbilds der mittleren Karte: 300 × 304. Dass die mittlere Karte
    /// ebenso groß ist, ist angenommen; klein und groß sind daraus abgeleitet (halbe Breite und Höhe bzw. doppelte Höhe, dazu die Lücke
    /// zwischen Karten). Nichts davon ist am echten PC gemessen (TD-106). Die Karte zeigt unser Bild in der Breite des Inhalts; stimmt die
    /// Höhe nicht, ändert man nur diese Tabelle.
    public static class KartenMasse
    {
        public const int Rand = 16, Kopf = 48, Aktionen = 40, Luecke = 12;
        /// Das Bild wird in dieser Dichte gezeichnet (Pixel je Maßeinheit der Karte): scharf bei 150 und 200 % Skalierung.
        public const int Dichte = 2;

        /// Größe der Karte in Maßeinheiten (epx) bei 100 %: Breite, Höhe.
        public static int KarteBreite(string groesse) { return groesse == Karten.Klein ? (300 - Luecke) / 2 : 300; }
        public static int KarteHoehe(string groesse)
        {
            if (groesse == Karten.Klein) return (304 - Luecke) / 2;
            if (groesse == Karten.Gross) return 2 * 304 + Luecke;
            return 304;
        }

        /// Fläche des Bildes in der Karte: ohne Rand, ohne den Kopf mit Name und Symbol und – bei mittel und groß – ohne die Zeile mit Knöpfen.
        public static int Breite(string groesse) { return KarteBreite(groesse) - 2 * Rand; }
        public static int Hoehe(string groesse) { return KarteHoehe(groesse) - Kopf - Rand - (groesse == Karten.Klein ? 0 : Aktionen); }

        /// Schriftgröße des Bildes in Prozent (wie die Größe je Widget am Schreibtisch): Maße, Schrift und Abstände wachsen und schrumpfen gemeinsam.
        /// Mittel und groß 80 %, damit das Fach 12 epx hoch ist wie bei den iPhone-Widgets und die längste Zeile des Stundenplans (Fach, Marke, Raum)
        /// in 268 epx Breite ohne Kürzen passt; klein 70 %, damit „Jetzt“ und „Dann“ hineinpassen. Seit GU-8 wächst auch die Schrift mit der Dichte.
        public static int Schrift(string groesse) { return groesse == Karten.Klein ? 70 : 80; }
    }

    /// Der Zustand eines Widgets im Board (je Karte einer): was das Board in CustomState aufbewahrt und beim Neustart zurückgibt.
    /// Es sind nur Einstellungen des Widgets, nie Zugang, Passwort oder Sitzung (SI-1, SI-3, SI-4).
    public class KartenZustand
    {
        public string Id = "", ArtId = "", Groesse = Karten.Mittel, ChildKey = "";
        public int KidIndex;
        public bool Compact, Overdue;
        public int HideExcused = Views.HideExcusedDays, HideRead = Views.HideReadDays;
        public List<string> Sections = new List<string>();
        /// „Widget anpassen“ ist offen (nur im Speicher, wird nicht aufbewahrt).
        public bool Anpassen;
        /// Zuletzt gesendeter Stand: nur senden, wenn sich etwas ändert.
        public string Gesendet = "";

        public KartenArt Art { get { return Karten.Art(ArtId); } }
        public string Kind { get { return Art != null ? Art.Kind : "timetable"; } }

        public static KartenZustand Neu(string id, string artId, string groesse)
        {
            var z = new KartenZustand();
            z.Id = id; z.ArtId = artId; z.Groesse = Karten.Groesse(groesse);
            z.Compact = WidgetDef.CompactDefault(z.Kind);
            return z;
        }

        /// Für CustomState: „v=1;kid=…“ – Werte ohne „;“ und „=“.
        public string Speichern()
        {
            var inv = CultureInfo.InvariantCulture;
            return "v=1;child=" + ChildKey + ";kid=" + KidIndex.ToString(inv) + ";compact=" + (Compact ? "1" : "0") + ";overdue=" + (Overdue ? "1" : "0")
                + ";excused=" + HideExcused.ToString(inv) + ";read=" + HideRead.ToString(inv) + ";sections=" + string.Join(",", Sections.ToArray());
        }

        /// Liest CustomState; Unbekanntes und Fehlerhaftes bleibt bei der Vorgabe (der Text kommt von einer fremden Stelle).
        public void Laden(string text)
        {
            if (string.IsNullOrEmpty(text) || text.Length > 2000) return;
            var map = new Dictionary<string, string>();
            foreach (string part in text.Split(';'))
            {
                int eq = part.IndexOf('=');
                if (eq > 0) map[part.Substring(0, eq)] = part.Substring(eq + 1);
            }
            string v;
            if (!map.TryGetValue("v", out v) || v != "1") return;
            if (map.TryGetValue("child", out v) && Karten.KindKeyOk(v)) ChildKey = v;
            if (map.TryGetValue("kid", out v)) KidIndex = Math.Max(0, Zahl(v, 0));
            if (map.TryGetValue("compact", out v)) Compact = v == "1";
            if (map.TryGetValue("overdue", out v)) Overdue = v == "1";
            if (map.TryGetValue("excused", out v)) HideExcused = Views.HideDays(Zahl(v, -1), Views.HideExcusedDays);
            if (map.TryGetValue("read", out v)) HideRead = Views.HideDays(Zahl(v, -1), Views.HideReadDays);
            if (map.TryGetValue("sections", out v)) Sections = Karten.Bereiche(v);
        }

        static int Zahl(string s, int fallback)
        {
            int n;
            return int.TryParse(s, NumberStyles.Integer, CultureInfo.InvariantCulture, out n) ? n : fallback;
        }

        /// Das Widget, das der Painter zeichnet: Einstellungen der Karte, Breite und Höhe der Fläche in der Karte (feste Höhe: ganze Einträge
        /// und „+ N weitere“). Stundenplan und Sammel sind in klein und mittel kompakt (eine Zeile je Stunde), groß zeigt auch die Hinweise.
        public WidgetDef ZuWidget(string groesse)
        {
            var w = new WidgetDef();
            w.Id = Id; w.Kind = Kind; w.ChildKey = ChildKey;
            w.Sections = new List<string>(Sections);
            w.Compact = Compact || ((Kind == "timetable" || Kind == "all") && groesse != Karten.Gross);
            w.Overdue = Overdue; w.HideExcused = HideExcused; w.HideRead = HideRead;
            w.Karte = groesse;
            int pct = KartenMasse.Schrift(groesse);
            w.Width = (int)Math.Round(KartenMasse.Breite(groesse) * 100.0 / pct);
            w.Height = (int)Math.Round(KartenMasse.Hoehe(groesse) * 100.0 / pct);
            return w;
        }
    }

    public static class Karten
    {
        public const string Klein = "small", Mittel = "medium", Gross = "large";

        /// Alle neun Arten mit den Größen aus konzepte/erledigt/gesamt.md („Was der Nutzer bekommt“). Klassenbuch, Abwesenheiten,
        /// Mitteilungen, Übersicht und Sammel haben kein „klein“ und stehen deshalb nie am Sperrbildschirm (SBE-5).
        // texte-ausnahme-anfang: Kennungen der Arten (Name in AppxManifest.xml und Zustand), keine Anzeige; angezeigt wird KartenArt.Name
        public static readonly KartenArt[] Arten = {
            new KartenArt("NaechsteStunde", "next", Klein, Mittel),
            new KartenArt("Stundenplan", "timetable", Klein, Mittel, Gross),
            new KartenArt("Tests", "exams", Klein, Mittel, Gross),
            new KartenArt("Hausuebungen", "homework", Klein, Mittel, Gross),
            new KartenArt("Klassenbuch", "classreg", Mittel, Gross),
            new KartenArt("Abwesenheiten", "absences", Mittel, Gross),
            new KartenArt("Mitteilungen", "messages", Mittel, Gross),
            new KartenArt("Uebersicht", "overview", Mittel, Gross),
            new KartenArt("Sammel", "all", Mittel, Gross),
        };
        // texte-ausnahme-ende

        public static KartenArt Art(string id)
        {
            foreach (var a in Arten) if (a.Id == id) return a;
            return null;
        }

        /// Die Größe, die das Board meldet („small“, „medium“, „large“, auch „Small“), sonst „mittel“.
        public static string Groesse(string text)
        {
            string t = (text ?? "").ToLowerInvariant();
            return t == Klein || t == Gross ? t : Mittel;
        }

        /// Ein Schlüssel „Zugang:Schüler“ besteht nur aus Buchstaben, Ziffern, „:“, „_“ und „-“ (der Text kommt von außen).
        public static bool KindKeyOk(string key)
        {
            if (key == null || key.Length > 80) return false;
            foreach (char c in key)
                if (!(c >= 'a' && c <= 'z') && !(c >= 'A' && c <= 'Z') && !(c >= '0' && c <= '9') && c != ':' && c != '_' && c != '-') return false;
            return true;
        }

        /// „timetable,exams“ → bekannte Bereiche in fester Reihenfolge (wie Config, leer = alle).
        public static List<string> Bereiche(string text)
        {
            var given = new List<string>((text ?? "").Split(','));
            var list = new List<string>();
            foreach (string s in Views.Sections) if (given.Contains(s)) list.Add(s);
            return list;
        }

        // ------------------------------------------------------------ Was die Karte zeigt

        /// Die Karte zeigt nur, was das Widget am Schreibtisch auch zeigt – in der Form der Größe: „klein“ nimmt vom Nächste-Stunde-Widget
        /// Jetzt und Dann, vom Stundenplan die nächsten Stunden; Tests zeigen in „klein“ und „mittel“ die Art, aber keinen Stoff, Hausübungen
        /// keinen Text. Den Namen des Widgets zeigt schon der Rahmen von Windows, die Pfeile zum Wechseln des Kindes sind die Knöpfe
        /// der Karte (Karten.Vorlage): im Bild stehen weder der doppelte Name noch Pfeile.
        public static void Reduziere(Shown s, WidgetDef def, string groesse)
        {
            bool wechsel = s.Switchable;   // die Karte hat die Knöpfe zum Wechseln des Kindes (KartenDienst), im Bild stehen keine Pfeile
            s.Switchable = false;
            if (s.Title == Config.KindTitle(def.Kind) || (def.Kind == "timetable" && s.Title == Texte.BereichStundenplan)) s.Title = "";
            if (groesse == Klein)
            {
                // Die Karte ist klein: nur das, was der Inhalt braucht, und sie steht auch am Sperrbildschirm (SBE-5), wo sie jeder sieht, der das Gerät
                // in die Hand nimmt. Kind wechseln gibt es dort nicht (keine Knöpfe); wo mehrere Kinder sind, steht immer der Vorname (SBE-6), nie der
                // ganze Name. Der Stand steht nur ab dem Vortag (wie am iPhone, Present.standInfo), sonst fällt er weg; der Schmuck entfällt.
                if (!s.StatusOld) s.Status = "";
                s.Ornament = "";
                s.KidName = Views.FirstName(s.KidName);
                if (def.Kind == "timetable") { if (s.ShowKid) { s.Right = s.KidName; s.ShowKid = false; } }   // „Heute“/„Morgen“ bleibt, es zeigt den Tag
                else { s.Title = ""; s.Right = ""; }
                // Fehler nur als kurzer Satz, ohne Einzelheiten: kein Benutzername, kein Server, kein Text von WebUntis (Present.card am iPhone)
                bool fehler = s.Errors.Count > 0;
                foreach (var b in s.Blocks) if (b.Error.Length > 0) { fehler = true; b.Error = ""; }
                s.Errors.Clear();
                if (fehler) s.Errors.Add(Texte.SperrFehler);
            }
            // Mittel: das Kind steht in der Titelzeile (rechts) statt in einer eigenen Zeile, wie in klein; „1/2“ entfällt, die Knöpfe der Karte zeigen es
            if (groesse == Mittel && wechsel && s.ShowKid && s.Title.Length > 0) { s.Right = s.KidName; s.ShowKid = false; }
            foreach (var b in s.Blocks)
            {
                if (b.Next != null && groesse == Klein && b.Next.Count > 2) b.Next.RemoveRange(2, b.Next.Count - 2);
                if (b.Lessons != null && groesse == Klein && b.Focus > 0 && b.Focus < b.Lessons.Count)
                {
                    b.Lessons.RemoveRange(0, b.Focus);   // schon vorbei: die nächsten Stunden stehen oben
                    b.Focus = 0;
                }
                // Klein: Stunden mit Beginn statt „von–bis“ (wie am iPhone, wo „bis“ in Zeile 2 steht), nirgends eine Detailzeile
                if (b.Lessons != null && groesse == Klein)
                    foreach (var l in b.Lessons)
                    {
                        int i = l.Start.IndexOf(Texte.VonBis("", "")); // der Gedankenstrich zwischen von und bis
                        if (i > 0) l.Start = l.Start.Substring(0, i);
                        l.End = ""; l.Detail = "";
                    }
                if (b.Entries != null && ((groesse == Klein && def.Kind != "exams") || (groesse == Mittel && (def.Kind == "homework" || def.Kind == "messages" || def.Kind == "overview" || def.Kind == "classreg" || def.Kind == "absences"))))
                    foreach (var e in b.Entries) e.Detail = "";   // „groß“ zeigt den Text; Tests zeigen in klein und mittel die Art (Present), Stoff nur in groß; mittel zeigt nur die Titelzeile wie das iPhone
            }
        }

        /// Der Inhalt als Text für die Sprachausgabe (altText des Bildes): Kopf, dann Zeile für Zeile, wie das Bild.
        public static string AltText(Shown s)
        {
            var lines = new List<string>();
            Zeile(lines, s.Title + (s.Right.Length > 0 ? " " + s.Right : ""));
            if (s.ShowKid) Zeile(lines, s.KidName);
            Zeile(lines, s.NamesLine);
            foreach (var b in s.Blocks)
            {
                Zeile(lines, b.Heading);
                Zeile(lines, b.NextHead);
                if (b.Next != null)
                    foreach (var n in b.Next) Zeile(lines, Verbinde(" ", n.Label, n.Subject, n.Teacher, n.Room, n.When, n.Change));
                if (b.Lessons != null)
                    foreach (var l in b.Lessons) Zeile(lines, Verbinde(" ", l.Period, l.Start + (l.End.Length > 0 ? "–" + l.End : ""), l.Subject, l.Room, l.Pill, l.Detail));
                if (b.Entries != null)
                    foreach (var e in b.Entries) Zeile(lines, Verbinde(" ", e.Left, e.Symbol, e.Title, e.Right, e.Detail));
                Zeile(lines, b.Empty);
                Zeile(lines, b.Footer);
                Zeile(lines, b.Error);
            }
            foreach (string e in s.Errors) Zeile(lines, e);
            Zeile(lines, s.Status);
            return string.Join("\n", lines.ToArray());
        }

        static void Zeile(List<string> lines, string text)
        {
            if (!string.IsNullOrEmpty(text)) lines.Add(text);
        }

        static string Verbinde(string sep, params string[] teile)
        {
            var list = new List<string>();
            foreach (string t in teile) if (!string.IsNullOrEmpty(t)) list.Add(t);
            return string.Join(sep, list.ToArray());
        }

        // ------------------------------------------------------------ Vorlagen (Adaptive Cards)

        const string Kopf = "\"type\":\"AdaptiveCard\",\"$schema\":\"http://adaptivecards.io/schemas/adaptive-card.json\",\"version\":\"1.5\"";

        // Das Bild in der Breite der Karte, hell oder dunkel nach dem Thema des Boards; ist es in beiden Themen gleich (Hell oder Dunkel fest
        // gewählt, Goth), steht nur eines da. Tippen öffnet WebUntis, ohne Zugang das Einstellungsfenster – beides nur, solange der Benutzer
        // angemeldet ist (isUserContextAuthenticated): am Sperrbildschirm öffnet ein Tippen nichts, auch kein Fenster hinter der Sperre.
        static string Bild(string aktion, string bedingung)
        {
            string aktionTeil = aktion.Length > 0 ? "\"selectAction\":" + aktion + "," : "";
            return "{\"type\":\"Container\",\"$when\":\"${" + bedingung + "}\"," + aktionTeil + "\"items\":["
                + "{\"type\":\"Image\",\"url\":\"${bildHell}\",\"size\":\"Stretch\",\"altText\":\"${alt}\",\"$when\":\"${$host.hostTheme != 'dark' || gleich}\"},"
                + "{\"type\":\"Image\",\"url\":\"${bildDunkel}\",\"size\":\"Stretch\",\"altText\":\"${alt}\",\"$when\":\"${$host.hostTheme == 'dark' && !gleich}\"}]}";
        }

        /// Die Karte: Bild, darunter Knöpfe (nicht in „klein“ und nicht, wenn das Board keine Aktionen erlaubt, etwa am Sperrbildschirm).
        public static readonly string Vorlage = "{" + Kopf + ",\"body\":["
            + Bild("{\"type\":\"Action.OpenUrl\",\"url\":\"${url}\"}", "!einrichten && $host.isUserContextAuthenticated")
            + "," + Bild("{\"type\":\"Action.Execute\",\"verb\":\"einstellungen\"}", "einrichten && $host.isUserContextAuthenticated")
            + "," + Bild("", "!$host.isUserContextAuthenticated")
            + "],\"actions\":["
            + "{\"type\":\"Action.Execute\",\"title\":\"\\u25C0\",\"verb\":\"kind-\",\"$when\":\"${wechsel && $host.widgetSize != 'small' && $host.isUserContextAuthenticated}\"},"
            + "{\"type\":\"Action.Execute\",\"title\":\"\\u25B6\",\"verb\":\"kind+\",\"$when\":\"${wechsel && $host.widgetSize != 'small' && $host.isUserContextAuthenticated}\"},"
            + "{\"type\":\"Action.Execute\",\"title\":\"${einstellungen}\",\"verb\":\"einstellungen\",\"$when\":\"${$host.widgetSize != 'small' && $host.isUserContextAuthenticated}\"}"
            + "]}";

        /// „Widget anpassen“: Kind (oder alle) und die Optionen, die das Fenster am Schreibtisch je Widget hat. Zugänge, Design und Feste
        /// gibt es hier nicht – sie stehen im Einstellungsfenster der App (Zugänge werden nie in einer Karte eingegeben).
        public static readonly string AnpassenVorlage = "{" + Kopf + ",\"body\":["
            + "{\"type\":\"TextBlock\",\"text\":\"${titel}\",\"weight\":\"Bolder\",\"wrap\":true},"
            + "{\"type\":\"Input.ChoiceSet\",\"id\":\"kind\",\"label\":\"${kindTitel}\",\"value\":\"${kindWert}\",\"style\":\"compact\",\"$when\":\"${zeigeKind}\",\"choices\":["
            + "{\"$data\":\"${kinder}\",\"title\":\"${titel}\",\"value\":\"${wert}\"}]},"
            + "{\"type\":\"Input.Toggle\",\"id\":\"compact\",\"title\":\"${compactTitel}\",\"value\":\"${compactWert}\",\"valueOn\":\"1\",\"valueOff\":\"0\",\"$when\":\"${zeigeCompact}\"},"
            + "{\"type\":\"Input.Toggle\",\"id\":\"overdue\",\"title\":\"${overdueTitel}\",\"value\":\"${overdueWert}\",\"valueOn\":\"1\",\"valueOff\":\"0\",\"$when\":\"${zeigeOverdue}\"},"
            + "{\"type\":\"Input.ChoiceSet\",\"id\":\"excused\",\"label\":\"${excusedTitel}\",\"value\":\"${excusedWert}\",\"style\":\"compact\",\"$when\":\"${zeigeExcused}\",\"choices\":["
            + "{\"$data\":\"${tage}\",\"title\":\"${titel}\",\"value\":\"${wert}\"}]},"
            + "{\"type\":\"Input.ChoiceSet\",\"id\":\"read\",\"label\":\"${readTitel}\",\"value\":\"${readWert}\",\"style\":\"compact\",\"$when\":\"${zeigeRead}\",\"choices\":["
            + "{\"$data\":\"${tage}\",\"title\":\"${titel}\",\"value\":\"${wert}\"}]},"
            + "{\"type\":\"TextBlock\",\"text\":\"${bereicheTitel}\",\"$when\":\"${zeigeBereiche}\"},"
            + "{\"$data\":\"${bereiche}\",\"type\":\"Input.Toggle\",\"id\":\"${id}\",\"title\":\"${titel}\",\"value\":\"${wert}\",\"valueOn\":\"1\",\"valueOff\":\"0\"}"
            + "],\"actions\":[{\"type\":\"Action.Execute\",\"title\":\"${fertig}\",\"verb\":\"fertig\"}]}";

        /// Die Daten zur Karte (ohne Zugangsdaten): zwei Bilder als data:-PNG, Text für die Sprachausgabe, Adresse von WebUntis.
        public static string Daten(byte[] hell, byte[] dunkel, string alt, string url, bool einrichten, bool wechsel)
        {
            bool gleich = dunkel == null || Gleich(hell, dunkel);
            var d = new Dictionary<string, object>();
            d["bildHell"] = DataUri(hell);
            d["bildDunkel"] = gleich ? "" : DataUri(dunkel);
            d["gleich"] = gleich;
            d["alt"] = alt;
            d["url"] = url;
            d["einrichten"] = einrichten;
            d["wechsel"] = wechsel;
            d["einstellungen"] = Texte.MenueEinstellungen;
            return Json.Write(d);
        }

        public static string DataUri(byte[] png) { return "data:image/png;base64," + Convert.ToBase64String(png); }

        static bool Gleich(byte[] a, byte[] b)
        {
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }

        /// Die Daten zu „Widget anpassen“: was zur Art gehört (Kompakt, Überfällige, Ausblenden, Bereiche) und die Kinder.
        public static string AnpassenDaten(KartenZustand z, Board board)
        {
            var d = new Dictionary<string, object>();
            string kind = z.Kind;
            d["titel"] = z.Art != null ? z.Art.Name : "";
            d["fertig"] = Texte.EinstFertig;
            var def = z.ZuWidget(z.Groesse);
            var keys = new List<string>();
            var kinder = new List<object>();
            kinder.Add(Wahl(Present.Together(def) ? Texte.EinstKindAlleZusammen : Texte.EinstKindAlleKinder, "alle"));
            foreach (var k in board.AllKids())
            {
                keys.Add(k.Key);
                kinder.Add(Wahl(k.Name + (k.Data.Child.ClassName.Length > 0 ? " (" + k.Data.Child.ClassName + ")" : ""), k.Key));
            }
            d["zeigeKind"] = Views.KidChoiceShown(keys);
            d["kindTitel"] = Texte.EinstKind;
            d["kindWert"] = z.ChildKey.Length == 0 ? "alle" : z.ChildKey;
            d["kinder"] = kinder;
            d["zeigeCompact"] = kind == "timetable" || kind == "all";
            d["compactTitel"] = Texte.EinstKompakt; d["compactWert"] = z.Compact ? "1" : "0";
            d["zeigeOverdue"] = kind == "homework" || kind == "all";
            d["overdueTitel"] = Texte.EinstUeberfaellige; d["overdueWert"] = z.Overdue ? "1" : "0";
            d["zeigeExcused"] = kind == "absences" || kind == "all";
            d["excusedTitel"] = Texte.EinstEntschuldigteAusblenden; d["excusedWert"] = z.HideExcused.ToString(CultureInfo.InvariantCulture);
            d["zeigeRead"] = kind == "messages" || kind == "all";
            d["readTitel"] = Texte.EinstGeleseneAusblenden; d["readWert"] = z.HideRead.ToString(CultureInfo.InvariantCulture);
            var tage = new List<object>();
            foreach (int t in Views.HideChoices)
                tage.Add(Wahl(t > 0 ? Texte.EinstAusblendenNach(t) : Texte.EinstAusblendenNie, t.ToString(CultureInfo.InvariantCulture)));
            d["tage"] = tage;
            d["zeigeBereiche"] = kind == "all";
            d["bereicheTitel"] = Texte.EinstBereiche;
            var gewaehlt = Views.ShownSections(z.Sections);
            var bereiche = new List<object>();
            foreach (string s in Views.Sections)
            {
                var b = new Dictionary<string, object>();
                b["id"] = "sec_" + s; b["titel"] = Views.SectionTitle(s); b["wert"] = gewaehlt.Contains(s) ? "1" : "0";
                bereiche.Add(b);
            }
            d["bereiche"] = bereiche;
            return Json.Write(d);
        }

        static Dictionary<string, object> Wahl(string titel, string wert)
        {
            var d = new Dictionary<string, object>();
            d["titel"] = titel; d["wert"] = wert;
            return d;
        }

        /// Die Eingaben aus „Widget anpassen“ (JSON der Karte) in den Zustand übernehmen. Der Text kommt von außen: nur Bekanntes
        /// wird übernommen, ein Kind nur, wenn es das gibt.
        public static void Uebernimm(KartenZustand z, string json, Board board)
        {
            if (string.IsNullOrEmpty(json) || json.Length > 20000) return;
            Dictionary<string, object> map;
            try { map = Json.Parse(json) as Dictionary<string, object>; }
            catch (FormatException) { return; }
            if (map == null) return;
            string v;
            if (Wert(map, "kind", out v))
            {
                if (v == "alle") z.ChildKey = "";
                else foreach (var k in board.AllKids()) if (k.Key == v) { z.ChildKey = v; break; }
                z.KidIndex = 0;
            }
            if (Wert(map, "compact", out v)) z.Compact = v == "1";
            if (Wert(map, "overdue", out v)) z.Overdue = v == "1";
            int n;
            if (Wert(map, "excused", out v) && int.TryParse(v, NumberStyles.Integer, CultureInfo.InvariantCulture, out n)) z.HideExcused = Views.HideDays(n, z.HideExcused);
            if (Wert(map, "read", out v) && int.TryParse(v, NumberStyles.Integer, CultureInfo.InvariantCulture, out n)) z.HideRead = Views.HideDays(n, z.HideRead);
            bool irgendeiner = false;
            var gewaehlt = new List<string>();
            foreach (string s in Views.Sections)
                if (Wert(map, "sec_" + s, out v)) { irgendeiner = true; if (v == "1") gewaehlt.Add(s); }
            if (irgendeiner && gewaehlt.Count > 0)
                z.Sections = gewaehlt.Count == Views.Sections.Length ? new List<string>() : gewaehlt;
        }

        static bool Wert(Dictionary<string, object> map, string key, out string v)
        {
            object o;
            v = "";
            if (!map.TryGetValue(key, out o) || o == null) return false;
            v = Convert.ToString(o, CultureInfo.InvariantCulture);
            return true;
        }
    }
}
