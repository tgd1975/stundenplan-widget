#!/usr/bin/env python3
"""Paketbeschreibung (AppxManifest.xml) des Windows-Pakets mit dem Widget-Anbieter (GU-4).

Eine Datei für das MSIX, das App und Anbieter zugleich ist (Grundsatz 2 in konzepte/offen/gesamt.md): die Anwendung, der COM-Server
für das Widget-Board und die neun Widget-Definitionen. Namen und Beschreibungen stammen aus gemeinsam/texte.json (kein Text hier im
Code); Arten und Größen müssen mit windows/src/Karten.cs übereinstimmen (tools: windows/paket/test_manifest.py prüft es).

  python3 windows/paket/manifest.py --version 0.1.5.0 --arch x64 --ausgabe AppxManifest.xml                 (Testpaket)
  python3 windows/paket/manifest.py --profil store --version 2.0.99.0 --arch x64 --ausgabe AppxManifest.xml   (Store, GU-5)

Name, Publisher und Anzeigenamen stehen an einer einzigen Stelle: windows/paket/identitaet.json (Profile „test“ und „store“).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

WURZEL = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
import gemeinsam_texte  # noqa: E402

# Dieselbe Klasse wie Anbieter.Klasse in windows/anbieter/Anbieter.cs.
KLASSE = "5B8E2C4A-6F13-4D97-A0C5-3E7B91D2F864"
IDENTITAET = Path(__file__).resolve().parent / "identitaet.json"
PLATZHALTER = "PLATZHALTER"
PROFILE = ("test", "store")
PROGRAMM = "StundenplanWidget.exe"
ARGUMENT = "-RegisterProcessAsComServer"   # Program.ComArgument in windows/src/Program.cs

# Kennung der Definition, Art des Fensters am Schreibtisch, Größen (wie Karten.Arten in windows/src/Karten.cs),
# Schlüssel des Namens und der Beschreibung in gemeinsam/texte.json.
ARTEN = [
    ("NaechsteStunde", "next", ("small", "medium"), "bereich_naechste_stunde", "widgetart_naechste_stunde_info"),
    ("Stundenplan", "timetable", ("small", "medium", "large"), "bereich_stundenplan", "widgetart_stundenplan_info"),
    ("Tests", "exams", ("small", "medium", "large"), "bereich_tests", "widgetart_tests_info"),
    ("Hausuebungen", "homework", ("small", "medium", "large"), "bereich_hausuebungen", "widgetart_hausuebungen_info"),
    ("Klassenbuch", "classreg", ("medium", "large"), "bereich_klassenbuch", "widgetart_klassenbuch_info"),
    ("Abwesenheiten", "absences", ("medium", "large"), "bereich_abwesenheiten", "widgetart_abwesenheiten_info"),
    ("Mitteilungen", "messages", ("medium", "large"), "bereich_mitteilungen", "widgetart_mitteilungen_info"),
    ("Uebersicht", "overview", ("medium", "large"), "bereich_uebersicht", "widgetart_uebersicht_info"),
    ("Sammel", "all", ("medium", "large"), "widget_sammel", "widgetart_sammel_info"),
]

def ARTEN_KURZ():
    """(Kennung, Art, Größen) je Widget – wie Karten.Arten in windows/src/Karten.cs (der Test vergleicht beides)."""
    return [(a[0], a[1], a[2]) for a in ARTEN]


# Bilder im Ordner Assets des Pakets (gezeichnet von den Tests: windows/tests/KartenBilder.cs, „Bilder des Pakets“).
LOGOS = ["StoreLogo.png", "Square44x44Logo.png", "Square150x150Logo.png"]


def bilder() -> list[str]:
    """Alle Dateien, die im Ordner Assets des Pakets liegen müssen."""
    liste = list(LOGOS)
    for kennung, *_ in ARTEN:
        liste += [f"Symbol_{kennung}.png", f"Vorschau_{kennung}_hell.png", f"Vorschau_{kennung}_dunkel.png"]
    return liste


def text(texte: dict, schluessel: str) -> str:
    wert = gemeinsam_texte.fassung(texte[schluessel], "windows")
    if not isinstance(wert, str):
        raise ValueError(f"{schluessel}: kein Text für Windows")
    return wert


def sperrbildschirm(groessen) -> bool:
    """Windows bietet ein Widget am Sperrbildschirm an, wenn es die Größe „klein“ hat (SBE-5)."""
    return "small" in groessen


def definition(texte: dict, kennung: str, groessen, name_schluessel: str, info_schluessel: str) -> str:
    name = text(texte, name_schluessel)
    info = text(texte, info_schluessel)
    kapazitaeten = "\n".join(f'                      <Capability><Size Name="{g}" /></Capability>' for g in groessen)
    alt = quoteattr(name)
    return f"""                  <Definition Id="{kennung}" DisplayName={quoteattr(name)} Description={quoteattr(info)} AllowMultiple="true" IsCustomizable="true">
                    <Capabilities>
{kapazitaeten}
                    </Capabilities>
                    <ThemeResources>
                      <Icons><Icon Path="Assets\\Symbol_{kennung}.png" /></Icons>
                      <Screenshots><Screenshot Path="Assets\\Vorschau_{kennung}_hell.png" DisplayAltText={alt} /></Screenshots>
                      <DarkMode><Screenshots><Screenshot Path="Assets\\Vorschau_{kennung}_dunkel.png" DisplayAltText={alt} /></Screenshots></DarkMode>
                      <LightMode><Screenshots><Screenshot Path="Assets\\Vorschau_{kennung}_hell.png" DisplayAltText={alt} /></Screenshots></LightMode>
                    </ThemeResources>
                  </Definition>"""


# Dieselben Einträge, die Microsoft.WindowsAppSDK.Widgets in einem Paket mit Framework-Abhängigkeit selbst ergänzt
# (runtimes-framework/package.appxfragment): Das Paket liefert die Laufzeit mit, also trägt es sie selbst ein (wie die Probe GU-1).
LAUFZEIT = """  <Extensions>
    <Extension Category="windows.activatableClass.proxyStub">
    <ProxyStub ClassId="93022121-B6C9-4A22-90DB-763E24FD99E1">
    <Path>Microsoft.Windows.Widgets.dll</Path>
    <Interface Name="Microsoft.Windows.Widgets.Providers.IWidgetProvider2" InterfaceId="38C3A963-DD93-479D-9276-04BF84EE1816"/>
    <Interface Name="Microsoft.Windows.Widgets.Providers.IWidgetProviderAnalytics" InterfaceId="661985A5-D187-482D-9EEF-6FDA05D21845"/>
    <Interface Name="Microsoft.Windows.Widgets.Providers.IWidgetProviderErrors" InterfaceId="90C1B5F0-0D3A-4AC6-ABB7-C97B367B8FCC"/>
    <Interface Name="Microsoft.Windows.Widgets.Providers.IWidgetResourceProvider" InterfaceId="DCF328C0-012C-40F5-BB28-3A1C714D027D" />
    <Interface Name="Microsoft.Windows.Widgets.Providers.IWidgetAnnouncementInvokedTarget" InterfaceId="2B62C81E-5947-439E-B213-7C59C13659A7"/>
    <Interface Name="Microsoft.Windows.Widgets.Providers.IWidgetProviderMessage" InterfaceId="EA4DC186-9E24-4B35-A5EF-A9F5DF72D6AC"/>
    <Interface Name="Microsoft.Windows.Widgets.Feeds.Providers.IFeedProvider" InterfaceId="7293A12B-0329-458D-AC25-5332BE478FDE"/>
    <Interface Name="Microsoft.Windows.Widgets.Feeds.Providers.IFeedResourceProvider" InterfaceId="e1b6266d-88a0-416c-9440-e341cb047cd3"/>
    <Interface Name="Microsoft.Windows.Widgets.Feeds.Providers.IFeedProviderMessage" InterfaceId="60c2442a-4c9d-4880-ba26-caca9e567dd4"/>
    <Interface Name="Microsoft.Windows.Widgets.Feeds.Providers.IFeedProviderAnalytics" InterfaceId="f6885791-3085-4bd7-9cb1-4f1354c3a687"/>
    <Interface Name="Microsoft.Windows.Widgets.Feeds.Providers.IFeedProviderErrors" InterfaceId="6611e00a-d86c-49a3-9381-b7da67ee62dc"/>
    <Interface Name="Microsoft.Windows.Widgets.Feeds.Providers.IFeedAnnouncementInvokedTarget" InterfaceId="5d44ae2a-072c-4df9-9fe5-34d5d2e9ff63"/>
    </ProxyStub>
    </Extension>
    <Extension Category="windows.activatableClass.inProcessServer">
      <InProcessServer>
        <Path>Microsoft.Windows.Widgets.dll</Path>
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Providers.WidgetUpdateRequestOptions" ThreadingModel="both" />
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Providers.WidgetManager" ThreadingModel="both" />
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Providers.WidgetResourceResponse" ThreadingModel="both" />
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Notifications.WidgetAnnouncement" ThreadingModel="both" />
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Feeds.Providers.FeedManager" ThreadingModel="both" />
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Feeds.Providers.CustomQueryParametersUpdateOptions" ThreadingModel="both" />
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Feeds.Providers.FeedResourceResponse" ThreadingModel="both" />
        <ActivatableClass ActivatableClassId="Microsoft.Windows.Widgets.Notifications.FeedAnnouncement" ThreadingModel="both" />
      </InProcessServer>
    </Extension>
  </Extensions>"""


class IdentitaetFehler(ValueError):
    """Die Paketidentität des Profils ist nicht benutzbar (zum Beispiel noch Platzhalter)."""


def identitaet(profil: str, datei: Path | None = None) -> dict:
    """Die Identität des Profils „test“ oder „store“ aus identitaet.json. Platzhalter und fehlende Werte sind ein Fehler mit klarer Meldung."""
    if profil not in PROFILE:
        raise IdentitaetFehler(f"Unbekanntes Profil „{profil}“ (erlaubt: {', '.join(PROFILE)})")
    daten = json.loads((datei or IDENTITAET).read_text(encoding="utf-8"))
    werte = daten.get(profil)
    if not isinstance(werte, dict):
        raise IdentitaetFehler(f"identitaet.json hat kein Profil „{profil}“")
    noetig = ["name", "publisher", "herausgeber", "anzeigename"] + (["produkt_id"] if profil == "store" else [])
    fehlt = [k for k in noetig if not isinstance(werte.get(k), str) or not werte[k].strip() or PLATZHALTER in werte[k]]
    if fehlt:
        raise IdentitaetFehler(
            f"Die Paketidentität für das Profil „{profil}“ ist noch nicht eingetragen (windows/paket/identitaet.json: {', '.join(fehlt)}). "
            "Die Werte nennt Partner Center, siehe docs/entwicklung/store.md, Teil 1.")
    if profil == "store" and not werte["publisher"].startswith("CN="):
        raise IdentitaetFehler("Der Publisher des Store-Pakets beginnt mit „CN=“ (Partner Center: Product identity → Package/Identity/Publisher)")
    return {k: werte[k] for k in (*noetig,)}


def manifest(version: str, arch: str, ident: dict, texte: dict | None = None) -> str:
    """Der Text der AppxManifest.xml. version: vier Zahlen (a.b.c.d); arch: x64 oder arm64."""
    if texte is None:
        texte = gemeinsam_texte.lade()
    app = text(texte, "app_name_kurz")
    anzeige = ident["anzeigename"]   # Package/Properties/DisplayName: im Store der reservierte Name
    beschreibung = text(texte, "einst_info_beschreibung")
    definitionen = "\n\n".join(definition(texte, *a[:1], a[2], a[3], a[4]) for a in ARTEN)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!--
  Paketbeschreibung des Windows-Pakets (GU-4). Erzeugt von windows/paket/manifest.py – nicht von Hand ändern.
  Der Teil „Widget-Anbieter“ folgt Microsofts Anleitung
  (https://learn.microsoft.com/windows/apps/develop/widgets/implement-widget-provider-cs und
  https://learn.microsoft.com/windows/apps/develop/widgets/widget-provider-manifest).
-->
<Package
  xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
  xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
  xmlns:uap3="http://schemas.microsoft.com/appx/manifest/uap/windows10/3"
  xmlns:com="http://schemas.microsoft.com/appx/manifest/com/windows10"
  xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
  IgnorableNamespaces="uap uap3 com rescap">

  <Identity Name={quoteattr(ident["name"])} Publisher={quoteattr(ident["publisher"])} Version={quoteattr(version)} ProcessorArchitecture={quoteattr(arch)} />

  <Properties>
    <DisplayName>{escape(anzeige)}</DisplayName>
    <PublisherDisplayName>{escape(ident["herausgeber"])}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>

  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>

  <Resources>
    <Resource Language="de-DE" />
  </Resources>

  <Applications>
    <Application Id="App" Executable="{PROGRAMM}" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements
        DisplayName={quoteattr(app)}
        Description={quoteattr(beschreibung)}
        BackgroundColor="transparent"
        Square150x150Logo="Assets\\Square150x150Logo.png"
        Square44x44Logo="Assets\\Square44x44Logo.png" />

      <Extensions>
        <!-- COM-Server: das Board startet das Programm und fragt nach dieser Klasse -->
        <com:Extension Category="windows.comServer">
          <com:ComServer>
            <com:ExeServer Executable="{PROGRAMM}" Arguments="{ARGUMENT}" DisplayName={quoteattr(app)}>
              <com:Class Id="{KLASSE}" DisplayName={quoteattr(app)} />
            </com:ExeServer>
          </com:ComServer>
        </com:Extension>

        <!-- Widget-Anbieter: neun Arten, Größen nach konzepte/offen/gesamt.md; „klein“ nur, wo es am Sperrbildschirm erlaubt ist (SBE-5) -->
        <uap3:Extension Category="windows.appExtension">
          <uap3:AppExtension Name="com.microsoft.windows.widgets" DisplayName={quoteattr(app)} Id="StundenplanWidget" PublicFolder="Public">
            <uap3:Properties>
              <WidgetProvider>
                <ProviderIcons>
                  <Icon Path="Assets\\StoreLogo.png" />
                </ProviderIcons>
                <Activation>
                  <CreateInstance ClassId="{KLASSE}" />
                </Activation>
                <Definitions>

{definitionen}

                </Definitions>
              </WidgetProvider>
            </uap3:Properties>
          </uap3:AppExtension>
        </uap3:Extension>
      </Extensions>
    </Application>
  </Applications>

  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>

{LAUFZEIT}

</Package>
"""


