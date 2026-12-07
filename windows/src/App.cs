using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Net.NetworkInformation;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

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

    /// Ein Prozess, ein Symbol im Infobereich, ein gemeinsamer Abruf aller Zugänge (nacheinander);
    /// danach zeichnen sich alle Widget-Fenster neu.
    public class WidgetApp : ApplicationContext
    {
        public Config Cfg;
        public readonly Dictionary<string, AccountData> States = new Dictionary<string, AccountData>();
        public bool Loading;
        readonly Dictionary<string, DateTime> lastAttempt = new Dictionary<string, DateTime>();
        readonly List<WidgetForm> forms = new List<WidgetForm>();
        readonly Control invoker;
        readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();
        NotifyIcon tray;
        ContextMenuStrip trayMenu;
        bool pendingForce, resumed, settingsOpen, aboutOpen, exiting;

        public WidgetApp()
        {
            invoker = new Control();
            invoker.CreateControl();
            IntPtr h = invoker.Handle;   // Fenster-Handle für BeginInvoke anlegen
            Cfg = Config.Load();
            foreach (var a in Cfg.Accounts) States[a.Id] = Cache.Load(a);

            trayMenu = new ContextMenuStrip();
            trayMenu.Items.Add("…");
            trayMenu.Opening += delegate (object s, System.ComponentModel.CancelEventArgs e)
            {
                trayMenu.Items.Clear();
                AddGlobalItems(trayMenu.Items, null);
                e.Cancel = false;
            };
            try
            {
                tray = new NotifyIcon();
                tray.Text = "Stundenplan";
                tray.Icon = AppIcon();
                tray.ContextMenuStrip = trayMenu;
                tray.DoubleClick += delegate { BringAllToView(); };
                tray.Visible = true;
            }
            catch { tray = null; }

            if (Cfg.Widgets.Count == 0)
            {
                Cfg.Widgets.Add(NewWidgetDef("timetable"));
                SaveConfig();
            }
            foreach (var w in Cfg.Widgets) OpenForm(w);

            timer.Interval = 15000;
            timer.Tick += delegate { Tick(); };
            timer.Start();
            try
            {
                SystemEvents.PowerModeChanged += OnPowerModeChanged;
                SystemEvents.UserPreferenceChanged += OnUserPreferenceChanged;
                NetworkChange.NetworkAvailabilityChanged += OnNetworkChanged;
            }
            catch { }
            invoker.BeginInvoke((MethodInvoker)delegate
            {
                if (!Cfg.IsComplete) OpenSettings();
                else RefreshNow(false);
            });
        }

        // ------------------------------------------------------------ Kinder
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

        // ------------------------------------------------------------ Widgets
        WidgetDef NewWidgetDef(string kind)
        {
            var w = new WidgetDef();
            w.Id = Cfg.NewWidgetId();
            w.Kind = kind;
            w.Width = Cfg.DefaultWidth;
            return w;
        }

        void OpenForm(WidgetDef w)
        {
            var f = new WidgetForm(this, w);
            forms.Add(f);
            f.FormClosed += delegate { forms.Remove(f); };
            f.Show();
        }

        public void AddWidget(string kind)
        {
            var w = NewWidgetDef(kind);
            // ersten freien Platz suchen: oben von rechts nach links, sonst unter vorhandenen Widgets
            Rectangle wa = Screen.PrimaryScreen.WorkingArea;
            float scale = 1f;
            using (var g = invoker.CreateGraphics()) scale = g.DpiX / 96f;
            int width = (int)(w.Width * scale), height = (int)(220 * scale), gap = (int)(16 * scale), step = (int)(20 * scale);
            var rows = new List<int>();
            rows.Add(wa.Top + gap);
            foreach (var f in forms) rows.Add(f.Bottom + gap);
            rows.Sort();
            Point? spot = null;
            foreach (int y in rows)
            {
                for (int x = wa.Right - gap - width; x >= wa.Left && spot == null; x -= step)
                {
                    var r = new Rectangle(x, y, width, height);
                    if (r.Bottom > wa.Bottom) break;
                    bool free = true;
                    foreach (var f in forms)
                    {
                        var b = f.Bounds;
                        b.Inflate(gap / 2, gap / 2);
                        if (b.IntersectsWith(r)) { free = false; break; }
                    }
                    if (free) spot = new Point(x, y);
                }
                if (spot != null) break;
            }
            if (spot == null) spot = new Point(wa.Right - gap - width - forms.Count * (int)(24 * scale), wa.Top + gap + forms.Count * (int)(24 * scale));
            w.X = Math.Max(wa.Left, spot.Value.X);
            w.Y = Math.Max(wa.Top, spot.Value.Y);
            Cfg.Widgets.Add(w);
            SaveConfig();
            OpenForm(w);
        }

        public void RemoveWidget(WidgetForm f)
        {
            Cfg.Widgets.Remove(f.Def);
            SaveConfig();
            f.AllowClose = true;
            f.Close();
            if (forms.Count == 0 && tray != null)
                try { tray.ShowBalloonTip(5000, "Stundenplan", "Alle Widgets entfernt. Neue über dieses Symbol: „Widget hinzufügen“.", ToolTipIcon.Info); } catch { }
        }

        public void SaveConfig()
        {
            try { Cfg.Save(); }
            catch (Exception ex) { Program.Log(ex); }
        }

        public void RepaintAll()
        {
            foreach (var f in forms.ToArray()) f.Reflow();
        }

        void ApplyAll()
        {
            foreach (var f in forms.ToArray()) f.ApplyConfig();
        }

        void BringAllToView()
        {
            foreach (var f in forms.ToArray()) f.BringToView();
        }

        // ------------------------------------------------------------ Menüs
        /// Gemeinsame Einträge für das Symbol im Infobereich und das Kontextmenü der Widgets.
        public void AddGlobalItems(ToolStripItemCollection items, WidgetForm source)
        {
            var add = new ToolStripMenuItem("Widget hinzufügen");
            foreach (string kind in Config.Kinds)
            {
                string k = kind;
                add.DropDownItems.Add(Config.KindTitle(k), null, delegate { AddWidget(k); });
            }
            items.Add(add);
            items.Add("Zugänge && Einstellungen …", null, delegate { OpenSettings(); });   // && = ein „&“ im Menü
            items.Add("Jetzt aktualisieren", null, delegate { RefreshNow(true); });
            if (source != null)
            {
                Account acc = source.CurrentAccount();
                var web = new ToolStripMenuItem("WebUntis im Browser öffnen", null, delegate { OpenWeb(acc); });
                web.Enabled = acc != null && acc.IsComplete;
                items.Add(web);
            }
            var auto = new ToolStripMenuItem("Mit Windows starten");
            auto.Checked = Config.AutostartEnabled;
            auto.Click += delegate
            {
                try { Config.AutostartEnabled = !Config.AutostartEnabled; }
                catch (Exception ex) { MessageBox.Show("Autostart konnte nicht geändert werden: " + ex.Message, "Stundenplan"); }
            };
            items.Add(auto);
            items.Add(new ToolStripSeparator());
            items.Add("Info", null, delegate { OpenAbout(); });
            items.Add("Beenden", null, delegate { Exit(); });
        }

        public void OpenWeb(Account a)
        {
            if (a == null || !a.IsComplete) return;
            try { Process.Start(new UntisClient(a.Server, a.School).WebUrl()); } catch { }
        }

        public void Exit()
        {
            if (exiting) return;
            exiting = true;
            timer.Stop();
            try
            {
                SystemEvents.PowerModeChanged -= OnPowerModeChanged;
                SystemEvents.UserPreferenceChanged -= OnUserPreferenceChanged;
                NetworkChange.NetworkAvailabilityChanged -= OnNetworkChanged;
            }
            catch { }
            SaveConfig();
            foreach (var f in forms.ToArray()) { f.AllowClose = true; f.Close(); }
            if (tray != null) { tray.Visible = false; tray.Dispose(); }
            ExitThread();
        }

        // ------------------------------------------------------------ Einstellungen
        public void OpenSettings()
        {
            if (settingsOpen) return;
            settingsOpen = true;
            try
            {
                using (var f = new SettingsForm(Cfg, States))
                {
                    if (f.ShowDialog() != DialogResult.OK) return;
                    ApplySettings(f.Result, f.TestedData);
                }
            }
            finally { settingsOpen = false; }
        }

        public void OpenAbout()
        {
            if (aboutOpen) return;
            aboutOpen = true;
            try { using (var f = new AboutForm(Cfg)) f.ShowDialog(); }
            finally { aboutOpen = false; }
        }

        void ApplySettings(Config result, Dictionary<string, AccountData> tested)
        {
            var old = Cfg;
            var refresh = new List<string>();
            // Fensterpositionen, die sich inzwischen geändert haben, übernehmen
            result.Widgets = old.Widgets;
            foreach (var a in result.Accounts)
            {
                var prev = old.FindAccount(a.Id);
                bool changed = prev == null || prev.CacheKey != a.CacheKey || prev.Password != a.Password;
                if (!changed) continue;
                AccountData d;
                if (tested != null && tested.TryGetValue(a.Id, out d)) { States[a.Id] = d; Cache.Save(a, d); }
                else { States[a.Id] = new AccountData(); Cache.Delete(a.Id); refresh.Add(a.Id); }
                lastAttempt.Remove(a.Id);
            }
            foreach (var a in old.Accounts)
            {
                if (result.FindAccount(a.Id) != null) continue;
                States.Remove(a.Id);
                Cache.Delete(a.Id);
                foreach (var w in result.Widgets)
                    if (w.ChildKey.StartsWith(a.Id + ":")) w.ChildKey = "";
            }
            Cfg = result;
            SaveConfig();
            ApplyAll();
            RepaintAll();
            if (refresh.Count > 0) RefreshNow(true);
        }

        // ------------------------------------------------------------ Ereignisse
        void OnPowerModeChanged(object s, PowerModeChangedEventArgs e)
        {
            if (e.Mode == PowerModes.Resume)
                invoker.BeginInvoke((MethodInvoker)delegate { resumed = true; lastAttempt.Clear(); });
        }

        void OnUserPreferenceChanged(object s, UserPreferenceChangedEventArgs e)
        {
            if (Cfg.Theme == "auto") invoker.BeginInvoke((MethodInvoker)delegate { ApplyAll(); });
        }

        void OnNetworkChanged(object s, NetworkAvailabilityEventArgs e)
        {
            if (!e.IsAvailable) return;
            invoker.BeginInvoke((MethodInvoker)delegate
            {
                bool anyError = false;
                foreach (var a in Cfg.Accounts) if (State(a).Error.Length > 0 && !Rejected(a)) anyError = true;
                if (anyError) { lastAttempt.Clear(); resumed = true; RefreshNow(false); }
            });
        }

        void Tick()
        {
            RefreshNow(false);
            RepaintAll();
        }

        // ------------------------------------------------------------ Laden
        /// Bei falschem Passwort oder falscher Schule keine automatischen Wiederholungen (Kontosperre).
        bool Rejected(Account a)
        {
            int code = State(a).ErrorCode;
            return code == -8504 || code == -8500;
        }

        bool Due(Account a, DateTime now)
        {
            if (!a.IsComplete || Rejected(a)) return false;
            var st = State(a);
            bool due = resumed || (now - st.FetchedAt).TotalMinutes >= Cfg.RefreshMinutes || st.FetchedAt.Date != now.Date;
            double minGap = st.Error.Length > 0 ? Math.Min(5, Cfg.RefreshMinutes) : 1;
            DateTime last;
            if (!lastAttempt.TryGetValue(a.Id, out last)) last = DateTime.MinValue;
            return due && (now - last).TotalMinutes >= minGap;
        }

        /// force: alle Zugänge sofort (auch nach „Passwort falsch“) – „Jetzt aktualisieren“.
        public void RefreshNow(bool force)
        {
            if (exiting) return;
            if (Loading) { if (force) pendingForce = true; return; }
            DateTime now = DateTime.Now;
            var jobs = new List<Account>();
            foreach (var a in Cfg.Accounts)
                if (a.IsComplete && (force || Due(a, now))) jobs.Add(a.Clone());
            resumed = false;
            if (jobs.Count == 0) return;
            Loading = true;
            foreach (var a in jobs) lastAttempt[a.Id] = now;
            RepaintAll();
            DateTime today = DateTime.Today;
            ThreadPool.QueueUserWorkItem(delegate
            {
                foreach (var a in jobs)
                {
                    AccountData res = null; string err = null; int code = 0;
                    try { res = UntisClient.FetchAccount(a.Server, a.School, a.User, a.Password, a.ClassName, today); }
                    catch (UntisException ex) { err = ex.Message; code = ex.Code; }
                    catch (Exception ex) { err = ex.GetType().Name + ": " + ex.Message; }
                    Account job = a; AccountData r = res; string e = err; int c = code;
                    try { invoker.BeginInvoke((MethodInvoker)delegate { OnFetched(job, r, e, c); }); } catch { }
                }
                try { invoker.BeginInvoke((MethodInvoker)delegate { OnRefreshDone(); }); } catch { }
            });
        }

        void OnFetched(Account job, AccountData res, string err, int code)
        {
            var a = Cfg.FindAccount(job.Id);
            if (a == null || a.CacheKey != job.CacheKey || a.Password != job.Password) return;   // inzwischen geändert
            AccountData st;
            if (res != null) st = res;
            else
            {
                st = State(a);
                st.Error = err ?? "Unbekannter Fehler";
                st.ErrorCode = code;
            }
            States[a.Id] = st;
            Cache.Save(a, st);
            RepaintAll();
        }

        void OnRefreshDone()
        {
            Loading = false;
            RepaintAll();
            if (pendingForce) { pendingForce = false; RefreshNow(true); }
        }

        // ------------------------------------------------------------ Symbol
        public static Icon AppIcon()
        {
            try
            {
                var ico = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                if (ico != null) return ico;
            }
            catch { }
            using (var bmp = new Bitmap(32, 32))
            {
                using (var g = Graphics.FromImage(bmp))
                {
                    g.SmoothingMode = SmoothingMode.AntiAlias;
                    WidgetForm.FillRound(g, Color.FromArgb(26, 115, 232), new Rectangle(1, 3, 30, 28), 5);
                    using (var b = new SolidBrush(Color.White)) g.FillRectangle(b, 5, 11, 22, 16);
                }
                return Icon.FromHandle(bmp.GetHicon());
            }
        }
    }
}
