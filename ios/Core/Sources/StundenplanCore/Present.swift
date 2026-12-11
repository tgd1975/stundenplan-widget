import Foundation

/*
 * Widget-Inhalte (Kopf, Zeilen, Hinweise) unabhängig von SwiftUI – wie Present.kt bzw. render_* in
 * linux/stundenplan.py. Die Widgets setzen Screen/Row nur noch in Views um.
 */

/** Feste Akzentfarben (RGB). Normale Textfarben kommen aus dem System (Hell/Dunkel). */
/** Bedeutung einer Farbe im Widget; welche Farbe daraus wird, bestimmen die Tokens des Designs (`Tokens.color`). */
enum Accent: Equatable {
    case none, red, orange, purple, blue, gray
}

enum WidgetKind: String, CaseIterable, Codable {
    case timetable = "timetable"
    case next = "next"
    case homework = "homework"
    case exams = "exams"
    case classreg = "classreg"
    case absences = "absences"
    case messages = "messages"
    case combined = "all"
    case overview = "overview"

    var key: String { rawValue }

    var title: String {
        switch self {
        case .timetable: return Texte.bereichStundenplan
        case .next: return Texte.bereichNaechsteStunde
        case .homework: return Texte.bereichHausuebungen
        case .exams: return Texte.bereichTests
        case .classreg: return Texte.bereichKlassenbuch
        case .absences: return Texte.bereichAbwesenheiten
        case .messages: return Texte.bereichMitteilungen
        case .combined: return Texte.widgetSammel
        case .overview: return Texte.bereichUebersicht
        }
    }

    static func of(_ key: String?) -> WidgetKind? { allCases.first { $0.key == key } }
}

struct Display: Equatable {
    var shortNames = false
    var showTeacher = true
}

/** Ein Zugang mit seinen zuletzt geladenen Daten (nur vollständig eingerichtete Zugänge). */
struct AccountView: Equatable {
    let id: String
    let user: String
    let data: AccountData
}

/** Kind = (Zugang, Schüler-ID); name = Anzeigename (umbenennbar). */
struct Kid: Equatable {
    let accountId: String
    let user: String
    let data: ChildData
    let name: String

    var key: String { "\(accountId):\(data.child.id)" }
    var firstName: String { Rules.firstName(name) }
}

/**
 * Einstellungen eines Widgets: Kind ("alle" oder "konto:schülerId"), Position beim Wechseln
 * und gewählte Bereiche des Sammel-Widgets (leer = alle), das immer eine Liste zeigt.
 */
struct WidgetSpec: Equatable {
    static let all = "alle"

    var kid: String = WidgetSpec.all
    var index: Int = 0
    var sections: [String] = []
    /** Stundenplan (auch im Sammel) in einer Zeile je Stunde. */
    var compact = false
    /** Hausübungen (auch im Sammel) mit den überfälligen. */
    var overdue = false
    /** Entschuldigte Abwesenheiten (auch im Sammel) nach so vielen Tagen ausblenden, 0 = nie (`Rules.hideChoices`). */
    var hideExcused = Rules.hideExcusedDays
    /** Gelesene Mitteilungen (auch im Sammel) nach so vielen Tagen ausblenden, 0 = nie. */
    var hideRead = Rules.hideReadDays

    var isAll: Bool { ["", "alle", "all", "*"].contains(kid.trimmed.lowercased()) }

    /** Bereiche des Sammel-Widgets in fester Reihenfolge; unbekannte fallen weg, keiner = alle. */
    var shownSections: [String] {
        let shown = Rules.sections.filter { sections.contains($0) }
        return shown.isEmpty ? Rules.sections : shown
    }
}

/** Gestaltung über das Grunddesign hinaus (Design „Jahreszeiten & Feste“). */
struct Look: Equatable {
    var theme = ThemeSettings()
    var birthdays: [String: String] = [:]
}

/**
 * section: Abschnittsüberschrift der Liste (Sammel), more: „+ N weitere“, note: Hinweis eines Abschnitts (leer, Fehler),
 * next: eine Zeile von „Nächste Stunde“ (Jetzt, Pause, Dann, Danach), heading: deren Überschrift („Schluss für heute“).
 */
enum RowType: Equatable { case lesson, item, section, more, note, next, heading }

/** Was Tippen auf den Hinweistext (leere Liste) bewirkt. */
enum EmptyAction: Equatable { case refresh, setup, configure }

/**
 * Eine Listenzeile. lesson: Stunde | Beginn/Ende | Fach/Detail | Raum/Markierung. Mit `compact` eine einzige Zeile:
 * Nummer | „von–bis“ (steht in `start`) | Fach | Raum | Pill, ohne Detail.
 * item: links (Datum/Name) | Titel … rechts / Detail.
 */
