using System;
using System.IO;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Stundenplan")]
[assembly: AssemblyProduct("Stundenplan")]
[assembly: AssemblyDescription("WebUntis-Widgets für den Desktop: Stundenplan, Hausübungen, Tests, Klassenbuch, Übersicht.")]
[assembly: AssemblyVersion("2.0.0.0")]
[assembly: AssemblyFileVersion("2.0.0.0")]
// Aktiviert u. a. die vom Betriebssystem vorgegebenen TLS-Versionen.
[assembly: TargetFramework(".NETFramework,Version=v4.7.2", FrameworkDisplayName = ".NET Framework 4.7.2")]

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
            try
            {
                var p = ServicePointManager.SecurityProtocol;
                if (p != 0 && (p & SecurityProtocolType.Tls12) == 0)
                    ServicePointManager.SecurityProtocol = p | SecurityProtocolType.Tls12;
            }
            catch { }

            bool created;
            using (var mutex = new Mutex(true, "Local\\StundenplanWidget.SingleInstance", out created))
            {
                if (!created)
                {
                    MessageBox.Show("Das Stundenplan-Widget läuft bereits (Symbol im Infobereich der Taskleiste).", "Stundenplan");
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
            try { File.AppendAllText(Path.Combine(Config.Dir, "error.log"), DateTime.Now.ToString("s") + "  " + ex + "\r\n\r\n"); } catch { }
        }
    }
}
