# Texte: eine Quelle für alle Plattformen

Jeder Text, den Nutzer sehen, steht **einmal** in `gemeinsam/texte.json`. Jede Plattform nimmt ihn aus einer
Datei, die daraus erzeugt wird. Ein Text wird an einer Stelle geändert und gilt überall (Vorgabe des Besitzers,
Konzept `konzepte/erledigt/review.md`, RF-6).

> **Regel: Ein neuer Text kommt nur über `gemeinsam/texte.json`.** Kein Text für Nutzer steht als
> Zeichenkette im Code, in einem Layout oder in `strings.xml` einer Plattform, sobald diese Plattform eine
> erzeugte Datei hat. `python3 tools/gemeinsam.py --pruefen` (in der CI, ruft `tools/gemeinsam_texte.py --pruefen` mit) lehnt Kopien ab; `pr-pruefer`
> und `plattform-abgleich` prüfen es mit.

## Was hinein gehört – und was nicht

Hinein: alles, was ein Nutzer auf dem Bildschirm liest.

- Widgets: Titel, Zeilen, Marken („Entfall“, „+ 3 weitere“), Leer-, Fehler- und Hinweistexte, die festen
  Fehlertexte des Datenkerns (auch die gekürzten Fassungen, die ins Widget kommen).
- Einstellungen: Beschriftungen, Schalter, Schaltflächen, Dialoge, Hinweise, Meldungen.
- Namen der Bereiche, Widget-Arten, Designs, Feste, Positionen und Anordnungen; Wochentage.
- Name und Beschreibung in der Widget-Auswahl des Systems, App-Name, Menüs.
- Linux: die Fragen und Ausgaben von `stundenplan.py setup` und der Kommandozeile, die ein Nutzer liest.

Nicht hinein: Protokollzeilen und Meldungen nur für Entwickler, `help=` der Kommandozeile, Conky-Konfiguration,
reguläre Ausdrücke, Schlüssel und Dateinamen, HTTP-Kopfzeilen, Schriftnamen, Farbcodes, der Inhalt der
Diagnose-Datei, Demo- und Beispieldaten (fiktive Namen und Fächer; auch die Beispieldaten der
Vorschau-Layouts `widget_preview*` der Widget-Auswahl), Texte in Skripten (`ci.cmd`,
`install.sh`), Tests.

## Format

Eine flache Datei: Schlüssel → Wert. Schlüssel sind `snake_case` aus `a-z`, `0-9` und `_`, ohne Umlaute
(`hausuebungen_anzahl`). Einträge, die mit `_` beginnen, sind Anmerkungen und werden nicht erzeugt
(`_hinweis`, `_abweichungen`). Ein Wert ist:

| Art | Beispiel | Bedeutung |
| --- | --- | --- |
| Zeichenkette | `"Noch keine Daten."` | derselbe Text auf allen fünf Plattformen |
| mit Platzhaltern | `"Unerwartete Antwort ({wo})."` | wird eine Funktion mit Parametern |
| Einzahl/Mehrzahl | `{"eins": "{n} Hausübung", "mehr": "{n} Hausübungen"}` | `eins` bei `n == 1`, sonst `mehr` |
| Liste | `["Montag", "Dienstag", …]` | ein Feld; ohne Platzhalter |
| Fassung je Plattform | `{"linux": "", "android+iphone": "Zum Einrichten tippen.", "mac": "Zum Einrichten klicken.", "windows": "Rechtsklick → „Kind“."}` | die Schlüssel sind `linux`, `android`, `iphone`, `mac`, `windows`, mit `+` zusammengefasst; jede Plattform höchstens einmal; `alle` für alle fünf (nur allein) |

- **Gibt es den Text auf einer Plattform nicht** (zum Beispiel die Fragen der Einrichtung im Terminal, nur
  Linux), nennt der Eintrag nur die Plattformen, die ihn haben. Die anderen bekommen keine Konstante.
- **Platzhalter** `{name}`: kleingeschrieben, Ziffern und `_`. `{n}` und `{n_…}` sind ganze Zahlen, alle
  anderen Zeichenketten, die der Aufrufer fertig einsetzt (Datum, Name, Fehlertext). Andere geschweifte
  Klammern gibt es nicht. Die Parameter heißen im Code wie die Platzhalter, in der Reihenfolge des ersten
  Auftretens; bei Einzahl/Mehrzahl immer mit `n`.
- **Zusammengesetzte Texte:** ein Satz, den der Nutzer als Ganzes liest, ist ein Text (mit Platzhaltern),
  auch wenn der Code ihn aus Teilen baut. Trennzeichen zwischen Zeilen (`", "`, `" · "`, Zeilenumbrüche) bleiben
  im Code. **Bedienhinweise** (Tippen, Klicken, Rechtsklick …) sind eigene Texte (`hinweis_…`) mit einer
  Fassung je Plattform; der Code hängt sie mit einem Leerzeichen an den Hauptsatz.
