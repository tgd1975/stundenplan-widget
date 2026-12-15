#if !os(macOS)
import Foundation

/*
 * Der Sperrbildschirm am iPhone (GU-9, SB-5 in konzepte/offen/sperrbildschirm.md): Rechteck (accessoryRectangular), Kreis
 * (accessoryCircular) und Zeile über der Uhr (accessoryInline) für „Nächste Stunde“, Stundenplan, Tests und Hausübungen. Hier steht, was
 * in den Formen steht; die Views (ios/Shared/LockViews.swift) setzen es nur um. Das System färbt die Formen einfarbig – deshalb tragen
 * Änderungen ein Zeichen und ein Wort statt einer Farbe (⇄ Änderung, ✗ Entfall), und es gibt keine Farbe.
 *
 * Nur das, was jeder sehen darf, der das Gerät in die Hand nimmt (SBE-5): Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht und
 * Sammel kommen nie hierher. Der Vorname steht nur bei mehreren Kindern (SBE-6). Die Regeln „diese Woche“, „bis morgen“ und „bis
 * Freitag“ sind `Rules.examsWeek` und `Rules.homeworkSoon` (docs/DESIGN.md, gemeinsam/faelle/regeln.json).
 */

/** Eine Zeile des Rechtecks. `bold`: Überschrift, `note`: Stand oder Fehler – fällt bei zu wenig Platz als Erstes weg. */
struct LockLine: Equatable {
    var text: String
    var bold = false
    var note = false
}

/** Der Kreis: oben ein Wort, in der Mitte das Große (Zahl oder Fach), unten ein Wort. */
struct LockCircle: Equatable {
    var top = ""
    var middle = ""
    var bottom = ""
}

struct LockCard: Equatable {
    /** Vorname des Kindes, nur wenn es mehrere gibt (SBE-6); sonst leer. */
    var name = ""
    var lines: [LockLine] = []
    var circle = LockCircle()
    /** Die Zeile über der Uhr (nur „Nächste Stunde“). */
    var inline = ""
}

enum Lock {
    /** Welche Arten es am Sperrbildschirm gibt (SBE-5). */
    static let kinds: [WidgetKind] = [.next, .timetable, .exams, .homework]

    /** Das Wort für den Tag einer Stunde, wenn es nicht heute ist: „morgen“ oder das Kürzel des Wochentags („Mo“). */
    static func dayWord(_ date: Int, _ today: Day) -> String {
        Rules.dayLabel(date, today).split(separator: " ").first.map(String.init) ?? ""
    }

    /** „Englisch · 112 ⇄“ – Fach, Raum und bei einer Änderung ihr Zeichen; bei Entfall „✗ Englisch · Entfall“ (Zeichen und Wort, Grundsatz 3). */
    static func lessonText(_ r: NextRow) -> String {
        if r.strike { return "\(r.sign) \(r.subject) · \(r.change)" }
        return [[r.subject, r.room].filter { !$0.isEmpty }.joined(separator: " · "), r.sign].filter { !$0.isEmpty }.joined(separator: " ")
    }

    /** Eine Stunde im Stundenplan: „3 Englisch · 112 ⇄“ (`withRoom`) oder kurz „4 ✗ Physik“. */
    private static func planText(_ l: Lesson, _ shortNames: Bool, withRoom: Bool) -> String {
        let nr = NextLesson.period(l)
        let subject = Rules.lessonSubject(l, shortNames: shortNames)
        var parts: [String] = nr.isEmpty ? [] : [nr]
        if l.cancelled {
            parts += [Texte.symbolEntfall, subject]
        } else {
            let room = l.room.ifEmpty(l.roomLong)
            let change = l.changed ? Texte.symbolAenderung : ""
            parts += [(withRoom && !room.isEmpty ? "\(subject) · \(room)" : subject), change].filter { !$0.isEmpty }
        }
        return parts.joined(separator: " ")
    }