struct Row: Equatable {
    var type: RowType
    var title: String
    var titleAccent: Accent = .none    // section: blue; note: gray oder red (Fehler)
    var faded = false
    var current = false
    var bar: Accent = .none
    var period: String? = nil          // lesson: nil = Spalte ausblenden
    var start = ""
    var end = ""
    var left = ""
    var leftAccent: Accent = .none
    var strike = false
    var detail = ""
    var detailAccent: Accent = .none
    var icon = ""                      // item: Symbol vor dem Titel (Mitteilungen: ★ ✉), in iconAccent
    var iconAccent: Accent = .none
    var right = ""
    var rightAccent: Accent = .none
    var pill = ""
    var pillAccent: Accent = .none
    var accountId = ""                 // Tippen öffnet WebUntis dieses Zugangs
    var count = 0                      // more: wie viele Einträge weggelassen sind
    var compact = false                // lesson: kompakte Sicht, eine Zeile; start = „08:00–08:45“, end und detail leer
    /**
     * next: `key` (now, pause, next, after), `left` = Jetzt/Pause/Dann/Danach, `title` = Fach (bei der Pause „bis 09:50“), `detail` =
     * Lehrkraft, `right` = Raum (bei Entfall „✗ Entfall“, rot), `when` = Zeit („2. Stunde, bis 09:35“), `change` = „⇄ Raum 112 statt 105“
     * (orange; ⇄ und ✗ stehen immer mit dem Wort, Grundsatz 3 des Konzepts).
     */
    var key = ""
    var when = ""
    var change = ""
    /** next, kleine Form: die Zeit ohne Stundennummer („bis 09:35“ statt „2. Stunde, bis 09:35“); sonst wie `when`. */
    var whenShort = ""

    /**
     * Der Balken der laufenden Stunde steht im Akzent (Blau, bei einer Farbvorlage deren Akzent) nur ohne Status: Entfall, Prüfung und
     * Änderung vor „läuft“ (Rot, Violett, Orange – wie auf allen Plattformen, auch im Stundenplan).
     */
    var barUsesAccent: Bool { current && !strike && (bar == .none || bar == .blue) }
}

struct Screen: Equatable {
    var title: String
    var date = ""
    var kidName = ""                   // "" = Kinderzeile ausblenden
    var kidPos = ""                    // "1/2"
    var canSwitch = false              // ◀ ▶ anzeigen
    var rows: [Row] = []
    /** Index in `rows` der Stunde, die bei knappem Platz oben stehen soll (Rules.lessonFocus); -1: keine Stundenliste von heute. */
    var focus = -1
    var empty = ""
    var error = ""
    var status = ""
    /** `status` ist ein Stand ab dem Vortag („Stand gestern 16:30“): die kleinen Formen zeigen den Stand nur dann. */
    var statusOld = false
    var action: EmptyAction = .refresh
    var theme = ThemeState(key: "standard")
    var kidIndex = 0
    var kidCount = 0
}

enum Present {
    static let icons = ["news": Texte.symbolNachrichtDesTages, "message": Texte.symbolMitteilung, "cancel": Texte.symbolEntfall,
                        "change": Texte.symbolAenderung, "exam": Texte.symbolTest, "homework": Texte.symbolHausuebung,
                        "absence": Texte.symbolAbwesenheit, "entry": Texte.symbolEintrag]

    /** Hauptsatz und Bedienhinweis mit einem Leerzeichen; ein leerer Hinweis entfällt (wie Android). */
    static func mitHinweis(_ haupt: String, _ hinweis: String) -> String { hinweis.isEmpty ? haupt : "\(haupt) \(hinweis)" }
    static let kindAccent: [String: Accent] = ["news": .blue, "message": .blue, "cancel": .red, "change": .orange,
                                               "exam": .purple, "homework": .orange, "absence": .red, "entry": .gray]

    static func allKids(_ accounts: [AccountView], _ aliases: [String: String]) -> [Kid] {
        accounts.flatMap { a in
            a.data.children.map { cd in
                let alias = aliases["\(a.id):\(cd.child.id)"] ?? ""
                return Kid(accountId: a.id, user: a.user, data: cd, name: alias.isBlank ? cd.child.name : alias)
            }
        }
    }

    /** "alle" / "" → alle; sonst Schüler-ID, Konto:ID oder Namensanfang (Vor- oder Nachname). */
    static func selectKids(_ kids: [Kid], _ spec: String) -> [Kid] {
        let s = Rules.kidForWidget(kids.map { $0.key }, stored: spec).trimmed.lowercased()   // genau ein Kind: dieses, was auch gespeichert ist
        if ["", "alle", "all", "*"].contains(s) { return kids }
        let hits = kids.filter { s == String($0.data.child.id) || s == $0.key.lowercased() }
        if !hits.isEmpty { return hits }
        return kids.filter { k in
            let n = k.name.lowercased()
            return n.split(whereSeparator: { $0.isWhitespace }).contains { $0.hasPrefix(s) } || n.hasPrefix(s)
        }
    }

