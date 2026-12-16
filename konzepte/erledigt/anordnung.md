# Größe, Einstellungsdialog und Anordnung auf mehreren Bildschirmen

Stand 2026-12-15, **umgesetzt** über die Gesamtumsetzung (GU): Der Besitzer hat die Fragen am 2026-12-14 entschieden (GUE-2:
Größe 70 bis 130 Prozent je Widget, nur über Menü und Einstellungsfenster; GUE-3: ein wählbarer Bildschirm für die Anordnung;
Einzelheiten in [gesamt.md](gesamt.md)). Gebaut sind AN-6 (Linux) und der Rechenteil von AN-1 als GU-6 (#188), AN-5 (Mac) als GU-7 (#190), AN-1 bis AN-4 (Windows) als
GU-8 (#198) und AN-8 (Anleitungen, Bilder, „Was ist neu“) als GU-12 (#201). AN-7 entfällt: Android und
iPhone haben keine Größe, dort bestimmt das System (Abweichung in `docs/DESIGN.md`). Was nur am echten Gerät zu sehen ist – die
Aufstellung mit mehreren Bildschirmen und gemischter Skalierung unter Windows (TD-49) und der Mac (TD-29) –, steht in `TODO.md`.
Der Text unten ist der Entwurf von damals und bleibt als Begründung stehen; die Fragen („Entscheidungen“) sind in `gesamt.md` beantwortet.

**Reihenfolge, Zuschnitt der Schritte und die Entscheidungen vom 2026-12-14 stehen in [gesamt.md](gesamt.md)** (Gesamtumsetzung); dieses Konzept bleibt als Begründung stehen.

Die Windows-Widgets laufen, aber drei Dinge stören im Alltag: Schrift und Layout wirken zu groß, der
Einstellungsdialog ist eine lange Seite, und „Anordnen“ funktioniert bei mehreren Bildschirmen nur mäßig.
Der dritte Punkt gilt auch auf Linux und Mac.

## Vorgaben des Besitzers

> „also die windows ‚widgets‘ arbeit wie geplant - layout / font ist zu groß, der konfigurationsdialog ist
> eine lange wurst, autoanordnen funktioniert nur mäßig gut ... vor allem bei multiscreensetups (gilt auch
> für linux und mac ... da muss man auch was tun können)“ (2026-12-11)

> „wichtig - wir sind im konzeptmodus - also bitte nur ein konzeptdokument anlegen - keine umsetzung
> starten.“ (2026-12-11)

## Befund

- **ANB-1 (Anordnung nur auf dem Hauptbildschirm):** Alle drei Desktop-Plattformen rechnen gegen einen
  einzigen Bildschirm. Windows: `Screen.PrimaryScreen.WorkingArea` in `windows/src/App.cs` (`Metrics`).
  Linux: `primary_monitor()` und `arrange()` in `linux/widgets.py`. Mac: `NSScreen.screens.first` in
  `AppController.arrangeWindows()`. Wer Widgets auf einem zweiten Bildschirm hat, bekommt sie bei
  Zeile, Spalte und Block auf den Hauptbildschirm zurückgeholt. Es gibt keine Einstellung, auf welchem
  Bildschirm angeordnet wird.
- **ANB-2 (Skalierung nur über das System):** Windows rechnet mit `DpiX` des Hilfsfensters (`App.Scale()`),
  also dem Hauptbildschirm. Ein Widget auf einem Bildschirm mit anderer Skalierung wird mit dem falschen
  Faktor gezeichnet und gerechnet (`WidgetForm`, `Painter`). Abstand und Rand (`Gap`, `Edge` = 24) sind
  feste Werte.
- **ANB-3 (keine Größeneinstellung):** Schriftgrößen kommen aus `tokens.json` (`Gestalt.*Pt` in
  `windows/src/Palette.cs`, Umrechnung px × 0,75 stimmt) und sind auf allen Plattformen gleich. Einstellbar
  ist nur die Breite in Pixeln je Widget. Schrift, Zeilenhöhe (`RowMinHeight` 42) und Rundungen wachsen
  nicht mit. Wer die Schrift kleiner will, muss das Widget verschmälern; dann brechen Texte um.
- **ANB-4 (Dialog ohne Gliederung):** `SettingsForm` (`windows/src/SettingsForm.cs`) legt Zugänge, Kinder,
  Widgets, Höhe, Anordnung, Anzeige, Design und Feste in eine Tabelle untereinander. Ist sie höher als der
  Bildschirm, wird sie erst beim Laden rollbar gemacht (`DialogBase.OnLoad`). Der Dialog hat über 40
  Bedienelemente und keine Reiter. Das Wort „Reiter“ steht noch in den Texten (`EinstReiterZugaenge` …),
  gemeint sind aber nur Überschriften.
- **ANB-5 (Fehlende Bildschirm-Erkennung bei Änderungen):** Unter Windows prüft nur `OnSomeScreen`, ob
  ein Widget noch auf einem Bildschirm liegt; wird ein Bildschirm abgesteckt, springt es auf den
  Hauptbildschirm und `Def.X` wird verworfen, ohne dass die Anordnung neu läuft. Der Mac hat
  `screensChanged`, aber ohne Neuanordnung auf dem gemeinten Bildschirm. Linux (Conky) hat nichts davon.

## Grundsätze

1. Funktion und Aussehen bleiben auf allen Plattformen gleich, wo es möglich ist (CLAUDE.md). Eine
   Plattform darf vorausgehen; die anderen werden in der Zeile „Nachziehen“ von `TODO.md` geführt.
2. Die Vorgabe (100 %) ändert sich ohne Zustimmung des Besitzers nicht, denn Android und iPhone sind
   nicht bemängelt worden. Was kleiner werden soll, soll einstellbar sein.
3. Ein fehlender Bildschirm führt nie zu einem unsichtbaren Widget: Es fällt auf den Hauptbildschirm zurück.
4. Sicherheit (SI-1 bis SI-12) ist nicht berührt: keine neue Speicherung von Zugangsdaten, kein Netzwerk.
   Neue Einstellungen kommen nur in `config` ohne Geheimnisse.

## Vorschlag

### Größe (ANS-1)

Neue Einstellung „Größe“ je Widget, 70 bis 130 % in 5-%-Schritten, Vorgabe 100 %. Sie skaliert Schrift,
Zeilenhöhe, Abstände, Rundungen **und** die Breite gemeinsam – das Widget sieht kleiner aus, bricht aber
nicht anders um. Die Breite in Pixeln bleibt als Ausgangswert; die Anzeige rechnet `Breite × Größe`.
Beim Ziehen am Rand ändert sich weiter die Breite, nicht die Größe. Gespeichert wird `scale` (Prozent) in
der Widget-Definition, bei fehlender Zeile 100.

Unter Windows ersetzt `Painter` den festen Faktor `DpiX / 96` durch `Dpi des Bildschirms des Widgets × Größe`
(löst ANB-2 mit). Android und iPhone nehmen den Wert aus der Widget-Konfiguration beziehungsweise
lassen ihn weg (das Betriebssystem bestimmt dort die Größe); Mac und Linux bekommen ihn im Fenster- und
Conky-Aufbau. Test: `tokens.json`-Test bleibt unverändert, dazu je Plattform ein Test, dass 100 % die
bisherigen Maße ergibt und 80 % alle Maße um den Faktor verkleinert (Rundung auf ganze Pixel).

Alternativen und warum nicht empfohlen: ein globaler Regler (ein großes Sammelwidget und ein kleines
„Nächste Stunde“ lassen sich nicht getrennt abstimmen) und kleinere Tokens für alle (ändert Android und
iPhone mit, ohne Anlass).

### Einstellungsdialog (ANS-2)

Windows bekommt echte Reiter (`TabControl`), feste Höhe ohne Rollen:

| Reiter | Inhalt |
| --- | --- |
| Zugänge | Zugänge, Kinder |
| Widgets | Liste, Reihenfolge, Höhe, Größe je Widget |
| Anordnung | Anordnung, Ausrichtung, Spalten, Bildschirm |
| Darstellung | Grunddesign, Design, Deckkraft, Fest, Ramadan-Verschiebung |
| Allgemein | Neu laden, Breite neuer Widgets, Kürzel, Lehrkraft, Autostart, Info |

Die Knöpfe „Speichern“ und „Abbrechen“ stehen unter den Reitern. Die Gliederung gilt in gleicher Reihenfolge
für Linux (`linux/einstellungen.py`, GTK `Notebook`) und Mac (`SettingsView`, `TabView`); die Texte der
Reiter kommen einmal in die Textliste und werden je Plattform übernommen (`docs/entwicklung/texte.md`).
Die Texte `EinstReiter…` werden dabei auf ihre Verwendung geprüft und umbenannt, damit „Reiter“ nicht zwei
Dinge heißt.

### Anordnung auf mehreren Bildschirmen (ANS-3)

- Neue Einstellung „Bildschirm“ auf dem Reiter Anordnung: Hauptbildschirm (Vorgabe), „Bildschirm 1“,
  „Bildschirm 2“ … Die Liste zeigt Nummer, Auflösung und Lage (links/rechts/oben/unten vom Hauptbildschirm),
  damit man sie erkennt. Gespeichert werden ein Schlüssel aus Auflösung und Lage und ein Hinweis auf die
  Nummer. Fehlt der Bildschirm (Dock getrennt), gilt der Hauptbildschirm, und beim Wiederkehren springt die
  Anordnung zurück – ohne die Einstellung zu überschreiben.
- Zeile, Spalte und Block rechnen mit dem Arbeitsbereich **dieses** Bildschirms und dessen Skalierung;
  `Gap` und `Edge` werden mit dieser Skalierung multipliziert. Der Rechenkern (`Arranger.Arrange`,
  `arrange()`, `Arrangement.topLefts`) bleibt unverändert, er bekommt nur das richtige Rechteck.
- „Frei“ lässt jedes Widget, wo es ist; liegt es auf keinem Bildschirm mehr, kommt es in den
  Arbeitsbereich des Hauptbildschirms (wie bisher `OnSomeScreen`), und der freie Platz für neue Widgets wird
  auf dem gewählten Bildschirm gesucht.
- Bei Änderung der Bildschirme (Windows `SystemEvents.DisplaySettingsChanged`, Mac `screensChanged`, Linux
  beim nächsten Lauf von `apply_layout`) ordnet die Anordnung neu, sofern sie nicht „frei“ ist.
- Linux (Conky): `xrandr --listmonitors` liefert Größe und Lage jedes Monitors; Conky wird mit
  `xinerama_head` je Widget auf den gewählten Monitor gesetzt. Die Leiste oben (`top_edge`, `_NET_WORKAREA`)
  wird für diesen Monitor ermittelt, nicht für den ersten. Unter Wayland ohne Angaben bleibt es beim
  Hauptbildschirm.

Später, nicht in diesem Konzept: ein Bildschirm je Widget (Gruppen je Bildschirm). Es ist mächtiger, aber
die Reihenfolge der Liste müsste je Bildschirm gelesen werden; es lässt sich auf ANS-3 aufsetzen.

### Reihenfolge der Plattformen (ANS-4)

Windows zuerst (Größe, Reiter, Bildschirmwahl), dann Mac und Linux als Nachziehen mit je einem Schritt.
Android und iPhone sind nur bei der Größe betroffen und nur, wenn das Betriebssystem es zulässt (ANE-4).

## Schritte

Nach der Entscheidung, je ein Pull Request mit „fertig, wenn …“; Umsetzung über den Skill `regie`.

- **AN-1 (Rechenkern mit Bildschirm):** Bildschirm-Auswahl und Arbeitsbereich je Bildschirm in
  `Arranger`-Aufruf (Windows), Test mit zwei Bildschirmen unterschiedlicher Skalierung und Lage.
  Fertig, wenn `windows/tests/Anordnung.cs` die Fälle „zweiter Bildschirm links, rechts, höher, anderer
  Maßstab, Bildschirm fehlt“ enthält und besteht.
- **AN-2 (Größe, Windows):** Einstellung `scale` je Widget, `Painter` und `WidgetForm` rechnen damit; Menü
  und Dialog; CI-Bilder bei 80 % und 100 %. Fertig, wenn 100 % die bisherigen Bilder ergibt (gleich Byte
  für Byte oder innerhalb der Toleranz des Bildtests) und 80 % kleiner ist.
- **AN-3 (Reiter, Windows):** `SettingsForm` mit Reitern nach Tabelle; Rollen in `DialogBase` entfällt für
  diesen Dialog; Bild je Reiter hell und dunkel. Fertig, wenn der Dialog bei 100 und 150 % Skalierung auf
  1366×768 ohne Rollen sichtbar ist.
- **AN-4 (Windows Anordnung, Bildschirm):** Einstellung „Bildschirm“, Reaktion auf geänderte Bildschirme,
  neue Widgets auf dem gewählten Bildschirm. Fertig, wenn AN-1 grün ist und der Besitzer es auf seinem
  Mehrbildschirmaufbau bestätigt (Todo für den Besitzer in `TODO.md`).
- **AN-5 (Mac nachziehen):** Reiter (`TabView`), Größe, Bildschirmwahl nach `NSScreen`, Neuanordnung bei
  `screensChanged`; Tests in `ArrangementTests` und `SettingsTests`. Nach AN-2 bis AN-4.
- **AN-6 (Linux nachziehen):** Reiter, Größe (Conky-Schriftfaktor), Bildschirmwahl über `xrandr` und
  `xinerama_head`; Tests in `test_widgets.py` mit festen `xrandr`-Ausgaben. Nach AN-2 bis AN-4.
- **AN-7 (Android und iPhone, Größe):** nur wenn ANE-4 es verlangt; sonst als dokumentierte Abweichung in
  `docs/gestaltung/README.md` und der Zeile „Nachziehen“.
- **AN-8 (Doku und Bilder):** Anleitungen (`docs/anleitung/*`), Website-Bilder und „Was ist neu“ nach
  `docs/entwicklung/website.md`; Skill `website`.

Prüfung je Pull Request mit `pr-pruefer`, `plattform-abgleich` und, wenn Einstellungen gespeichert werden,
`sicherheits-pruefer`.

## Entscheidungen

Noch keine. Fragen an den Besitzer (2026-12-11, gestellt, offen):

- **ANE-1 (Größe):** Regler je Widget (Empfehlung) oder global oder kleinere Vorgabe für alle?
- **ANE-2 (Dialog):** Reiter auf allen drei Desktop-Plattformen (Empfehlung), nur Windows oder einklappbare
  Abschnitte?
- **ANE-3 (Bildschirme):** ein wählbarer Bildschirm für die Anordnung (Empfehlung), je Widget ein
  Bildschirm oder eine gemeinsame Fläche aller Bildschirme?
- **ANE-4 (Reihenfolge):** Windows zuerst, dann Mac und Linux nachziehen (Empfehlung) oder alles in einem
  Zug? Und: soll die Größe auch auf Android und iPhone eingestellt werden können, oder bleibt dort das
  System maßgebend?

## Offen

- Die Antworten auf ANE-1 bis ANE-4.
- Wie groß „zu groß“ ist: ein Bildschirmfoto der Windows-Widgets mit der Skalierung und der Auflösung
  des Besitzers würde zeigen, ob 85 % reichen oder 70 % nötig sind (Vorgabe für den Test in AN-2).
- ~~Aufbau des Bildschirm-Schlüssels~~ **Beantwortet (GU-6):** `<Breite>x<Höhe><±x><±y>` in Pixeln, die Lage der linken
  oberen Ecke relativ zu der des Hauptbildschirms (`2560x1440+1920+0`, `1920x1080-1920+0`); zwei gleiche Monitore
  unterscheiden sich durch die Lage. Der Hauptbildschirm steht als leerer Text, Nummer 1; `screenNr` ist nur der Hinweis für
  die Anzeige. Regeln: `docs/DESIGN.md`, „Größe und Bildschirme“.
- Ob Linux unter Wayland die Monitore je Widget überhaupt zuweisen kann (Conky läuft dort über XWayland).
  Wird mit AN-6 geprüft; ohne Antwort bleibt Linux beim Hauptbildschirm und wird als Abweichung geführt.
  **Beantwortet (GU-6):** Linux nimmt, was `xrandr --listmonitors` (auch XWayland) meldet; ohne Angabe gilt der
  Hauptbildschirm. Als Abweichung in `docs/DESIGN.md`, „Je Plattform“.
