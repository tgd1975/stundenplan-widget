using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle(StundenplanWidget.Texte.AppNameKurz)]
[assembly: AssemblyProduct(StundenplanWidget.Texte.AppNameKurz)]
[assembly: AssemblyDescription("WebUntis-Widgets für den Desktop: Stundenplan, Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen, Übersicht.")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]
// Verhalten wie ein für .NET Framework 4.7.2 gebautes Programm (TLS: siehe UntisClient).
// texte-ausnahme-anfang: Assembly-Attribute verlangen Konstanten; Metadaten für die Laufzeit, kein Text für Nutzer (Texte.WinDebugDotnet ist eine Methode)
[assembly: TargetFramework(".NETFramework,Version=v" + StundenplanWidget.FrameworkVersion.Number, FrameworkDisplayName = ".NET Framework " + StundenplanWidget.FrameworkVersion.Number)]
// texte-ausnahme-ende

namespace StundenplanWidget
{
    /// Version des .NET Framework, als die sich das Programm meldet (siehe oben).
    static class FrameworkVersion { public const string Number = "4.7.2"; }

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
