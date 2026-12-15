// Bildschirme: beschreiben, wählen, Arbeitsbereich – reine Rechnung ohne Fenster und ohne System.Windows.Forms (Kern), damit sie sich
// testen lässt. Vorlage: linux/bildschirm.py (und mac/Sources/StundenplanMac/Monitors.swift); Regeln in docs/DESIGN.md, „Größe und
// Bildschirme“, Fälle in gemeinsam/faelle/anordnung.json (Abschnitte bildschirme, anordnung, abstecken, zuordnung).
// Koordinaten wie in den Fällen: Pixel des Desktops, y wächst nach unten, die Lage der linken oberen Ecke relativ zum Desktop (der Hauptbildschirm
// steht unter Windows bei 0, 0). Die Bildschirme liest Monitore.cs.
using System;
using System.Collections.Generic;
using System.Globalization;

namespace StundenplanWidget
{
    /// Ein Bildschirm: Größe und Lage in Pixeln, sein Maßstab und sein Arbeitsbereich (ohne Taskleiste).
    public class Bildschirm
    {
        public int Width, Height, X, Y;
        public bool Primary;
        /// Maßstab in Prozent aus der DPI dieses Bildschirms (Per-Monitor-DPI): 100, 125, 150 …
        public int Scale = 100;
        public Box WorkArea;
        public Bildschirm(int width, int height, int x, int y, bool primary, int scale, Box workArea)
        {
            Width = width; Height = height; X = x; Y = y; Primary = primary; Scale = scale; WorkArea = workArea;
        }
    }

    /// Ein Eintrag der Auswahl „Bildschirm“ im Reiter Anordnung.
    public class BildschirmWahl
    {
        /// Gespeicherter Schlüssel; leer = Hauptbildschirm.
        public string Key = "";
        /// Nummer für die Anzeige (Hauptbildschirm: 1).
        public int Number;
        public string Text = "";
        public override string ToString() { return Text; }
    }

    public static class Bildschirme
    {
        // texte-ausnahme-anfang: Kennungen der Lage zum Hauptbildschirm (gemeinsam/faelle/anordnung.json), keine Anzeige; angezeigt wird SideText
        public const string Links = "links", Rechts = "rechts", Oben = "oben", Unten = "unten";
        // texte-ausnahme-ende

        /// Index des Hauptbildschirms: der als primär gemeldete, sonst der erste; -1 ohne Bildschirme.
        public static int MainIndex(List<Bildschirm> mons)
        {
            for (int i = 0; i < mons.Count; i++) if (mons[i].Primary) return i;
            return mons.Count == 0 ? -1 : 0;
        }

        /// Indizes in der Reihenfolge der Plätze „Bildschirm 1“, „Bildschirm 2“ …: der Hauptbildschirm zuerst, die übrigen wie in der Liste.
        public static List<int> Ordered(List<Bildschirm> mons)
        {
            var list = new List<int>();
            int main = MainIndex(mons);
            if (main < 0) return list;
            list.Add(main);
            for (int i = 0; i < mons.Count; i++) if (i != main) list.Add(i);
            return list;
        }

        /// Nummer des Bildschirms mit diesem Index (Hauptbildschirm: 1).
        public static int Number(List<Bildschirm> mons, int index)
        {
            int at = Ordered(mons).IndexOf(index);
            return (at < 0 ? 0 : at) + 1;
        }

        static string Signed(int n) { return (n < 0 ? "-" : "+") + Math.Abs(n).ToString(CultureInfo.InvariantCulture); }

        /// Schlüssel zum Speichern: Auflösung und Lage zum Hauptbildschirm („2560x1440+1920+0“, „1920x1080-1920+0“). Zwei gleiche Monitore
        /// unterscheidet die Lage; wird alles zusammen verschoben, bleibt der Schlüssel gleich.
        public static string Key(Bildschirm m, Bildschirm main)
        {
            return m.Width.ToString(CultureInfo.InvariantCulture) + "x" + m.Height.ToString(CultureInfo.InvariantCulture) + Signed(m.X - main.X) + Signed(m.Y - main.Y);
        }

        /// Lage zum Hauptbildschirm nach dem Versatz der Mitten; bei gleichem Versatz waagrecht.
        public static string Side(Bildschirm m, Bildschirm main)
        {
            int dx = (m.X * 2 + m.Width) - (main.X * 2 + main.Width);
            int dy = (m.Y * 2 + m.Height) - (main.Y * 2 + main.Height);
            if (Math.Abs(dx) >= Math.Abs(dy)) return dx > 0 ? Rechts : Links;
            return dy > 0 ? Unten : Oben;
        }

