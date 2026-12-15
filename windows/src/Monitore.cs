// Stundenplan-Widget für Windows – die Bildschirme des Systems lesen (GU-8): Lage, Arbeitsbereich ohne Taskleiste und der Maßstab je Bildschirm aus
// seiner DPI (Per-Monitor-DPI v2, Program.cs). Die Rechnung steht in Bildschirme.cs (Kern); hier ist nur das System.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace StundenplanWidget
{
    public static class Monitore
    {
        [DllImport("user32.dll")]
        static extern IntPtr MonitorFromPoint(Point pt, uint flags);

        [DllImport("shcore.dll")]
        static extern int GetDpiForMonitor(IntPtr monitor, int type, out uint dpiX, out uint dpiY);

        const uint MonitorDefaultToNearest = 2;
        const int MdtEffectiveDpi = 0;

        /// Alle Bildschirme in der Reihenfolge des Systems; ohne Windows (Tests unter Linux) leer.
        public static List<Bildschirm> Lese()
        {
            var list = new List<Bildschirm>();
            Screen[] all;
            try { all = Screen.AllScreens; }
            catch (Exception) { return list; }
            foreach (var s in all)
            {
                Rectangle b = s.Bounds, w = s.WorkingArea;
                list.Add(new Bildschirm(b.Width, b.Height, b.X, b.Y, s.Primary, ScaleOf(b), new Box(w.X, w.Y, w.Width, w.Height)));
            }
            return list;
        }

        /// Maßstab des Bildschirms in Prozent: round_half_up(dpi × 100 / 96); 100, wenn die DPI nicht zu erfahren ist (Windows 7, kein Windows).
        static int ScaleOf(Rectangle bounds)
        {
            if (Environment.OSVersion.Platform != PlatformID.Win32NT) return Groesse.Standard;
            try
            {
                IntPtr m = MonitorFromPoint(new Point(bounds.X + bounds.Width / 2, bounds.Y + bounds.Height / 2), MonitorDefaultToNearest);
                uint x, y;
                if (m != IntPtr.Zero && GetDpiForMonitor(m, MdtEffectiveDpi, out x, out y) == 0 && x > 0) return Groesse.ScaleFromDpi((int)x);
            }
            catch (Exception) { }
            return Groesse.Standard;
        }
    }
}