    /** Kinder, die das Widget gerade zeigt (für Geburtstage im Design). */
    static func displayedKids(_ kind: WidgetKind, _ kids: [Kid], _ spec: WidgetSpec) -> [Kid] {
        (kind == .overview || kind == .messages || kids.count <= 1) ? kids : [kids[floorMod(spec.index, kids.count)]]
    }

    static func themeFor(_ kids: [Kid], _ look: Look, _ now: DateTime) -> ThemeState {
        Feste.themeFor(now, look.theme, kids.map { ($0.name, look.birthdays[$0.key] ?? "") })
    }

    static func screen(_ kind: WidgetKind, _ accounts: [AccountView], _ aliases: [String: String], _ display: Display,
                       _ spec: WidgetSpec, _ now: DateTime, loading: Bool = false, look: Look = Look()) -> Screen {
        let today = now.day
        let todayText = Rules.shortDate(today)
        if accounts.isEmpty {
            return Screen(title: kind.title, empty: mitHinweis(Texte.leerNichtEingerichtet, Texte.hinweisNichtEingerichtet), action: .setup,
                          theme: themeFor([], look, now))
        }

        let all = allKids(accounts, aliases)
        let kids = selectKids(all, spec.kid)
        let relevant = (kids.isEmpty || spec.isAll) ? accounts : accounts.filter { a in kids.contains { $0.accountId == a.id } }
        let stand = standInfo(relevant, now, loading)
        let status = stand.text
        // Fehler aller Zugänge, nicht nur der gezeigten: ein kaputter Zugang fällt in jedem Widget auf (TD-54)
        let error = loading ? "" : accountErrors(accounts, accounts.count > 1)
        let noData = mitHinweis(Texte.leerKeineDaten, Texte.hinweisZumLaden)
        let missingText = mitHinweis(Texte.leerKeinKind, Texte.hinweisKind)
        // Festes Kind nicht (mehr) vorhanden – aber nur, wenn sein Zugang schon Daten hat
        let kidAccount = spec.kid.contains(":") ? String(spec.kid.split(separator: ":", maxSplits: 1, omittingEmptySubsequences: false)[0]) : ""
        let missing = !spec.isAll && kids.isEmpty && !all.isEmpty &&
            (!accounts.contains { $0.id == kidAccount } || accounts.contains { $0.id == kidAccount && !$0.data.children.isEmpty })
        let theme = themeFor(displayedKids(kind, kids, spec), look, now)

        if kind == .overview {
            var seen = Set<String>()
            let msgs = (spec.isAll ? accounts : relevant).flatMap { $0.data.messages }.filter { seen.insert("\($0.kind)|\($0.id)").inserted }
            let items = Rules.overview(kids.map { k in
                var d = k.data
                d.child.name = k.name
                return d
            }, msgs, now)
            let names = ((1...3).contains(kids.count) && all.count > 1) ? kids.map { $0.firstName }.joined(separator: ", ") : ""
            let acc = relevant.first?.id ?? ""
            let empty: String
            if missing { empty = missingText }
            else if all.isEmpty { empty = noData }
            else { empty = Texte.leerUebersicht }
            return Screen(title: Texte.bereichUebersicht, date: todayText, kidName: names, rows: items.map { overviewRow($0, acc) },
                          empty: empty, error: error, status: status, action: missing ? .configure : .refresh,
                          theme: theme, kidCount: kids.count)
        }

        if kind == .messages {
            // Mitteilungen gehören zum Zugang: alle gezeigten Zugänge zusammen, ohne Wechsel
            let shown = spec.isAll ? accounts : relevant
            let rows = messageRows(shown.flatMap { $0.data.messages }, now, shown.first?.id ?? "", hideRead: spec.hideRead)
            let names = ((1...3).contains(kids.count) && all.count > 1 && !spec.isAll) ? kids.map { $0.firstName }.joined(separator: ", ") : ""
            let msgError = messagesError(shown, accounts.count > 1)
            // Hinweis, darunter die rote Zeile (TD-54)
            let empty: String
            if missing { empty = missingText }
            else if all.isEmpty && msgError.isEmpty { empty = noData }
            else { empty = emptyMessages(spec) }
            return Screen(title: kind.title, date: todayText, kidName: names, rows: rows, empty: empty,
                          error: missing ? error : [msgError, error].filter { !$0.isEmpty }.joined(separator: "\n"),
                          status: status, action: missing ? .configure : .refresh, theme: theme, kidCount: kids.count)
        }

        if kids.isEmpty {
            return Screen(title: kind.title, date: kind == .timetable ? "" : todayText,
                          empty: missing ? missingText : noData,
                          error: error, status: status, action: missing ? .configure : .refresh, theme: theme)
        }

        let idx = floorMod(spec.index, kids.count)
        let kid = kids[idx]
        let kidName = all.count > 1 ? kid.name : ""
        let kidPos = kids.count > 1 ? Texte.kopfKindNummer(idx + 1, kids.count) : ""
        if kind == .next {
            // Nächste Stunde: aus den Stunden des Kindes und der Uhrzeit, ohne neuen Abruf (docs/DESIGN.md)
            let secError = sectionError("timetable", kid, accounts)
            var err = error
            if let e = secError, !e.isEmpty {
                err = [Texte.fehlerBereichZeile(Rules.sectionTitles["timetable"] ?? "timetable", e), err].filter { !$0.isEmpty }.joined(separator: "\n")
            }
            // ohne eine einzige Stunde und mit Fehler wüssten wir „keine Stunden in den nächsten zwei Wochen“ nicht
            let unknown = noTimetableAndError("timetable", kid) && !(secError ?? "").isEmpty
            let rows = unknown ? [] : nextRows(NextLesson.view(kid.data.lessons, now, shortNames: display.shortNames), display, kid.accountId)
            return Screen(title: kind.title, date: todayText, kidName: kidName, kidPos: kidPos, canSwitch: kids.count > 1,
                          rows: rows, error: err, status: status, statusOld: stand.old,
                          theme: theme, kidIndex: idx, kidCount: kids.count)
        }
        if kind == .combined {
            // Liste: die gewählten Bereiche untereinander (wie das Sammelwidget unter Linux)
            var rows: [Row] = []
            var focus = -1
            for sec in spec.shownSections {
                let d = sectionData(sec, kid, accounts, display, spec, now)
                var empty = d.empty
                var problem = ""
                let secError = sectionError(sec, kid, accounts)
                if secError == Rules.classregNotOffered {
                    empty = Rules.classregNotOffered   // kein Fehler, und „keine Einträge“ wüssten wir nicht
                } else if let e = secError, !e.isEmpty {
                    problem = Texte.fehlerBereichZeile(Rules.sectionTitles[sec] ?? sec, e)
                    if noTimetableAndError(sec, kid) { empty = "" }
                }
                rows.append(Row(type: .section, title: d.heading, titleAccent: .blue))
                if d.focus >= 0 { focus = rows.count + d.focus }   // der Stundenplan zeigt alle Stunden (listCut)
                if d.rows.isEmpty {
                    if !empty.isEmpty { rows.append(Row(type: .note, title: empty, titleAccent: .gray, accountId: kid.accountId)) }
                } else {
                    let cut = Rules.listCut(sec, d.rows.count)
                    rows += d.rows.prefix(cut.shown)
                    if cut.more > 0 {
                        rows.append(Row(type: .more, title: Rules.moreText(cut.more), accountId: kid.accountId, count: cut.more))
                    }
                }
                // Je Abschnitt unter seinem Hinweis bzw. seiner Liste, nicht gesammelt am Ende (TD-54)
                if !problem.isEmpty { rows.append(Row(type: .note, title: problem, titleAccent: .red, accountId: kid.accountId)) }
            }
            // Mit Kinderzeile (◀ Name n/m ▶) steht im Kopf „Heute“, der Name nur dort; sonst der Vorname
            return Screen(title: kidName.isEmpty ? kid.firstName : Texte.tagtitelHeute, date: todayText, kidName: kidName, kidPos: kidPos, canSwitch: kids.count > 1,
                          rows: rows, focus: focus, error: error, status: status, theme: theme, kidIndex: idx, kidCount: kids.count)
        }
        let section = kind.key
        let d = sectionData(section, kid, accounts, display, spec, now)
        let rows = d.rows
        var empty = d.empty
        var err = error
        let secError = sectionError(section, kid, accounts)
        if secError == Rules.classregNotOffered {
            empty = Rules.classregNotOffered   // kein Fehler, und „keine Einträge“ wüssten wir nicht
        } else if let e = secError, !e.isEmpty {
            // Hinweis bleibt, die rote Zeile steht darunter (TD-54, wie Linux und Windows)
            err = [Texte.fehlerBereichZeile(Rules.sectionTitles[section] ?? section, e), err].filter { !$0.isEmpty }.joined(separator: "\n")
            if noTimetableAndError(section, kid) { empty = "" }
        }
        return Screen(
            title: d.title, date: d.date.isEmpty && section != "timetable" ? todayText : d.date,
            kidName: kidName,
            kidPos: kidPos,
            canSwitch: kids.count > 1,
            rows: rows, focus: d.focus, empty: empty, error: err, status: status,
            theme: theme, kidIndex: idx, kidCount: kids.count
        )
    }

