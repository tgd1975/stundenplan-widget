import Foundation

/** Regeln für Stundenplan und Listen (wie linux/untis.py bzw. Rules.kt, siehe docs/DESIGN.md). */
enum Rules {
    static let dayNames = Texte.wochentage
    static let dayShort = Texte.wochentageKurz

    /**
     * Bereiche (Sammel-Widget, Schlüssel in ChildData.errors). Begriffe wie in WebUntis:
     * Klassenbucheinträge und Abwesenheiten sind getrennt; "messages" gilt für den Zugang, nicht ein Kind.
     */
    static let sections = ["timetable", "homework", "exams", "classreg", "absences", "messages"]
    static let sectionTitles = [
        "timetable": Texte.bereichStundenplan, "homework": Texte.bereichHausuebungen, "exams": Texte.bereichTests,
        "classreg": Texte.bereichKlassenbuch, "absences": Texte.bereichAbwesenheiten, "messages": Texte.bereichMitteilungen,
    ]

    /**
     * Sammelwidget als Liste: der Stundenplan vollständig, jeder andere Bereich höchstens `listLimit` Einträge, dann
     * „+ N weitere“ (list_cut und more_text in linux/untis.py). Gibt (gezeigt, weitere) zurück.
     */
    static let listLimit = 3

    static func listCut(_ section: String, _ count: Int) -> (shown: Int, more: Int) {
        let n = max(0, count)
        if section == "timetable" { return (n, 0) }
        let shown = min(n, listLimit)
        return (shown, n - shown)
    }

    static func moreText(_ more: Int) -> String { Texte.weitereN(more) }

    /** Zeile des Verbindungstests je Kind (wie child_summary in linux/untis.py). */
    static func childSummary(_ cd: ChildData) -> String {
        let entries = cd.classreg.filter { $0.kind == "entry" }.count
        return Texte.testKindZeile(cd.child.name, cd.child.className.ifEmpty(Texte.testKlasseUnbekannt),
            [Texte.zaehlStunden(cd.lessons.count), Texte.zaehlHausuebungen(cd.homework.count), Texte.zaehlTests(cd.exams.count),
             Texte.zaehlKlassenbucheintraege(entries), Texte.zaehlAbwesenheiten(cd.classreg.count - entries)].joined(separator: ", "))
    }

    /**
     * Ergebnis des Verbindungstests, Aufbau wie connection_report in linux/untis.py: Kopfzeile, je Kind ein Block mit Leerzeile davor
     * (bei gesperrten Bereichen eine Zeile mit 3 Leerzeichen Einzug, Bereiche in der Reihenfolge der Sammel-Liste, Unbekanntes danach),
     * die Mitteilungen, ein Fehler des Zugangs. Bildschirmtext: Servertexte dürfen hier stehen (SI-7 gilt für Dateien und Protokolle).
     */
    static func connectionReport(_ data: AccountData) -> String {
        var s = Texte.testVerbindungOk
        for cd in data.children {
            s += "\n\n" + Texte.testHaken(childSummary(cd))
            let known = sections.filter { cd.errors[$0] != nil }.map { Texte.setupBereichsfehlerEintrag(sectionTitles[$0] ?? $0, cd.errors[$0] ?? "") }
            let other = cd.errors.keys.filter { !sections.contains($0) }.sorted().map { Texte.setupBereichsfehlerEintrag($0, cd.errors[$0] ?? "") }
            if !(known + other).isEmpty { s += "\n   " + Texte.testNichtVerfuegbar((known + other).joined(separator: "; ")) }
        }
        s += "\n\n" + (data.messagesError.isEmpty ? Texte.testHaken(messagesSummary(data.messages.count))
                                                 : Texte.testMitteilungenNichtVerfuegbar(data.messagesError))
        s += "\n\n" + (data.serverVersion.isEmpty ? Texte.testWebuntisVersionUnbekannt : Texte.testWebuntisVersion(data.serverVersion))
        if !data.error.isEmpty { s += "\n\n" + Texte.fehlerZeile(data.error) }
        return s
    }

    static func messagesSummary(_ n: Int) -> String { Texte.zaehlMitteilungen(n) }

