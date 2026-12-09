# Review der Implementierung und Refactoring

Stand 2026-12-08, **umgesetzt** (RF-1 bis RF-10 mit #115, #121, #122, #123 und #124; offen bleiben RFB-24 mit TD-49 sowie
TD-69 bis TD-75 in [TODO.md](../../TODO.md)) – Review aller fünf Plattformen, der Werkzeuge und der CI auf `main`
(bcc0da4); 53 Befunde mit Fundstelle, Vorschlag in zehn Schritten (RF-1 bis RF-10); drei Fragen vom
Besitzer am 2026-12-08 entschieden (RFE-1 bis RFE-3), nichts offen; die Texte kommen nach seiner
Vorgabe aus einer gemeinsamen Datei (RF-6). Umgesetzt wird seit 2026-12-08, die Schritte stehen als
TD-59 bis TD-68 in [TODO.md](../../TODO.md), alle erledigt.
**RF-1 (Testgrundlage) muss vor dem 23.12.2026 auf `main` sein** (RFB-43, Ferien im Mock).

Worum es geht: Der Code ist in zehn Tagen in gut 540 Commits entstanden. Das Review prüft, was davon
falsch, riskant oder schwer zu pflegen ist, und schlägt vor, was in welcher Reihenfolge umgebaut wird.

## Vorgaben des Besitzers

> „mach ein konzept - review die implementierung und schlag, sofern notwendig, ein passendes
> refactoring vor . natürlich gerne auch alles was dir sonst noch auffällt ... mach noch keine
> änderungen. nur das konzept“ (2026-12-08)

> „ad linux anders als die anderen ... for what ist worth ... linux ist die einzig wirklich getestete
> plattform ... heißt nicht, dass dort alles besser, korrekter, richtiger ist ... aber es ist
> zumindest ein wenig bestätigt“ (2026-12-08, zu den Abweichungen zwischen den Plattformen)

> „ad unterschiedliche texte in der gui ... können wir da nicht ein gemiensames file mit den texten
> verwenden? dann bleibt das immer in sync“ (2026-12-08, zu RFB-27, Texte in fünf Fassungen)

Dazu gelten unverändert die Grundsätze in [docs/entwicklung/index.md](../../docs/entwicklung/index.md)
(gleiche Regeln überall, keine Abhängigkeiten zur Laufzeit, eine Sitzung pro Konto, Fehler pro
Bereich, keine persönlichen Daten, Verschlüsselung Pflicht) und die Regeln SI-1 bis SI-12 in
[sicherheit.md](../../docs/entwicklung/sicherheit.md).

## Wie geprüft wurde

Sechs Prüfungen nebeneinander, alle nur lesend: Linux (Referenz), Android, Swift (iPhone und Mac),
Windows, Werkzeuge mit CI und Tests, dazu der Agent `plattform-abgleich` mit „alles“. Die
128 Linux-Tests liefen grün gegen den Mock (in eigenen Ordnern, `git status` danach unverändert),
der Absturz aus RFB-6 ist im Container `swift:6.1` nachgestellt, die Fehler RFB-1, RFB-2, RFB-6,
RFB-9, RFB-11 (Windows), RFB-17 und RFB-43 sind zusätzlich von Hand im Code nachgesehen. Was nur ein
echtes Gerät zeigen kann, steht als „ungeprüft“ da.

Im echten Einsatz mit einem WebUntis-Zugang bestätigt ist nur Linux. Android, iPhone, Mac und Windows
liefen bisher nur in Emulator, Simulator und CI (offen: TD-7, TD-24, TD-29, TD-49). Befunde, die nur ein
echtes Gerät zeigt (Fensterverhalten, Schlüsselbund, Zeitbudget der Widgets), wiegen dort deshalb
schwerer, als ihre Wahrscheinlichkeit im Code aussieht.