    /** Inhalt eines Bereichs für ein Kind: Kopf, Zeilen, Text ohne Einträge; heading = Überschrift in der Liste. */
    private struct SectionData {
        var title: String
        var date: String
        var rows: [Row]
        var empty: String
        var heading: String
        var focus = -1
    }

    /** Texte ohne Einträge: wird etwas ausgeblendet, behaupten sie nicht „in den letzten 30 Tagen“. */
    private static func emptyAbsences(_ spec: WidgetSpec) -> String {
        spec.hideExcused > 0 ? Texte.leerAbwesenheitenAktuell : Texte.leerAbwesenheiten
    }

    private static func emptyMessages(_ spec: WidgetSpec) -> String {
        spec.hideRead > 0 ? Texte.leerMitteilungenNeu : Texte.leerMitteilungen
    }

    private static func sectionData(_ section: String, _ kid: Kid, _ accounts: [AccountView], _ display: Display,
                                    _ spec: WidgetSpec, _ now: DateTime) -> SectionData {
        let head = Rules.sectionTitles[section] ?? section
        switch section {
        case "timetable":
            let view = Rules.pickDay(kid.data.lessons, now)
            return SectionData(title: view?.title ?? Texte.bereichStundenplan, date: view?.dateText ?? "",
                               rows: timetableRows(view, display, now, kid.accountId, compact: spec.compact),
                               empty: Texte.leerStundenplan,
                               heading: view.map { Texte.sammelStundenplanTitel($0.title, $0.dateText) } ?? head,
                               focus: view.flatMap { $0.isToday ? Rules.lessonFocus($0.lessons, now) : nil } ?? -1)
        case "homework":
            return SectionData(title: head, date: "", rows: homeworkRows(kid, now, overdue: spec.overdue), empty: Texte.leerHausuebungen, heading: head)
        case "exams":
            return SectionData(title: head, date: "", rows: examRows(kid, now), empty: Texte.leerTests, heading: head)
        case "absences":
            return SectionData(title: head, date: "", rows: absenceRows(kid, now, hideExcused: spec.hideExcused),
                               empty: emptyAbsences(spec), heading: head)
        case "messages":
            let msgs = accounts.first(where: { $0.id == kid.accountId })?.data.messages ?? []
            return SectionData(title: head, date: "", rows: messageRows(msgs, now, kid.accountId, hideRead: spec.hideRead),
                               empty: emptyMessages(spec), heading: head)
        default:
            return SectionData(title: Texte.bereichKlassenbuch, date: "", rows: classregRows(kid, now),
                               empty: Texte.leerKlassenbuch, heading: Texte.bereichKlassenbuch)
        }
    }