    /**
     * Klassenbucheinträge holt zuerst der Web-Abruf (api/classreg/classregevents); getClassregEvents (JSON-RPC) ist nur
     * der Rückfall. Meldet auch der -32601 („method not found“), ist das kein Fehler: die
     * Schule gibt die Einträge für Apps nur nicht frei – ob es welche gibt, lässt sich so nicht sagen.
     */
    static let classregNotOffered = Texte.fehlerKlassenbuchNichtFreigegeben

    // Zeiträume (Tage relativ zu heute)
    static let timetableDays = 13
    static let homeworkFrom = -7
    static let homeworkTo = 28
    static let examsTo = 42
    static let classregFrom = -60

    static func minutes(_ hmm: Int) -> Int { hmm / 100 * 60 + hmm % 100 }
    static func pad2(_ i: Int) -> String { (0...9).contains(i) ? "0\(i)" : String(i) }
    static func hhmm(_ hmm: Int) -> String { pad2(hmm / 100) + ":" + pad2(hmm % 100) }

    /** WebUntis zählt die Wochentage 1 = Sonntag … 7 = Samstag. */
    static func untisWeekday(_ d: Day) -> Int { d.weekday % 7 + 1 }

    /** "So, 06.12." */
    static func shortDate(_ d: Day) -> String { Texte.kopfWochentagDatum(dayShort[d.weekday - 1], "\(pad2(d.day)).\(pad2(d.month)).") }

    /** 'heute', 'morgen', 'gestern' oder 'Mo 07.12.'. */
    static func dayLabel(_ d: Int, _ today: Day) -> String {
        if d == 0 { return "" }
        let day = Day(untis: d)
        switch today.days(to: day) {
        case 0: return Texte.relativHeute
        case 1: return Texte.relativMorgen
        case -1: return Texte.relativGestern
        default: return Texte.relativWochentagDatum(dayShort[day.weekday - 1], "\(pad2(day.day)).\(pad2(day.month)).")
        }
    }

    /**
     * Der Stand-Text aller Widgets (stand_text in linux/untis.py, docs/DESIGN.md „Stand“): („Stand 09:12“, ab dem Vortag). Am selben
     * Kalendertag wie `now` nur die Uhrzeit, am Tag davor „Stand gestern 16:30“, früher „Stand 12.12. 16:30“; ein Abruf in der Zukunft
     * zählt als heute; ohne Abruf leer. Gezählt wird nach Kalendertagen, nicht nach 24 Stunden.
     */
    static func standText(_ fetched: DateTime?, _ now: DateTime) -> (text: String, old: Bool) {
        guard let f = fetched else { return ("", false) }
        let time = pad2(f.hour) + ":" + pad2(f.minute)
        let diff = f.day.days(to: now.day)
        if diff <= 0 { return (Texte.statusStand(time), false) }
        if diff == 1 { return (Texte.statusStandGestern(time), true) }
        return (Texte.statusStand("\(pad2(f.day.day)).\(pad2(f.day.month)). \(time)"), true)
    }

    /** Auf n Zeichen kürzen (mit …), Zeilenumbrüche werden zu Leerzeichen. */
    static func cut(_ s: String?, _ n: Int) -> String {
        let t = (s ?? "").replacingOccurrences(of: "\n", with: " ")
        if t.count <= n { return t }
        let head = String(t.prefix(max(1, n - 1)))
        return head.replacingOccurrences(of: "\\s+$", with: "", options: .regularExpression) + "…"
    }

    // ------------------------------------------------------------------ Stundenplan

    /** Stundennummern über das Zeitraster der Schule zuordnen. */
    static func applyTimegrid(_ lessons: [Lesson], _ grid: [TimeUnit]) -> [Lesson] {
        if grid.isEmpty { return lessons }
        return lessons.map { l in
            let day = untisWeekday(Day(untis: l.date))
            let units = grid.filter { $0.day == day }
            let f = units.first(where: { $0.start <= l.start && l.start < $0.end })?.name ?? ""
            let t = units.last(where: { $0.start < l.end && l.end <= $0.end })?.name ?? ""
            var x = l
            x.periodFrom = f.ifEmpty(t)
            x.periodTo = t.ifEmpty(f)
            return x
        }
    }

    private struct SeenKey: Hashable {
        let date: Int, start: Int, end: Int
        let key: MergeKey
    }

