// Stundenplan-Widget für Windows – der Dienst hinter den Karten im Widget-Board (GU-4): hält den Zustand jedes angehefteten Widgets,
// rechnet Bild, Text und Karte aus den Daten der App und gibt sie an das Board weiter. Er lädt nichts selbst – das tut die App
// (WidgetApp), die in jedem Fall dasselbe Programm ist, ob das Board es startet oder der Nutzer. Alle Aufrufe kommen von dem einen
// Thread der App (anbieter/ stellt sie dorthin).
using System;
using System.Collections.Generic;

namespace StundenplanWidget
{
    /// Zeichnet die Karte als PNG (KartenBild.cs); ein Austausch für die Tests ohne Zeichnen.
    public interface IKartenZeichner
    {
        /// systemHell: hell oder dunkel, wie das Board es meldet (gilt bei Design „wie Windows“); Hell/Dunkel fest gewählt gilt immer.
        byte[] Zeichne(Board board, WidgetDef def, KartenZustand z, bool systemHell, DateTime jetzt);
    }

    /// Gibt eine Karte an das Board weiter (anbieter/: WidgetManager.UpdateWidget).
    public interface IKartenSenke
    {
        void Sende(string widgetId, string vorlage, string daten, string zustand);
    }

    public class KartenDienst
    {
        readonly Board board;
        readonly IKartenZeichner zeichner;
        readonly IKartenSenke senke;
        readonly Func<DateTime> uhr;
        readonly Action einstellungen;
        readonly Dictionary<string, KartenZustand> karten = new Dictionary<string, KartenZustand>();

        /// einstellungen: öffnet das Einstellungsfenster der App („Zugang einrichten“, Knopf in der Karte).
        public KartenDienst(Board board, IKartenZeichner zeichner, IKartenSenke senke, Func<DateTime> uhr, Action einstellungen)
        {
            this.board = board; this.zeichner = zeichner; this.senke = senke; this.uhr = uhr; this.einstellungen = einstellungen;
        }

        public int Anzahl { get { return karten.Count; } }

        /// Gibt es ein Widget dieser Art (Art des Fensters am Schreibtisch, „next“ …)? Für den Wecker zum Stundenwechsel.
        public bool HatArt(string kind)
        {
            foreach (var z in karten.Values) if (z.Kind == kind) return true;
            return false;
        }

        public KartenZustand Zustand(string id)
        {
            KartenZustand z;
            return karten.TryGetValue(id, out z) ? z : null;
        }

        /// Ein Widget ist neu oder wieder da (Anlegen im Board, Neustart, Wechsel der Größe). Unbekannte Arten werden nicht angenommen.
        public KartenZustand Anlegen(string id, string artId, string groesse, string aufbewahrt)
        {
            if (Karten.Art(artId) == null || string.IsNullOrEmpty(id)) return null;
            KartenZustand z;
            if (!karten.TryGetValue(id, out z))
            {
                z = KartenZustand.Neu(id, artId, groesse);
                z.Laden(aufbewahrt);
                karten[id] = z;
            }
            z.Groesse = Karten.Groesse(groesse);
            Sende(z, true);
            return z;
        }

        public void Entfernen(string id) { karten.Remove(id); }

        /// „Widget anpassen“ im Menü der Karte.
        public void Anpassen(string id)
        {
            KartenZustand z;
            if (!karten.TryGetValue(id, out z)) return;
            z.Anpassen = true;
            Sende(z, true);
        }

        /// Ein Knopf oder die Karte wurde bedient. data: die Eingaben der Karte als JSON (nur bei „fertig“ von Belang).
        public void Aktion(string id, string verb, string data)
        {
            KartenZustand z;
            if (!karten.TryGetValue(id, out z)) return;
            switch (verb)
            {
                case "kind-": z.KidIndex--; break;   // Present rechnet auf die Zahl der Kinder um (auch unter 0)
                case "kind+": z.KidIndex++; break;
                case "einstellungen": if (einstellungen != null) einstellungen(); return;
                case "fertig":
                    Karten.Uebernimm(z, data, board);
                    z.Anpassen = false;
                    break;
                default: return;
            }
            Sende(z, true);
        }

        /// Daten, Uhr, Thema oder Einstellungen haben sich geändert: jede Karte, deren Inhalt sich geändert hat, neu senden.
        public void Aktualisiere()
        {
            foreach (var z in new List<KartenZustand>(karten.Values)) Sende(z, false);
        }

        void Sende(KartenZustand z, bool erzwingen)
        {
            DateTime jetzt = uhr();
            string vorlage, daten, stand;
            if (z.Anpassen)
            {
                vorlage = Karten.AnpassenVorlage;
                daten = Karten.AnpassenDaten(z, board);
                stand = "anpassen|" + z.Speichern() + "|" + daten;
            }
            else
            {
                var def = z.ZuWidget(z.Groesse);
                var kids = Present.ShownKids(board, def, z.KidIndex);
                var theme = board.ThemeFor(kids, jetzt);
                var shown = Present.Build(board, def, z.KidIndex, jetzt, theme);
                bool wechsel = shown.Switchable;   // vor Reduziere merken: das setzt Switchable = false (im Bild keine Pfeile), die Knöpfe der Karte wechseln aber das Kind
                Karten.Reduziere(shown, def, z.Groesse);
                z.KidIndex = shown.KidIndex;
                string alt = Karten.AltText(shown);
                var cfg = board.Cfg;
                stand = z.Speichern() + "|" + z.Groesse + "|" + theme.Key + "|" + theme.Ornament + "|" + theme.Candles + "|" + cfg.Theme + "|" + alt;
                if (!erzwingen && stand == z.Gesendet) return;
                byte[] hell = zeichner.Zeichne(board, def, z, true, jetzt);
                byte[] dunkel = cfg.Theme == "auto" ? zeichner.Zeichne(board, def, z, false, jetzt) : null;   // fest gewählt: ein Bild für beide Themen
                vorlage = Karten.Vorlage;
                daten = Karten.Daten(hell, dunkel, alt, Adresse(kids), !cfg.IsComplete, wechsel);
            }
            z.Gesendet = stand;
            senke.Sende(z.Id, vorlage, daten, z.Speichern());
        }

        /// WebUntis im Browser wie am Schreibtisch (der Zugang des gezeigten Kindes); immer https (SI-5).
        public static string Adresse(List<Kid> kids)
        {
            const string vorgabe = "https://www.webuntis.com/";
            if (kids.Count == 0) return vorgabe;
            var a = kids[0].Acc;
            if (a == null || !a.IsComplete) return vorgabe;
            try
            {
                string url = new UntisClient(a.Server, a.School).WebUrl();
                return url.StartsWith("https://", StringComparison.Ordinal) ? url : vorgabe;
            }
            catch (Exception) { return vorgabe; }
        }
    }
}
