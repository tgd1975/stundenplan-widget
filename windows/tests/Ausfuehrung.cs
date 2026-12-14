// Bringt die Abschnitte aus Test.cs (Section/Check) in MSTest: je Abschnitt ein Testfall, damit `dotnet test` sie einzeln
// meldet. Die Prüfungen selbst bleiben Check(…) in tests\*.cs; schlägt eine fehl, steht ihre Zeile in der Meldung des Falls.
using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.VisualStudio.TestTools.UnitTesting;

[TestClass]
public class Ausfuehrung
{
    public static IEnumerable<string> Abschnitte() { return T.SectionNames(); }

    public static IEnumerable<object[]> Namen() { return Abschnitte().Select(n => new object[] { n }); }

    [TestMethod]
    [DynamicData(nameof(Namen))]
    public void Abschnitt(string name)
    {
        if (!OperatingSystem.IsWindows() && T.NeedsWindows(name)) Assert.Inconclusive("braucht Windows (DPAPI) – läuft in der CI auf windows-latest");
        int checks;
        List<string> failed = T.RunSection(name, out checks);
        Assert.AreEqual(0, failed.Count, failed.Count + " von " + checks + " Prüfungen fehlgeschlagen:\n" + string.Join("\n", failed));
        Assert.IsTrue(checks > 0, "keine einzige Prüfung gelaufen");
    }
}