    /** Doppelstunden zusammenfassen – auch über eine kurze Pause (≤ 25 min). */
    static func merge(_ lessons: [Lesson]) -> [Lesson] {
        var out: [Lesson] = []
        var seen = Set<SeenKey>()
        let sorted = lessons.stableSorted { a, b in
            if a.date != b.date { return a.date < b.date }
            if a.start != b.start { return a.start < b.start }
            return a.subject < b.subject
        }
        for l in sorted {
            if !seen.insert(SeenKey(date: l.date, start: l.start, end: l.end, key: l.mergeKey)).inserted { continue }
            let idx = out.firstIndex { r in
                let gap = minutes(l.start) - minutes(r.end)
                return r.date == l.date && (0...25).contains(gap) && r.mergeKey == l.mergeKey
            }
            if let i = idx {
                out[i].end = l.end
                out[i].periodTo = l.periodTo.ifEmpty(out[i].periodTo)
            } else {
                out.append(l)
            }
        }
        return out
    }

    /** Heute, solange die letzte nicht entfallene Stunde läuft – sonst der nächste Schultag. */
    static func pickDay(_ lessons: [Lesson], _ now: DateTime) -> DayView? {
        let today = now.day.untis
        let nowMin = now.minuteOfDay
        let byDate = Dictionary(grouping: lessons.filter { $0.date >= today }, by: { $0.date })
        for date in byDate.keys.sorted() {
            let day = byDate[date]!
            if date == today {
                let end = day.filter { !$0.cancelled }.map { minutes($0.end) }.max() ?? day.map { minutes($0.end) }.max() ?? 0
                if nowMin >= end { continue }
            }
            let d = Day(untis: date)
            let diff = now.day.days(to: d)
            let title: String
            switch diff {
            case 0: title = Texte.tagtitelHeute
            case 1: title = Texte.tagtitelMorgen
            default: title = dayNames[d.weekday - 1]
            }
            let text = diff > 6 ? "\(pad2(d.day)).\(pad2(d.month)).\(d.year)" : shortDate(d)
            return DayView(date: d, isToday: diff == 0, title: title, dateText: text, lessons: merge(day))
        }
        return nil
    }

    static func lessonTag(_ l: Lesson) -> String {
        if l.cancelled { return Texte.tagEntfall }
        if l.exam { return Texte.tagPruefung }
        if l.teacherChanged { return Texte.tagVertretung }
        if l.roomChanged { return Texte.tagRaumaenderung }
        if l.irregular { return Texte.tagAenderung }
        return ""
    }

    /** Fach: kurz („M“) oder lang („Mathematik“), jeweils mit dem anderen als Ersatz. */
    static func lessonSubject(_ l: Lesson, shortNames: Bool) -> String {
        shortNames ? l.subject.ifEmpty(l.subjectLong) : l.subjectLong.ifEmpty(l.subject)
    }

    /**
     * Die eine Zeile einer Stunde in der kompakten Sicht (Einstellung „Kompakt – eine Zeile je Stunde“, compact_line in
     * linux/untis.py): Nummer, Uhrzeit „von–bis“, Fach, Raum, bei einer Änderung die Pill. Farben als Accent.
     */
    struct CompactLine: Equatable {
        var period = ""
        var time = ""
        var subject = ""
        var subjectAccent: Accent = .none
        var strike = false
        var room = ""
        var roomAccent: Accent = .none
        var pill = ""
        var pillAccent: Accent = .none
        var bar: Accent = .none
        var current = false
        var faded = false
    }

    /** `grid`: hat der Tag Stundennummern – sonst entfällt die Spalte. Laufend und vergangen gibt es nur am heutigen Tag. */
    static func compactLine(_ l: Lesson, _ now: DateTime, shortNames: Bool = false, grid: Bool = true) -> CompactLine {
        let nowMin = now.minuteOfDay
        let today = l.date == now.day.untis
        let current = today && minutes(l.start) <= nowMin && nowMin < minutes(l.end)
        let past = today && nowMin >= minutes(l.end)
        let tag = lessonTag(l)
        let period = !grid ? "" : ((l.periodTo.isEmpty || l.periodTo == l.periodFrom) ? l.periodFrom : Texte.vonBis(l.periodFrom, l.periodTo))
        let pillAccent: Accent = l.cancelled ? .red : l.exam ? .purple : !tag.isEmpty ? .orange : .none
        let bar: Accent = l.cancelled ? .red : l.exam ? .purple : l.changed ? .orange : current ? .blue : .none
        return CompactLine(
            period: period, time: Texte.vonBis(hhmm(l.start), hhmm(l.end)), subject: lessonSubject(l, shortNames: shortNames),
            subjectAccent: l.cancelled ? .red : .none, strike: l.cancelled, room: l.room.ifEmpty(l.roomLong),
            roomAccent: l.roomChanged && !l.cancelled ? .orange : .none,
            pill: tag == Texte.tagRaumaenderung ? Texte.stundeMarkeRaumKurz : tag, pillAccent: pillAccent, bar: bar,
            current: current, faded: past || l.cancelled)
    }