    /**
     * Stundenplan ohne eine einzige Stunde und mit Fehler: „Keine Stunden in den nächsten zwei Wochen“ wüssten wir nicht,
     * deshalb steht nur die rote Zeile (wie Linux und Windows).
     */
    private static func noTimetableAndError(_ section: String, _ kid: Kid) -> Bool {
        section == "timetable" && kid.data.lessons.isEmpty
    }

    private static func sectionError(_ section: String, _ kid: Kid, _ accounts: [AccountView]) -> String? {
        section == "messages" ? accounts.first(where: { $0.id == kid.accountId })?.data.messagesError : kid.data.errors[section]
    }

    /**
     * Ein Widget, das nicht scrollt, zeigt höchstens `limit` Zeilen. Endet der Ausschnitt auf einer Abschnittsüberschrift
     * (Sammel als Liste), fällt sie weg – ohne ihren Eintrag stünde sie allein. `hidden` = die Einträge, die fehlen
     * (Stunden und Einträge einzeln, „+ N weitere“ mit seiner Zahl; Überschriften und Hinweise zählen nicht).
     * Mit `focus` (`Screen.focus`) steht die laufende Stunde bei knappem Platz oben (siehe unten).
     * Eine Fehlerzeile verschwindet nie: die roten Zeilen der weggefallenen Abschnitte kommen als `errors` zurück und
     * stehen am Ende bei den Fehlern der Zugänge (wie Linux und Windows).
     */
    static func fit(_ rows: [Row], _ limit: Int, focus: Int = -1) -> (shown: [Row], hidden: Int, errors: [String]) {
        var rows = rows
        // Laufende Stunde oben (Rules.firstVisible): die früheren Stunden fallen oben weg – nur so viele, wie nötig sind, und
        // höchstens bis zur laufenden; kein Hinweis darauf (die Stundennummer zeigt, dass frühere fehlen)
        if focus > 0, focus < rows.count, rows.count > limit, let first = rows.firstIndex(where: { $0.type == .lesson }), focus > first {
            rows.removeSubrange(first..<(first + min(focus - first, rows.count - max(0, limit))))
        }
        var shown = Array(rows.prefix(max(0, limit)))
        if shown.last?.type == .section { shown.removeLast() }
        let cut = rows[shown.count...]
        let hidden = cut.reduce(0) { n, r in
            switch r.type {
            case .lesson, .item: return n + 1
            case .more: return n + r.count
            case .next: return n + 1
            case .section, .note, .heading: return n
            }
        }
        let errors = cut.filter { $0.type == .note && $0.titleAccent == .red }.map { $0.title }
        return (shown, hidden, errors)
    }