    static func card(_ kind: WidgetKind, _ accounts: [AccountView], _ aliases: [String: String], _ display: Display,
                     _ spec: WidgetSpec, _ now: DateTime) -> LockCard {
        let screen = Present.screen(kind, accounts, aliases, display, spec, now)
        let title = kind.title
        let all = Present.allKids(accounts, aliases)
        let kids = Present.selectKids(all, spec.kid)
        // Hinweiszeilen: der Stand nur ab dem Vortag, ein Fehler nur als kurzer Satz ohne Einzelheiten (Namen, Server)
        var notes: [LockLine] = []
        let relevant = (kids.isEmpty || spec.isAll) ? accounts : accounts.filter { a in kids.contains { $0.accountId == a.id } }
        let stand = Present.standInfo(relevant, now, false)
        if stand.old { notes.append(LockLine(text: stand.text, note: true)) }
        if !screen.error.isEmpty { notes.append(LockLine(text: Texte.sperrFehler, note: true)) }
        guard !kids.isEmpty else {   // nicht eingerichtet, noch keine Daten, Kind nicht gefunden
            return LockCard(lines: [LockLine(text: title, bold: true), LockLine(text: screen.empty)] + notes,
                            circle: LockCircle(middle: "–"), inline: title)
        }
        let kid = kids[floorMod(spec.index, kids.count)]
        var card: LockCard
        switch kind {
        case .next: card = next(kid, display, now, title: title)
        case .timetable: card = timetable(kid, display, now, title: title)
        case .exams: card = exams(kid, now, title: title)
        case .homework: card = homework(kid, now, overdue: spec.overdue, title: title)
        default: card = LockCard(lines: [LockLine(text: title, bold: true)], circle: LockCircle(middle: "–"), inline: title)
        }
        card.name = all.count > 1 ? kid.firstName : ""
        card.lines += notes
        return card
    }

    // ------------------------------------------------------------------ Nächste Stunde

    private static func next(_ kid: Kid, _ display: Display, _ now: DateTime, title: String) -> LockCard {
        let today = now.day
        // ohne eine einzige Stunde und mit Fehler wüssten wir „keine Stunden in den nächsten zwei Wochen“ nicht
        if kid.data.lessons.isEmpty && !(kid.data.errors["timetable"] ?? "").isEmpty {
            return LockCard(lines: [LockLine(text: title, bold: true)], circle: LockCircle(middle: "–"), inline: title)
        }
        let v = NextLesson.view(kid.data.lessons, now, shortNames: display.shortNames)
        let rows = v.rows
        var lines: [LockLine] = []
        func text(_ r: NextRow) -> String {   // eine Stunde an einem anderen Tag: mit dem Tag davor
            r.date == today.untis ? lessonText(r) : "\(r.when) \(lessonText(r))"
        }
        switch v.state {
        case .now:
            let cur = rows[0]
            let until = Rules.hhmm(cur.end)
            lines = [LockLine(text: "\(Texte.naechsteJetzt) \(lessonText(cur))", bold: true),
                     LockLine(text: rows.count > 1 ? Texte.sperrBisDann(until) : Texte.naechsteBis(until)),
                     LockLine(text: rows.count > 1 ? text(rows[1]) : Texte.naechsteSchluss, bold: true)]
        case .pause:
            lines = [LockLine(text: "\(Texte.naechstePause) \(rows[0].when)", bold: true), LockLine(text: Texte.sperrDann)]
            if rows.count > 1 { lines.append(LockLine(text: text(rows[1]), bold: true)) }
        case .before:
            lines = [LockLine(text: rows[0].when.ifEmpty(Texte.naechsteDann), bold: true), LockLine(text: lessonText(rows[0]), bold: true)]
            if rows.count > 1 { lines.append(LockLine(text: "\(Texte.naechsteDanach) \(lessonText(rows[1]))")) }
        case .after, .none:
            lines = [LockLine(text: v.head, bold: true)]
            if let first = rows.first { lines += [LockLine(text: first.when), LockLine(text: lessonText(first), bold: true)] }
        }

        // Kreis und Zeile über der Uhr: die nächste Stunde, mit dem Kürzel des Fachs
        let short = NextLesson.view(kid.data.lessons, now, shortNames: true).rows.first { $0.key == "next" }
        guard let n = short else {
            return LockCard(lines: lines, circle: LockCircle(middle: "–"), inline: Texte.sperrKeineStunden)
        }
        let room = n.strike ? n.sign : [n.room, n.sign].filter { !$0.isEmpty }.joined(separator: " ")
        let circle = LockCircle(top: n.date == today.untis ? Texte.naechsteDann : dayWord(n.date, today), middle: n.subject, bottom: room)
        let at = n.date == today.untis ? Rules.hhmm(n.start) : Texte.naechsteTagBeginn(dayWord(n.date, today), Rules.hhmm(n.start))
        let inline = n.strike ? "\(n.sign) \(n.subject) \(at)"
            : [["\(n.subject) \(at)", n.room].filter { !$0.isEmpty }.joined(separator: " · "), n.sign].filter { !$0.isEmpty }.joined(separator: " ")
        return LockCard(lines: lines, circle: circle, inline: inline)
    }