    /**
     * Welche Stunde bei knappem Platz oben stehen soll (Index in `DayView.lessons`): am heutigen Tag die laufende, in einer
     * Pause die nächste, vor Beginn die erste; nach der letzten Stunde und an jedem anderen Tag die erste.
     */
    static func lessonFocus(_ lessons: [Lesson], _ now: DateTime) -> Int {
        let today = now.day.untis
        let nowMin = now.minuteOfDay
        return lessons.firstIndex { $0.date == today && nowMin < minutes($0.end) } ?? 0
    }

    /**
     * Erste gezeigte Stunde, wenn nur `capacity` Stunden passen: `lessonFocus` oben, aber nie weiter, als dass die letzte
     * Stunde noch unten steht (wie ein Scrollen bis zum Ende der Liste); passt alles, 0.
     */
    static func firstVisible(_ lessons: [Lesson], _ now: DateTime, capacity: Int) -> Int {
        let n = lessons.count
        if capacity <= 0 || n <= capacity { return 0 }
        return min(lessonFocus(lessons, now), n - capacity)
    }

    // ------------------------------------------------------------------ Kind einer Widget-Einstellung

    /** Zeigt die Einstellung die Auswahl des Kindes? Nicht bei genau einem Kind über alle Zugänge (Schlüssel „konto:schülerId“). */
    static func kidChoiceShown(_ kidKeys: [String]) -> Bool { kidKeys.count != 1 }

    /** Kind eines Widgets: bei genau einem Kind dieses, bei jedem Widget (auch mit „alle“ oder anderem Kind gespeichert; beim Anlegen
     und bei jeder Anzeige); sonst das gespeicherte (`stored`) oder „alle“. */
    static func kidForWidget(_ kidKeys: [String], stored: String? = nil) -> String {
        kidKeys.count == 1 ? kidKeys[0] : (stored ?? WidgetSpec.all)
    }

    /** Nächster Zeitpunkt, an dem sich die Anzeige ändert (Stundenbeginn/-ende, Tageswechsel). */
    static func nextChange(_ lessons: [Lesson], _ now: DateTime) -> DateTime {
        let today = now.day
        let t = today.untis
        var next = today.plus(1).startOfDay
        for l in lessons where l.date == t {
            for hmm in [l.start, l.end] {
                let h = hmm / 100, m = hmm % 100
                if !(0...23).contains(h) || !(0...59).contains(m) { continue }
                let at = today.at(h, m)
                if at > now && at < next { next = at }
            }
        }
        return next
    }

    /** Klasse des Kindes = häufigste Klassenangabe im Stundenplan (bei Gleichstand die zuerst gesehene). */
    static func mostCommonClass(_ lessons: [Lesson]) -> (Int, String) {
        var order: [String] = []
        var counts: [String: (Int, String, Int)] = [:]
        for l in lessons where l.classId != 0 {
            let k = "\(l.classId)|\(l.className)"
            if let c = counts[k] { counts[k] = (c.0, c.1, c.2 + 1) } else { counts[k] = (l.classId, l.className, 1); order.append(k) }
        }
        var best: (Int, String, Int)?
        for k in order { if let c = counts[k], best == nil || c.2 > best!.2 { best = c } }
        return best.map { ($0.0, $0.1) } ?? (0, "")
    }

    // ------------------------------------------------------------------ Listen für die Widgets

    /** So weit zurück zeigt die Einstellung „Überfällige Hausübungen zeigen“ (= der Abruf, `homeworkFrom`). */
    static let homeworkOverdueDays = -homeworkFrom

    /**
     * Überfällig: nicht erledigt und der Termin liegt vor heute. WebUntis hat dafür kein eigenes Feld (nur `completed` und
     * `dueDate`, docs/entwicklung/schnittstellen.md); „überfällig“ ist abgeleitet.
     */
    static func homeworkOverdue(_ h: Homework, _ today: Day) -> Bool { !h.completed && h.dueDate < today.untis }