    /** Die Fehlerzeilen am Fuß: zuerst die der weggefallenen Abschnitte, dann die der Zugänge – keine geht verloren. */
    static func footerErrors(_ dropped: [String], _ error: String) -> [String] {
        dropped + error.split(separator: "\n", omittingEmptySubsequences: true).map(String.init)
    }

    /**
     * Wie viele Zeilen ein Widget höchstens fasst (es kann nicht scrollen). Jede Fehlerzeile am Fuß nimmt eine Zeile
     * weg, bei kleinen Widgets (Kindwahl in der Kopfzeile, Einträge einzeilig) ebenso: lieber ein Eintrag weniger, als
     * dass ein Fehler der Zugänge abgeschnitten wird. Mindestens eine Zeile. `oneLineLessons`: kompakte Sicht des
     * Stundenplans, eine Zeile je Stunde – dann ist die Obergrenze höher (mittel 6, groß 14), damit mehr Stunden
     * hineinpassen; die Höhe regelt `ViewThatFits` (WidgetViews), die Zahl ist nur die größte Fassung.
     */
    static func rowLimit(compact: Bool, kidRow: Bool, errorLines: Int, oneLineLessons: Bool = false) -> Int {
        if compact { return max(1, (oneLineLessons ? compactOneLine : 4) - errorLines) }
        let extra = (kidRow ? 1 : 0) + errorLines
        return max(3, (oneLineLessons ? largeOneLine : 9) - extra)
    }

    /** Größte Fassung der Zeilen bei kompakten Stundenzeilen (mittleres und großes Widget); WidgetViews hat 14 Fassungen. */
    static let compactOneLine = 6, largeOneLine = 14

    /** Hat der Bildschirm Stundenzeilen der kompakten Sicht (eine Zeile je Stunde)? */
    static func hasOneLineLessons(_ rows: [Row]) -> Bool { rows.contains { $0.type == .lesson && $0.compact } }

    /** Fehler beim Laden der Mitteilungen (gilt je Zugang); Zugänge mit allgemeinem Fehler zählen nicht. */
    static func messagesError(_ accounts: [AccountView], _ multi: Bool) -> String {
        accounts.filter { $0.data.error.isEmpty && !$0.data.messagesError.isEmpty }.prefix(2)
            .map { multi ? Texte.fehlerMitteilungenZeileKonto($0.user, $0.data.messagesError) : Texte.fehlerMitteilungenZeile($0.data.messagesError) }.joined(separator: "\n")
    }

    static func accountErrors(_ accounts: [AccountView], _ multi: Bool) -> String {
        accounts.filter { !$0.data.error.isEmpty }.prefix(2)
            .map { multi ? Texte.fehlerKontoZeile($0.user, $0.data.error) : Texte.fehlerZeile($0.data.error) }.joined(separator: "\n")
    }

    /** Der Stand aller gezeigten Zugänge (der älteste Abruf, `Rules.standText`); läuft gerade ein Abruf, „Aktualisiere …“. */
    static func standInfo(_ accounts: [AccountView], _ now: DateTime, _ loading: Bool) -> (text: String, old: Bool) {
        if loading { return (Texte.statusAktualisiere, false) }
        guard let fetched = accounts.map({ $0.data.fetchedAt }).filter({ $0 > 0 }).min() else { return ("", false) }
        return Rules.standText(DateTime(millis: fetched), now)
    }

    static func status(_ accounts: [AccountView], _ now: DateTime, _ loading: Bool) -> String { standInfo(accounts, now, loading).text }

    // ------------------------------------------------------------------ Nächste Stunde

