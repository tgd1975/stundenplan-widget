# Sperrbildschirm und Nächste Stunde

Stand 2026-12-15, **umgesetzt**: Der Besitzer hat am 2026-12-11 Plattformen, Umfang und
Auslieferung entschieden (SBE-1 bis SBE-8). **Umgesetzt 2026-12-11:** SB-1, SB-2, SB-4, SB-9 und SB-10 (die Website ohne
Sperrbildschirm), das Widget „Nächste Stunde“ am Startbildschirm und am Schreibtisch auf allen fünf Plattformen (TD-88 bis
TD-92 in `TODO.md`). **Den Rest hat die Gesamtumsetzung (GU) am 2026-12-15 erledigt:** SB-3 (Android-Sperrbildschirm) als GU-10
(#196, TD-102): die fünf Widgets ohne Sperrbildschirm in `res/xml-v36/`, geprüft am Emulator mit Android 16 QPR2 (API 36.1; Ablauf
`android-emulator.yml`, Job „Sperrbildschirm“); SB-5 (iPhone-Sperrbildschirm) als GU-9 (#195, TD-101); SB-6 bis SB-8 (Windows:
Probe, Widget-Anbieter, Paket und Store) als GU-1 (#185), GU-4 (#193) und GU-5 (#194); der Rest von SB-10 (Website und
Anleitungen) als GU-12 (#201, TD-104). Was nur der Besitzer prüfen kann – was der Sperrbildschirm und das Widget-Board von Windows
am echten PC zeigen (TD-106), und die Einreichung im Microsoft Store (TD-107, TD-108) –, steht in `TODO.md`.

**Reihenfolge, Zuschnitt der Schritte und die Entscheidungen vom 2026-12-14 stehen in [gesamt.md](gesamt.md)** (Gesamtumsetzung); dieses Konzept bleibt als Begründung stehen.

Ein Blick aufs gesperrte Handy oder auf den Sperrbildschirm des PCs soll sagen, **was jetzt ist und
wohin es als Nächstes geht**. Dafür bekommt jede Plattform mit Sperrbildschirm ein kleines Widget
„Nächste Stunde“: iPhone, Android und Windows. Android und iPhone bekommen es auch für den
Startbildschirm. Die Idee stammt aus LW-2 (Nächste Stunde) in [lehrer.md](../offen/lehrer.md). Dieses Konzept
baut sie zuerst für Schülerinnen, Schüler und Eltern. Die Zeilen für Lehrkräfte (Pausenaufsicht,
„Vertretung für …“) setzt später LS-3 (Mein Tag, Nächste Stunde) darauf.

## Vorgaben des Besitzers

> „ich will das bei android, iphone und windows entsprechend haben ... mach das konzept dafür. wenn
> wir signierte msix apps machen müssen, dann wird das so sein ... wenn das erst wieder kommt in
> android ... auch gut - aber es kommt ... und iphone passts auch.
>
> und wenn wir ein startbildschirmwidget brauchen für android und iphone - super ... dann planen
> wir das ein“ (2026-12-11)

Vorher, als Frage (2026-12-11): „haben wir für die sperrbildschirme auch infos? also dort wos geht
(linux nicht - aber alle anderen?) oder können wir die widgets einfach dort anzeigen?“

## Befund

- **SBB-1 (iPhone):** Unsere Widgets bieten nur Mittel, Groß und Extragroß an
  ([StundenplanWidgets.swift:86](../../ios/Widgets/StundenplanWidgets.swift)). Der Sperrbildschirm
  kennt nur die Größen `accessoryRectangular` (zwei bis drei Zeilen), `accessoryCircular` (Kreis)
  und `accessoryInline` (eine Zeile über der Uhr). Sie sind einfarbig, das System tönt sie passend zum
  Hintergrundbild. StandBy (iPhone quer beim Laden) zeigt kleine Widgets (`systemSmall`), die wir
  auch nicht anbieten. Unsere Widgets erscheinen dort also gar nicht.
- **SBB-2 (Android):** Seit Android 5 gibt es am Sperrbildschirm keine fremden Widgets. Mit
  Android 16 QPR2 (Ende 2025) kommen sie zurück: als zweite Seite des Sperrbildschirms, zuerst auf
  Pixel-Geräten, andere Hersteller ziehen nach. **Jedes Widget** ist dort erlaubt, solange die App es
  nicht mit `widgetCategory="not_keyguard"` (in `res/xml-v36/`) ausschließt. Empfohlen sind etwa
  4 × 3 Zellen, dynamische Größe und dynamische Farben. Tippen verlangt das Entsperren. Unsere
  Widgets sind heute nur als `home_screen` angemeldet und würden dort also alle auftauchen, auch
  Klassenbuch und Abwesenheiten. Quelle:
  [Android Developers Blog, 2025-03](https://android-developers.googleblog.com/2025/03/widgets-on-lock-screen-faq.html),
  [9to5Google, 2025-08](https://9to5google.com/2025/08/20/android-qpr2-lock-screen-widgets/).
- **SBB-3 (Windows):** Windows 11 zeigt am Sperrbildschirm Widgets aus dem Widget-Board (Win+W).
  Seit 2025 dürfen das auch Widgets anderer Anbieter sein, zuerst im EWR. Ein Widget-Anbieter muss
  eine **paketierte App (MSIX)** sein und braucht das Windows App SDK (.NET 8 oder C++). Er liefert
  Adaptive Cards in drei Größen: klein, mittel, groß. Unser Widget ist heute ein Fenster am
  Schreibtisch, gebaut mit dem C#-Compiler von .NET Framework 4.x und als ZIP ohne Signatur
  ausgeliefert ([windows/README.md](../../windows/README.md), „Einschränkungen“). Welche Größen der
  Sperrbildschirm nimmt, ist nicht dokumentiert. Das klärt SB-6 (Windows-Probe). Quelle:
  [Widget-Anbieter (Win32)](https://learn.microsoft.com/windows/apps/develop/widgets/implement-widget-provider-win32),
  [Windows Latest, 2025-02](https://www.windowslatest.com/2025/02/05/hands-on-windows-11s-new-lock-screen-widget-customization-with-3rd-party-apps/amp/).
- **SBB-4 (Signatur für Windows):** Eine MSIX muss signiert sein. Zwei Wege sind möglich:
  über den **Microsoft Store**, der das Paket kostenlos signiert (die Anmeldung ist seit 2025 für
  Einzelpersonen gratis, mit Ausweis und Selfie), oder mit einem eigenen **OV-Zertifikat** einer
  Zertifizierungsstelle um etwa 150 bis 300 $ im Jahr. Azure Artifact Signing gibt es für
  Einzelpersonen nur in den USA und in Kanada. Quelle:
  [Code-Signing-Optionen](https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options),
  [Store gratis für Einzelpersonen](https://blogs.windows.com/windowsdeveloper/2025/09/10/free-developer-registration-for-individual-developers-on-microsoft-store/).
- **SBB-5 (Mac, Linux):** macOS hat keine Widgets am Sperrbildschirm, Linux (GNOME) auch nicht. Das
  bleibt so.
- **SBB-6 (Daten):** Alles Nötige ist schon da. Der Stundenplan reicht von heute bis +13 Tage,
  das Zeitraster liefert Beginn und Ende jeder Stunde. Einen neuen Abruf braucht es nicht.

## Grundsätze

1. **Eine Logik für alle.** Was „jetzt“, „Pause“, „dann“ und „danach“ ist, rechnet die Referenz
   `linux/untis.py`. Alle Plattformen bestehen dieselben Testfälle in `gemeinsam/faelle/`.
2. **Die Zeit läuft aus dem Speicher.** Der Wechsel von einer Stunde zur nächsten braucht kein Netz.
   Jede Plattform plant die Anzeige für jeden Stundenwechsel im Voraus aus dem letzten Stand:
   WidgetKit über einen Eintrag je Wechsel, Android über einen Wecker je Wechsel ohne Recht auf exakte
   Wecker, Windows über den Widget-Anbieter. Geladen wird wie bisher.
3. **Ohne Farbe lesbar.** Am Sperrbildschirm des iPhones gibt es keine Farbe. Änderungen tragen
   darum immer ein Zeichen und ein Wort: ⇄ für Raum oder Lehrkraft, ✗ für Entfall. Das gilt auch dort,
   wo Farbe möglich ist.
4. **Am Sperrbildschirm nichts Heikles.** Ihn sieht jeder, der das Gerät in die Hand nimmt. Erlaubt
   sind „Nächste Stunde“, Stundenplan, Tests und Hausübungen. Klassenbuch, Abwesenheiten und
   Mitteilungen dürfen nie dorthin, ebenso Übersicht und Sammel, die sie enthalten können
   (SBE-5).
5. **Tippen öffnet die App.** Das Widget selbst tut nichts. Am Sperrbildschirm verlangt das System
   vorher das Entsperren.
6. **Sicherheit wie bisher.** Kein neuer Ort für Passwort oder Sitzung (SI-1 bis SI-4). Der
   Widget-Anbieter unter Windows liest nur den Zwischenspeicher der App und meldet sich selbst nie an
   (siehe „Windows“).
7. **Gleiche Gestaltung.** Am Startbildschirm, auf dem Android-Sperrbildschirm und in StandBy sieht
   „Nächste Stunde“ aus wie die anderen Widgets: Farben, Designs und Feste wie gewohnt. Nur das
   iPhone-Rechteck, der Kreis, die Zeile und die Adaptive Cards unter Windows sind schlichter, weil das
   System es so verlangt.

## Was das Widget zeigt

![SB-1: Nächste Stunde als Widget, hell und dunkel](sperrbildschirm/sb-1.png)

Vier Zeilen, je nach Tageszeit:

| Zeile | Inhalt |
|---|---|
| **Jetzt** | die laufende Stunde: Fach, Lehrkraft, Raum, „2. Stunde, bis 09:35“ |
| **Pause** | nur zwischen zwei Stunden: „bis 09:50“ |
| **Dann** | die nächste Stunde, die stattfindet, mit Änderung („Raum 112 statt 105“, orange) |
| **Danach** | die übernächste, wenn Platz ist. Eine entfallene Stunde rot und durchgestrichen. |

Über den Tag hinweg ändert sich die Aussage:

![SB-3: Zustände über den Tag](sperrbildschirm/sb-3.png)

- **Vor der Schule:** „1. Stunde 07:50“ mit Fach, Raum und Lehrkraft.
- **In einer Stunde, in der Pause:** wie oben.
- **Die nächste Stunde entfällt:** sie steht da, mit ✗ und „entfällt“. Die Zeile danach zeigt die
  Stunde, die wirklich stattfindet.
- **Nach der letzten Stunde:** „Schluss für heute“ und die erste Stunde des nächsten Schultags. Der
  Tag wechselt nach derselben Regel wie `pick_day` in `docs/DESIGN.md`.
- **Wochenende, Ferien:** „Keine Stunden bis Do 07.01.“ mit der ersten Stunde danach. Liegt sie
  hinter den 14 Tagen, die wir laden: „Keine Stunden in den nächsten zwei Wochen“.
- **Ohne Netz:** Die Stunden laufen aus dem Speicher weiter. Ab dem Vortag steht „Stand gestern
  16:30“ darunter, wie heute „Stand …“ in den anderen Widgets.
- **Fehler:** kurz und ohne Einzelheiten („Anmeldung nötig – in der App öffnen“). Die Einzelheiten
  stehen in der App.

Bei mehreren Kindern wählt man das Kind beim Einrichten, wie bei den anderen Widgets. Am
Sperrbildschirm steht sein Vorname nur, wenn der Zugang mehrere Kinder hat (SBE-6). Am
Startbildschirm steht er wie in den anderen Widgets im Kopf.

## Plattformen

### iPhone

![SB-2: iPhone-Sperrbildschirm mit Zeile, Rechteck und Kreis](sperrbildschirm/sb-2.png)

- **Startbildschirm:** „Nächste Stunde“ als neues Widget in Klein (`systemSmall`) und Mittel.
- **StandBy:** dasselbe kleine Widget, in Farbe, nachts vom System rot getönt.
- **Sperrbildschirm:** drei Formen.
  - *Rechteck:* „Jetzt Mathematik · 204 / bis 09:35, dann / Englisch · 112 ⇄“.
  - *Kreis:* der Raum der nächsten Stunde („dann E 112“).
  - *Zeile über der Uhr:* „E 09:50 · 112“. Das System setzt das Datum davor.
- **Stundenplan, Tests, Hausübungen** bekommen am Sperrbildschirm je ein Rechteck und Tests und
  Hausübungen dazu einen Kreis mit ihrer Zahl (SBE-5). Am Startbildschirm bleiben sie, wie sie sind.

  ![SB-5: Stundenplan, Tests und Hausübungen am iPhone-Sperrbildschirm](sperrbildschirm/sb-5.png)

  - *Stundenplan:* die nächsten Stunden von jetzt an, mit ⇄ und ✗.
  - *Tests:* der nächste Test mit Tag, Fach und Art, darunter, wie viele diese Woche noch kommen. Im
    Kreis: die Zahl dieser Woche.
  - *Hausübungen:* was bis morgen fällig ist, darunter, was bis Freitag noch dazukommt. Im Kreis:
    die Zahl bis morgen.
  - Welche Tage „diese Woche“ und „bis morgen“ heißen, legt SB-1 (Referenz) in `docs/DESIGN.md` fest,
    nach den Regeln, die `exams_view` und `homework_view` schon haben.
- Das iPad bekommt dieselben Formen an seinem Sperrbildschirm, ohne eigenen Aufwand.

### Android

![SB-4: StandBy am iPhone und zweite Seite des Android-Sperrbildschirms](sperrbildschirm/sb-4.png)

- **Startbildschirm:** „Nächste Stunde“ als neues Widget, 2 × 2 bis 4 × 3 Zellen, mit dynamischer
  Größe: Klein zeigt Jetzt und Dann, Groß alle vier Zeilen.
- **Sperrbildschirm:** dasselbe Widget, ab Android 16 QPR2 von selbst, ebenso Stundenplan, Tests
  und Hausübungen. Es kommt kein eigenes Format dazu. Klassenbuch, Abwesenheiten, Mitteilungen,
  Übersicht und Sammel bekommen `widgetCategory="not_keyguard"` in `res/xml-v36/` (SBE-5). Ältere
  Android-Versionen lesen den Ordner nicht und bleiben unverändert.
- Die Farben bleiben unsere Designs statt der dynamischen Systemfarben (Grundsatz 7). Google
  empfiehlt dynamische Farben, verlangt sie aber nicht.
- Geprüft im Emulator mit dem Abbild `system-images;android-36.1;google_apis;x86_64` (Android 16 QPR2, SDK_INT 36, volle
  Version 36.1; Quelle: `sdkmanager --list`, 2026-12-15). Qualifier ist `-v36`: QPR2 meldet SDK_INT 36, der Ordner gilt damit auch
  für Android 16 ohne QPR2, wo die Kategorie nichts bewirkt. Den Namen `not_keyguard` kennt das Platform-SDK ab 36; mit
  `compileSdk` 35 nimmt aapt2 nur die Zahl (9 = `home_screen` + `not_keyguard`), die Datei erklärt das. Die Auswahl „Lock
  screen widgets“ zeigt von der App genau vier Widgets (Nächste Stunde, Stundenplan, Tests, Hausübungen).

### Windows

Unter Windows wird „Nächste Stunde“ ein Widget im **Widget-Board** (Win+W). Von dort holt es sich
auch der Sperrbildschirm.

- **Widget-Anbieter:** ein kleines Programm mit .NET 8 und dem Windows App SDK. Es liegt mit der
  bestehenden App in **einem** MSIX-Paket. Es liefert Adaptive Cards: „Nächste Stunde“ klein (Jetzt
  und Dann) und mittel (alle vier Zeilen), dazu Stundenplan, Tests und Hausübungen in mittel, mit
  demselben Inhalt wie die Rechtecke am iPhone (SBE-5). Die Gestaltung bestimmt hier weitgehend
  Windows. Es gibt kein Schmuckbild und Farbe nur für ⇄ und ✗.
- **Daten:** Der Anbieter meldet sich nicht selbst an. Er liest den Zwischenspeicher
  `cache-<id>.json` der App und rechnet „Nächste Stunde“ mit demselben Code (`Logic.cs` wird für
  beide übersetzt). Grund: eine Anmeldung je Zugang statt zwei, kein zweiter Ort für
  Geheimnisse, ein Weg für Fehler. Damit das klappt, muss die App laufen, wie heute
  mit „Mit Windows starten“.
- **Paket:** Die ganze App wird als MSIX ausgeliefert. Ein paketiertes Programm liest und schreibt
  `%LOCALAPPDATA%` an einem umgeleiteten Ort. Einstellungen und Zugänge aus der ZIP-Version werden
  beim ersten Start übernommen (SI-11). Das DPAPI-Geheimnis bleibt gültig, weil es am Benutzer hängt
  und nicht am Ort.
- **Auslieferung über den Microsoft Store (SBE-7).** Der Store signiert das Paket, Updates kommen
  von selbst, ein eigenes Zertifikat braucht es nicht. Die CI baut das MSIX und lädt es hoch. Für
  SI-9 (Auslieferung nachprüfbar) liegt dasselbe MSIX mit Prüfsumme in `SHA256SUMS.txt` und
  Herkunftsnachweis über `attest-build-provenance` auch im GitHub-Release. Ohne Store-Signatur lässt es
  sich dort aber nicht installieren, es dient nur zum Vergleich. Die bisherige ZIP mit dem
  Schreibtisch-Widget bleibt im Release für alle, die den Store nicht wollen, dann ohne Widget-Board
  und Sperrbildschirm.
- **Schreibtisch-Widget:** Die Fenster am Schreibtisch bleiben, wie sie sind, und bekommen die neue
  Art „Nächste Stunde“ (SBE-8).

### Mac und Linux

Sie haben keinen Sperrbildschirm für Widgets (SBB-5). „Nächste Stunde“ kommt dort als neue
Widget-Art am Schreibtisch (SBE-8): Mac als Fenster wie die anderen, Linux als Conky-Widget.

## Schritte

Erst wenn das Konzept entschieden ist. Bis dahin stehen die Schritte nur hier, nicht in `TODO.md`.
Je Schritt ein Pull Request.

| Schritt | Was | fertig, wenn … | hängt ab von |
|---|---|---|---|
| SB-1 (Referenz) | `naechste_stunde()` in `linux/untis.py`: Jetzt, Pause, Dann, Danach, alle Zustände aus „Was das Widget zeigt“; Regeln in `docs/DESIGN.md`; Testfälle in `gemeinsam/faelle/`; Texte in `gemeinsam/texte.json` | die Testfälle laufen in der Referenz grün, die Regeln stehen in `DESIGN.md` | – |
| SB-2 (Android-Startbildschirm) | neues Widget „Nächste Stunde“ mit dynamischer Größe, Wecker je Stundenwechsel, Testfälle aus SB-1 in Kotlin | Widget im Emulator hell und dunkel fotografiert, Testfälle grün | SB-1 |
| SB-3 (Android-Sperrbildschirm) | `not_keyguard` für Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht und Sammel (`res/xml-v36/`); Prüfung im Emulator mit Android 16 QPR2, sobald es ein Abbild für die CI gibt; Anleitung | ein Bild vom Sperrbildschirm aus dem Emulator oder von einem Gerät | SB-2 |
| SB-4 (iPhone-Startbildschirm und StandBy) | „Nächste Stunde“ in Klein und Mittel, ein Eintrag je Stundenwechsel, Testfälle aus SB-1 im Swift-Kern | Bildschirmfotos aus dem Simulator hell und dunkel, Testfälle grün | SB-1 |
| SB-5 (iPhone-Sperrbildschirm) | „Nächste Stunde“ als Rechteck, Kreis, Zeile; Stundenplan, Tests, Hausübungen als Rechteck, Tests und Hausübungen auch als Kreis; Zeichen statt Farbe; Vorname nur bei mehreren Kindern | Bildschirmfotos aller Formen aus dem Simulator | SB-4 |
| SB-6 (Windows-Probe) | kleinster Widget-Anbieter in einem MSIX mit Testzertifikat: erscheint er im Widget-Board und am Sperrbildschirm? Welche Größen nimmt der Sperrbildschirm? Bauen in der CI auf `windows-latest` | Antworten mit Bildern im Konzept; Bau in der CI grün | – |
| SB-7 (Windows-Widget) | Widget-Anbieter .NET 8 mit Adaptive Cards: „Nächste Stunde“ klein und mittel, Stundenplan, Tests, Hausübungen mittel; `Logic.cs` gemeinsam; liest `cache-<id>.json`; Testfälle aus SB-1 | Testfälle grün, Bilder der Karten hell und dunkel | SB-1, SB-6 |
| SB-8 (Windows-Paket und Store) | ganze App als MSIX, Übernahme der Daten aus der ZIP-Version (SI-11), Upload in den Microsoft Store aus der CI, MSIX mit Prüfsumme und Herkunftsnachweis im Release (SI-9), Anleitung zur Installation | die App ist im Store, ein Release-Lauf lädt sie hoch; `sicherheits-pruefer` gibt frei | SB-7 |
| SB-9 (Schreibtisch) | „Nächste Stunde“ als Widget-Art am Schreibtisch für Windows, Mac und Linux | Bilder je Plattform hell und dunkel | SB-1 |
| SB-10 (Website) | Seite „Nächste Stunde“ unter „Widgets“ mit Startbildschirm und Sperrbildschirm je Plattform; Anleitungen; „Was ist neu“ | `mkdocs build --strict` grün, hell und dunkel und bei 360 px angesehen | SB-3, SB-5, SB-8 |

SB-1, SB-6 laufen parallel an. Danach Android (SB-2, SB-3), iPhone (SB-4, SB-5) und Windows (SB-7,
SB-8) nebeneinander, weil sie keine Dateien teilen.

## Entscheidungen

| Nr. | Frage | Antwort des Besitzers | Datum |
|---|---|---|---|
| SBE-1 (Plattformen) | Wo soll es Widgets am Sperrbildschirm geben? | „ich will das bei android, iphone und windows entsprechend haben“ | 2026-12-11 |
| SBE-2 (MSIX) | Windows braucht dafür eine signierte MSIX-App. Machen? | „wenn wir signierte msix apps machen müssen, dann wird das so sein“ | 2026-12-11 |
| SBE-3 (Android später) | Android hat es erst ab Android 16 QPR2. Trotzdem? | „wenn das erst wieder kommt in android ... auch gut - aber es kommt“ | 2026-12-11 |
| SBE-4 (Startbildschirm) | Ein eigenes Startbildschirm-Widget für Android und iPhone? | „wenn wir ein startbildschirmwidget brauchen für android und iphone - super ... dann planen wir das ein“ | 2026-12-11 |
| SBE-5 (Was auf den Sperrbildschirm darf) | Welche Widgets dürfen auf den Sperrbildschirm? | „Auch Stundenplan, Hausübungen“: „Nächste Stunde“, Stundenplan, Tests und Hausübungen; gesperrt bleiben Klassenbuch, Abwesenheiten und Mitteilungen | 2026-12-11 |
| SBE-6 (Name des Kindes) | Steht der Name des Kindes am Sperrbildschirm? | „Vorname bei mehreren Kindern“ | 2026-12-11 |
| SBE-7 (Windows-Auslieferung) | Microsoft Store oder eigenes Zertifikat? | „Microsoft Store“ | 2026-12-11 |
| SBE-8 (Schreibtisch) | „Nächste Stunde“ auch als Widget am Schreibtisch unter Windows, Mac und Linux? | „Ja“ | 2026-12-11 |

## Offen

- Was die Windows-Probe SB-6 klärt: welche Größen der Sperrbildschirm nimmt und ob er unser Widget
  in Österreich schon anbietet.
- Der Upload in den Store aus der CI braucht ein Entwicklerkonto des Besitzers. Das wird eine
  Todo-Zeile, sobald SB-8 beginnt.