    /**
     * Offene Hausübungen ab heute (nach Fälligkeit), danach erledigte der nächsten Tage. `overdue` (Einstellung des Widgets):
     * zuerst die überfälligen der letzten `homeworkOverdueDays` Tage.
     */
    static func homeworkView(_ hw: [Homework], _ today: Day, overdue: Bool = false) -> [Homework] {
        let t = today.untis
        let first = today.minus(homeworkOverdueDays).untis
        let order: (Homework, Homework) -> Bool = { a, b in a.dueDate != b.dueDate ? a.dueDate < b.dueDate : a.subject < b.subject }
        let late = overdue ? hw.filter { homeworkOverdue($0, today) && $0.dueDate >= first }.stableSorted(by: order) : []
        return late + hw.filter { !$0.completed && $0.dueDate >= t }.stableSorted(by: order) +
            hw.filter { $0.completed && $0.dueDate >= t }.stableSorted(by: order)
    }

    /** Orange: nicht erledigt und bis morgen fällig (auch überfällig). */
    static func homeworkDueSoon(_ h: Homework, _ today: Day) -> Bool { !h.completed && h.dueDate <= today.plus(1).untis }

    /** Farbe einer Hausübung in der Liste: überfällig rot, bis morgen fällig orange, sonst keine. */
    static func homeworkAccent(_ h: Homework, _ today: Day) -> Accent {
        homeworkOverdue(h, today) ? .red : homeworkDueSoon(h, today) ? .orange : .none
    }

    static func examsView(_ exams: [Exam], _ today: Day) -> [Exam] {
        let t = today.untis
        return exams.filter { $0.date >= t }.stableSorted { lexLess([$0.date, $0.start], [$1.date, $1.start]) }
    }

    /** Letzter Tag von „dieser Woche“ (Sonntag); am Samstag und Sonntag zählt schon die kommende Woche (`school_week_end`). */
    static func schoolWeekEnd(_ today: Day) -> Day {
        let wd = today.weekday - 1   // Montag = 0
        return today.plus(wd < 5 ? 6 - wd : 6 - wd + 7)
    }

    /** Der Freitag von „bis Freitag“: der dieser Woche, ab Samstag der der kommenden Woche (`school_friday`). */
    static func schoolFriday(_ today: Day) -> Day {
        let wd = today.weekday - 1
        return today.plus(wd < 5 ? 4 - wd : 4 - wd + 7)
    }

    /**
     * Tests in kleiner Größe (Sperrbildschirm, `exams_week`): der nächste Test (der erste von `examsView`) und die Zahl der Tests
     * dieser Woche, vom heutigen Tag bis Sonntag (`schoolWeekEnd`), der nächste mitgezählt. Es zählen Kalendertage.
     */
    static func examsWeek(_ exams: [Exam], _ today: Day) -> (next: Exam?, count: Int) {
        let view = examsView(exams, today)
        let end = schoolWeekEnd(today).untis
        return (view.first, view.filter { $0.date <= end }.count)
    }

    /**
     * Hausübungen in kleiner Größe (`homework_soon`): die noch offenen, die bis morgen fällig sind (wie `homeworkView`, mit den
     * überfälligen zuerst, wenn `overdue`), und die Zahl der offenen, die danach bis Freitag (`schoolFriday`) fällig werden.
     * Erledigte zählen nicht; ist Freitag schon morgen oder vorbei, ist die Zahl 0.
     */
    static func homeworkSoon(_ hw: [Homework], _ today: Day, overdue: Bool = false) -> (untilTomorrow: [Homework], untilFriday: Int) {
        let open = homeworkView(hw, today, overdue: overdue).filter { !$0.completed }
        let tomorrow = today.plus(1).untis, friday = schoolFriday(today).untis
        return (open.filter { $0.dueDate <= tomorrow }, open.filter { $0.dueDate > tomorrow && $0.dueDate <= friday }.count)
    }

    /** Einstellungen je Widget „Entschuldigte ausblenden“ und „Gelesene ausblenden“: nach so vielen Tagen, 0 = nie. */
    static let hideChoices = [3, 7, 14, 0]
    /** Vorgabe bei Abwesenheiten, auch wenn die Einstellung fehlt. */
    static let hideExcusedDays = 7
    /** Vorgabe bei Mitteilungen, auch wenn die Einstellung fehlt. */
    static let hideReadDays = 14

