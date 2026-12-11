import Foundation

/** Zu welchen Zeitpunkten sich ein Widget neu zeichnet (iPhone: Einträge einer Timeline). */
enum EntryTimes {
    /**
     * Ab jetzt bis zum Ende des Zeitraums: zu jedem Stundenwechsel und um Mitternacht, höchstens
     * `limit` Zeitpunkte. Der erste ist `now`.
     */
    static func times(lessons: [Lesson], from now: Date, hours: Double = 26, limit: Int = 48) -> [Date] {
        times(from: now, hours: hours, limit: limit) { Rules.nextChange(lessons, $0) }
    }

    /**
     * „Nächste Stunde“: ein Eintrag je Wechsel der Anzeige (`NextLesson.change`), über die Stunden aller Kinder, die das Widget zeigen
     * kann (beim Wechseln mit ◀ ▶ zeigt es jedes davon). Der Wechsel braucht keinen Abruf (Grundsatz 2 des Konzepts).
     */
    static func nextLessonTimes(kids lessons: [[Lesson]], from now: Date, hours: Double = 26, limit: Int = 48) -> [Date] {
        times(from: now, hours: hours, limit: limit) { t in
            lessons.map { NextLesson.change($0, t) }.min() ?? t.day.plus(1).startOfDay
        }
    }

    private static func times(from now: Date, hours: Double, limit: Int, change: (DateTime) -> DateTime) -> [Date] {
        var times = [now]
        var t = DateTime(date: now)
        let horizon = now.addingTimeInterval(hours * 3600)
        while times.count < limit {
            let next = change(t)
            let d = next.date()
            if d > horizon || d <= times.last! { break }
            times.append(d)
            t = next
        }
        return times
    }
}
