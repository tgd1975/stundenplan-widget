using System;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle(StundenplanWidget.Texte.AppNameKurz)]
[assembly: AssemblyProduct(StundenplanWidget.Texte.AppNameKurz)]
[assembly: AssemblyDescription("WebUntis-Widgets für den Desktop: Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Übersicht.")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]

namespace StundenplanWidget
{
    static class Program
    {
        /// Argument, mit dem Windows das Programm für das Widget-Board startet (Paket/AppxManifest: com:ExeServer).
        public const string ComArgument = "-RegisterProcessAsComServer";
        const string ZeigenName = "Local\\StundenplanWidget.Zeigen", FensterName = "Local\\StundenplanWidget.Fenster";
        static EventWaitHandle fensterZeigen;

        /// Die Fenster am Schreibtisch sind da (WidgetApp): ein zweiter Start meldet dann „läuft bereits“ statt sie zu holen.
        public static void DesktopOffen() { if (fensterZeigen != null) fensterZeigen.Set(); }

        [STAThread]
        static void Main(string[] args)
        {
            // Per-Monitor-DPI v2 (GU-8): jeder Bildschirm hat seinen eigenen Maßstab, die Widgets rechnen mit dem des Bildschirms, auf dem sie stehen
            // (Monitore.cs, WidgetForm). Vor dem ersten Fenster; gelingt es nicht (ältere Windows-Version), bleibt der Maßstab des Systems.
            if (Environment.OSVersion.Platform == PlatformID.Win32NT)
                try { Application.SetHighDpiMode(HighDpiMode.PerMonitorV2); } catch { }
            bool fromBoard = Array.IndexOf(args, ComArgument) >= 0;
#if !ANBIETER
            if (fromBoard) return;   // nur das Paket hat einen Anbieter für das Board; die ZIP-Fassung hätte mit dem Argument kein Fenster und keinen Zweck
#endif
            bool created;
            using (var mutex = new Mutex(true, "Local\\StundenplanWidget.SingleInstance", out created))
            {
                if (!created)
                {
                    // Läuft das Programm schon: kam es vom Board, ist nichts zu tun. Startet der Nutzer es und es läuft nur für das Board,
                    // holt es die Fenster am Schreibtisch; zeigt es sie schon, bleibt es bei der Meldung wie bisher.
                    if (!fromBoard && !ZweiterStart()) MessageBox.Show(Texte.WinLaeuftBereits, Texte.AppNameKurz);
                    return;
                }
                // Wie unter .NET Framework: Fenster ohne eigene Schrift (Info) nehmen Microsoft Sans Serif 8,25 pt statt Segoe UI 9 pt,
                // das .NET 8 sonst einsetzt – das Aussehen bleibt gleich (GU-2).
                Application.SetDefaultFont(new System.Drawing.Font("Microsoft Sans Serif", 8.25f));
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.ThreadException += delegate (object s, ThreadExceptionEventArgs e) { Log(e.Exception); };
                AppDomain.CurrentDomain.UnhandledException += delegate (object s, UnhandledExceptionEventArgs e) { Log(e.ExceptionObject as Exception); };
                fensterZeigen = new EventWaitHandle(false, EventResetMode.ManualReset, FensterName);
                var zeigen = new EventWaitHandle(false, EventResetMode.AutoReset, ZeigenName);
                var app = new WidgetApp(!fromBoard);
                var wartet = new Thread(delegate () { while (zeigen.WaitOne()) app.Post(app.ShowDesktop); });
                wartet.IsBackground = true;
                wartet.Start();
#if ANBIETER
                Anbieter.Starte(app);   // Widget-Anbieter für das Board, wenn das Programm ein Paket ist (anbieter/)
#endif
                Application.Run(app);
                GC.KeepAlive(mutex);
            }
        }

        /// Ein zweiter Start: läuft die erste Instanz ohne Fenster am Schreibtisch, bittet er sie, sie zu zeigen (true); zeigt sie sie schon, false.
        static bool ZweiterStart()
        {
            try
            {
                EventWaitHandle fenster, zeigen;
                if (!EventWaitHandle.TryOpenExisting(FensterName, out fenster) || fenster.WaitOne(0)) return false;
                if (!EventWaitHandle.TryOpenExisting(ZeigenName, out zeigen)) return false;
                zeigen.Set();
                return true;
            }
            catch (Exception) { return false; }
        }

        public static void Log(Exception ex)
        {
            try { ErrorLog.Append(Path.Combine(Config.Dir, "error.log"), ex, DateTime.Now); } catch { }
        }
    }
}
