import Foundation

/**
 * Das Widget „Nächste Stunde“ (next_lesson und next_change in linux/untis.py, Regeln in docs/DESIGN.md, Abschnitt „Nächste Stunde“):
 * Jetzt, Pause, Dann und Danach aus den Stunden und der Uhrzeit – ohne neuen Abruf. Alle Plattformen bestehen dieselben Fälle
 * (`next_lesson` und `next_change` in gemeinsam/faelle/regeln.json).
 */

/** Eine Zeile des Widgets. key: now (Jetzt), pause, next (Dann), after (Danach); label ist ihr Text. */
struct NextRow: Equatable {
    var key: String
    var label = ""
    var subject = ""         // leer bei der Pause
    var teacher = ""
    var room = ""
    var roomAccent: Accent = .none   // orange bei geändertem Raum, außer bei Entfall
    var strike = false       // Entfall: Fach durchgestrichen und rot
    var sign = ""            // ✗ bei Entfall, ⇄ bei einer Änderung – immer mit dem Wort in `change` (Grundsatz 3)
    var change = ""          // „Entfall“, „Raum 112 statt 105“, „Vertretung statt MUE“, „Änderung“ (mehrere mit „, “)
    var when = ""            // „2. Stunde, bis 09:35“, „bis 09:50“, „1. Stunde 07:50“, „morgen 07:50“ – oder ""
    var date = 0             // yyyymmdd der Stunde (bei der Pause: heute)
    var start = 0            // hmm: Beginn der Stunde, bei der Pause der Beginn der nächsten Stunde
    var end = 0              // hmm: Ende der Stunde, bei der Pause 0
}

enum NextState: String, Equatable {
    case before   // vor der Schule
    case now      // in einer Stunde
    case pause
    case after    // nach der letzten Stunde
    case none     // kein Unterricht heute
}

/** Was „Nächste Stunde“ zeigt. head: Überschrift bei after und none, sonst "". stand: „Stand 09:12“ (leer ohne Abruf). */
struct NextView: Equatable {
    var state: NextState
    var head = ""
    var rows: [NextRow] = []
    var stand = ""
    var standOld = false     // ab dem Vortag: die kleinen Formen zeigen den Stand nur dann
}

enum NextLesson {
    private static func period(_ l: Lesson) -> String {
        if l.periodFrom.isEmpty { return "" }
        return l.periodTo.isEmpty || l.periodTo == l.periodFrom ? l.periodFrom : Texte.vonBis(l.periodFrom, l.periodTo)
    }

    /** (Zeichen, Wort) einer Stunde: Entfall, sonst die Änderungen (Raum, Lehrkraft, sonst „Änderung“); ohne: ("", ""). */
    static func change(of l: Lesson) -> (sign: String, text: String) {
        if l.cancelled { return (Texte.symbolEntfall, Texte.tagEntfall) }
        var parts: [String] = []
        let room = l.room.ifEmpty(l.roomLong)
        if l.roomChanged {
            parts.append(!l.roomOrg.isEmpty && l.roomOrg != room && !room.isEmpty
                         ? Texte.naechsteRaumStatt(room, l.roomOrg) : Texte.tagRaumaenderung)
        }
        if l.teacherChanged {
            parts.append(l.teacherOrg.isEmpty ? Texte.tagVertretung : Texte.naechsteVertretungStatt(l.teacherOrg))
        }
        if parts.isEmpty && l.irregular { parts.append(Texte.tagAenderung) }
        return parts.isEmpty ? ("", "") : (Texte.symbolAenderung, parts.joined(separator: ", "))
    }

