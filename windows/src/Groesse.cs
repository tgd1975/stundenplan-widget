// Größe je Widget (`scale`) und Maßstab eines Bildschirms – reine Rechnung ohne Fenster, damit sie sich testen lässt (Kern).
// Vorlage: norm_scale, scaled und window_scaled in linux/konfig.py; Regeln in docs/DESIGN.md, „Größe und Bildschirme“, Fälle in
// gemeinsam/faelle/anordnung.json (Abschnitte groesse und fenster). Alle Maße in Pixeln.
using System;

namespace StundenplanWidget
{
    public static class Groesse
    {
        public const int Min = 70, Max = 130, Step = 5, Standard = 100;

        /// Größe aus einer gelesenen Zahl: auf den nächsten Fünfer gerundet (ab .5 aufwärts), zwischen 70 und 130; nan und inf ergeben 100.
        public static int Norm(double value)
        {
            if (double.IsNaN(value) || double.IsInfinity(value)) return Standard;
            double steps = Math.Floor(value / Step + 0.5) * Step;
            return (int)Math.Min(Max, Math.Max(Min, steps));
        }

        /// Größe aus einem gelesenen Wert (JSON, Einstellung): alles, was keine Zahl ist (fehlt, Text, Wahrheitswert, Liste), ergibt 100.
        public static int Norm(object value)
        {
            if (value is bool || value == null) return Standard;
            if (value is int) return Norm((double)(int)value);
            if (value is long) return Norm((double)(long)value);
            if (value is double) return Norm((double)value);
            if (value is float) return Norm((double)(float)value);
            if (value is decimal) return Norm((double)(decimal)value);
            return Standard;
        }

        /// Eine Stufe größer beziehungsweise kleiner, in den Grenzen von 70 bis 130.
        public static int Bigger(int scale) { return Norm((double)(scale + Step)); }
        public static int Smaller(int scale) { return Norm((double)(scale - Step)); }

        /// value × percent / 100 auf ganze Pixel, ab .5 aufwärts; bei negativen Werten gespiegelt (ihr Betrag wird gerundet).
        public static int Scaled(int value, int percent)
        {
            long n = ((long)Math.Abs(value) * percent + 50) / 100;
            return (int)(value < 0 ? -n : n);
        }

        /// Breite oder Höhe eines Fensters: Grundwert × Größe × Maßstab des Bildschirms, **einmal** gerundet (ab .5 aufwärts) – nicht erst mit
        /// der Größe und dann noch einmal mit dem Maßstab (352 × 130 % × 150 % ergibt 686, zweimal gerundet 687).
        public static int WindowScaled(int value, int scale, int percent)
        {
            long n = ((long)Math.Abs(value) * scale * percent + 5000) / 10000;
            return (int)(value < 0 ? -n : n);
        }

        /// Ein Zahlenwert auf ganze Pixel, ab .5 aufwärts (bei negativen gespiegelt); die Epsilon fängt Kommafehler wie 2,4999999 ab.
        public static int Round(double v)
        {
            double a = Math.Floor(Math.Abs(v) + 0.5 + 1e-9);
            return (int)(v < 0 ? -a : a);
        }

        /// Maßstab eines Bildschirms in Prozent aus seiner DPI (96 dpi = 100 %, 144 = 150 %): `round_half_up(dpi × 100 / 96)`.
        public static int ScaleFromDpi(int dpi)
        {
            return (int)(((long)Math.Max(0, dpi) * 100 + 48) / 96);
        }
    }
}