Zeilennummern: Stand 8c9e524; `linux/` und `ios/Shared/Store.swift` Stand bcc0da4 (nach #109).

## Kurzurteil

**Was gut ist und so bleibt:**

- Der Kern ist von der Darstellung getrennt: `untis.py`, `core/` (Android) und `ios/Core` rechnen
  mit `today`/`now` als Parameter, `Present` liefert reine Daten (`Screen`, `Row`), die Oberflächen
  setzen sie nur um. Der Swift-Kern läuft unter Linux, der Mac nutzt ihn über einen Verweis statt
  eines fünften Ports.
- Feste-Kalender, Rangfolge, Sortierung, Horizonte und die Rückfall-Kette sind auf allen fünf
  Plattformen gleich; die 52 Schmuckbilder ebenso.
- Sicherheit ist sorgfältig umgesetzt: Schlüsselspeicher ohne Rückfall, keine Anmeldung mit leerem
  Passwort, `http://` überall abgelehnt, keine Weiterleitungen, feste Texte in Protokollen und
  Diagnose, private Dateien. Seit #109 ist kein Verstoß gegen SI-2 mehr offen.
- Prozess-Tod und Abstürze sind bedacht (Android und Mac schreiben über tmp und rename, veraltete
  Ergebnisse werden verworfen), die CI läuft nur, was betroffen ist, und die Linux-Tests schützen
  sich vor der echten Konfiguration.
- `anonymisieren.json` als gemeinsame Testfälle aller Plattformen – das Vorbild für RF-5.

**Ein Neubau ist nicht nötig.** Nötig sind sechs Dinge, in dieser Reihenfolge:

1. **Fehler im Abruf beheben**, die in der Referenz stecken und deshalb auf allen Plattformen
   (RFB-1 bis RFB-6): Neuanmeldung ohne Grenze, verschluckte Verbindungsfehler, ein kaputter Bereich
   reißt den ganzen Zugang mit.
2. **„Eine Sitzung pro Konto“ und das Speichern wirklich durchsetzen** (RFB-7 bis RFB-11): „Verbindung
   testen“ und die Diagnose melden sich überall neben dem laufenden Abruf an; Einstellungen können auf
   vier Plattformen verloren gehen.
3. **Sicherheitsränder schließen** (RFB-12 bis RFB-18), vor allem die Widget-Dateien unter Linux
   (SI-6) und den Signaturschlüssel in der CI (vor TD-1, Android-Signaturschlüssel).
4. **Drift an der Quelle abstellen** (RFB-27 bis RFB-33, RFB-44): Texte, Gestaltungswerte und
   Testfälle sind von Hand in vier bis fünf Sprachen kopiert – dort entstehen fast alle Abweichungen.
   Ausgangspunkt beim Angleichen ist Linux, die einzige im echten Einsatz bestätigte Plattform.
   Künftig liegt jeder Text einmal in einer gemeinsamen Datei, aus der jede Plattform ihre Fassung
   erzeugt bekommt (Vorgabe des Besitzers).
5. **Große Dateien entflechten** (RFB-34 bis RFB-42): `stundenplan.py` (2239 Zeilen, rund zehn
   Aufgaben), `WidgetForm.cs` (versteckt ungetestete Regeln), iPhone und Mac mit doppelter Schicht,
   die beim iPhone schwächer und ungetestet ist.
6. **Tests dort, wo heute keine sind** (RFB-45 bis RFB-47): Abrufpfade, die Plattformschicht
   (Speicher, Schlüsselbund, Abrufplan) und Swift im Pull Request.

## Befund

Gewicht: **Fehler** – falsches Verhalten, im Code belegt oder nachgestellt; **Risiko** – kann
schiefgehen, selten oder nur am Gerät prüfbar; **Struktur** – erschwert Pflege und erzeugt Drift;
**klein**. In Klammern der Schritt, der den Befund behebt.

### A. Abruf – Referenz und alle Ports

**RFB-1 (Neuanmeldung nach 401 ohne Grenze)** – Fehler – alle Plattformen (RF-2)
`linux/untis.py:725`, `core/Session.kt:388-391`, `Untis.swift:430-434`, `Untis.cs:373-378`. Jede
REST-Antwort 401 meldet neu an, ohne die alte Sitzung abzumelden und ohne Grenze je Sitzung.
Scheitert die Neuanmeldung mit -8504 (Passwort falsch) oder -8500, wird das nur ein Fehler des
Bereichs: Die übrigen Bereiche und Kinder versuchen es erneut (bei zwei Kindern bis etwa fünf
Fehlversuche je Lauf), und der Stopp für automatische Wiederholungen greift nicht. Selten (Passwort am
Server geändert), kann dann aber das Konto sperren.
→ Höchstens eine Neuanmeldung je Sitzung, vorher abmelden; ein Anmeldefehler dabei ist ein Fehler des
Zugangs wie bei der ersten Anmeldung.

**RFB-2 (Verbindungsfehler leeren Kinderliste und Bereiche)** – Fehler – alle Plattformen (RF-2)
`linux/untis.py:784-800`, `core/Session.kt:427-438`, `Repository.kt:100`. `children()` schluckt jeden
Fehler, auch Zeitüberschreitung und 5xx. Trifft ein kurzer Aussetzer bei einem Eltern-Konto genau
diesen Aufruf, ist die Kinderliste leer (unter Linux mit dem Fehler „Für dieses Konto wurden keine
Schüler gefunden.“), und das Ergebnis überschreibt den Zwischenspeicher: Alle Widgets des Zugangs
zeigen bis zum nächsten Lauf keine Daten. Ebenso ersetzt ein
Verbindungsfehler in einem einzelnen Bereich dessen letzte gute Daten – während ein Verbindungsfehler
des ganzen Zugangs die alten Daten stehen lässt.
→ Verbindungsfehler in `children()` sind Fehler des Zugangs (alte Daten bleiben). Ein einzelner
Bereich behält bei Verbindungsfehlern seine letzten Daten und zeigt dazu den Fehler (RFE-1).

**RFB-3 (Ein kaputter Bereich reißt den Zugang mit)** – Fehler – Referenz, Android; Swift ungeprüft, Windows anders (RF-2)
`linux/untis.py:1046-1069` und `:552-563`, `core/Session.kt:208-229`, `Rules.kt:87,119`. „Fehler pro
Bereich“ greift nur für `UntisError`. Eine unerwartete Antwort (Text statt Objekt, unmögliches Datum)
bricht mit `AttributeError`/`DateTimeException` den ganzen Zugang ab (unter Linux nachgestellt); unter
Android hält dieselbe Ausnahme in `dayLabel` das Zeichnen aller Widgets an. `_http` in Python wandelt
`http.client.IncompleteRead`, `BadStatusLine`, `LineTooLong` und `InvalidURL` nicht um. Windows fängt
dagegen jede Ausnahme je Bereich – also auch hier ungleich.
→ Ein Helfer je Bereich fängt jede Ausnahme beim Auslesen mit festem Text („Unerwartete Antwort.“);
`_http` fängt auch `HTTPException` und `ValueError`.

**RFB-4 (Fehler der Mitteilungen geht verloren)** – Fehler – alle Plattformen (RF-2)
`linux/untis.py:940-942`, `stundenplan.py:796`. Scheitern die Mitteilungen (REST, etwa 403), die
Nachrichten des Tages aber nicht, verschwindet der Fehler: Das Widget zeigt „Keine Mitteilungen in den
letzten 30 Tagen.“
→ Fehler setzen und die Nachrichten des Tages trotzdem zeigen.

**RFB-5 (Leerer Name bringt die Übersicht zum Absturz)** – Fehler, selten – Referenz (RF-2)
`linux/untis.py:436`, `stundenplan.py:860,867,890`. `name.split()[0]` wirft bei leerem Namen; der
Zweig über das Menü in `children()` (`untis.py:779`) hat anders als `:792` keinen Ersatznamen.
→ Ersatzname „Kind“ mit der Nummer des Kindes wie in `:792`, eine Funktion `first_name()` im Kern;
Ports prüfen.

**RFB-6 (Absturz bei sehr großer Zahl)** – Fehler – iPhone, Mac, auch die Widget-Erweiterung (RF-2)
`ios/Core/…/Parse.swift:86,101`. `Parse.date` und `Parse.time` wandeln eine Kommazahl ohne
Grenzprüfung um (`Int64(d)`, `Int(d)`); ab 9,2·10¹⁸ endet das Programm (im Container nachgestellt).
Der rekursive `JSONReader` (`JSON.swift:186`) hat keine Tiefengrenze. Unwahrscheinlich, weil die
Daten von WebUntis kommen.
→ Über das vorhandene `asLong` umwandeln, Tiefengrenze wie in `RawJson.cs`; derselbe Fall als
gemeinsamer Testfall (RF-5).

### B. Eine Sitzung pro Konto

**RFB-7 (Verbindungstest und Diagnose neben dem Abruf)** – Risiko – Android, iPhone, Mac, Windows (RF-3)
`AccountActivity.kt:169`, `AboutActivity.kt:121` gegen `Scheduler.kt:41-45`; `AccountEditView.swift:171-173`,
`mac/…/SettingsView.swift:566`; `SettingsForm.cs:649`, `About.cs:311` gegen `App.cs:442`. Nur der
Hintergrundabruf nimmt die Sperre; „Verbindung testen“ und „Diagnose erstellen …“ melden sich daneben
an. Läuft beides, hat das Konto zwei Sitzungen (Grundsatz 3 der Entwicklung). `ios/README.md:27` behauptet das
Gegenteil.
→ Eine Sperre je Zugang, die alle drei Aufrufer nehmen; Test und Diagnose warten auf den laufenden
Abruf.

**RFB-8 (Linux-Sperre schützt nicht)** – Fehler – Linux (RF-3)
`stundenplan.py:456-476`, `:1214-1221`, `:428`. Die Sperre prüft das Alter einer Datei und schreibt sie
danach. Von vier gleichzeitig gestarteten Abrufen liefen ein bis vier parallel (fünfmal nachgestellt).
`force=True` (Befehl `refresh`, Knopf `einstellungen.py:1001`) übergeht die Sperre und löscht im
`finally` die eines anderen Prozesses; der feste tmp-Name in `save_state` lässt zwei Schreiber
zusammenstoßen.
→ `fcntl.flock` wie bei `layout.lock`, `force` wartet auf die Sperre, tmp-Name mit Prozessnummer.

**RFB-9 (Linux ruft nach einem Fehler jede Minute ab)** – Fehler – Linux (RF-3)
`stundenplan.py:433-453`. Nach einem Fehlversuch bleibt `fetchedAt` auf dem letzten Erfolg; die
Wartezeit von 5 min wird daran gemessen und ist damit sofort abgelaufen. Solange der Fehler bleibt
(Netz, Server, Schlüsselbund), meldet sich jede Conky-Minute an bzw. fragt `secret-tool`. Ob ein
gesperrter Schlüsselbund dann jede Minute nach dem Entsperren fragt: ungeprüft.
→ Zeit des letzten Versuchs im Zwischenspeicher neben den Daten.

**RFB-10 (iPhone-Widgets warten blockierend)** – Risiko – iPhone (RF-3)
`ios/Widgets/StundenplanWidgets.swift:41-51`, `ios/Shared/Refresher.swift:76-80`, `Store.swift:239-247`.
Jede Timeline lädt selbst und wartet mit `flock(LOCK_EX)` in einem `Task.detached` – bis zu acht
gleichzeitig, bis zu 45 s je Anfrage. Das kann das Zeitbudget von WidgetKit sprengen (wie streng:
ungeprüft). Schlägt `open` fehl, läuft der Abruf ganz ohne Sperre.
→ `LOCK_EX|LOCK_NB`, bei belegter Sperre überspringen – der laufende Abruf lädt die Timelines
ohnehin neu.

### C. Speichern

**RFB-11 (Einstellungen können verloren gehen)** – Risiko – Linux, Windows, iPhone, Mac (RF-3)

- Linux: `config.json` wird mit `O_TRUNC` geschrieben (`stundenplan.py:233-238`); liest ein anderer
  Prozess dazwischen, gilt `Config()`, und `load_config_with_widgets` speichert danach über die
  Zugänge. Bei Zeile, Spalte oder Block speichert jeder Conky-Lauf den Stand, den er beim Start geladen
  hat (`:1212/1242/1556`) – eine Änderung aus dem Fenster kann verloren gehen. `hoehen.json` ohne
  Sperre (`:1419-1434`).
- Windows: `Config.cs:358-363` und `:457-460` löschen das Original, bevor die neue Datei umbenannt ist –
  ein Absturz dazwischen lässt `config.txt` fehlen, der nächste Start beginnt ohne Zugänge.
  `Config.Load` läuft ungeschützt im Konstruktor (`App.cs:43`): Ist die Datei gesperrt (Virenscanner,
  Synchronisierung), endet das Programm ohne Meldung.
- iPhone und Mac: Ist `config.json` nicht lesbar, gilt `Config()`, und das nächste Speichern
  überschreibt alle Zugänge (`ios/Shared/Store.swift:117-125`, `mac/…/Store.swift:187-190,204`); das
  iPhone verwirft Schreibfehler mit `try?`.

→ Überall über tmp-Datei und atomares Ersetzen (`os.replace`, `File.Replace`, `rename`); eine
unlesbare Datei wird nie überschrieben, sondern zur Seite gelegt und gemeldet; Linux lädt Positionen
unter der Sperre frisch.

### D. Sicherheit

**RFB-12 (Linux-Widget-Dateien lesbar, Vorname im Dateinamen)** – Risiko, SI-6 – Linux (RF-3)
`stundenplan.py:1305-1309`, `:1741-1748`. Widget- und Autostart-Dateien entstehen mit der umask
(nachgeprüft: 0644, Ordner 0755). Sie enthalten den Wert von `-k`: im Terminal den Vornamen, auch im
Dateinamen (`hausuebungen-mia.conkyrc`), aus dem Fenster Konto und Schüler-ID. Der Wert steht damit
auch in der Prozessliste. Der Abschnitt „Stand“ in `sicherheit.md` führt SI-6 für Linux als erfüllt.
→ Ordner 0700, Dateien 0600, Dateiname und Befehlszeile tragen nur die Kennung des Widgets; welches
Kind es zeigt, steht in `config.json`. „Stand“ in `sicherheit.md` danach richtigstellen.

**RFB-13 (Linux lässt Passwörter liegen)** – Risiko, SI-6 – Linux (RF-3)
`stundenplan.py:400-404`, `einstellungen.py:975-981`, `stundenplan.py:1010-1052`. `delete_password`
prüft den Rückgabewert von `secret-tool clear` nicht – das Fenster meldet „Zugang entfernt“, das
Passwort bleibt. Bei `KeyringError` entfernt das Fenster den Zugang trotzdem. `setup` im Terminal lässt
beim Ändern von Benutzer oder Schule das alte Passwort liegen (das Fenster löscht es,
`einstellungen.py:379`). „Zugang entfernen“ im Terminal lässt Anzeigenamen und Geburtstage stehen
(`:1126-1133`).
→ Rückgabewert prüfen, den Zugang erst nach gelöschtem Passwort entfernen; ein gemeinsamer Ablauf für
Terminal und Fenster.

**RFB-14 (Ändern löscht zuerst das alte Passwort)** – Risiko, SI-2 – iPhone, Mac (RF-3)
`Keychain.set` löscht den alten Eintrag und legt danach den neuen an; scheitert das Anlegen, ist das
alte Passwort weg. #109 nennt das als bekannt und nicht geändert.
→ Vorhandenen Eintrag mit `SecItemUpdate` ändern, nur einen neuen mit `SecItemAdd` anlegen.

**RFB-15 (Ausnahme für den Mock im ausgelieferten Code)** – Risiko, SI-5 – Windows, iPhone, Mac, Linux (RF-3)
`Untis.cs:60,75` (`AllowLocalHttp`, öffentliches Feld), `Untis.swift:46-56,98` (`allowLocalHttp`,
`static var`), `linux/untis.py:287` (`ALLOW_LOCAL_HTTP`). Gesetzt werden sie nur von Tests, ein
Angriffsweg ist das nicht. SI-5 sagt aber wörtlich: die Ausnahme „nur in Tests und Debug-Builds, nie
in einem ausgelieferten Paket“. Android macht es richtig (nur im debug-Quellsatz). Dazu: Windows setzt
fest TLS 1.2 und schließt damit 1.3 aus (`Untis.cs:67`); Swift überlässt die Mindestversion App
Transport Security – ob das für das mit SwiftPM gebaute Mac-Programm greift, ist ungeprüft.
→ Windows: Schalter nur im Test-Build (`#if MOCK`, `build.cmd` ohne); Swift: `#if DEBUG`; Linux:
Schalter aus `untis.py` entfernen, die Tests ersetzen `url_allowed`. Windows `Tls12 | Tls13` (wo
vorhanden), Swift `tlsMinimumSupportedProtocolVersion = .TLSv12`.

**RFB-16 (kleine Sicherheitsränder)** – klein – Windows, Android (RF-3)
Windows speichert einen Zugang ohne Passwort; der Abruf meldet dann alle 5 min „Kein Passwort
gespeichert“, ohne ins Netz zu gehen (`SettingsForm.cs:667-679`). Android entschlüsselt beim Ändern
das Passwort ins verdeckte Feld, das es im Instance-State ablegt (`AccountActivity.kt:59`).
→ Windows: Speichern ohne Passwort ablehnen. Android: Feld leer mit Hinweis „unverändert“,
`android:saveEnabled="false"`.

**RFB-17 (Signaturschlüssel in jedem PR-Lauf)** – Risiko, SI-8 und SI-9 – CI (RF-4, **vor TD-1**)
`ci.yml:228-242,288`, `release.yml:57,171`. Ist der Android-Schlüssel als Secret hinterlegt, packt
jeder Lauf eines Pull Requests aus einem Branch dieses Repos ihn aus: Jede PR-APK trüge die
Release-Signatur, Gradle-Code des Pull Requests und die Fremdaktion `setup-gradle` sähen den Schlüssel,
gelöscht wird er nur bei Erfolg. Heute ist kein Secret gesetzt.
→ Nur signieren, wenn `inputs.android_version` gesetzt ist; Aufräumen mit `if: always()`; Secrets
einzeln übergeben statt `secrets: inherit`.

**RFB-18 (Lieferkette der CI)** – Risiko, SI-9 und SI-12 – CI (RF-4)
Alle Aktionen hängen nur an einem Tag (`@v4`), auch die fremden `gradle/actions/setup-gradle` und
`reactivecircus/android-emulator-runner` (`ci.yml:65,223`, `android-emulator.yml:62,78`); kein
Dependabot; die Logs warnen schon vor Node 20. `pages.yml:231-234` gibt `pages: write` und
`id-token: write` auch dem Build-Job, der Fremdpakete installiert. `SHA256SUMS.txt` entsteht im selben
Job wie die Dateien – das schützt vor Übertragungsfehlern, nicht vor einer ausgetauschten Datei
(`release.yml:189-191`).
→ Aktionen auf Commit-SHA (Version als Kommentar), `.github/dependabot.yml`, Rechte je Job;
Herkunftsnachweis mit `actions/attest-build-provenance` im Release (kostenlos für öffentliche Repos –
ungeprüft).

### E. Fehler einzelner Plattformen

**RFB-19 (Linux wechselt die Kinder falsch)** – Fehler – Linux (RF-7)
`stundenplan.py:843,881,1286`. Der Wechsel rechnet nur bei jedem `texeci 60` neu; bei `rotate 20`
springt der Index jede Minute um drei: bei drei Kindern immer dasselbe, bei sechs nur zwei (gerechnet;
ob Conky davon abdriftet, ungeprüft). `linux/README.md:19` verspricht „alle 20 Sekunden“.
→ Intervall von `texeci` gleich `rotate`.

**RFB-20 (Linux-Fenster blockiert)** – Risiko – Linux (RF-7)
`einstellungen.py:650, 604-609, 1001`. Auf dem GTK-Thread laufen `check_keyring` (bis 15 s) und bei
jeder Änderung `save_config` mit Zeichnen aller Widgets und Aufrufen von `xwininfo`, `xrandr`,
`xprop`; `refresh_all` läuft im Thread auf demselben `self.cfg`, das die Oberfläche gleichzeitig
ändert.
→ Diese Arbeit über `in_thread` mit einer Kopie der Konfiguration.

**RFB-21 (Linux, Kleinigkeiten)** – klein – Linux (RF-7)
`show` klebt Stunde, Uhrzeit und Fach zusammen („1–208:00Mathematik“, `stundenplan.py:931-934`);
`minimum_height` rechnet mit `WINDOW_EXTRA_W` statt `WINDOW_EXTRA_H` (`stundenplan.py:1584`, ein Test schreibt den Fehler fest);
`HTTPError` wird nicht geschlossen (`untis.py:554`); `parse_lesson` nimmt `int(d["date"])` statt
`parse_date` (`untis.py:977`); `test_school_search` fällt bei einer Fehlantwort des Mocks auf das echte
`schoolsearch.webuntis.com` durch (`untis.py:602-616`).

**RFB-22 (Android öffnet das WebUntis des falschen Zugangs)** – Fehler, klein – Android (RF-8)
`Present.kt:177,192-195,210-211`. Übersicht und Mitteilungen geben allen Zeilen die Kennung des ersten
Zugangs; ohne Untis-App öffnet ein Tipp das WebUntis des falschen Zugangs. Fehlt das fest gewählte
Kind, zeigen beide still die Mitteilungen aller Zugänge. Swift prüfen.
→ Zugang je Zeile mitführen; fehlt das Kind, immer den Hinweis zeigen.

**RFB-23 (Android: Hintergrundarbeit)** – klein – Android (RF-8)
`onStopJob` liefert `true`, der Arbeitsthread läuft aber weiter, danach holt `JOB_NOW` alles noch
einmal (`Scheduler.kt:33`). Nach einem Prozess-Tod liest `renderAll` alle Zwischenspeicher im
Hauptthread (`Widgets.kt:22,48,62`); Kopf und Liste rechnen `Present.screen` getrennt aus zwei
Momentaufnahmen; `Stil.night()` baut beim Design Goth je Textfeld einen eigenen Context.
→ Abbruch-Flag zwischen den Zugängen, `goAsync()`, ein Ergebnis je Durchlauf.

**RFB-24 (Windows: Fensterverhalten)** – Risiko, nur am PC prüfbar – Windows (RF-9 mit TD-49)
`BringToView` setzt `TopMost` kurz auf `true`, der Haken auf `WM_WINDOWPOSCHANGING` schreibt das aber
auf `HWND_BOTTOM` um: Der Doppelklick auf das Symbol holt die Widgets nicht nach vorn
(`WidgetForm.cs:140-155,271-277`, `windows/README.md:68` behauptet es). `ShowDialog()` ohne Besitzer
kann Einstellungen und Info hinter anderen Fenstern öffnen (`App.cs:326,339`). Die Dialoge skalieren
ihre festen Pixelmaße nicht (`AutoScaleMode.Font` ohne `AutoScaleDimensions`, `SettingsForm.cs:30-39`,
`About.cs:249`); bei 150 % wird das Versionsfeld abgeschnitten.
→ Merker `raising`, unsichtbarer Besitzer, Maße wie `S()` im Widget – zusammen mit dem Test auf dem
echten PC.

**RFB-25 (Windows, Kleinigkeiten)** – klein – Windows (RF-9)
`error.log` wächst ohne Grenze, eine Ausnahme in `OnPaint` schreibt alle 15 s je Widget
(`Program.cs:48`, `WidgetForm.cs:330`); Menüs werden ohne Dispose geleert, das Ersatzsymbol nie
freigegeben (`App.cs:482-500`); `ApplySettings` überschreibt eine Anordnung, die sich bei offenem
Dialog geändert hat (`App.cs:372`); `Json.IsNumber`/`Truthy` kennen `RawNumber` nicht (`Model.cs:323-338`).

**RFB-26 (Mac, Kleinigkeiten)** – klein – Mac (RF-10)
`board.config` liest bei jedem Zugriff `config.json`, `screen()` je Widget alle `state-*.json` – alle
15 s und bei jedem Klick, im Hauptthread (`Board.swift:17,30-36`, `AppController.swift:90,139-156`);
`Decor.image` lädt das Bild bei jeder Auswertung von `body` neu (`WidgetView.swift:90-105`). Der Mac
ersetzt „Tippen“ im fertigen Text durch „Klicken“ (`Board.swift:39-41`) – auch in Fehlertexten des
Servers.
→ Zwischenspeicher mit Revisionszähler, Bildcache. Das Verb je Plattform kommt schon mit RF-6 aus
`texte.json` (eigene Fassung für den Mac, Inhalt 1); der Ersatz in `Board.swift` fällt dann weg.

### F. Abweichungen zwischen den Plattformen

Gefunden vom `plattform-abgleich` („alles“). Bekannte, schon eingetragene Drift (TD-18, TD-20, TD-21,
TD-54) steht hier nicht noch einmal.

**RFB-27 (Texte in fünf Fassungen)** – Fehler – alle (RF-6)

| Zustand | Android, iPhone, Mac | Windows | Linux |
| --- | --- | --- | --- |
| Abruf läuft, noch nichts da | „Lade Daten …“ | „Lade Daten …“ | „Noch keine Daten.“ |
| nichts da, letzter Abruf mit Fehler | „Keine Daten.“ | „Noch keine Daten.“ | „Noch keine Daten.“ |
| nichts da, noch nie geladen | „Tippen zum Laden.“ | „Noch keine Daten.“ | „Noch keine Daten.“ |
| gewähltes Kind fehlt | „Kind nicht gefunden – zum Einrichten tippen.“ | „Das gewählte Kind wurde nicht gefunden. Rechtsklick → „Kind“.“ | „Kein passendes Kind gefunden.“ |

Dazu: Windows hängt an -8509 „Ggf. beim Zugang eine Klasse eintragen.“ und an „kein JSON“
„Server-Adresse prüfen.“ an (`Untis.cs:233,290`); das iPhone heißt den Schalter „Kurze Fachnamen
(M, D …)“, alle anderen „Kürzel statt Namen“ (`ContentView.swift:109`); das Intervall heißt „Daten neu
laden alle … Minuten“ (Linux), „Aktualisieren alle“ (Windows), „Aktualisieren“ (Mac, iPhone); Windows
setzt bei leerem Titel „Hausübung“ bzw. „Test“ ein (`WidgetForm.cs:923,942`), die anderen nicht.
→ Jeder Text steht einmal in `gemeinsam/texte.json`, jede Plattform nimmt ihn aus der daraus erzeugten
Datei (Inhalt 1, Vorgabe des Besitzers). Ausgangspunkt sind die Texte von Linux (Grundsatz 3), dazu
ein Bedienhinweis je Plattform, wo Tippen, Klicken oder Rechtsklick weiterhilft. Die beiden
Windows-Zusätze kommen auf alle Plattformen, auch Linux (RFE-2).

**RFB-28 (Intervall: freie Zahl oder Auswahl)** – Fehler oder Plattformgrenze – alle (RF-6)
Linux und Windows: frei von 5 bis 240 Minuten. Android, iPhone, Mac: Auswahl 15/30/60/120/240. Für
Android und iPhone ist das eine Grenze des Systems, für den Mac nicht (`mac/…/Store.swift:98`).
→ Nach Grundsatz 3: Linux bleibt, der Mac wird frei wie Linux und Windows; Android und iPhone behalten
die Auswahl, das steht als Plattformgrenze in „Je Plattform“ der Widget-Seiten.

**RFB-29 (Entfall: Rest der Zeile grau oder nicht)** – Fehler – alle (RF-6)
Die Gestaltung legt fest: „Entfall: Fach durchgestrichen in `cancel`, Balken und Pill in `cancel`“
(`docs/gestaltung/README.md:150`); über Uhrzeit, Lehrkraft und Raum sagt sie nichts. Linux zeigt das
Fach mit „✗ “ in Rot, den Balken rot und den Rest der Zeile in `faded` (`stundenplan.py:684-697`).
Android lässt den Rest in den normalen Farben (ein Test erzwingt es, `PresentTest.kt:37-48`). Das
iPhone blendet die ganze Zeile samt Rot auf 50 % (`Present.swift:452`), Windows auf 35 %
(`WidgetForm.cs:~826`), der Mac graut sie ebenfalls aus.
→ Überall wie unter Linux (RFE-3): Fach durchgestrichen (Conky: „✗ “) und Balken und Pill in `cancel`,
Uhrzeit, Lehrkraft und Raum in `faded`; das Rot wird nie mit ausgeblendet. Die Zeile „Entfall“ in
`docs/gestaltung/README.md` bekommt den Zusatz, dazu ein gemeinsamer Testfall.

**RFB-30 (HTML-Zeichen)** – Fehler – Android, iPhone, Mac (RF-6)
Android und Swift haben eine eigene Tabelle mit etwa 75 benannten Zeichen (`Parse.kt:78`,
`Parse.swift:67`), Linux (`html.unescape`) und Windows (`WebUtility.HtmlDecode`) kennen alle.
Unbekannte bleiben auf den Handys roh stehen; `&nbsp;` wird dort ein normales Leerzeichen, unter Linux
und Windows ein geschütztes.
→ Mindestens die 252 Zeichen von HTML 4 auf allen Plattformen, `&nbsp;` wie unter Linux und Windows
(Grundsatz 3); gemeinsamer Testfall.

**RFB-31 (Windows: Reihenfolge und Fang)** – klein – Windows (RF-2)
Windows holt Abwesenheiten vor den Klassenbucheinträgen (`Untis.cs:~798`), die anderen danach; bei
gleichem Zeitpunkt kann die Übersicht anders ordnen. Windows fängt je Bereich jede Ausnahme (siehe
RFB-3).

**RFB-32 (Gestaltung über TD-20 und TD-21 hinaus)** – Fehler – iPhone, Mac, Windows (TD-20, TD-21)
Die laufende Stunde bei Jahreszeiten und Vorlagen nimmt nur Android aus `now` in `tokens.json`; Mac
mischt Akzent 13 %/10 % (`WidgetView.swift:71`), Windows 16 %/10 % (`WidgetForm.cs:37`), das iPhone 12 %
für alle Designs (`WidgetViews.swift:224`). Balken, Radien und Pill: Windows Balken 3 px/Radius 1,
Pill-Schrift in Statusfarbe auf verblasstem Grund, Zeile Radius 6 (`WidgetForm.cs:821,1136`); iPhone
Balken 3 px/1,5, Zeile Radius 4, Pill-Schrift fest weiß, Größe 9. Das iPhone nimmt Systemfarben statt
`ink`, `muted`, `faded`. Der Mac macht Geometrie und Textfarben richtig.
→ TD-20 und TD-21 um `now`, Balken, Radien, Pill und (iPhone) Textfarben ergänzen – mit RF-6, das die
Tests gegen `tokens.json` bringt.

**RFB-33 (Undokumentierte Plattformgrenze)** – klein – Linux (RF-6)
Linux setzt „✗ “ vor den Entfall und hat keine Pills („Raum“ als Text rechts), weil Conky das nicht
kann; das steht in keinem Abschnitt „Je Plattform“ der Widget-Seiten.

### G. Struktur

**RFB-34 (Regeln der Referenz an zwei Orten)** – Struktur – Linux, Windows (RF-7, RF-9)
Gemeinsame Regeln stehen nur in `stundenplan.py`, nicht in `untis.py`: „bald fällig“ (`:740` bis
morgen, `:753` drei Tage), das Entdoppeln der Mitteilungen in der Übersicht (`:859`), die Leertexte;
„Verspätung“ (`:785`) gegen „Verspätet“ (`untis.py:466`). Wer eine Plattform nachbaut, muss beide Dateien
lesen. Windows versteckt dieselben Regeln ungetestet in `WidgetForm.Render` (Hausübung orange
`:912-929`, Test violett `:931-948`, Farben der Übersicht `:974-982`, Fußzeile mit höchstens zwei
Kontofehlern `:735-755`).
→ Regeln und Texte nach `untis.py`; Windows bekommt `Present.cs` wie Android und Swift.

**RFB-35 (Große Dateien mit vielen Aufgaben)** – Struktur – alle (RF-7 bis RF-10)

| Datei | Zeilen | was alles darin steckt |
| --- | --- | --- |
| `linux/stundenplan.py` | 2239 | Pfade (beim Import, die Tests tauschen sieben globale Variablen), Konfiguration, Schlüsselbund, Abruf, Kinderwahl, Conky-Ausgabe, Terminal-Dialog, Widget-Verwaltung mit X11, Migrationen, Diagnose, Befehle |
| `windows/src/WidgetForm.cs` | 1159 | Farben, Fensterverhalten, Menü, Maus, Datenauswahl, Regeln, Messen und Zeichnen in einer Methode mit Zustandsfeldern |
| `windows/src/Untis.cs` | 1090 | Transport, Endpunkte, Abruf, Schulsuche; `ErrorText` und `ErrorFixed` als zwei fast gleiche `switch` |
| `mac/…/SettingsView.swift` | 704 | sechs Typen |
| `android/…/core/Session.kt` | 619 | Transport, Sitzung, Endpunkte, Ablauf mit fünf kopierten `try`/`catch` |
| `Present.screen` (Kotlin, Swift) | je ~140 | fünf Rückgabezweige, Bereichsfehler zweimal fast gleich |

**RFB-36 (iPhone und Mac doppelt, iPhone schwächer)** – Struktur – iPhone, Mac (RF-10)
`Demo.swift` ist auf beiden bis auf den Kommentar gleich. `Store` doppelt (`Account` wortgleich,
Grundfelder von `Config`, Zwischenspeicher, `newId`, Aufräumen) – schon auseinandergelaufen: Das iPhone
prüft `refreshMinutes` nicht gegen die Auswahl. `Refresher`: iPhone mit globaler Pause von 5 min auch
nach Erfolg und ohne Test, Mac je Zugang (60 s nach Erfolg, 300 s nach Fehler), mit Aufwachen und
abgelehntem Schlüsselbund, zehn Tests. Das Zugangsformular steht zweimal
(`mac/…/AccountForm.swift:31-91`, `ios/App/AccountEditView.swift:120-225`), die Mac-Fassung ist testbar.
→ Die Mac-Fassungen ohne AppKit wandern in den Kern, das iPhone nutzt sie.

**RFB-37 (Wissen über Bereiche verstreut)** – Struktur – Android, Linux (RF-7, RF-8)
Was zu einem Bereich gehört (Schlüssel, Titel, Reiter, Leertext, View), steht unter Android an fünf
Stellen (`Rules.kt:16-20`, `Present.kt:25-38,136`, `WidgetRenderer.kt:254`, `WidgetConfigActivity.kt:76-90`),
unter Linux in sieben Tabellen (`WIDGETS`, `WIDGET_NAMES`, `widget_title`, `render.titles`,
`SECTION_TITLES`, `einstellungen.py:25-28`, `ALL_TOGETHER`).
→ Je Plattform eine Aufzählung der Bereiche; die Schlüssel bleiben Zeichenketten (Zwischenspeicher).

**RFB-38 (Android-Kern nur per Absprache ohne `android.*`)** – Struktur – Android (RF-8)
`core/` liegt im Modul `:app`; die Unit-Tests übersetzen gegen `android.jar`, ein `import android…` im
Kern fiele niemandem auf.
→ Eigenes Gradle-Modul `:core` (kotlin-jvm).

**RFB-39 (Farben an mehreren Stellen)** – Struktur – Windows, Swift (RF-9, RF-10 mit TD-20/TD-21)
Windows: Standardfarben in `Theme` (`WidgetForm.cs:13-28`) und `Feste.Palettes` (`Feste.cs:117`). Swift:
Der Kern trägt die Farben der alten Gestaltung (`Present.swift:9-22`), die nur das iPhone nutzt; der Mac
hat `Tokens`; `Color(rgb:)` doppelt.

**RFB-40 (Abrufplan außer unter Linux nicht testbar)** – Struktur – Windows, iPhone, Android (RF-8 bis RF-10)
Linux hat dafür eine reine Funktion (`needs_refresh`). Windows hält `Due`, `Rejected` und die 5 min
nach einem Fehler im `ApplicationContext` (`App.cs:410-425`), das iPhone im ungetesteten `Refresher`,
Android in `Repository.due` – ausgerechnet der Schutz vor der Kontosperre nach -8504 ist auf diesen
drei Plattformen ohne Test.
→ Je Plattform eine reine Funktion mit Tests.

**RFB-41 (Schmuckbilder von Hand kopiert)** – Struktur – Android (RF-5)
Alle 52 Bilder liegen byte-gleich ein zweites Mal in `android/app/src/main/res/drawable-nodpi/` und
werden von Hand kopiert; `FesteTest.kt:197` prüft nur, ob sie da sind. `bauen.md:244` behauptet, Gradle
übernehme sie. `Themes.ornament` ist ein `when` mit etwa 50 Zweigen (`WidgetRenderer.kt:376-430`) – ein
neues Bild ohne Zweig fehlt im Widget, ohne dass ein Test es merkt.
→ Gradle-Aufgabe kopiert aus `assets/decor/`; Test „jedes Schmuckbild hat eine Ressource“.

**RFB-42 (Toter Code)** – klein – alle (in den Schritten der Plattform)
Linux: `feste._hebrew_leap`, `reload_widgets`, `Out.dark`. Android: `Session.webUrl()`,
`Screen.kidIndex`/`kidCount`, `ThemeState.candles` und `Palette.bgArgb` (nur ein Test liest sie),
`Untis.userAgent` (veränderbar, nie gesetzt, Version fest „2.0“), vermutlich `SettingsActivity.kt:61-65`,
`row_faded.xml`/`item_faded.xml`. Swift: `saveConfig` (`ios/Shared/Store.swift`), `Re.matches`/`Re.split`,
`.systemSmall` (nicht in `supportedFamilies`). Windows: `Config.Migrated`, `AccountForm.Describe` (nur
von Tests benutzt). Doppelt in Windows: `Fit.MoreText`/`Views.ListMoreText`, Pill-Text/`LessonTag`,
`KindTitle`/`SectionTitle`.

### H. Tests und CI

**RFB-43 (Ferien im Mock laufen am 23.12. ab)** – Fehler, **eilig** – Mock, Linux, Windows (RF-1)
`tools/mock_untis.py:100`: Weihnachtsferien fest vom 23.12.2026 bis 6.1.2027, „heute“ ist das echte
Datum. Am 23. und 24.12. liegt das ganze 13-Tage-Fenster in den Ferien, der Mock liefert keine Stunde:
`linux/test_stundenplan.py:2089` und `windows/tests/Test.cs:296,370` werden rot. Kotlin und Swift
umgehen das mit einer Kopie der Ferientermine (`MockServerTest.kt:26`, `MockServerTests.swift:22`).
→ Ferien nur auf Wunsch (`/_config?ferien=1`), die Kopien weg.

**RFB-44 (Testfälle von Hand in vier Sprachen)** – Struktur – alle (RF-5)
Die Regeltests stehen viermal: Linux 64 Tests, Kotlin 81, Swift 80, Windows 488 Prüfungen.
`list_cut`/`more_text`: dieselben sieben Fälle in `test_stundenplan.py:495-501`, `RulesTest.kt:264-271`,
`RulesTests.swift:316-322`, `Test.cs:268-274`. Die Kopien driften schon: Advent prüft Python für 2026,
Kotlin und Swift zusätzlich 2027 und 2022, C# 2023; die Ramadan-Tabelle 2023–2030 gibt es nur in C#;
Windows prüft `pick_day` gegen den laufenden Mock statt gegen `timetable.json`. Gemeinsame Testdaten
liegen ausgerechnet unter `android/app/src/test/resources/`. Kotlin, Swift und C# lesen die fiktiven
Daten per regulärem Ausdruck aus dem Python-Quelltext des Mocks; fehlt die Datei, liefert Swift still
eine leere Zeichenkette (`MockDaten.kt:7-28`, `MockDaten.swift:6-12`, `Test.cs:709-735`).
→ Ordner `gemeinsam/` (siehe Inhalt 1).

**RFB-45 (Abrufpfade nirgends getestet)** – Fehler in der Abdeckung – alle (RF-2, RF-5)
Auf keiner Plattform getestet, teils weil der Mock es nicht kann: Rückfall der Hausübungen bei
400/403/404/405, Neuanmeldung nach 401, kürzerer Zeitraum bei -7004/-8507, `getClassregEvents` ohne
Element bei -32602, eine von zwei Mitteilungsquellen scheitert, Tests mit `deleted`, kaputte
Antworten, leere Namen, der Jahreswechsel. Linux und Android haben keinen Test für den
Ramadan-Versatz ±2. Unter Linux sind die Kernregeln dünn getestet (`homework_view`, `exams_view`,
`day_label`, die Parser nur über den Mock), die Diagnose dagegen mit etwa 640 Zeilen.
→ Mock: jeder dieser Fälle über `/_config` einschaltbar; Testfälle in `gemeinsam/`.

**RFB-46 (Plattformschicht ohne Tests)** – Struktur – iPhone, Windows, Android (RF-8 bis RF-10)
`ios/Shared` und `ios/Widgets` haben keinen einzigen Test (Store, Schlüsselbund, Abrufregeln,
Timeline) – SI-1 bis SI-6 sind für das iPhone nur durch Lesen belegt. Windows: nichts aus `App.cs` und
`WidgetForm.cs`. Android: Verschlüsselung, „Passwort nicht in Einstellungen, Zwischenspeicher und
`crash.txt`“, „Zugang entfernen löscht Passwort und Zwischenspeicher“, `Repository.due`, die Übernahme
aus Version 1, der Scheduler.

**RFB-47 (Swift läuft im Pull Request nicht)** – Struktur – CI (RF-1)
`tools/ci_betroffen.py:48-49`. Kern und Mac-Teile ohne AppKit laufen unter Linux (Docker `swift:6.1`,
`bauen.md:157`), trotzdem fällt ein Fehler im Swift-Kern erst nach dem Merge auf – ebenso ein kaputter
Verweis `mac/…/Core` oder gleichnamige Typen in Kern und `ios/Shared`.
→ Job „Swift (Linux)“ für `ios/Core` und `mac/` im Pull Request, etwa 3–4 min auf Ubuntu.

**RFB-48 (Tabelle „Betroffen?“ lückenhaft)** – Fehler – CI (RF-1)
`tools/ci_betroffen.py:32,37`. Linux liest `android/app/src/test/resources/` (`test_stundenplan.py:71`) und
`tokens.json` (`:629,:2022`), Android `tokens.json` (`GestaltungTest.kt:17`), `test_website.py:245,356` liest
`README.md` und `.github/ISSUE_TEMPLATE/geraet.yml` – keine dieser Dateien steht in der Zeile des
Bereichs; `test_ci_betroffen.py:35` schreibt die Lücke fest. Ein Pull Request, der nur
`anonymisieren.json` oder `tokens.json` ändert, lässt die Referenz ungetestet.

**RFB-49 (Tests, die nur den Code spiegeln)** – klein – Android, Linux (RF-7, RF-8)
Android: Tests lesen den Quelltext und zählen Aufrufe (`ProtokollTest.kt:77-93,109-124`), `WidgetBilder`
ruft das private `build` per Reflection (`WidgetBilder.kt:173`), `MockServerTest` hängt am echten
Datum. Linux: `gap_x = 416`, `minimum_height = 268  # 300 − 32`, Suche im Quelltext
(`test_stundenplan.py:262`). Wertvoll und zu behalten: „kein `Log.` außer in `CrashLog`“, „kein
`stackTraceToString`“.

**RFB-50 (CI: Prüfungen, die nicht prüfen, und Kosten)** – Fehler und Kosten – CI (RF-4)
Lint lässt den Build nie scheitern (`lintRelease || true`, `abortOnError=false`, `ci.yml:263-277`; zuletzt
376 Hinweise). Nur Mac und Emulator haben `timeout-minutes`; hängt der Simulator, belegt der
iPhone-Job bis zu 6 h einen der knappen macOS-Runner (`ci.yml:301,342`). Die iPhone-Bildschirmfotos
brauchen 8,9 der 16,7 min des Jobs und laufen nach jedem Merge, der `ios/` berührt – auch nur am Kern –,
und im Release noch einmal (`ci.yml:333-363`, `release.yml:161-171`). `./gradlew test` läuft die
Unit-Tests zweimal, jeder der drei Emulator-Jobs baut die APK neu, `mock.log` wird bei Fehlern nie
hochgeladen, `apt-get install` ohne `update` (`ci.yml:113`).

**RFB-51 (`ci.yml` schwer lesbar)** – Struktur – CI (RF-4)
495 Zeilen; Logik inline in Bash, PowerShell und Python (versionCode `:246-253`, Windows-Version
`:155-168`, Lint `:264-277`, Wahl des Simulators `:336-340`); der Start des Mocks ist sechsmal kopiert
und auf jeder Plattform anders übergeben (`STUNDENPLAN_MOCK`, `-Duntis.mock`, Argument `mock`, fest
Port 8765 in `Test.cs:13`). Die Versionsformeln aus `releases.md:129-130` sind ungetestet, die Grenze
N ≤ 98 wird nicht geprüft; Windows-Entwicklungsstände melden sich als „2.0.0“ (`ci.yml:160`,
`Program.cs:12`), alle anderen als `0.0.0-dev.N`.
→ `versionen.py artefakt <plattform> <version>` mit Tests, Skripte nach `tools/ci/`,
`mock_untis.py --port N --warten`, C# liest `STUNDENPLAN_MOCK`.

**RFB-52 (Werkzeuge)** – klein – tools (RF-4)
`make_decor.py` hat keinen PEP-723-Block, `bauen.md:219,241` sagt `pip install`; Pillow ist in keinem
Werkzeug festgelegt (eine andere Version ändert alle 52 PNGs); `make_ios_icon.py` zeichnet das alte
Motiv (TD-20), `bauen.md:175` sagt „gleiches Motiv“; `pr_warten.py` und `website_bilder.py` ohne Tests,
`android_bilder.sh` nicht in shellcheck.

### I. Dokumentation

**RFB-53 (Doku stimmt nicht)** – klein bis Risiko – (im Schritt, der die Datei ohnehin ändert)

- **Risiko:** `bauen.md:28,35` („Ausprobieren ohne Installation“) setzt nur `XDG_CONFIG_HOME` und
  `XDG_CACHE_HOME`; `DATA_DIR` und der Schlüsselbund bleiben die echten – genau der Fall, den der Skill
  `lokal-testen` verbietet. (RF-4)
- **SI-12 Punkt 3:** Das Absturzprotokoll `crash.txt` unter Android (beim Start gezeigt, teilbar) fehlt
  in `android/README.md` und `docs/anleitung/datenschutz.md`. (RF-3)
- `sicherheit.md`, Abschnitt „Stand“: SI-6 Linux (RFB-12), SI-5 (RFB-15). (RF-3)
- `releases.md:39` empfiehlt `rebase -i` und `--force-with-lease` – gegen CLAUDE.md und Skill `pr`;
  `releases.md:193-202` weicht von `TABELLE` in `ci_betroffen.py` ab. (RF-1)
- `mitmachen.md:19,42` „drei Plattformen“, `:40` ohne Swift; `fehler.yml:42` und `mitmachen.md:10` nennen
  die Diagnose nur für Linux; die Labels `fehler` und `wunsch` gibt es nicht. (RF-4)
- `ios/README.md:27` (RFB-7), `:10` nennt den Android-Kern als Vorlage statt der Referenz;
  `mac/README.md:77` bindet das Repo im Container beschreibbar ein, `bauen.md:195` mit `:ro`;
  `docs/DESIGN.md:4,14` nennt den Mac weder als Nutzer des Kerns noch bei ◀ ▶ (dort auch das Mausrad).
  (RF-10)
- `windows/README.md:68` (RFB-24), Dateiliste `:181-184` ohne `Program.cs` und `RawJson.cs`. (RF-9)
- `android/README.md`, „Technisches“: ohne `ExactJson`, `Tls`, `Links`, `ErrorReport`, `Model`; „nur bei
  Netzverbindung“ gilt nur für den regelmäßigen Job (`Scheduler.kt:104`); Kommentare sprechen von „sechs
  Arten“ (`WidgetRenderer.kt:49`, `MockServerTest.kt:110`), es sind acht. (RF-8)
- `linux/untis.py:5-6` und `feste.py:9` nennen als Ports nur Android und Windows; der Docstring von
  `stundenplan.py` nennt `anordnen` nicht; `linux/README.md:19` (RFB-19). (RF-7)
- `TODO.md`: TD-18 nennt noch `stundenplan.conkyrc` (die Datei entsteht heute aus `CONKY_TEMPLATE`),
  TD-21 noch `Color.Firebrick` (mit TD-53 erledigt). (RF-1)
- `.claude/skills/release/SKILL.md:31,73` hängt einen Tag-Fehler an RB-6 (erstes Release), laut
  `releases.md:252` lief RB-6 ohne Fehler. (RF-4)
- `docs/assets/bilder/windows-widgets.png` zeigt noch Grußzeilen („Alles Gute zum 11. Geburtstag …“) –
  wird mit TD-22 (Bildschirmfotos neu) ersetzt.

## Grundsätze

1. **Fehler vor Umbau.** Erst beheben, was falsch ist (RF-1 bis RF-4), dann gegen Drift absichern
   (RF-5, RF-6), zuletzt entflechten (RF-7 bis RF-10). Der Umbau landet so auf getestetem Verhalten.
2. **Verhalten ändert sich zuerst in der Referenz und im selben Pull Request auf allen Plattformen**
   (Skill `alle-plattformen`), mit `plattform-abgleich` vor dem Merge.
3. **Bei Abweichungen ist Linux der Ausgangspunkt.** Linux ist als einzige Plattform im echten Einsatz
   bestätigt (Besitzer 2026-12-08). Das macht es nicht automatisch richtig: Eine andere Fassung gewinnt,
   wenn eine Vorgabe (Gestaltung, DESIGN.md) es verlangt, eine Plattform es nicht anders kann oder
   unter Linux ein Fehler belegt ist – nicht, weil mehr Plattformen es so machen. Umgekehrt ist jede
   Änderung an Linux die riskanteste, weil sie die einzige bestätigte Plattform trifft: dort nur
   verschieben, wo es geht, und nach jedem Schritt mit Linux-Änderung die Widgets lokal neu
   installieren (Skill `linux-lokal`).
4. **Fünf eigene Umsetzungen bleiben.** Gemeinsamer Code über die Sprachen hinweg (Kotlin
   Multiplatform, ein Kern in Rust oder C, eingebettetes Python oder JavaScript) ist verworfen: Er
   bräche Grundsatz 2 der Entwicklung (C# 5 mit dem eingebauten `csc`, nur Apple-Frameworks, nur die
   Python-Standardbibliothek) und machte Installation und Prüfung schwerer. Ebenso verworfen ist
   Programmlogik, die aus einer gemeinsamen Beschreibung erzeugt wird: Das hieße, einen Übersetzer in
   vier Sprachen zu bauen und zu pflegen – mehr Arbeit und schwerer zu prüfen als fünf Fassungen mit
   gemeinsamen Testfällen. Ausgenommen sind die Texte (Grundsatz 5): Sie sind reine Daten, und die
   erzeugten Dateien liegen im Repo, also braucht keine Werkzeugkette (`build.cmd`, Gradle, SwiftPM,
   XcodeGen) einen neuen Schritt.
5. **Gegen Drift: gemeinsame Daten statt gemeinsamem Code.** Testfälle und Texte liegen einmal in
   `gemeinsam/`. Gegen die Testfälle prüft sich jede Plattform – wie heute schon `anonymisieren.json`
   und `GestaltungTest` gegen `tokens.json`; die erwarteten Ergebnisse erzeugt die Referenz, wer sie
   neu erzeugt, sieht im Diff jede geänderte Erwartung, und jede Plattform, die nicht nachzieht, wird
   rot. Die Texte nimmt jede Plattform direkt aus einer daraus erzeugten Datei (Vorgabe des
   Besitzers): Ein Text wird an einer Stelle geändert und gilt überall.
6. **Ein Umbau ändert kein Verhalten.** Code wird verschoben, Tests sind vorher und nachher grün;
   Sichtbares ändert sich nur in RF-2, RF-3 und RF-6 und bei den Fehlern, die RF-7 bis RF-10 nebenbei
   beheben (RFB-19 bis RFB-26).
7. **Apple gebündelt.** Was nur auf macOS prüfbar ist, kommt so zusammen, dass das iPhone einmal neu
   ausgeliefert wird: RF-10 mit TD-20 (iPhone-Gestaltung) oder nach TD-7 (Test auf dem iPhone). Ab RF-1
   prüft der Job „Swift (Linux)“ Kern und Mac schon im Pull Request.
8. **Windows-Fensterverhalten nur mit TD-49** (Test auf dem echten PC); alles andere an Windows prüft
   die CI.
9. **Wenige Pull Requests.** Ein Schritt, ein Pull Request; Korrekturen der Doku gehen in den Schritt,
   der die Datei ohnehin ändert (Zuordnung bei RFB-53).

## Inhalt

### 1. Ordner `gemeinsam/` (RF-5, RF-6)

```text
gemeinsam/
  README.md              was hier liegt, wer es liest, wie es entsteht
  fiktiv.json            Namen, Klassen, Fächer des Mocks – bisher per regulärem Ausdruck aus mock_untis.py gelesen
  texte.json             jeder Text, den Nutzer sehen, mit Fassungen je Plattform (RF-6)
  faelle/
    diagnose.json        bisher android/app/src/test/resources/diagnose/anonymisieren.json
    webuntis/            Rohantworten: timetable.json, timegrid.json (bisher unter android/)
    feste.json           je Tag 2023–2035: aktives Design und Schmuckbild, als Zeiträume zusammengefasst
    regeln.json          list_cut, more_text, day_label, merge, pick_day, homework_view, exams_view,
                         classreg_view, messages_view, overview – Eingabe, festes „jetzt“, Ergebnis
    auslesen.json        parse_date, parse_time, parse_lesson, parse_exam_*, parse_absence,
                         HTML-Zeichen, Grenzwerte (RFB-6)
```

- `tools/gemeinsam.py` (PEP 723, `uv run`) erzeugt die Ergebnisse in `faelle/` aus der Referenz; der
  Linux-Job prüft mit `--pruefen`, dass die Dateien zum Code passen.
- Jede Plattform liest die Fälle mit einem kleinen Test (Android über `sourceSets.test.resources.srcDir`,
  Swift und Windows über den Pfad im Repo). Die von Hand kopierten Regeltests fallen weg, die
  plattformeigenen bleiben.
- `tokens.json` bleibt in `docs/gestaltung/` (es ist eine Vorgabe); iPhone, Mac und Windows bekommen
  einen Test dagegen wie Linux und Android.
- `tools/ci_betroffen.py`: `gemeinsam/` und `docs/gestaltung/tokens.json` betreffen alle Plattformen.

**Texte (RF-6).** Jeder Text, den Nutzer sehen, steht einmal in `gemeinsam/texte.json`: in den
Widgets (Titel, Leer- und Fehlertexte, die festen Fehlertexte des Kerns), in den Einstellungen, die
Namen der Bereiche, Widget-Arten, Designs und Feste, Wochentage und Monate, Name und Beschreibung in
der Widget-Auswahl des Systems. Nicht darin: Protokollzeilen und Meldungen, die nur Entwickler sehen.
Ein Text ist eine Zeichenkette, eine Fassung je Plattform oder Einzahl und Mehrzahl (Beispiel, der
Wortlaut kommt erst in RF-6):

```json
{
  "noch_keine_daten": "Noch keine Daten.",
  "hinweis_kind": {"linux": "", "android": "Zum Einrichten tippen.", "iphone": "Zum Einrichten tippen.",
                   "mac": "Zum Einrichten klicken.", "windows": "Rechtsklick → „Kind“."},
  "unerwartete_antwort_bei": "Unerwartete Antwort ({wo}).",
  "hausuebungen_anzahl": {"eins": "{n} Hausübung", "mehr": "{n} Hausübungen"}
}
```

`tools/gemeinsam.py` erzeugt daraus je Plattform eine Datei, die im Repo liegt und mit „Erzeugt aus
`gemeinsam/texte.json` – nicht von Hand ändern“ beginnt:

| Plattform | Erzeugte Datei | Zugriff im Code |
| --- | --- | --- |
| Linux | `linux/texte.py` | `texte.NOCH_KEINE_DATEN` |
| Android | `android/app/src/main/java/de/stundenplanwidget/app/core/Texte.kt`, dazu `res/values/texte.xml` für Layouts und die Widget-Auswahl (ersetzt `strings.xml`) | `Texte.nochKeineDaten`, `@string/noch_keine_daten` |
| iPhone, Mac | `ios/Core/Sources/StundenplanCore/Texte.swift` (der Mac über den Verweis auf den Kern) | `Texte.nochKeineDaten`; Fassungen für iPhone und Mac mit `#if os(macOS)` |
| Windows | `windows/src/Texte.cs` | `Texte.NochKeineDaten` |

- Texte mit Platzhaltern werden Funktionen mit benannten Parametern (`Texte.unerwarteteAntwortBei(wo)`),
  Anzahlen wählen Einzahl oder Mehrzahl selbst. Unter C# 5 gibt es kein `$"…"`, dort setzt der
  Erzeuger mit `+` zusammen.
- **Warum erzeugte Dateien und nicht die JSON-Datei zur Laufzeit lesen:** Die Datei müsste in sechs
  Pakete (Linux-Installation, Android-App, iPhone-App und ihre Widget-Erweiterung, Mac-App,
  Windows-Programm); fehlt sie in einem, zeigt dort kein Widget etwas. Ein Tippfehler im Schlüssel fiele
  erst zur Laufzeit auf, ein falscher Name in der erzeugten Datei schon beim Bauen (Linux: im Test).
  Android-Layouts und die Widget-Auswahl lesen ohnehin nur Ressourcen. Einen neuen Schritt im Bau
  braucht es nicht: `build.cmd` baut `src\*.cs`, Gradle, SwiftPM und XcodeGen nehmen jede Datei im
  Ordner, der Mac den Kern über den Verweis.
- **Damit es in sync bleibt:** `tools/gemeinsam.py --pruefen` im Linux-Job meldet erzeugte Dateien, die
  nicht zu `texte.json` passen (auch von Hand geänderte), und jeden Text aus `texte.json`, der noch
  irgendwo anders im Code als Zeichenkette steht. Eine Änderung an `texte.json` lässt die Jobs aller
  Plattformen laufen. Ein neuer Text kommt nur über `texte.json`: Regel in `docs/entwicklung/` und im
  Skill `alle-plattformen`, geprüft von `pr-pruefer` und `plattform-abgleich`.
- **Linux bekommt ein neues Modul.** `install.sh` (`:13`) und das Linux-Paket der Release (`ci.yml:131`)
  zählen die Module einzeln auf; fehlt `texte.py` in einer der Listen, startet kein Widget. Beide
  kopieren deshalb künftig alle Module außer den Tests, und ein Test installiert in einen leeren Ordner
  und importiert dort jedes Modul.
- Nicht in `gemeinsam/`: die Darstellung (`Screen`, `Row`) – das sind Typen der Plattform.

### 2. Abruf: Sollverhalten (RF-2)

Zuerst in `linux/untis.py`, dann gleich in Kotlin, Swift und C#, mit Testfällen gegen den Mock:

| Fall | heute | neu |
| --- | --- | --- |
| REST antwortet 401 | neu anmelden, ohne Grenze, ohne Abmelden | einmal je Sitzung: abmelden, neu anmelden, wiederholen; danach 401 als Fehler des Bereichs |
| Neuanmeldung scheitert mit -8504/-8500 | Fehler des Bereichs, weitere Versuche | Fehler des Zugangs, keine weiteren Versuche, Stopp für automatische Wiederholung |
| Kinderliste: keine Antwort, Zeitüberschreitung, 5xx | leere Liste, Zwischenspeicher überschrieben | Fehler des Zugangs, alte Daten bleiben |
| Bereich: unerwartete Antwort, Ausnahme beim Auslesen | ganzer Zugang scheitert (Windows: Fehler des Bereichs) | Fehler des Bereichs mit festem Text „Unerwartete Antwort.“ |
| Bereich: keine Antwort, Zeitüberschreitung, 5xx | Fehler ersetzt die Daten des Bereichs | die letzten Daten des Bereichs bleiben, dazu der Fehler (RFE-1); eine Absage des Servers (403, nicht freigegeben) wie heute |
| Mitteilungen scheitern, Nachrichten des Tages nicht | Fehler verschwindet | Fehler wird gezeigt, die Nachrichten auch |
| leerer Name | Absturz der Übersicht | „Kind“ mit der Nummer des Kindes |
| Reihenfolge der Abrufe | Windows Abwesenheiten zuerst | überall Klassenbucheinträge, dann Abwesenheiten |

Der Mock lernt dafür über `/_config`: 401 auf einen Pfad, den Rückfall der Hausübungen, -7004/-8507,
-32602 bei `getClassregEvents`, eine scheiternde Mitteilungsquelle, kaputte Antworten, `deleted` bei
Tests und ein festes „heute“.

### 3. Eine Sitzung, sicher speichern (RF-3)

| Plattform | Sperre | Speichern | Schlüsselbund und Dateien |
| --- | --- | --- | --- |
| Linux | `flock` statt Dateialter; `force` wartet; Zeit des letzten Versuchs; Verbindungstest und Diagnose unter der Sperre | tmp + `os.replace` für `config.json`, `hoehen.json`; Positionen unter der Sperre frisch laden | Rückgabe von `secret-tool clear` prüfen; Widget-Dateien 0600 in 0700, nur Widget-Kennung in Dateiname und Befehlszeile |
| Android | eine Sperre je Zugang für Job, Verbindungstest, Diagnose | schon atomar | Passwortfeld leer, `saveEnabled=false` |
| iPhone | Verbindungstest unter `Store.exclusive`; Timelines `LOCK_NB` | unlesbare Datei nie überschreiben, Schreibfehler melden | `SecItemUpdate` statt Löschen und Anlegen |
| Mac | Verbindungstest unter `Refresher.sessionLock` | unlesbare Datei nie überschreiben | wie iPhone |
| Windows | Verbindungstest und Diagnose warten auf den laufenden Abruf | `File.Replace`; liegengebliebene `.tmp` übernehmen; Laden abfangen und melden | Speichern ohne Passwort ablehnen |
| alle außer Android | – | – | Ausnahme für den Mock nur in Test-Builds (RFB-15); TLS 1.2 als Untergrenze ausdrücklich |

Pflicht vor dem Merge: `sicherheits-pruefer`; „Stand“ in `sicherheit.md` wird richtiggestellt (nur der
Stand, nicht die Regeln).

### 4. Zielstruktur je Plattform (RF-7 bis RF-10)

**Linux** – `untis.py` und `feste.py` behalten Namen und öffentliche Funktionen (die Ports ändern sich
dadurch nicht). `untis.py` nimmt die Regeln und Texte aus RFB-34 auf. `stundenplan.py` wird aufgeteilt,
bleibt aber der Einstieg (Conky-Dateien, `einstellungen.py` und der Installer rufen ihn auf):

```text
linux/
  untis.py         Kern: Abruf, Auslesen, Regeln, Texte (Referenz)
  feste.py         Jahreszeiten, Feste (Referenz)
  konfig.py        Pfade als Objekt statt Konstanten beim Import, Dataclasses, atomares Schreiben, Migrationen
  schluessel.py    Schlüsselbund (SI-1, SI-2, SI-11)
  abruf.py         Zwischenspeicher, flock, Wartezeiten
  conky.py         Ausgabe für Conky (Out, render*)
  widgets.py       Widget-Dateien, Anordnung, X11, Prozesse
  diagnose.py
  stundenplan.py   Befehle, Terminal-Dialog
  einstellungen.py Fenster (schwere Arbeit im Thread, RFB-20)
```

Die Kopierliste in `install.sh` und die Test-Sandbox ziehen mit. Die Testdatei wird nach Modulen
geteilt.

**Android** – `core/` wird ein eigenes Modul `:core`; `Session.kt` teilt sich in `Http.kt`,
`Session.kt`, `Fetch.kt` (mit dem Helfer je Bereich aus RF-2); `Present.screen` in eine Funktion je
Widget-Art; eine Aufzählung `Section`; `App.kt`, `Crypto.kt`, `Stil.kt` als eigene Dateien (eine
SI-Prüfung findet den Code sofort); Spiegeltests durch Verhaltenstests ersetzen; `Repository.due` in
den Kern, mit Test.

**Windows** (C# 5, `build.cmd` bleibt) – Kern ohne WinForms: `UntisSession`, `UntisApi`, `Fetch`,
`Parse`, `Logic`, **`Present`** (Inhalt eines Widgets mit Regeln und Texten, wie Android und Swift),
**`Refresh`** (Abrufplan), `Palette` (TD-21), `Config`, `Secrets`, `Cache`. Oberfläche: `App`,
`WidgetForm` (Fenster, Maus, z-Ordnung), **`Painter`** (zeichnet auf ein beliebiges `Graphics`),
Dialoge. Reihenfolge: zuerst `Painter` nur verschieben und in der CI jede Widget-Art hell und dunkel in
eine Bitmap zeichnen (Sicherheitsnetz – und nebenbei die Windows-Bilder für TD-41, die heute fehlen),
dann `Present` herauslösen. Tests in Teildateien (`partial class`) mit Filter.

**iPhone und Mac** – in den Kern (nur Foundation, unter Linux testbar, über den Verweis auch im Mac):
`Demo`, `Account`, Grundeinstellungen, `SecretStore`, `Keychain` (hinter `canImport(Security)`),
Zwischenspeicher je Zugang, `Refresher` in der Mac-Fassung mit Sperre als Parameter, `AccountForm`,
`Tokens`. `ios/Shared` behält nur WidgetKit und UIKit, `mac/` nur AppKit und SwiftUI. Kern und iPhone
ändern sich in einem Pull Request (sonst brechen gleichnamige Typen den iPhone-Bau, der erst nach dem
Merge läuft); vor dem Merge einmal von Hand `workflow_dispatch` auf dem Branch, damit die Apple-Jobs
laufen. Der Verweis `mac/…/Core` bleibt (tragfähig, ein Paket mit `public` am ganzen Kern lohnt nicht).

## Schritte

Umfang je Schritt (Arbeit eines Umsetzers): klein ≤ ½ Tag, mittel ≈ 1 Tag, groß ≥ 2 Tage.

| Schritt | Inhalt | fertig, wenn … | Umfang | nach |
| --- | --- | --- | --- | --- |
| RF-1 (Testgrundlage) | RFB-43 Ferien im Mock nur auf Wunsch, Kopien weg; RFB-48 Tabelle „Betroffen?“ ergänzt, Test Doku ↔ Tabelle; RFB-47 Job „Swift (Linux)“ mit Prüfung des Verweises; TD-55 (Konzepte aus der CI) mit; Doku aus RFB-53 | alle Tests mit `/_config?heute=20261223` grün, Swift läuft im Pull Request – **vor dem 23.12.** | klein | – |
| RF-2 (Abruf robust) | RFB-1 bis RFB-6, RFB-31, Mock-Fälle aus RFB-45; RFE-1 | Sollverhalten aus Inhalt 2 auf allen Plattformen mit Tests gegen den Mock; `plattform-abgleich` ohne Befund | mittel bis groß | RF-1 |
| RF-3 (Sitzung, Speichern, Sicherheit) | RFB-7 bis RFB-16 nach Inhalt 3; `sicherheit.md` „Stand“, `crash.txt` in Datenschutz | Tests je Plattform für Sperre, atomares Speichern, unlesbare Datei, Schlüsselbund; `sicherheits-pruefer` ohne Befund | groß | RF-2 |
| RF-4 (CI härten) | RFB-17, RFB-18, RFB-50 bis RFB-52, Doku aus RFB-53 | Schlüssel nur im Release, Aktionen gepinnt, Dependabot, Lint zählt, Zeitgrenzen, Fotos nur bei App/Widgets; Attestierung mit dem nächsten Release (auf Wort des Besitzers) | mittel | RF-1, **vor TD-1** |
| RF-5 (Gemeinsame Testfälle) | Inhalt 1 ohne `texte.json`; RFB-41, RFB-44, Rest aus RFB-45 | jede Plattform liest `gemeinsam/faelle/`, die kopierten Regeltests sind weg, `--pruefen` im Linux-Job | groß | RF-2 |
| RF-6 (Texte und Abweichungen) | Texte nach Inhalt 1: `texte.json`, Erzeugen und `--pruefen` in `tools/gemeinsam.py`, alle sichtbaren Texte aller Plattformen aus der erzeugten Datei (mit dem Verb des Mac aus RFB-26), Linux-Installation und -Paket mit allen Modulen; RFB-27 bis RFB-30, RFB-33 nach RFE-2 und RFE-3 (unter Linux ändern sich dabei nur die beiden Fehlertexte; danach lokal installieren); TD-20 und TD-21 um RFB-32 ergänzt; Tests gegen `tokens.json` auf iPhone, Mac, Windows | `--pruefen` grün (keine Kopie eines Textes außerhalb der erzeugten Dateien), Regel für neue Texte in der Doku; `plattform-abgleich` ohne Befund; Linux-Widgets lokal neu installiert und im Einsatz | groß | RF-5 |
| RF-7 (Linux entflechten) | Inhalt 4 Linux; RFB-19 bis RFB-21, RFB-34, RFB-37, RFB-42, RFB-49 | `stundenplan.py` nur noch Befehle und Dialog; Tests grün, Widgets lokal neu installiert und im Einsatz (Skill `linux-lokal`); nur verschoben, kein neues Verhalten außer RFB-19 bis RFB-21 | groß | RF-6 |
| RF-8 (Android entflechten) | Inhalt 4 Android; RFB-22, RFB-23, RFB-37, RFB-38, RFB-40, RFB-42, RFB-46, RFB-49 | Modul `:core`, Tests aus RFB-46, Emulator grün | groß | RF-6 |
| RF-9 (Windows entflechten) | Inhalt 4 Windows; RFB-25, RFB-34, RFB-39, RFB-40, RFB-42, RFB-46; RFB-24 mit TD-49 | CI zeichnet alle Widget-Arten, `Present` und `Refresh` mit Tests | groß | RF-6 |
| RF-10 (Gemeinsame Apple-Schicht) | Inhalt 4 iPhone und Mac; RFB-26, RFB-36, RFB-39, RFB-40, RFB-42, RFB-46 | iPhone nutzt Store, Refresher, Formular aus dem Kern; Tests für `ios/Shared` | groß | RF-6, mit TD-20 oder nach TD-7 |

RF-4 kann neben RF-2 laufen (andere Dateien). RF-7 bis RF-9 können nebeneinander laufen (je ein
Ordner). Grob gerechnet sind es etwa 18 Arbeitstage eines Umsetzers, dazu die Prüfungen (RF-6 ist
mit der gemeinsamen Textdatei von mittel auf groß gewachsen: rund 150 bis 250 Stellen mit Text je
Plattform).

## Entscheidungen

Vom Besitzer am 2026-12-08 im Fragen-Formular beantwortet.

**RFE-1 (Verbindungsfehler in einem Bereich)** – Frage: Ein Abruf bekommt für einen einzelnen Bereich
keine Antwort (Zeitüberschreitung, Serverfehler); was zeigt das Widget? – Antwort: „Letzte Daten mit
Fehler“ – die zuletzt geladenen Einträge bleiben stehen, dazu die Fehlerzeile; bei einer Absage des
Servers (403, nicht freigegeben) bleibt es wie heute. (2026-12-08)

**RFE-2 (Hinweise von Windows)** – Frage: Die Leer- und Fehlertexte werden überall gleich (Wortlaut von
Linux, Bedienhinweis je Plattform); kommen die beiden Windows-Hinweise bei -8509 („Ggf. beim Zugang eine
Klasse eintragen.“) und „kein JSON“ („Server-Adresse prüfen.“) auf alle Plattformen oder fallen sie
weg? – Antwort: „Hinweise überall“. (2026-12-08)

**RFE-3 (Entfall)** – Frage: Wie sieht der Rest der Zeile einer entfallenen Stunde aus (Uhrzeit,
Lehrkraft, Raum)? – Antwort: „Rest grau wie Linux“ – Fach, Balken und Pill rot, der Rest in `faded`.
(2026-12-08)

Keine Entscheidung, sondern Klarstellung: Die Frage nach dem Umfang (alle Schritte, ohne Entflechten
oder nur Fehler) beantwortete der Besitzer mit „ich verstehe die frage nicht ... du sollst ein konzept
schreiben ...“ (2026-12-08). Das Konzept schlägt alle zehn Schritte vor; was davon wann umgesetzt wird,
sagt der Besitzer mit „umsetzen“.

## Offen

Nichts. Bewusst nicht gefragt:

- Intervall (RFB-28): folgt aus Grundsatz 3 – Linux bleibt, der Mac zieht nach, die Handys behalten die
  Auswahl als dokumentierte Plattformgrenze.
- Ein Tipp auf den Kopf meldet unter Android auch Zugänge mit falschem Passwort an – so verlangt es
  DESIGN.md („bis zur Änderung der Einstellungen oder manuellem Aktualisieren“).
- Texte zur Laufzeit lesen oder je Plattform als Datei erzeugen (zur Vorgabe vom 2026-12-08):
  technische Wahl, Begründung in Inhalt 1.
