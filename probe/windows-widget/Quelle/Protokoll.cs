using System.Runtime.InteropServices;

namespace ProbeWidget;

/// <summary>Schreibt eine Textdatei, die der Besitzer (oder das Skript auf dem Runner) nachher lesen kann.</summary>
/// <remarks>
/// Im Paket liegt sie unter %LOCALAPPDATA%\Packages\&lt;Paketfamilie&gt;\LocalState\probe.log, ohne Paket unter
/// %TEMP%\ProbeWidget\probe.log. Es werden nur technische Angaben geschrieben (keine Daten, keine Zugänge).
/// </remarks>
internal static class Protokoll
{
    static readonly object Sperre = new();
    static string? _datei;

    public static string Datei => _datei ??= Bestimmen();

    static string Bestimmen()
    {
        string ordner;
        try
        {
            ordner = Windows.Storage.ApplicationData.Current.LocalFolder.Path;
        }
        catch (Exception)   // ohne Paketidentität (zum Beispiel --selbsttest)
        {
            ordner = Path.Combine(Path.GetTempPath(), "ProbeWidget");
        }
        Directory.CreateDirectory(ordner);
        return Path.Combine(ordner, "probe.log");
    }

    public static void Schreibe(string text)
    {
        try
        {
            lock (Sperre)
            {
                var datei = Datei;
                if (File.Exists(datei) && new FileInfo(datei).Length > 512 * 1024)
                {
                    File.Move(datei, datei + ".alt", overwrite: true);
                }
                File.AppendAllText(datei, $"{DateTime.Now:yyyy-MM-dd HH:mm:ss.fff} [{Environment.ProcessId}] {text}{Environment.NewLine}");
            }
        }
        catch (Exception)
        {
            // Das Protokoll darf den Anbieter nie zu Fall bringen.
        }
    }

    // Nur Typ und HRESULT: Meldungstexte können Pfade mit dem Benutzernamen enthalten.
    public static void Fehler(string wo, Exception e) => Schreibe($"FEHLER in {wo}: {e.GetType().Name} (HRESULT 0x{e.HResult:X8})");

    public static string System() =>
        $"{RuntimeInformation.OSDescription}, Prozess {RuntimeInformation.ProcessArchitecture}, {RuntimeInformation.FrameworkDescription}";
}