    // ------------------------------------------------------------------ Stundenplan

    private static func timetable(_ kid: Kid, _ display: Display, _ now: DateTime, title: String) -> LockCard {
        if kid.data.lessons.isEmpty && !(kid.data.errors["timetable"] ?? "").isEmpty {
            return LockCard(lines: [LockLine(text: title, bold: true)])
        }
        guard let view = Rules.pickDay(kid.data.lessons, now) else {
            return LockCard(lines: [LockLine(text: title, bold: true), LockLine(text: Texte.leerStundenplan)])
        }
        // heute ab der Stunde, die läuft oder noch kommt; an einem anderen Tag der ganze Tag
        let nowMin = now.minuteOfDay
        let rest = view.isToday ? view.lessons.filter { Rules.minutes($0.end) > nowMin } : view.lessons
        guard let first = rest.first else {
            return LockCard(lines: [LockLine(text: title, bold: true), LockLine(text: Texte.leerStundenplan)])
        }
        // die Überschrift nennt nur die erste Stunde („ab 1.“, auch bei einer Doppelstunde 1–2), der Tag klein: „morgen“ oder der Wochentag
        let nr = first.periodFrom
        let tag = now.day.days(to: view.date) == 1 ? Texte.relativMorgen : view.title
        let head: String
        if nr.isEmpty { head = view.isToday ? title : "\(title) \(tag)" }
        else { head = view.isToday ? Texte.sperrStundenplanAb(nr) : Texte.sperrStundenplanTagAb(tag, nr) }
        var lines = [LockLine(text: head, bold: true), LockLine(text: planText(first, display.shortNames, withRoom: true))]
        let more = rest.dropFirst().prefix(2).map { planText($0, display.shortNames, withRoom: false) }
        if !more.isEmpty { lines.append(LockLine(text: more.joined(separator: " · "))) }
        return LockCard(lines: lines)
    }

    // ------------------------------------------------------------------ Tests und Hausübungen

    private static func exams(_ kid: Kid, _ now: DateTime, title: String) -> LockCard {
        let today = now.day
        let week = Rules.examsWeek(kid.data.exams, today)
        let circle = LockCircle(top: title, middle: String(week.count), bottom: Texte.sperrKreisWoche)
        guard let e = week.next else {
            return LockCard(lines: [LockLine(text: title, bold: true), LockLine(text: Texte.leerTests)], circle: circle)
        }
        var lines = [LockLine(text: Texte.sperrTestTag(Rules.dayLabel(e.date, today)), bold: true),
                     LockLine(text: [e.subject, e.kind].filter { !$0.isEmpty }.joined(separator: " · "))]
        if week.count > 0 { lines.append(LockLine(text: Texte.testsDieseWoche(week.count))) }
        return LockCard(lines: lines, circle: circle)
    }

    private static func homework(_ kid: Kid, _ now: DateTime, overdue: Bool, title: String) -> LockCard {
        let soon = Rules.homeworkSoon(kid.data.homework, now.day, overdue: overdue)
        let circle = LockCircle(top: Texte.sperrKreisHausuebungen, middle: String(soon.untilTomorrow.count), bottom: Texte.relativMorgen)
        // eine Angabe je Hausübung, wie sie der Kreis zählt (zwei im selben Fach: zweimal das Fach); „+ N weitere“ zählt ebenso
        let list = soon.untilTomorrow
        var what = Texte.hausuebungenNichtsBisMorgen
        if !list.isEmpty {
            what = list.prefix(3).map(\.subject).joined(separator: ", ")
            if list.count > 3 { what += " " + Texte.weitereN(list.count - 3) }
        }
        var lines = [LockLine(text: Texte.sperrHausuebungenBisMorgen, bold: true), LockLine(text: what)]
        // Überfälliges trägt ohne Farbe ein Wort (Grundsatz 3)
        let late = list.filter { Rules.homeworkOverdue($0, now.day) }.count
        if late > 0 { lines.append(LockLine(text: Texte.sperrUeberfaellig(late))) }
        if soon.untilFriday > 0 { lines.append(LockLine(text: Texte.hausuebungenBisFreitag(soon.untilFriday))) }
        return LockCard(lines: lines, circle: circle)
    }
}
#endif
