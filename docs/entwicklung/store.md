# Microsoft Store: erste Einreichung und automatische Updates

Gilt für das Windows-Paket (MSIX) mit den Widgets im Widget-Board (GU-5, Konzept
[gesamt.md](../../konzepte/erledigt/gesamt.md)). Die ZIP bleibt daneben, wie sie ist: für alle ohne Store, nur mit den
Fenstern am Schreibtisch ([Release-Dateien](releases.md#release-dateien)).

Der Ablauf hat drei Teile. Teil 1 und 2 macht der Besitzer **einmal von Hand**, weil Microsoft die erste Einreichung
nicht über die Schnittstelle erlaubt ([Microsoft-Doku](https://learn.microsoft.com/windows/apps/publish/msstore-dev-cli/overview)).
Teil 3 richtet die Automatik ein; danach lädt jeder Release-Lauf das Update selbst hoch.

| Teil | Wer | Ergebnis |
|---|---|---|
| 1. Namen reservieren, Werte nennen | Besitzer, dann ein Pull Request | Paketidentität steht in `windows/paket/identitaet.json` |
| 2. Erste Einreichung | Besitzer | die App ist im Store veröffentlicht |
| 3. Zugangsdaten als GitHub-Secrets | Besitzer | ab dem nächsten Release lädt der Release-Lauf Updates hoch |

Die Oberfläche von Partner Center ändert sich gelegentlich; die Namen der Menüs stammen aus der Microsoft-Doku mit den
Links darunter. Weicht ein Menü ab, gilt die Doku.

## Teil 1: Namen reservieren und Werte nennen

Voraussetzung: das Entwicklerkonto (steht seit 2026-12-14, TD-105).

1. In [Partner Center](https://partner.microsoft.com/dashboard) unter **Apps and games** (Apps und Spiele) auf **New product** und
   **MSIX or PWA app** klicken. Als Namen **Stundenplan-Widget** eintragen (vom Besitzer entschieden) und **Reserve product name**.
   Der Name muss frei sein; Microsoft prüft das sofort. Ist er vergeben, sag es uns, bevor du einen anderen nimmst. Der Name steht in der
   Store-Liste und als Name des Pakets; im Startmenü und im Widget-Board steht der Kurzname „Stundenplan“ wie auf den anderen
   Plattformen (`app_name_kurz`).
   **Marken:** „WebUntis“ und „Untis“ sind Marken der Untis GmbH. Sie gehören nicht in den Namen der App (auch nicht „… für WebUntis“ im
   Namen); in der Beschreibung dürfen sie nur beschreibend stehen („für WebUntis“, „Daten aus WebUntis“), mit dem Satz, dass das Projekt
   nicht von Untis ist.
   ([Name reservieren](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/reserve-your-apps-name))
2. In der neuen App unter **Product management** (Produktverwaltung) → **Product identity** (Produktidentität) stehen die Werte,
   die das Paket tragen muss ([Microsoft-Doku](https://learn.microsoft.com/windows/apps/publish/view-app-identity-details)).
   Diese fünf Werte (die Tabelle) gehen an uns (an den Chat, der GU-5 betreut; sie sind nicht geheim – sie stehen
   in jedem ausgelieferten Paket). Der reservierte Name „Stundenplan-Widget“ steht schon in `identitaet.json`; er muss genau so in
   Partner Center stehen:

   | Wert in Partner Center | Schlüssel in `identitaet.json` (Profil `store`) | sieht so aus |
   |---|---|---|
   | Package/Identity/Name | `name` | `12345Vorname.Stundenplan…` |
   | Package/Identity/Publisher | `publisher` | `CN=` und eine lange Kennung mit Bindestrichen |
   | Package/Properties/PublisherDisplayName | `herausgeber` | dein Anzeigename als Herausgeber |
   | Store ID (Produkt-ID) | `produkt_id` | zwölf Zeichen, beginnt mit `9` |
   | reservierter Name | `anzeigename` | `Stundenplan-Widget`, schon eingetragen |

   Genau abschreiben (Groß- und Kleinschreibung und Satzzeichen zählen). Wir tragen sie in
   [`windows/paket/identitaet.json`](../../windows/paket/identitaet.json) ein; das Paket für den Store und das
   Testpaket unterscheiden sich nur dort und in der Signatur ([Aufbau](releases.md#microsoft-store-und-msix)).
3. Solange diese Werte fehlen, baut der Release-Lauf kein Store-Paket (eine Warnung im Lauf sagt es) und alles andere läuft
   wie gewohnt.

## Teil 2: Erste Einreichung von Hand

1. **Paket holen.** Nach dem Eintragen der Werte (Teil 1) unter **Actions** → **Release** → **Run workflow**, Branch `main`,
   Haken bei **Trockenlauf** setzen. Der Lauf baut das Paket und veröffentlicht nichts: kein Tag, kein Release, kein Upload. Im
   fertigen Lauf unter **Artifacts** das Artefakt `windows-store` laden; darin liegt
   `StundenplanWidget-Windows-Store-<Version>.msixbundle` (x64 und arm64 in einer Datei). Bei einem echten Release liegt dieselbe
   Datei auf der Release-Seite, mit Prüfsumme in `SHA256SUMS.txt` und Herkunftsnachweis. Das Paket ist unsigniert: der Store
   signiert es nach der Prüfung selbst ([Microsoft-Doku](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/app-package-requirements#code-signing-for-microsoft-store-submissions)).
   Von Hand lässt es sich deshalb nicht installieren; dafür gibt es die ZIP.
2. In Partner Center bei der App **Start submission** (Einreichung starten) und die Seiten der Reihe nach ausfüllen
   ([Übersicht der Seiten](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/create-app-submission)):

   - **Pricing and availability:** Base price **Free**; Markets, Audience, Schedule bei den Vorgaben lassen.
   - **Properties:** Category **Education** (vom Besitzer entschieden); **Privacy policy URL:**
     `https://tgd1975.github.io/stundenplan-widget/anleitung/datenschutz/` (unsere Seite, die Pflicht ist, weil die App
     Zugangsdaten der Schule verarbeitet); **Website:** `https://tgd1975.github.io/stundenplan-widget/`; Support: die
     Seite `https://github.com/tgd1975/stundenplan-widget/issues`.
   - **Age ratings:** den Fragebogen ausfüllen ([Doku](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/age-ratings)).
     Die App ist ein Werkzeug („Utility, Productivity, Collaboration, or Reference“) ohne Gewalt, ohne Glücksspiel, ohne
     Chat, ohne Inhalte anderer Nutzer, ohne Käufe und ohne Standort; die Fragen also mit **Nein** beantworten. Sie
     zeigt nur Daten aus dem eigenen WebUntis-Zugang.
   - **Packages:** die `.msixbundle` aus Schritt 1 hochladen und warten, bis sie **Validated** ist. Nennt Partner Center
     einen Fehler zu Name oder Publisher, stimmt ein Wert aus Teil 1 nicht: den Fehler an uns melden, nichts im Paket ändern.
   - **Store listings** (Deutsch reicht): Beschreibung, Bildschirmfotos, Logo. Die Bildschirmfotos liefert die CI: im selben Lauf wie das
     Paket (Teil 2, Schritt 1) das Artefakt `windows-store-bilder`, sechs PNG mit 1920 × 1080 (der Store verlangt mindestens eines
     ab 1366 × 768, vier und mehr sind besser), hell und dunkel, drei Designs, nur fiktive Daten (SI-7). Sie zeigen die Widgets am
     Schreibtisch auf einem einfachen Hintergrund; das Widget-Board selbst ist nicht darunter, denn wie es dort aussieht, zeigt erst ein
     echter PC (TD-106). Ein Vorschlag für die Beschreibung steht unten.
   - **Submission options:** **Restricted capabilities** ist Pflicht, weil das Paket `runFullTrust` verlangt: den Text unten
     einfügen. Unter **Notes for certification** den Hinweis unten.
3. **Submit for certification.** Die Prüfung dauert Stunden bis wenige Tage. Wird sie abgelehnt, schreibt Microsoft den Grund
   in Partner Center; ihn dem Chat weitergeben. Eine zweite Einreichung ist dann normal (Risiko in
   [gesamt.md](../../konzepte/erledigt/gesamt.md)).
4. Sobald die App im Store steht, ist Teil 2 fertig. Teil 3 wartet darauf (Microsoft: erst nach der ersten
   Veröffentlichung geht es über die Schnittstelle).

### Text für „Restricted capabilities“ (`runFullTrust`)

Auf Englisch, weil die Prüfer es lesen:

> Stundenplan is a classic .NET 8 desktop program (Windows Forms) packaged as MSIX, together with an out-of-process COM widget
> provider for the Windows widgets board. It needs the runFullTrust capability because it is a Win32 desktop application and
> not a UWP app: it draws its own borderless widget windows on the desktop, stores the user's credentials with the Windows
> Data Protection API (DPAPI, current user), keeps its settings under %APPDATA%, and opens the user's default browser.
> It requests no administrator rights, installs no service or driver, and connects only (HTTPS, certificate checked by Windows)
> to the WebUntis server of the user's own school. No analytics, no advertising, no other servers.

### Hinweis für „Notes for certification“

> The app shows the timetable, homework and tests from the user's school (WebUntis). It needs a WebUntis account of a school
> and cannot be tested without one; we cannot give out real accounts. Without an account the widgets show "Zugang einrichten"
> (set up access), which opens the settings window. The widgets appear in the widgets board (Win+W, "+") as nine entries
> named "Stundenplan …". Source code and privacy policy: https://github.com/tgd1975/stundenplan-widget

### Vorschlag für die Beschreibung (dein Wort gilt)

> Stundenplan, Hausübungen, Tests, Klassenbuch, Abwesenheiten und Mitteilungen aus WebUntis als Widgets: im Widget-Board von
> Windows 11, am Sperrbildschirm (Nächste Stunde, Stundenplan, Hausübungen, Tests) und auf dem Desktop. Für Schüler- und
> Eltern-Konten, auch mit mehreren Kindern. Dein Passwort bleibt auf deinem PC (Windows-Schutz DPAPI), kein Server
> dazwischen, keine Werbung, keine Statistik. Nicht von Untis; Untis und WebUntis sind Marken der Untis GmbH. Quelltext (MIT):
> github.com/tgd1975/stundenplan-widget

## Teil 3: Zugangsdaten für die Automatik

Erst nach der Veröffentlichung in Teil 2. Der Release-Lauf nutzt die
[Microsoft Store Developer CLI](https://learn.microsoft.com/windows/apps/publish/msstore-dev-cli/overview) (`msstore publish`) mit einer
Entra-App, die in Partner Center die Rolle **Manager** hat. Die Zugangsdaten stehen nur als GitHub-Secrets in einem eigenen
**Environment** mit Schutzregel; sie stehen nie im Repository und nie in einem Log (SI-8).

1. **Tenant verbinden** (falls noch nicht): Partner Center → Zahnrad → **Account settings** → **Tenants** →
   **Associate Microsoft Entra ID with your Partner Center account**
   ([Doku](https://learn.microsoft.com/windows/apps/publish/partner-center/associate-existing-azure-ad-tenant-with-partner-center-account)).
   Ohne eigenen Tenant legt Partner Center an dieser Stelle einen neuen an (kostenlos).
2. **Entra-App anlegen** im [Entra-Admin-Center](https://entra.microsoft.com/): **App registrations** → **New registration**, Name
   zum Beispiel `stundenplan-widget-release`, nur dieses Verzeichnis (single tenant), keine Weiterleitungsadresse. Auf der
   Übersichtsseite stehen **Application (client) ID** und **Directory (tenant) ID**. Unter **Certificates & secrets** →
   **New client secret** ein Geheimnis erzeugen (Gültigkeit so lang wie möglich, höchstens 24 Monate) und **sofort den Wert** kopieren
   (Spalte *Value*, nicht *Secret ID*); er wird nur einmal angezeigt. Das Ablaufdatum notieren: danach scheitert der Upload mit einer
   Anmeldefehler-Meldung, und ein neues Secret ersetzt das alte.
3. **Entra-App in Partner Center eintragen:** Account settings → **User management** → Reiter **Microsoft Entra applications** →
   **Add Microsoft Entra applications**, die App wählen, Rolle **Manager**
   ([Doku](https://learn.microsoft.com/windows/apps/publish/partner-center/manage-azure-ad-applications-in-partner-center)).
4. **Seller ID:** Partner Center → Account settings → **Organization profile** → **Identifiers**; dort steht die Kennung des Verkäufers
   (bei Entwicklerkonten auch unter **Legal info** → Reiter **Developer**). Hier die Doku nach dem Wortlaut „Seller ID“
   gegenlesen; die Oberfläche kann abweichen.
5. **Environment anlegen** im Repository: **Settings** → **Environments** → **New environment**, Name genau `microsoft-store`.
   Darin:
   - Gibt es `microsoft-store` schon (ein Lauf legt das Environment ohne Schutz an), öffnen und den Schutz setzen, bevor die Secrets
     kommen.
   - **Required reviewers:** dich selbst. Jeder Upload wartet dann auf deine Freigabe (Schutzregel).
   - **Deployment branches and tags:** **Selected branches and tags**, nur `release`.
   - **Environment secrets** (**Add environment secret**), vier Stück, genau diese Namen:

     | Secret | Wert |
     |---|---|
     | `MSSTORE_TENANT_ID` | Directory (tenant) ID |
     | `MSSTORE_CLIENT_ID` | Application (client) ID |
     | `MSSTORE_CLIENT_SECRET` | Wert des Client-Geheimnisses |
     | `MSSTORE_SELLER_ID` | Seller ID |

   Auf der Befehlszeile geht es auch (fragt den Wert verdeckt ab, nichts landet im Verlauf):
   `gh secret set MSSTORE_CLIENT_SECRET --env microsoft-store -R tgd1975/stundenplan-widget`. Nie als Repository-Secret,
   nie mit `echo`, nie über die Zwischenablage eines geteilten Rechners.
6. Fertig. Ab dem nächsten Release baut der Lauf das Paket, legt es ins GitHub-Release und der Job **Microsoft Store** wartet
   auf deine Freigabe. Nach der Freigabe lädt er das Paket hoch und reicht ein. Fehlen die Secrets oder die Produkt-ID, überspringt
   der Job den Upload mit einer Meldung; der Release läuft trotzdem durch.

## Danach

- Jedes Windows-Release mit neuer Windows-Version erzeugt eine Einreichung; ein Release, das Windows nicht ändert, lädt nichts hoch
  (der Store lehnt dieselbe Version ab). Die Store-Version ergibt sich aus der Windows-Version
  ([Abbildung](releases.md#microsoft-store-und-msix)).
- Zertifizierung dauert wieder Stunden bis Tage. Eine Ablehnung zeigt Partner Center; der Job meldet nur, ob der Upload gelang
  (`msstore submission status` zeigt den Stand).
- Läuft das Client-Geheimnis ab oder ändert sich die Seller ID, scheitert der Job mit einer Anmeldemeldung: neues Geheimnis im
  Environment ersetzen (Teil 3, Schritt 2 und 5).
- Zum Nachlesen des Stands: `msstore submission status <Produkt-ID>` (nach `msstore reconfigure`, siehe Microsoft-Doku) oder
  Partner Center.
