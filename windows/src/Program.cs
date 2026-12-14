using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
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
        [DllImport("user32.dll")]
        static extern bool SetProcessDPIAware();

        [STAThread]
        static void Main()
        {
            if (Environment.OSVersion.Platform == PlatformID.Win32NT)
                try { SetProcessDPIAware(); } catch { }
            bool created;
            using (var mutex = new Mutex(true, "Local\\StundenplanWidget.SingleInstance", out created))
            {
                if (!created)
                {
                    MessageBox.Show(Texte.WinLaeuftBereits, Texte.AppNameKurz);
                    return;
                }
                // Wie unter .NET Framework: Fenster ohne eigene Schrift (Info) nehmen Microsoft Sans Serif 8,25 pt statt Segoe UI 9 pt,
                // das .NET 8 sonst einsetzt – das Aussehen bleibt gleich (GU-2).
                Application.SetDefaultFont(new System.Drawing.Font("Microsoft Sans Serif", 8.25f));
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.ThreadException += delegate (object s, ThreadExceptionEventArgs e) { Log(e.Exception); };
                AppDomain.CurrentDomain.UnhandledException += delegate (object s, UnhandledExceptionEventArgs e) { Log(e.ExceptionObject as Exception); };
                Application.Run(new WidgetApp());
                GC.KeepAlive(mutex);
            }
        }

        public static void Log(Exception ex)
        {
            try { ErrorLog.Append(Path.Combine(Config.Dir, "error.log"), ex, DateTime.Now); } catch { }
        }
    }
}
