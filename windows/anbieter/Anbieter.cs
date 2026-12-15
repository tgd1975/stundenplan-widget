// Stundenplan-Widget für Windows – Widget-Anbieter für das Board (GU-4): der COM-Server, den Windows startet, wenn der Nutzer ein Widget
// anheftet (Paket/AppxManifest: com:ExeServer). Es ist dasselbe Programm wie die App am Schreibtisch (Grundsatz 2): wer es startet, ist gleich.
// Dieser Teil kennt nur das Windows App SDK und COM; was eine Karte zeigt, steht in src/Karten.cs und src/KartenDienst.cs (mit Tests).
// Ausnahme von der Abdeckung (GU-3): die Aktivierung durch das Board läuft nur auf einem PC mit Board, nicht auf einem Runner (Ergebnis GU-1).
using System;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using Microsoft.Windows.Widgets.Providers;
using WinRT;

namespace StundenplanWidget
{
    static class Anbieter
    {
        /// Die Klasse des COM-Servers; steht auch in Paket/AppxManifest.xml (windows/paket/manifest.py).
        public const string Klasse = "5B8E2C4A-6F13-4D97-A0C5-3E7B91D2F864";

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        static extern int GetCurrentPackageFullName(ref int length, StringBuilder name);

        [DllImport("ole32.dll")]
        static extern int CoRegisterClassObject([MarshalAs(UnmanagedType.LPStruct)] Guid rclsid,
            [MarshalAs(UnmanagedType.IUnknown)] object pUnk, uint dwClsContext, uint flags, out uint lpdwRegister);

        /// Läuft das Programm als Paket (MSIX)? Nur dann kann das Board es erreichen; die ZIP ohne Paket zeigt nur die Fenster am Schreibtisch.
        public static bool HatPaket()
        {
            int length = 0;
            return GetCurrentPackageFullName(ref length, null) == 122;   // ERROR_INSUFFICIENT_BUFFER: es gibt einen Namen (15700 = kein Paket)
        }

        /// Meldet den Anbieter bei Windows an (eigener Thread, damit das Board in einem eigenen Apartment ankommt) und hängt die Karten an die App.
        public static void Starte(WidgetApp app)
        {
            if (!HatPaket()) return;
            var dienst = new KartenDienst(app.Board, new KartenBild(), new Senke(), delegate { return DateTime.Now; }, delegate { app.Post(app.OpenSettings); });
            app.Karten = dienst;
            var thread = new Thread(delegate () { Server(app, dienst); });
            thread.SetApartmentState(ApartmentState.MTA);
            thread.IsBackground = true;
            thread.Start();
        }

        static void Server(WidgetApp app, KartenDienst dienst)
        {
            try
            {
                ComWrappersSupport.InitializeComWrappers();
                var fabrik = new WidgetProviderFactory(app, dienst);
                uint cookie;
                int hr = CoRegisterClassObject(Guid.Parse(Klasse), fabrik, 0x4 /* CLSCTX_LOCAL_SERVER */, 0x1 /* REGCLS_MULTIPLEUSE */, out cookie);
                if (hr < 0) Marshal.ThrowExceptionForHR(hr);
                new ManualResetEvent(false).WaitOne();   // das Programm endet mit der App; Windows räumt die Anmeldung dann selbst weg
                GC.KeepAlive(fabrik);
            }
            catch (Exception ex) { Program.Log(ex); }
        }
    }

    /// Gibt eine Karte an das Board weiter.
    sealed class Senke : IKartenSenke
    {
        public void Sende(string widgetId, string vorlage, string daten, string zustand)
        {
            try
            {
                var optionen = new WidgetUpdateRequestOptions(widgetId);
                optionen.Template = vorlage;
                optionen.Data = daten;
                optionen.CustomState = zustand;
                WidgetManager.GetDefault().UpdateWidget(optionen);
            }
            catch (Exception ex) { Program.Log(ex); }
        }
    }
}