    /**
     * Jetzt, Pause, Dann und Danach. Nur Tage mit mindestens einer stattfindenden Stunde zählen als Schultag; der heutige endet mit
     * der letzten stattfindenden Stunde (wie `pickDay`). Dann ist die nächste Stunde in der Zeit, auch wenn sie entfällt; Danach die
     * folgende desselben Tages – entfällt Dann, die nächste, die stattfindet. `fetched`: Zeitpunkt des letzten Abrufs.
     */
    static func view(_ lessons: [Lesson], _ now: DateTime, shortNames: Bool = false, fetched: DateTime? = nil) -> NextView {
        let today = now.day.untis
        let nowMin = now.minuteOfDay
        var byDate: [Int: [Lesson]] = [:]
        for l in Rules.merge(lessons.filter { $0.date >= today }) { byDate[l.date, default: []].append(l) }
        let days = byDate.keys.sorted().filter { d in byDate[d]!.contains { !$0.cancelled } }
        let todayLessons = days.contains(today) ? byDate[today] ?? [] : []
        let active = todayLessons.filter { !$0.cancelled }
        let over = !active.isEmpty && nowMin >= active.map { Rules.minutes($0.end) }.max()!
        var ahead: [Lesson] = []   // was noch nicht begonnen hat, in der Zeit
        for d in days {
            if d == today && over { continue }
            ahead += byDate[d]!.filter { d > today || Rules.minutes($0.start) > nowMin }
        }
        let (stand, old) = Rules.standText(fetched, now)

        func row(_ key: String, _ label: String, _ l: Lesson, _ when: String = "") -> NextRow {
            let (sign, text) = change(of: l)
            let teacher = shortNames ? l.teacher.ifEmpty(l.teacherLong) : l.teacherLong.ifEmpty(l.teacher)
            return NextRow(key: key, label: label, subject: Rules.lessonSubject(l, shortNames: shortNames), teacher: teacher,
                           room: l.room.ifEmpty(l.roomLong), roomAccent: l.roomChanged && !l.cancelled ? .orange : .none,
                           strike: l.cancelled, sign: sign, change: text, when: when, date: l.date, start: l.start, end: l.end)
        }

        /** Wann eine kommende Stunde beginnt, wo das nicht aus dem Zusammenhang folgt: an einem anderen Tag und vor der Schule. */
        func whenAhead(_ l: Lesson, _ before: Bool) -> String {
            let nr = period(l)
            if l.date != today { return Texte.naechsteTagBeginn(Rules.dayLabel(l.date, now.day), Rules.hhmm(l.start)) }
            if before { return nr.isEmpty ? Rules.hhmm(l.start) : Texte.naechsteStundeBeginn(nr, Rules.hhmm(l.start)) }
            return ""
        }

        func following(_ before: Bool = false) -> [NextRow] {
            guard let first = ahead.first else { return [] }
            var out = [row("next", Texte.naechsteDann, first, whenAhead(first, before))]
            let rest = ahead.dropFirst().filter { $0.date == first.date }
            let second = first.cancelled ? rest.first { !$0.cancelled } : rest.first
            if let s = second { out.append(row("after", Texte.naechsteDanach, s, whenAhead(s, before))) }
            return out
        }

        if todayLessons.isEmpty || over {
            if !todayLessons.isEmpty {   // heute war Schule, nun ist sie aus
                return NextView(state: .after, head: Texte.naechsteSchluss, rows: following(), stand: stand, standOld: old)
            }
            if let first = ahead.first {
                return NextView(state: .none, head: Texte.naechsteKeineStundenBis(Rules.dayLabel(first.date, now.day)),
                                rows: following(), stand: stand, standOld: old)
            }
            return NextView(state: .none, head: Texte.leerStundenplan, rows: [], stand: stand, standOld: old)
        }
        if let current = active.first(where: { Rules.minutes($0.start) <= nowMin && nowMin < Rules.minutes($0.end) }) {
            let nr = period(current)
            let until = Rules.hhmm(current.end)
            let when = nr.isEmpty ? Texte.naechsteBis(until) : Texte.naechsteStundeBis(nr, until)
            return NextView(state: .now, rows: [row("now", Texte.naechsteJetzt, current, when)] + following(), stand: stand, standOld: old)
        }
        if nowMin < active.map({ Rules.minutes($0.start) }).min()! {
            return NextView(state: .before, rows: following(true), stand: stand, standOld: old)
        }
        // heute läuft noch eine, sonst wäre der Tag aus
        guard let resume = ahead.first(where: { !$0.cancelled }) else {
            return NextView(state: .after, head: Texte.naechsteSchluss, rows: following(), stand: stand, standOld: old)
        }
        let pause = NextRow(key: "pause", label: Texte.naechstePause, when: Texte.naechsteBis(Rules.hhmm(resume.start)),
                            date: today, start: resume.start)
        return NextView(state: .pause, rows: [pause] + following(), stand: stand, standOld: old)
    }

    /**
     * Wann sich `view` das nächste Mal ändert, ohne neue Daten (Einträge der Timeline): der erste Beginn oder das Ende einer Stunde
     * von heute, nach dem die Zeilen anders sind, sonst Mitternacht („heute“, „morgen“ und „Stand gestern“ wechseln dann). Ein Wechsel
     * gilt ab der vollen Minute, Sekunden zählen nicht.
     */
    static func change(_ lessons: [Lesson], _ now: DateTime) -> DateTime {
        let today = now.day
        let midnight = today.plus(1).startOfDay
        let minute = DateTime(today, now.hour, now.minute)
        let base = view(lessons, now)
        var marks = Set<Int>()
        for l in lessons where l.date == today.untis {
            for hmm in [l.start, l.end] where (0...23).contains(hmm / 100) && (0...59).contains(hmm % 100) { marks.insert(hmm) }
        }
        for hmm in marks.sorted() {
            let at = today.at(hmm / 100, hmm % 100)
            if at > minute && at < midnight {
                let v = view(lessons, at)
                if v.state != base.state || v.head != base.head || v.rows != base.rows { return at }
            }
        }
        return midnight
    }
}