        public static string SideText(string side)
        {
            switch (side)
            {
                case Rechts: return Texte.BildschirmLageRechts;
                case Oben: return Texte.BildschirmLageOben;
                case Unten: return Texte.BildschirmLageUnten;
            }
            return Texte.BildschirmLageLinks;
        }

        /// „Bildschirm 2 · 2560 × 1440 · rechts vom Hauptbildschirm“.
        public static string Describe(List<Bildschirm> mons, int index)
        {
            int main = MainIndex(mons);
            if (main < 0) return "";
            var m = mons[index];
            return Texte.EinstBildschirmZeile(Number(mons, index), m.Width, m.Height, SideText(Side(m, mons[main])));
        }

        /// Der Bildschirm, auf dem angeordnet wird (sein Index; -1 ohne Bildschirme), und ob der gespeicherte gefunden wurde. Leer, nicht (mehr)
        /// da oder unbekannt: der Hauptbildschirm (found nur dann false, wenn ein Schlüssel gespeichert war und fehlt). Die Einstellung selbst
        /// bleibt unberührt: kommt der Bildschirm wieder, gilt er wieder.
        public static int Choose(List<Bildschirm> mons, string stored, out bool found)
        {
            found = true;
            int main = MainIndex(mons);
            if (main < 0 || string.IsNullOrEmpty(stored)) return main;
            for (int i = 0; i < mons.Count; i++)
                if (i != main && Key(mons[i], mons[main]) == stored) return i;
            found = false;
            return main;
        }

        /// Der Bildschirm, auf dem der Mittelpunkt eines Fensters liegt (-1, wenn auf keinem).
        public static int Containing(List<Bildschirm> mons, Box w)
        {
            int cx = w.X + FloorDiv(w.W, 2), cy = w.Y + FloorDiv(w.H, 2);
            foreach (int i in Ordered(mons))
            {
                var m = mons[i];
                if (m.X <= cx && cx < m.X + m.Width && m.Y <= cy && cy < m.Y + m.Height) return i;
            }
            return -1;
        }

        /// Der Bildschirm, zu dem ein Fenster gehört: der, auf dem sein Mittelpunkt liegt, sonst der Hauptbildschirm („Frei“: jedes Widget bleibt,
        /// wo es ist; steht es auf keinem Bildschirm, gilt der Hauptbildschirm). -1 ohne Bildschirme.
        public static int OfWindow(List<Bildschirm> mons, Box w)
        {
            int i = Containing(mons, w);
            return i >= 0 ? i : MainIndex(mons);
        }

        /// Die wählbaren Bildschirme – der Hauptbildschirm, dann jeder weitere – und ob der gespeicherte nicht angeschlossen ist. Er bleibt dann als
        /// Auswahl stehen (es gilt der Hauptbildschirm, bis er wieder da ist); storedNumber ist die Nummer, unter der er einmal gespeichert wurde
        /// (0 = unbekannt: die nächste freie).
        public static List<BildschirmWahl> Choices(List<Bildschirm> mons, string stored, int storedNumber, out bool missing)
        {
            var list = new List<BildschirmWahl>();
            var haupt = new BildschirmWahl(); haupt.Text = Texte.EinstBildschirmHaupt; haupt.Number = 1;
            list.Add(haupt);
            int main = MainIndex(mons);
            if (main >= 0)
            {
                var order = Ordered(mons);
                for (int k = 1; k < order.Count; k++)
                {
                    var w = new BildschirmWahl();
                    w.Key = Key(mons[order[k]], mons[main]); w.Number = Number(mons, order[k]); w.Text = Describe(mons, order[k]);
                    list.Add(w);
                }
            }
            missing = !string.IsNullOrEmpty(stored) && list.FindIndex(delegate (BildschirmWahl c) { return c.Key == stored; }) < 0;
            if (missing)
            {
                var w = new BildschirmWahl();
                w.Key = stored; w.Number = storedNumber > 0 ? storedNumber : list.Count + 1; w.Text = Texte.EinstBildschirmFehlt(w.Number);
                list.Add(w);
            }
            return list;
        }

        /// Abrunden (Python //), auch bei negativen Zahlen.
        public static int FloorDiv(int a, int b)
        {
            int q = a / b;
            return (a % b != 0 && ((a < 0) != (b < 0))) ? q - 1 : q;
        }
    }
}
