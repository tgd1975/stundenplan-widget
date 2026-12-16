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
    /// Ein Prozess, ein Symbol im Infobereich, ein gemeinsamer Abruf aller Zugänge (nacheinander);
    /// danach zeichnen sich alle Widget-Fenster neu.
    public class WidgetApp : ApplicationContext
    {
        public readonly Board Board;
        public Config Cfg { get { return Board.Cfg; } }
        public Dictionary<string, AccountData> States { get { return Board.States; } }
        public bool Loading { get { return Board.Loading; } set { Board.Loading = value; } }
        readonly Dictionary<string, DateTime> lastAttempt = new Dictionary<string, DateTime>();
        readonly List<WidgetForm> forms = new List<WidgetForm>();
        readonly Control invoker;
        readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();
        readonly System.Windows.Forms.Timer changeTimer = new System.Windows.Forms.Timer();   // „Nächste Stunde“: genau zum Stundenwechsel neu zeichnen
        readonly System.Windows.Forms.Timer screenTimer = new System.Windows.Forms.Timer();   // Bildschirme geändert: gesammelt nach einer kurzen Pause neu anordnen
        /// Woher die Bildschirme kommen: das System; die Tests setzen eine feste Liste (ein zweiter Bildschirm links, rechts, mit anderem Maßstab …).
        public Func<List<Bildschirm>> BildschirmQuelle = Monitore.Lese;
        NotifyIcon tray;
        ContextMenuStrip trayMenu;
        bool pendingForce, resumed, settingsOpen, aboutOpen, exiting, arranging, desktopShown;
        DateTime lastWork = DateTime.Now;
        /// Die Karten im Widget-Board (GU-4); null, wenn das Programm kein Widget-Anbieter ist (ZIP ohne Paket, Tests).
        public KartenDienst Karten;
        /// Ohne Fenster am Schreibtisch beendet sich das Programm, wenn so lange keine Karte im Board ist.
        public static readonly TimeSpan IdleExit = TimeSpan.FromMinutes(10);

        /// desktop = false: vom Widget-Board gestartet (COM), ohne Fenster und Symbol am Schreibtisch. Es lädt trotzdem selbst
        /// (Grundsatz 2 in konzepte/erledigt/gesamt.md); die Fenster kommen, wenn der Nutzer das Programm startet (ShowDesktop).
        public WidgetApp(bool desktop = true)
        {
            invoker = new Control();
            invoker.CreateControl();
            IntPtr h = invoker.Handle;   // Fenster-Handle für BeginInvoke anlegen
            string loadError;
            var loaded = Config.TryLoad(out loadError);
            if (loaded == null)   // nicht mit leeren Einstellungen weitermachen: das nächste Speichern überschriebe die Zugänge
            {
                MessageBox.Show(loadError, Texte.AppNameKurz, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                Environment.Exit(1);
            }
            Board = new Board(loaded);
            foreach (var a in Cfg.Accounts) States[a.Id] = Cache.Load(a);

            if (desktop) CreateDesktop();

            timer.Interval = 15000;
            timer.Tick += delegate { Tick(); };
            timer.Start();
            changeTimer.Tick += delegate { changeTimer.Stop(); RepaintAll(); };
            screenTimer.Interval = 800;
            screenTimer.Tick += delegate { screenTimer.Stop(); ScreensChanged(); };
            ArmChangeTimer();
            try
            {
                SystemEvents.DisplaySettingsChanged += OnDisplaySettingsChanged;
                SystemEvents.PowerModeChanged += OnPowerModeChanged;
                SystemEvents.UserPreferenceChanged += OnUserPreferenceChanged;
                NetworkChange.NetworkAvailabilityChanged += OnNetworkChanged;
            }
            catch { }
            invoker.BeginInvoke((MethodInvoker)delegate
            {
                if (!Cfg.IsComplete) { if (desktopShown) OpenSettings(); }   // vom Board gestartet: die Karte sagt „Zugang einrichten“
                else RefreshNow(false);
            });
        }

        // ------------------------------------------------------------ Schreibtisch
        /// Symbol im Infobereich und die Fenster der Widgets (beim ersten Start ein Stundenplan).
        void CreateDesktop()
        {
            desktopShown = true;
            trayMenu = new ContextMenuStrip();
            trayMenu.Items.Add("…");
            trayMenu.Opening += delegate (object s, System.ComponentModel.CancelEventArgs e)
            {
                ClearMenu(trayMenu.Items);
                AddGlobalItems(trayMenu.Items, null);
                e.Cancel = false;
            };
            try
            {
                tray = new NotifyIcon();
                tray.Text = Texte.AppNameKurz;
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
            foreach (var w in Cfg.Widgets) OpenForm(w).Show();
            ArrangeAll();
            Program.DesktopOffen();
        }

        /// Der Nutzer startet das Programm, während es für das Board läuft: die Fenster am Schreibtisch kommen dazu; sind sie schon da, kommen sie nach vorn.
        public void ShowDesktop()
        {
            if (exiting) return;
            if (desktopShown) { BringAllToView(); return; }
            CreateDesktop();
            if (!Cfg.IsComplete) OpenSettings();
        }

        public bool DesktopShown { get { return desktopShown; } }

        /// Für andere Threads (das Board ruft den Anbieter auf einem eigenen Thread): auf dem Thread der App ausführen.
        public void Post(Action action)
        {
            if (exiting) return;
            try { invoker.BeginInvoke((MethodInvoker)delegate { if (!exiting) action(); }); } catch (InvalidOperationException) { }
        }

        // ------------------------------------------------------------ Kinder
        public AccountData State(Account a) { return Board.State(a); }
        public List<Kid> AllKids() { return Board.AllKids(); }

        // ------------------------------------------------------------ Widgets
        WidgetDef NewWidgetDef(string kind)
        {
            var w = new WidgetDef();
            w.Id = Cfg.NewWidgetId();
            w.Kind = kind;
            w.Compact = WidgetDef.CompactDefault(kind);   // das Sammelwidget ist neu kompakt (eine Zeile je Stunde)
            w.Width = Cfg.DefaultWidth;
            var keys = new List<string>();
            foreach (var k in AllKids()) keys.Add(k.Key);
            w.ChildKey = Views.KidForWidget(keys, null);   // genau ein Kind: dieses fest
            return w;
        }

        WidgetForm OpenForm(WidgetDef w)
        {
            var f = new WidgetForm(this, w);
            forms.Add(f);
            f.FormClosed += delegate { forms.Remove(f); };
            return f;
        }

        static Box ToBox(Rectangle r) { return new Box(r.X, r.Y, r.Width, r.Height); }

        // ------------------------------------------------------------ Bildschirme (GU-8)
        /// Die Bildschirme jetzt (Lage, Arbeitsbereich, Maßstab); nie leer: ohne Angabe des Systems ein einziger Bildschirm von 1920 × 1080.
        public List<Bildschirm> Bildschirmliste()
        {
            List<Bildschirm> list = null;
            try { list = BildschirmQuelle(); } catch (Exception ex) { Program.Log(ex); }
            if (list == null || list.Count == 0)
            {
                list = new List<Bildschirm>();
                list.Add(new Bildschirm(1920, 1080, 0, 0, true, Groesse.Standard, new Box(0, 0, 1920, 1080)));
            }
            return list;
        }

        /// Der Bildschirm der Anordnung: der gewählte (Cfg.Screen), fehlt er, der Hauptbildschirm. found: ob der gewählte da ist.
        public Bildschirm ChosenMonitor(List<Bildschirm> mons, out bool found)
        {
            return mons[Bildschirme.Choose(mons, Cfg.Screen, out found)];
        }

        /// Wo neue Widgets entstehen: auf dem gewählten Bildschirm.
        public Bildschirm TargetMonitor()
        {
            bool found;
            return ChosenMonitor(Bildschirmliste(), out found);
        }

        public Bildschirm MainMonitor()
        {
            var mons = Bildschirmliste();
            return mons[Bildschirme.MainIndex(mons)];
        }

        /// Der Maßstab des Bildschirms, zu dem ein Fenster gehört (Mittelpunkt, sonst Hauptbildschirm).
        public int ScaleAt(Box window)
        {
            var mons = Bildschirmliste();
            return mons[Bildschirme.OfWindow(mons, window)].Scale;
        }

        /// Liegt der Mittelpunkt des Fensters auf einem Bildschirm?
        public bool OnAnyScreen(Box window)
        {
            return Bildschirme.Containing(Bildschirmliste(), window) >= 0;
        }

        /// Die Bildschirme haben sich geändert (Monitor ab- oder angesteckt, andere Auflösung, anderer Maßstab): Fenster auf Bildschirmen, die es
        /// nicht mehr gibt, kommen auf den Hauptbildschirm, Fenster mit neuem Maßstab bekommen ihre neue Größe, und die Anordnung (nicht „frei“) läuft neu.
        /// Die Einstellung „Bildschirm“ bleibt unberührt: kommt der Bildschirm wieder, kehren die Widgets zurück.
        public void ScreensChanged()
        {
            if (exiting) return;
            foreach (var f in forms.ToArray()) f.ApplyConfig();
            ArrangeAll();
        }

        void OnDisplaySettingsChanged(object s, EventArgs e)
        {
            // kommt in einer Folge von Ereignissen und auf einem anderen Thread: der Zeitgeber läuft auf dem der App
            try { invoker.BeginInvoke((MethodInvoker)delegate { screenTimer.Stop(); screenTimer.Start(); }); } catch (InvalidOperationException) { }
        }

        /// Neues Widget: es entsteht auf dem gewählten Bildschirm; bei „frei“ auf dem ersten freien Platz dort (mit seiner echten Höhe), sonst
        /// ans Ende der Reihenfolge – dann ordnet die Anordnung es ein.
        public void AddWidget(string kind)
        {
            var w = NewWidgetDef(kind);
            Cfg.Widgets.Add(w);
            var f = OpenForm(w);
            if (Cfg.Layout == "frei")
            {
                var mons = Bildschirmliste();
                bool found;
                int at = Bildschirme.Choose(mons, Cfg.Screen, out found);
                var m = mons[at];
                int edge = Groesse.Scaled(Arranger.Edge, m.Scale);
                var taken = new List<Box>();
                foreach (var o in forms) if (o != f && Bildschirme.OfWindow(mons, ToBox(o.Bounds)) == at) taken.Add(ToBox(o.Bounds));
                Box spot = Arranger.FreeSpot(m.WorkArea, edge, edge, Groesse.Scaled(20, m.Scale), ToBox(f.Bounds), taken);
                f.MoveTo(new Point(spot.X, spot.Y), m.Scale);
            }
            f.Show();
            if (Cfg.Layout != "frei") ArrangeAll();
            SaveConfig();
        }

        /// Alle Widgets nach der gewählten Anordnung setzen (Zeile, Spalte, Block in der Reihenfolge der Liste) – auf dem gewählten Bildschirm,
        /// mit dessen Arbeitsbereich und Maßstab; Rand und Abstand sind 24 px mal dieser Maßstab. Bei „frei“ bleibt jedes, wo es ist. Wird ein
        /// Widget höher oder niedriger, ordnet sich der Rest neu.
        public void ArrangeAll()
        {
            if (Cfg.Layout == "frei" || arranging || exiting) return;
            foreach (var f in forms) if (f.Busy) return;
            var order = new List<WidgetForm>();
            foreach (var w in Cfg.Widgets)
                foreach (var f in forms) if (f.Def == w) { order.Add(f); break; }
            var mons = Bildschirmliste();
            bool found;
            var m = ChosenMonitor(mons, out found);
            int edge = Groesse.Scaled(Arranger.Edge, m.Scale);
            var sizes = new List<Box>();
            foreach (var f in order) { Size z = f.SizeAt(m.Scale); sizes.Add(new Box(z.Width, z.Height)); }   // so groß, wie sie auf diesem Bildschirm gezeichnet werden
            var pos = Arranger.Arrange(Cfg.Layout, Cfg.LayoutSide, Cfg.LayoutColumns, sizes, m.WorkArea, edge, edge);
            if (pos == null) return;
            arranging = true;
            try
            {
                bool changed = false;
                for (int i = 0; i < order.Count; i++)
                {
                    var p = new Point(pos[i].X, pos[i].Y);
                    if (order[i].Def.X == p.X && order[i].Def.Y == p.Y && order[i].Location == p && order[i].ScalePercent == m.Scale && order[i].DrawnSize == order[i].Def.Scale) continue;
                    order[i].MoveTo(p, m.Scale);
                    changed = true;
                }
                if (changed) SaveConfig();
            }
            finally { arranging = false; }
        }

        /// Ein Widget wurde mit der Maus gezogen: die Anordnung ist „frei“; alle bleiben, wo sie gerade stehen.
        public void LeaveLayout()
        {
            if (Cfg.Layout == "frei") return;
            Cfg.Layout = "frei";
            SaveConfig();
        }

        public void RemoveWidget(WidgetForm f)
        {
            Cfg.Widgets.Remove(f.Def);
            SaveConfig();
            f.AllowClose = true;
            f.Close();
            ArrangeAll();   // in Zeile, Spalte und Block rücken die übrigen nach
            if (forms.Count == 0 && tray != null)
                try { tray.ShowBalloonTip(5000, Texte.AppNameKurz, Texte.MeldungAlleWidgetsEntfernt + " " + Texte.HinweisWidgetHinzufuegenSymbol, ToolTipIcon.Info); } catch { }
        }

        public void SaveConfig()
        {
            try { Cfg.Save(); }
            catch (Exception ex) { Program.Log(ex); }
        }

        public void RepaintAll()
        {
            foreach (var f in forms.ToArray()) f.Reflow();
            ArrangeAll();
            ArmChangeTimer();
            UpdateCards();
        }

        /// Die Karten im Board nachführen (nur die, deren Inhalt sich geändert hat).
        void UpdateCards()
        {
            if (Karten == null) return;
            try { Karten.Aktualisiere(); }
            catch (Exception ex) { Program.Log(ex); }
        }

        /// „Nächste Stunde“ wechselt ohne Abruf, nur mit der Uhr: ein Wecker auf den nächsten Wechsel (Views.NextChange, ab der vollen
        /// Minute) über alle Kinder, damit das Widget nicht erst beim nächsten Takt (alle 15 Sekunden) umspringt. Ohne ein solches Widget aus.
        public void ArmChangeTimer()
        {
            changeTimer.Stop();
            if (exiting) return;
            bool any = false;
            foreach (var w in Cfg.Widgets) if (w.Kind == "next") any = true;
            if (Karten != null && Karten.HatArt("next")) any = true;
            if (!any) return;
            DateTime now = DateTime.Now, soon = DateTime.MaxValue;
            foreach (var k in AllKids())
            {
                DateTime at = Views.NextChange(k.Data.Lessons, now);
                if (at < soon) soon = at;
            }
            if (soon == DateTime.MaxValue) return;
            changeTimer.Interval = (int)Math.Max(500, Math.Min(86400000, (soon - now).TotalMilliseconds + 300));
            changeTimer.Start();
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
            var add = new ToolStripMenuItem(Texte.MenueWidgetHinzufuegen);
            foreach (string kind in Config.Kinds)
            {
                string k = kind;
                add.DropDownItems.Add(Config.KindTitle(k), null, delegate { AddWidget(k); });
            }
            items.Add(add);
            items.Add(Texte.MenueEinstellungen.Replace("&", "&&"), null, delegate { OpenSettings(); });   // && = ein „&“ im Menü
            items.Add(Texte.EinstJetztAktualisieren, null, delegate { RefreshNow(true); });
            if (source != null)
            {
                Account acc = source.CurrentAccount();
                var web = new ToolStripMenuItem(Texte.MenueWebuntisOeffnen, null, delegate { OpenWeb(acc); });
                web.Enabled = acc != null && acc.IsComplete;
                items.Add(web);
            }
            var auto = new ToolStripMenuItem(Texte.EinstAutostart);
            auto.Checked = Config.AutostartEnabled;
            auto.Click += delegate
            {
                try { Config.AutostartEnabled = !Config.AutostartEnabled; }
                catch (Exception ex) { MessageBox.Show(Texte.FehlerAutostartAendern(ex.Message), Texte.AppNameKurz); }
            };
            items.Add(auto);
            items.Add(new ToolStripSeparator());
            items.Add(Texte.EinstInfo, null, delegate { OpenAbout(); });
            items.Add(Texte.MenueBeenden, null, delegate { Exit(); });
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
            changeTimer.Stop();
            screenTimer.Stop();
            try
            {
                SystemEvents.DisplaySettingsChanged -= OnDisplaySettingsChanged;
                SystemEvents.PowerModeChanged -= OnPowerModeChanged;
                SystemEvents.UserPreferenceChanged -= OnUserPreferenceChanged;
                NetworkChange.NetworkAvailabilityChanged -= OnNetworkChanged;
            }
            catch { }
            SaveConfig();
            foreach (var f in forms.ToArray()) { f.AllowClose = true; f.Close(); }
            if (tray != null) { tray.Visible = false; if (tray.Icon != null) tray.Icon.Dispose(); tray.Dispose(); }
            ExitThread();
        }

        // ------------------------------------------------------------ Einstellungen
        public void OpenSettings()
        {
            if (settingsOpen) return;
            settingsOpen = true;
            try
            {
                var at = Cfg.Clone();
                using (var f = new SettingsForm(Cfg, States, Bildschirmliste()))
                {
                    if (f.ShowDialog() != DialogResult.OK) return;
                    f.Result.KeepLayoutIfUnchanged(at, Cfg);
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
            // Die Fenster (und ihre Positionen) bleiben die alten; aus dem Dialog kommen Reihenfolge, Höhe und Größe.
            var ordered = new List<WidgetDef>();
            foreach (var edited in result.Widgets)
                foreach (var o in old.Widgets)
                    if (o.Id == edited.Id) { o.Height = edited.Height; o.Scale = edited.Scale; ordered.Add(o); break; }
            foreach (var o in old.Widgets) if (!ordered.Contains(o)) ordered.Add(o);
            result.Widgets = ordered;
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
            Board.Cfg = result;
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
                foreach (var a in Cfg.Accounts) if (Refresh.RetryAfterNetwork(State(a))) anyError = true;
                if (anyError) { lastAttempt.Clear(); resumed = true; RefreshNow(false); }
            });
        }

        void Tick()
        {
            RefreshNow(false);
            RepaintAll();
            if (Karten != null && Karten.Anzahl > 0) lastWork = DateTime.Now;
            // Vom Board gestartet, ohne Fenster am Schreibtisch und ohne Karte: nichts mehr zu tun (wie der Anbieter der Probe)
            if (!desktopShown && Karten != null && DateTime.Now - lastWork > IdleExit) Exit();
        }

        // ------------------------------------------------------------ Laden
        bool Due(Account a, DateTime now)
        {
            DateTime last;
            if (!lastAttempt.TryGetValue(a.Id, out last)) last = DateTime.MinValue;
            return Refresh.Due(a.IsComplete, State(a), now, last, resumed, Cfg.RefreshMinutes);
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
            // Die letzten Daten je Zugang: bei einem Verbindungsfehler bleiben sie stehen (RFE-1).
            var previous = new Dictionary<string, AccountData>();
            foreach (var a in jobs) { var last = State(a); if (last.HasData) previous[a.Id] = last; }
            ThreadPool.QueueUserWorkItem(delegate
            {
                foreach (var a in jobs)
                {
                    AccountData res = null; string err = null; int code = 0;
                    AccountData old;
                    previous.TryGetValue(a.Id, out old);
                    try { res = SessionLock.Run(a, () => UntisClient.FetchAccount(a.Server, a.School, a.User, a.Password, a.ClassName, today, null, old)); }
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
                st = Refresh.Failed(State(a), err, code);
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
            // Ersatzsymbol, wenn die Datei kein Symbol hat: das App-Symbol (docs/gestaltung/app-symbol.svg) in 32 px
            using (var bmp = new Bitmap(32, 32))
            {
                using (var g = Graphics.FromImage(bmp)) DrawAppSymbol(g, 32);
                IntPtr h = bmp.GetHicon();
                try { using (var tmp = Icon.FromHandle(h)) return (Icon)tmp.Clone(); }   // Kopie mit eigenem Handle
                finally { DestroyIcon(h); }
            }
        }

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        static extern bool DestroyIcon(IntPtr handle);

        /// Leert ein Menü und gibt die Einträge frei (Items.Clear() allein lässt sie liegen, RFB-25).
        public static void ClearMenu(ToolStripItemCollection items)
        {
            var old = new List<ToolStripItem>();
            foreach (ToolStripItem it in items) old.Add(it);
            items.Clear();
            foreach (var it in old) it.Dispose();
        }

        static Color Rgb(int c) { return Color.FromArgb((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF); }

        /// Die Formen von app-symbol.svg (64er-Raster, die Bildmarke um 1,15 vergrößert) auf ein Quadrat der Kantenlänge size.
        public static void DrawAppSymbol(Graphics g, int size)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            float k = size / 64f;
            Color tinte = Rgb(Palette.Tinte), weiss = Rgb(Palette.OnTinte), marker = Rgb(Palette.Marker);
            Painter.FillRound(g, tinte, new Rectangle(0, 0, size, size), (int)Math.Round(15 * k));
            Func<float, float> m = delegate (float v) { return (32 + (v - 32) * 1.15f) * k; };
            using (var b = new SolidBrush(marker))
            using (var p = new Pen(marker, 1.2f * 1.15f * k))
            {
                p.LineJoin = LineJoin.Round;
                var pts = new PointF[] { new PointF(m(11.6f), m(26.1f)), new PointF(m(53.9f), m(24.8f)), new PointF(m(52.4f), m(38.2f)), new PointF(m(10.1f), m(39.5f)) };
                g.FillPolygon(b, pts);
                g.DrawPolygon(p, pts);
            }
            float[][] rows = {   // x, y, Breite, Höhe, Radius, 1 = weiß / 0 = tinte
                new float[] { 15, 16.5f, 7, 7, 2.5f, 1 }, new float[] { 26, 16.5f, 23, 7, 3.5f, 1 },
                new float[] { 15, 28.5f, 7, 7, 2.5f, 0 }, new float[] { 26, 28.5f, 19, 7, 3.5f, 0 },
                new float[] { 15, 40.5f, 7, 7, 2.5f, 1 }, new float[] { 26, 40.5f, 15, 7, 3.5f, 1 } };
            foreach (var r in rows)
            {
                var rect = new Rectangle((int)Math.Round(m(r[0])), (int)Math.Round(m(r[1])), (int)Math.Round(r[2] * 1.15f * k), (int)Math.Round(r[3] * 1.15f * k));
                Painter.FillRound(g, r[5] > 0 ? weiss : tinte, rect, (int)Math.Round(r[4] * 1.15f * k));
            }
        }
    }
}
