// Stundenplan-Widget für Windows – was ein Widget zeigt, unabhängig von WinForms (wie Present.kt und Present.swift).
using System;
using System.Collections.Generic;

namespace StundenplanWidget
{
    /// Ein Kind aus einem Zugang, mit Anzeigename.
    public class Kid
    {
        public Account Acc;
        public ChildData Data;
        public string Name = "";
        public string Key { get { return Acc.Id + ":" + Data.Child.Id; } }
        public string FirstName { get { string f = Views.FirstName(Name); return f.Length > 0 ? f : Name; } }
    }

    /// Was alle Widgets zusammen wissen: die Einstellungen, die letzten Daten je Zugang und ob gerade geladen wird.
    public class Board
    {
        public Config Cfg;
        public readonly Dictionary<string, AccountData> States = new Dictionary<string, AccountData>();
        public bool Loading;

        public Board(Config cfg) { Cfg = cfg; }

        public AccountData State(Account a)
        {
            AccountData d;
            if (!States.TryGetValue(a.Id, out d)) { d = new AccountData(); States[a.Id] = d; }
            return d;
        }

        public List<Kid> AllKids()
        {
            var list = new List<Kid>();
            foreach (var a in Cfg.Accounts)
                foreach (var cd in State(a).Children)
                {
                    var k = new Kid();
                    k.Acc = a; k.Data = cd;
                    string alias;
                    k.Name = Cfg.Aliases.TryGetValue(a.Id + ":" + cd.Child.Id, out alias) && alias.Length > 0 ? alias : cd.Child.Name;
                    list.Add(k);
                }
            return list;
        }

        /// "" = alle Kinder, sonst das eine gewählte (leer, wenn es nicht/noch nicht da ist).
        public List<Kid> KidsFor(WidgetDef w)
        {
            var all = AllKids();
            if (w.ChildKey.Length == 0) return all;
            var list = new List<Kid>();
            foreach (var k in all) if (k.Key == w.ChildKey) list.Add(k);
            return list;
        }

        /// Design „Jahreszeiten & Feste“ für die angezeigten Kinder.
        public ThemeState ThemeFor(List<Kid> shown, DateTime now)
        {
            var bdays = new List<KeyValuePair<string, string>>();
            foreach (var k in shown)
            {
                string b;
                if (Cfg.Birthdays.TryGetValue(k.Key, out b) && b.Length > 0) bdays.Add(new KeyValuePair<string, string>(k.Name, b));
            }
            return Feste.ThemeFor(now, Cfg.ThemeSettings(), bdays);
        }
    }
}