    /** Die Zeilen von „Nächste Stunde“ (NextView → Row): Überschrift, dann je Zeile Jetzt, Pause, Dann, Danach. */
    static func nextRows(_ v: NextView, _ display: Display, _ accountId: String = "") -> [Row] {
        var rows: [Row] = []
        if !v.head.isEmpty { rows.append(Row(type: .heading, title: v.head, accountId: accountId)) }
        for r in v.rows {
            if r.key == "pause" {
                rows.append(Row(type: .next, title: r.when, titleAccent: .gray, left: r.label, accountId: accountId, key: r.key))
                continue
            }
            let changed = !r.sign.isEmpty && !r.strike
            rows.append(Row(type: .next, title: r.subject, titleAccent: r.strike ? .red : .none, current: r.key == "now",
                            bar: r.strike ? .red : changed ? .orange : .none, left: r.label, strike: r.strike,
                            detail: display.showTeacher && !r.strike ? r.teacher : "",
                            right: r.strike ? "\(r.sign) \(r.change)" : r.room,
                            rightAccent: r.strike ? .red : r.roomAccent, accountId: accountId, key: r.key, when: r.when,
                            change: changed ? "\(r.sign) \(r.change)" : "",
                            whenShort: r.key == "now" ? Texte.naechsteBis(Rules.hhmm(r.end)) : r.when))
        }
        return rows
    }

    /**
     * Welche Zeilen von „Nächste Stunde“ ein Widget zeigt: die Überschrift immer, von den Zeilen höchstens `limit` (mindestens eine).
     * Die kleine Form (Klein, auch in StandBy) zeigt Jetzt und Dann bzw. Pause und Dann; vor der Schule, nach Schluss und in den
     * Ferien nur Dann (beide Stunden stehen im Mittel-Widget).
     */
    static func fitNext(_ rows: [Row], small: Bool, limit: Int) -> [Row] {
        let lines = rows.filter { $0.type == .next }
        let cap = small ? (lines.first.map { $0.key == "now" || $0.key == "pause" } == true ? 2 : 1) : lines.count
        var left = max(1, min(cap, limit))
        return rows.filter { r in
            if r.type != .next { return true }
            if left == 0 { return false }
            left -= 1
            return true
        }
    }

    // ------------------------------------------------------------------ Zeilen

    static func timetableRows(_ view: DayView?, _ display: Display, _ now: DateTime, _ accountId: String = "", compact: Bool = false) -> [Row] {
        guard let v = view else { return [] }
        let nowMin = now.minuteOfDay
        let grid = v.lessons.contains { !$0.periodFrom.isEmpty }
        if compact {
            return v.lessons.map { l in
                let c = Rules.compactLine(l, now, shortNames: display.shortNames, grid: grid)
                return Row(type: .lesson, title: c.subject, titleAccent: c.subjectAccent, faded: c.faded, current: c.current, bar: c.bar,
                           period: grid ? c.period : nil, start: c.time, strike: c.strike, right: c.room, rightAccent: c.roomAccent,
                           pill: c.pill, pillAccent: c.pillAccent, accountId: accountId, compact: true)
            }
        }
        return v.lessons.map { l in
            let isNow = v.isToday && Rules.minutes(l.start) <= nowMin && nowMin < Rules.minutes(l.end)
            let past = v.isToday && nowMin >= Rules.minutes(l.end)
            let bar: Accent = l.cancelled ? .red : l.exam ? .purple : l.changed ? .orange : isNow ? .blue : .none
            let period: String? = !grid ? nil : ((l.periodTo.isEmpty || l.periodTo == l.periodFrom) ? l.periodFrom : Texte.vonBis(l.periodFrom, l.periodTo))
            let subject = display.shortNames ? l.subject.ifEmpty(l.subjectLong) : l.subjectLong.ifEmpty(l.subject)
            var parts: [String] = []
            if display.showTeacher {
                var t = display.shortNames ? l.teacher.ifEmpty(l.teacherLong) : l.teacherLong.ifEmpty(l.teacher)
                if l.teacherChanged && !l.teacherOrg.isEmpty { t = (t.isEmpty ? "" : "\(t) ") + Texte.stundeLehrkraftStatt(l.teacherOrg) }
                if !t.isEmpty { parts.append(t) }
            }
            if l.roomChanged && !l.roomOrg.isEmpty && l.roomOrg != l.room { parts.append(Texte.stundeRaumStatt(l.roomOrg)) }
            if !l.info.isEmpty { parts.append(l.info) }
            let pill: (String, Accent)
            if l.cancelled { pill = (Texte.tagEntfall, .red) }
            else if l.exam { pill = (Texte.tagPruefung, .purple) }
            else if l.teacherChanged { pill = (Texte.tagVertretung, .orange) }
            else if l.roomChanged { pill = (Texte.stundeMarkeRaumKurz, .orange) }
            else if l.irregular { pill = (Texte.tagAenderung, .orange) }
            else { pill = ("", .none) }
            return Row(
                type: .lesson, title: subject, titleAccent: l.cancelled ? .red : .none, faded: past || l.cancelled, current: isNow, bar: bar, period: period,
                start: Rules.hhmm(l.start), end: Rules.hhmm(l.end), strike: l.cancelled,
                detail: parts.joined(separator: " · "),
                detailAccent: (l.changed && !l.cancelled && !past) ? .orange : .none,
                right: l.room.ifEmpty(l.roomLong),
                rightAccent: (l.roomChanged && !l.cancelled) ? .orange : .none,
                pill: pill.0, pillAccent: pill.1, accountId: accountId
            )
        }
    }

