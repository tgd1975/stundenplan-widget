using System.Runtime.InteropServices;
using ProbeWidget;
using ProbeWidget.COM;

// Aufrufe:
//   ProbeWidget.exe                      COM-Server für das Widget-Board (so startet ihn das Board über das Paket)
//   ProbeWidget.exe --assets <Ordner>    zeichnet Logo und Vorschaubilder des Pakets
//   ProbeWidget.exe --selbsttest <Ordner> zeichnet Testbild hell und dunkel in allen Stufen, schreibt befund.txt
// Der Server hat nichts mit WebUntis zu tun: kein Netzwerk, keine Anmeldung, keine Daten.

const string Klasse = "7A0C6B52-9D43-4B7F-A6E5-1F2C3B4D5E60";   // CLSID, steht auch in Paket/AppxManifest.xml

if (args.Length >= 2 && args[0] == "--assets") { Werkzeug.Assets(args[1]); return 0; }
if (args.Length >= 2 && args[0] == "--selbsttest") { Werkzeug.Selbsttest(args[1]); return 0; }

Protokoll.Schreibe($"Start: {Protokoll.System()}, Argumente: {string.Join(' ', args)}");

[DllImport("ole32.dll")]
static extern int CoRegisterClassObject([MarshalAs(UnmanagedType.LPStruct)] Guid rclsid,
    [MarshalAs(UnmanagedType.IUnknown)] object pUnk, uint dwClsContext, uint flags, out uint lpdwRegister);

[DllImport("ole32.dll")]
static extern int CoRevokeClassObject(uint dwRegister);

WinRT.ComWrappersSupport.InitializeComWrappers();
var fabrik = new WidgetProviderFactory<WidgetProvider>();
var hr = CoRegisterClassObject(Guid.Parse(Klasse), fabrik, 0x4 /* CLSCTX_LOCAL_SERVER */, 0x1 /* REGCLS_MULTIPLEUSE */, out var cookie);
if (hr < 0)
{
    Protokoll.Schreibe($"CoRegisterClassObject fehlgeschlagen: 0x{hr:X8}");
    return 1;
}
Protokoll.Schreibe("COM-Server angemeldet, warte auf das Board");

try
{
    // Beenden: wenn das letzte Widget entfernt wurde, oder nach 10 Minuten ohne Widget und ohne Aufruf.
    while (!WidgetProvider.Leer.WaitOne(TimeSpan.FromSeconds(30)))
    {
        if (WidgetProvider.Anzahl == 0 && WidgetProvider.Ruhe > TimeSpan.FromMinutes(10))
        {
            Protokoll.Schreibe("Ende: seit 10 Minuten kein Widget und kein Aufruf");
            break;
        }
    }
}
finally
{
    CoRevokeClassObject(cookie);
    GC.KeepAlive(fabrik);
}
Protokoll.Schreibe("Ende");
return 0;