    /** Gespeicherter Wert einer Einstellung „… ausblenden“; fehlt er oder steht er nicht zur Wahl, gilt die Vorgabe. */
    static func hideDays(_ value: Int?, _ fallback: Int) -> Int {
        guard let v = value, hideChoices.contains(v) else { return fallback }
        return v
    }

    /**
     * Klassenbucheinträge (entries = true) oder Abwesenheiten/Verspätungen der letzten days Tage, neueste zuerst.
     * `hideExcused` (Einstellung des Widgets, 0 = nie): entschuldigte Abwesenheiten und Verspätungen, deren Datum vor
     * heute − hideExcused Tagen liegt, fallen weg. Offene, solche ohne Angabe und Klassenbucheinträge bleiben.
     */
    static func classregView(_ items: [ClassregItem], _ today: Day, days: Int = 30, entries: Bool = true,
                             hideExcused: Int = 0) -> [ClassregItem] {
        let t = today.minus(days).untis
        let old = hideExcused > 0 && !entries ? today.minus(hideExcused).untis : 0
        return items.filter { $0.date >= t && ($0.kind == "entry") == entries && !($0.excused == true && $0.date < old) }
            .stableSorted { lexLess([-$0.date, -$0.start], [-$1.date, -$1.start]) }
    }

    /**
     * Nachrichten des Tages zuerst, dann Mitteilungen neueste zuerst: ungelesene immer, gelesene der letzten days Tage.
     * `hideRead` (Einstellung des Widgets, 0 = nie): gelesene Mitteilungen, deren Datum vor heute − hideRead Tagen liegt,
     * fallen weg (WebUntis nennt kein Lesedatum). Ungelesene und Nachrichten des Tages bleiben.
     */
    static func messagesView(_ messages: [Message], _ today: Day, days: Int = 30, hideRead: Int = 0) -> [Message] {
        let t = today.minus(days).untis
        let old = hideRead > 0 ? today.minus(hideRead).untis : 0
        var seen = Set<String>()
        func key(_ m: Message) -> [Int] { [m.kind == "news" ? 0 : 1, -m.date, -m.time] }
        func shown(_ m: Message) -> Bool {
            (m.kind == "news" || m.unread || m.date >= t) && !(m.kind == "message" && !m.unread && m.date < old)
        }
        return messages.filter { shown($0) && seen.insert("\($0.kind)|\($0.id)").inserted }
            .stableSorted { lexLess(key($0), key($1)) }
    }

