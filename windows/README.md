# stundenplan-widget – Windows

Kleines Desktop-Widget, das den heutigen Schultag aus WebUntis anzeigt. Nach dem
Ende der letzten (nicht entfallenen) Stunde springt es auf den nächsten Schultag
(„Morgen“, am Freitagnachmittag „Montag“, nach den Ferien das Datum).

Angezeigt werden: Stundennummer, Uhrzeit, Fach, Raum, Lehrkraft, Hinweistexte.
Doppelstunden werden zusammengefasst. Markiert werden Entfall (rot, durchgestrichen),
Vertretung/Raumänderung (orange), Prüfungen (violett) und die laufende Stunde.

## Installation

**Variante A – fertige EXE:** `StundenplanWidget.exe` starten. Windows SmartScreen meldet
eventuell „Unbekannter Herausgeber“ (die Datei ist nicht signiert) → „Weitere
Informationen“ → „Trotzdem ausführen“.

**Variante B – selbst kompilieren (empfohlen, wenn SmartScreen stört):**
`build.cmd` doppelklicken. Das nutzt den in Windows enthaltenen C#-Compiler von
.NET Framework 4.x, es muss nichts installiert werden. Ergebnis: `StundenplanWidget.exe`
im selben Ordner.

Voraussetzung: Windows 10 oder 11 (enthält .NET Framework 4.8).

## Einrichtung

Beim ersten Start öffnet sich das Einstellungsfenster:

1. **Schule suchen** (Name oder Ort) und Treffer anklicken – füllt Server und Schulname.
   Alternativ die Adresse der WebUntis-Anmeldeseite in das Feld *Server* einfügen,
   z. B. `https://nessa.webuntis.com/WebUntis/?school=gym-musterstadt` – Server und
   Schulname werden daraus übernommen.
2. **Benutzername und Passwort** wie bei der WebUntis-Anmeldung im Browser.
3. **Klasse** leer lassen (eigener Stundenplan). Nur bei Eltern-Konten oder wenn der
   eigene Stundenplan nicht abrufbar ist, die Klasse eintragen (z. B. `8b`).
4. „Verbindung testen“ → „Speichern“.

## Bedienung

| Aktion | Wirkung |
|---|---|
| Ziehen mit linker Maustaste | Widget verschieben (Position wird gespeichert) |
| Doppelklick | WebUntis im Browser öffnen |
| Rechtsklick / Symbol im Infobereich | Menü: Aktualisieren, Einstellungen, „Immer im Vordergrund“, „Mit Windows starten“, Beenden |

Standardmodus ist „Auf dem Desktop“: Das Widget liegt hinter allen Fenstern.
„Immer im Vordergrund“ legt es über alle Fenster.

## Technisches

- Daten: WebUntis-JSON-RPC-Schnittstelle (`/WebUntis/jsonrpc.do`), Abruf von heute
  + 13 Tagen, alle 30 Minuten (einstellbar), zusätzlich nach dem Aufwachen aus dem Standby und – nach einem Fehler – sobald wieder Netz da ist.
  Pro Abruf: Anmelden → Stundenplan + Zeitraster → Abmelden.
- Einstellungen: `%APPDATA%\StundenplanWidget\config.txt`; das Passwort ist per Windows-DPAPI
  verschlüsselt (nur mit demselben Windows-Konto lesbar).
- Letzter Stand wird in `cache.json` gespeichert → Anzeige auch offline nach Neustart.
- Bei „Benutzername oder Passwort falsch“ versucht das Widget keine weiteren
  automatischen Anmeldungen (Schutz vor Kontosperre), bis die Einstellungen geändert
  oder manuell aktualisiert wird.
- Autostart: Registry-Eintrag unter `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- Fehlerprotokoll bei Abstürzen: `%APPDATA%\StundenplanWidget\error.log`.

## Tests

Mit Mono (Linux/macOS) oder unter Windows mit `csc`:

```bash
python3 tools/mock_untis.py 8765
```

```bash
cd windows && mcs -langversion:5 -target:winexe -codepage:utf8 -out:StundenplanWidget.exe -r:System.dll -r:System.Drawing.dll -r:System.Windows.Forms.dll -r:System.Web.Extensions.dll -r:System.Security.dll src/*.cs
```

```bash
cd windows && mcs -langversion:5 -out:tests/test.exe -r:StundenplanWidget.exe -r:System.Web.Extensions.dll tests/Test.cs && cp StundenplanWidget.exe tests/ && mono tests/test.exe
```

## Einschränkungen

- Es ist ein Desktop-Widget, kein Eintrag im Windows-11-Widget-Board (Win+W). Dafür
  wäre eine signierte, als MSIX paketierte App nötig.
- Schulen, die nur Anmeldung per Microsoft/Google/IServ (SSO) zulassen, funktionieren
  nicht – es wird ein WebUntis-Passwort benötigt.
- Einige Schulen sperren den API-Zugriff für Schülerkonten; dann erscheint
  „Keine Berechtigung“. Abhilfe ggf. über das Feld *Klasse*.