- **Ausgangspunkt ist Linux** (Grundsatz 3 des Konzepts). Weicht eine Plattform ab, braucht es einen Grund
  (die Plattform kann es nicht anders, eine Vorgabe der Gestaltung oder ein belegter Fehler unter Linux).
- **Plattformwörter** bleiben je Plattform: Wo ein Text das System nennt (Schlüsselbund, Keystore, DPAPI, Tippen,
  Klicken, Dateimanager), steht ein Eintrag mit mehreren Fassungen – zum Beispiel `diagnose_vorher`,
  `einst_info_beschreibung`, `einst_link_anleitung`, `einst_zugang_entfernen_detail`, `widgetart_sammel_info`.
  Der übrige Satz ist in allen Fassungen derselbe.
- Führende und abschließende Leerzeichen sind nicht erlaubt (Android-Ressourcen verlieren sie).
- Die Anmerkung `_abweichungen` hält die bisherigen Fassungen der Plattformen fest, die der gemeinsame Wortlaut
  (Linux, bei Texten ohne Linux-Fassung die Mehrheit der Plattformen, bei Gleichstand Android) ablöst – nur zur
  Nachschau, sie wird nicht erzeugt und muss nicht gepflegt werden.
- **Hauptsatz und Hinweis:** Wo eine Plattform nur den Bedienhinweis anders sagt, steht der Hauptsatz einmal und der
  Hinweis je Plattform (`leer_kein_kind` + `hinweis_kind`, `leer_nicht_eingerichtet` + `hinweis_nicht_eingerichtet`,
  `leer_keine_daten` + `hinweis_zum_laden`); der Code setzt beide mit einem Leerzeichen zusammen und lässt einen
  leeren Hinweis weg.

## Die erzeugten Dateien

`python3 tools/gemeinsam_texte.py` schreibt sie neu. Jede beginnt mit „Erzeugt aus `gemeinsam/texte.json` –
nicht von Hand ändern“. Der Erzeuger schreibt **nur Dateien, die es schon gibt**; die Datei einer Plattform
legt der Schritt an, der sie umstellt (`python3 tools/gemeinsam_texte.py --anlegen linux|android|apple|windows`).

| Plattform | Datei | Zugriff im Code |
| --- | --- | --- |
| Linux | `linux/texte.py` | `texte.NOCH_KEINE_DATEN`, `texte.hausuebungen_anzahl(n)` |
| Android | `android/core/src/main/kotlin/de/stundenplanwidget/app/core/Texte.kt` und `res/values/texte.xml` (Layouts, Manifest, Widget-Auswahl) | `Texte.nochKeineDaten`, `Texte.hausuebungenAnzahl(n)`, `@string/noch_keine_daten`, `@plurals/hausuebungen_anzahl` |
| iPhone, Mac | `ios/Core/Sources/StundenplanCore/Texte.swift` (der Mac über den Verweis auf den Kern; Fassungen je Gerät mit `#if os(macOS)`; Texte nur für den Mac mit `#if !os(iOS)`, weil der Mac-Code auch unter Linux übersetzt und getestet wird) | `Texte.nochKeineDaten`, `Texte.hausuebungenAnzahl(n)` |
| Windows | `windows/src/Texte.cs` (die erzeugte Datei kommt ohne `$"…"` aus, Platzhalter mit `+`) | `Texte.NochKeineDaten`, `Texte.HausuebungenAnzahl(n)` |

`texte.xml` enthält alle Texte von Android, auch die, die der Code über `Texte.kt` liest; ungenutzte
Ressourcen meldet die Lint-Prüfung höchstens als Warnung.

Warum erzeugte Dateien und nicht die JSON-Datei zur Laufzeit: Die Datei müsste in sechs Pakete (Linux-Installation,
Android-App, iPhone-App samt Widget-Erweiterung, Mac-App, Windows-Programm); fehlt sie in einem, zeigt dort kein
Widget etwas. Ein falscher Name fällt in der erzeugten Datei schon beim Bauen auf. Die Bauwerkzeuge brauchen
keinen neuen Schritt: `windows/StundenplanWidget.csproj` nimmt `src\**\*.cs`, Gradle, SwiftPM und XcodeGen nehmen jede Datei im Ordner,
der Mac den Kern über den Verweis. Linux kopiert alle Module (`install.sh`, Paket der Release), also auch
`texte.py`.

## Einen Text hinzufügen oder ändern