    /**
     * Das Wichtigste aller angegebenen Kinder in einer Liste:
     * Nachrichten des Tages und ungelesene Mitteilungen, Stundenplanänderungen heute (noch nicht
     * vorbei) bis +3 Tage, Tests bis +14 Tage, offene Hausübungen bis +3 Tage, Klassenbucheinträge
     * und Abwesenheiten der letzten 7 Tage. Sortierung: Heutiges/Kommendes nach (Datum, Priorität, Uhrzeit), Vergangenes danach.
     */
    static func overview(_ data: [ChildData], _ messages: [Message], _ now: DateTime, limit: Int = 12) -> [OverviewItem] {
        let today = now.day
        let t = today.untis
        let nowMin = now.minuteOfDay
        let multi = data.count > 1
        var out: [OverviewItem] = []
        for m in messages {
            if m.kind == "news" && (m.date == 0 || m.date == t) {
                out.append(OverviewItem(date: t, time: 0, prio: 0, kind: "news", title: m.subject, detail: cut(m.preview, 120)))
            } else if m.kind == "message" && m.unread {
                out.append(OverviewItem(date: t, time: 0, prio: 1, kind: "message", title: m.subject,
                                        detail: m.sender.isEmpty ? "" : Texte.uebersichtVonAbsender(m.sender)))
            }
        }
        for cd in data {
            let who = multi ? firstName(cd.child.name) : ""
            let horizon = today.plus(3).untis
            for l in merge(cd.lessons) {
                if l.date < t || l.date > horizon || !(l.cancelled || l.changed) { continue }
                if l.date == t && minutes(l.end) <= nowMin { continue }
                let per: String
                if !l.periodFrom.isEmpty {
                    per = (l.periodFrom == l.periodTo || l.periodTo.isEmpty) ? Texte.uebersichtStundeEine(l.periodFrom) : Texte.uebersichtStundeBereich(l.periodFrom, l.periodTo)
                } else {
                    per = hhmm(l.start)
                }
                var detail = lessonTag(l)
                if l.teacherChanged && !l.teacherOrg.isEmpty {
                    detail += " " + Texte.uebersichtVertretungStatt(l.teacherLong.ifEmpty(l.teacher), l.teacherOrg)
                } else if l.roomChanged && !l.room.isEmpty {
                    detail += (!l.roomOrg.isEmpty && l.roomOrg != l.room) ? " " + Texte.uebersichtRaumStatt(l.room, l.roomOrg) : " " + Texte.uebersichtRaum(l.room)
                }
                out.append(OverviewItem(date: l.date, time: l.start, prio: l.cancelled ? 2 : 3, kind: l.cancelled ? "cancel" : "change",
                                        title: "\(dayLabel(l.date, today)) \(per) \(l.subjectLong.ifEmpty(l.subject))",
                                        detail: detail, child: who))
            }
            let examHorizon = today.plus(14).untis
            for e in examsView(cd.exams, today) {
                if e.date > examHorizon { break }
                out.append(OverviewItem(date: e.date, time: e.start, prio: 2, kind: "exam",
                                        title: "\(e.kind.ifEmpty(Texte.uebersichtTestVorgabe)) \(e.subject)".trimmed,
                                        detail: dayLabel(e.date, today) + (e.start != 0 ? ", \(hhmm(e.start))" : "") +
                                            (e.text.isEmpty ? "" : " · \(e.text)"),
                                        child: who))
            }
            let hwHorizon = today.plus(3).untis
            for h in cd.homework {
                if h.completed || h.dueDate < t || h.dueDate > hwHorizon { continue }
                out.append(OverviewItem(date: h.dueDate, time: 0, prio: 3, kind: "homework", title: Texte.uebersichtHausuebungTitel(h.subject).trimmed,
                                        detail: Texte.uebersichtHausuebungDetail(dayLabel(h.dueDate, today), h.text), child: who))
            }
            let since = today.minus(7).untis
            for c in cd.classreg where c.date >= since {
                let title: String
                switch c.kind {
                case "absence": title = Texte.abwesenheitAbwesend
                case "late": title = Texte.uebersichtVerspaetet
                default: title = Texte.uebersichtKlassenbucheintrag
                }
                var detail = Texte.uebersichtEintragDetail(dayLabel(c.date, today), c.title)
                    + (c.subject.isEmpty ? "" : " " + Texte.uebersichtFachKlammer(c.subject))
                if c.kind != "entry" && !c.status.isEmpty { detail += " " + Texte.uebersichtStatus(c.status) }
                out.append(OverviewItem(date: c.date, time: c.start, prio: 4, kind: c.kind == "entry" ? "entry" : "absence",
                                        title: title, detail: detail, child: who))
            }
        }
        // Zukünftiges/Heutiges nach Datum aufsteigend, Vergangenes (Klassenbucheinträge, Abwesenheiten) danach, neueste zuerst
        let sorted = out.stableSorted { a, b in
            func key(_ x: OverviewItem) -> [Int] { [x.date >= t ? 0 : 1, x.date >= t ? x.date : -x.date, x.prio, x.time] }
            return lexLess(key(a), key(b))
        }
        return Array(sorted.prefix(limit))
    }

    /** Erstes Wort eines Namens ("Mia Muster" → "Mia"). */
    static func firstName(_ name: String) -> String {
        name.trimmed.split(whereSeparator: { $0.isWhitespace }).first.map(String.init) ?? ""
    }
}

extension Array where Element: Identifiable {
    /**
     * Zugang mit gleicher id ersetzen oder anhängen – erst wenn der Schlüsselspeicher das Passwort
     * angenommen hat; wirft er, bleibt die Liste unverändert (SI-2). Hier, weil ios/Shared kein
     * Testziel hat.
     */
    mutating func put(_ element: Element, afterStoring storeSecret: () throws -> Void) rethrows {
        try storeSecret()
        if let i = firstIndex(where: { $0.id == element.id }) { self[i] = element } else { append(element) }
    }
}