def fehlende_bilder(ordner: Path) -> list[str]:
    return [b for b in bilder() if not (ordner / b).is_file()]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--bilder-pruefen", metavar="ORDNER", help="nur prüfen, ob alle Bilder des Pakets im Ordner liegen")
    p.add_argument("--version", help="vier Zahlen, zum Beispiel 0.1.5.0")
    p.add_argument("--arch", choices=["x64", "arm64"])
    p.add_argument("--profil", choices=PROFILE, default="test", help="Identität aus identitaet.json: test (Testzertifikat) oder store (Partner Center)")
    p.add_argument("--identitaet-pruefen", action="store_true", help="nur prüfen, ob das Profil benutzbar ist (Exit 3 bei Platzhaltern)")
    p.add_argument("--ausgabe")
    a = p.parse_args(argv)
    if a.bilder_pruefen:
        fehlt = fehlende_bilder(Path(a.bilder_pruefen))
        for b in fehlt:
            print(f"Bild fehlt: {b}", file=sys.stderr)
        return 1 if fehlt else 0
    try:
        ident = identitaet(a.profil)
    except IdentitaetFehler as e:
        print(f"Fehler: {e}", file=sys.stderr)
        return 3
    if a.identitaet_pruefen:
        return 0
    if not (a.version and a.arch and a.ausgabe):
        p.error("--version, --arch und --ausgabe sind nötig")
    if len(a.version.split(".")) != 4 or not all(t.isdigit() for t in a.version.split(".")):
        print("Die Version braucht vier Zahlen (a.b.c.d)", file=sys.stderr)
        return 2
    Path(a.ausgabe).write_text(manifest(a.version, a.arch, ident), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