1. In `gemeinsam/texte.json` den Eintrag anlegen oder ändern – Wortlaut von Linux als Ausgangspunkt, bei
   Platzhaltern mit sprechenden Namen, bei Bedienwörtern als eigener Hinweis je Plattform.
2. `python3 tools/gemeinsam_texte.py` – schreibt die erzeugten Dateien.
3. Im Code den Text aus `Texte` nehmen, nirgends als Zeichenkette hinschreiben.
4. `python3 tools/gemeinsam_texte.py --pruefen` und die Tests der betroffenen Plattformen.

Eine Änderung an `texte.json` lässt die Jobs aller Plattformen laufen (`ci_betroffen.py`).

## Prüfen

`python3 tools/gemeinsam_texte.py --pruefen` (in der CI als Teil von `python3 tools/gemeinsam.py --pruefen`) meldet (Exit 1):

- eine erzeugte Datei, die nicht zu `texte.json` passt (auch von Hand geändert),
- auf jeder Plattform, die schon eine erzeugte Datei hat, einen Text, der im Code noch als Zeichenkette
  steht. Gesucht wird in den Quelldateien der Plattform ohne Tests und ohne die erzeugten Dateien: eine
  Zeichenkette, die genau so lautet (Platzhalter beliebig), oder – bei Sätzen ab 12 Zeichen – einen Text enthält.
  Texte unter 4 Zeichen (ohne Platzhalter) werden nicht gesucht – außer den Zeichen der Symboltabellen
  (Schlüssel `symbol_…`: „★“, „✉“, „◀“ …, „•“): dort muss die Zeichenkette genau so lauten, andere einzelne Zeichen
  bleiben unbeachtet. Ein f-String zählt wie eine Zeichenkette mit Einsetzung.
- auf denselben Plattformen einen Text, den der Code **aus Teilen zusammensetzt** („Bruchstück“): `"⚠ " + fehler`,
  `"+ " + n + " weitere"`, `"+ ${n} weitere"` mit Text drumherum, `"Keine Berechtigung (" + wo + ")"`. Zwei Arten:
  (1) ein festes Stück einer Zeichenkette (der Teil zwischen den Einsetzungen `${…}`, `$name`, `\(…)`, `{…}`, `%s`,
  ohne Leerraum am Rand), das ein Stück eines Textes ist und als Satzteil taugt – mehrere Wörter (ab 5 Zeichen), ein
  Bildzeichen wie „⚠“ oder ein Wort mit `:` oder `(` am Ende (ab 6 Zeichen); (2) bei einem Text mit Platzhaltern
  alle seine festen Stücke (zusammen ab 8 Zeichen, mindestens zwei) der Reihe nach in den Zeichenketten **einer
  Zeile**. Ein Stück, das selbst ein ganzer Text ohne Platzhalter ist („✓“), zählt nicht; einzelne Wörter, Trennzeichen
  (`": "`, `" · "`), Schlüssel und Dateiendungen auch nicht. Der Wortlaut dort kommt aus `Texte.*`; gibt es den
  ganzen Satz noch nicht, kommt er als neuer Text mit Platzhaltern nach `texte.json` (`--kopien` zeigt die Stellen).

**Gespeicherte Werte, die wie ein Text lauten** („dunkel“, „hell“, „rechts“ als Wert in `config.json` oder in einer
Conky-Datei) sind Kennungen, keine Texte. Eine Zeile, die mit `# kennung` (Python) oder `// kennung` endet, nimmt die
Suche aus. Nur dafür und nur dort, wo der Wert gespeichert wird; der Name, den Nutzer sehen, kommt aus der erzeugten
Datei.

Ausnahme nur dort, wo Sprache oder Gerüst Zeichenketten im Quelltext verlangen (zum Beispiel die App Intents
von Apple, die Titel und Beschreibungen zur Übersetzungszeit lesen und keine Konstanten aus dem Code nehmen, oder
ein Assembly-Attribut in C#, das eine Konstante verlangt). Das gilt für Kopien und Bruchstücke gleichermaßen:
ein Kommentar `texte-ausnahme-anfang: <Grund>` und weiter unten `texte-ausnahme-ende` nehmen die Zeilen dazwischen
aus der Suche. Ohne Grund ist der Anfang ein Fehler. Die Wortlaute dort stehen weiterhin in `texte.json`
(zum Beispiel `ios_intent_*`) und werden von Hand angeglichen.

`--kopien <plattform>` zeigt dieselbe Suche auch ohne erzeugte Datei: die Arbeitsliste, wenn eine Plattform
umgestellt wird.

Tests des Erzeugers: `python3 -m unittest -v tools/test_gemeinsam_texte.py` (je Zielsprache ein Beispiel,
Einzahl/Mehrzahl, Platzhalter, Zeichen, die ein Escape brauchen, Prüfung gegen die echte Datei).