    static func homeworkRows(_ kid: Kid, _ now: DateTime, overdue: Bool = false) -> [Row] {
        let today = now.day
        return Rules.homeworkView(kid.data.homework, today, overdue: overdue).map { h in
            let accent = Rules.homeworkAccent(h, today)
            return Row(type: .item, title: h.completed ? Texte.hausuebungErledigt(h.subject) : h.subject, faded: h.completed, bar: accent,
                       left: Rules.dayLabel(h.dueDate, today), leftAccent: accent,
                       detail: h.remark.isEmpty ? h.text : Texte.hausuebungTextMitBemerkung(h.text, h.remark), accountId: kid.accountId)
        }
    }

    static func examRows(_ kid: Kid, _ now: DateTime) -> [Row] {
        let today = now.day
        let soonLimit = today.plus(3).untis
        return Rules.examsView(kid.data.exams, today).map { e in
            let accent: Accent = e.date <= soonLimit ? .purple : .none
            return Row(type: .item, title: e.subject, bar: accent, left: Rules.dayLabel(e.date, today), leftAccent: accent,
                       detail: [e.kind, e.text.ifEmpty(e.name), e.rooms].filter { !$0.isEmpty }.joined(separator: " · "),
                       right: e.start != 0 ? Rules.hhmm(e.start) : "", accountId: kid.accountId)
        }
    }

    /** Klassenbucheinträge der letzten 30 Tage. */
    static func classregRows(_ kid: Kid, _ now: DateTime) -> [Row] {
        let today = now.day
        return Rules.classregView(kid.data.classreg, today).map { c in
            Row(type: .item, title: c.title.ifEmpty(Texte.klassenbuchEintragStandard), left: Rules.dayLabel(c.date, today), detail: c.text,
                right: c.subject, accountId: kid.accountId)
        }
    }

    /** Abwesenheiten und Verspätungen der letzten 30 Tage; nicht entschuldigte in Rot. `hideExcused`: Tage, 0 = nie. */
    static func absenceRows(_ kid: Kid, _ now: DateTime, hideExcused: Int = Rules.hideExcusedDays) -> [Row] {
        let today = now.day
        return Rules.classregView(kid.data.classreg, today, entries: false, hideExcused: hideExcused).map { c in
            let accent: Accent = c.excused == false ? .red : .none
            let time = c.start != 0 ? Texte.vonBis(Rules.hhmm(c.start), Rules.hhmm(c.end)) : ""
            let art = c.kind == "late" ? Texte.abwesenheitVerspaetung : Texte.abwesenheitAbwesend
            let title = (!c.title.isEmpty && c.title != Texte.abwesenheitVerspaetung) ? Texte.abwesenheitMitTitel(art, c.title) : art
            return Row(type: .item, title: title, bar: accent, left: Rules.dayLabel(c.date, today),
                       detail: [time, c.text].filter { !$0.isEmpty }.joined(separator: " · "),
                       right: c.status, rightAccent: accent, accountId: kid.accountId)
        }
    }

    /** Nachrichten des Tages (★) und Mitteilungen (✉); Ungelesenes mit Balken in Blau (accent). */
    static func messageRows(_ messages: [Message], _ now: DateTime, _ accountId: String = "",
                            hideRead: Int = Rules.hideReadDays) -> [Row] {
        let today = now.day
        return Rules.messagesView(messages, today, hideRead: hideRead).map { m in
            let news = m.kind == "news"
            let accent: Accent = (news || m.unread) ? .blue : .none
            return Row(type: .item, title: m.subject.ifEmpty(news ? Texte.mitteilungNachrichtDesTages : Texte.mitteilungStandard), bar: accent,
                       left: Rules.dayLabel(m.date, today), leftAccent: accent, detail: m.preview,
                       icon: icons[m.kind] ?? Texte.symbolMitteilung, iconAccent: accent == .none ? .gray : accent,
                       right: m.sender, accountId: accountId)
        }
    }

    static func overviewRow(_ it: OverviewItem, _ accountId: String = "") -> Row {
        let accent = kindAccent[it.kind] ?? .gray
        // Symbol in der Farbe seiner Art (Gestaltung: „Symbole der Übersicht, in ihrer Farbe“), nicht Teil des Titels
        return Row(type: .item, title: it.title, bar: accent, left: Rules.cut(it.child, 7), leftAccent: accent, detail: it.detail,
                   icon: icons[it.kind] ?? Texte.symbolStandard, iconAccent: accent, accountId: accountId)
    }
}
