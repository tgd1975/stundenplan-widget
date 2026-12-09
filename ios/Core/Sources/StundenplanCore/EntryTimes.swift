import Foundation

/** Zu welchen Zeitpunkten sich ein Widget neu zeichnet (iPhone: Einträge einer Timeline). */
enum EntryTimes {
    /**
     * Ab jetzt bis zum Ende des Zeitraums: zu jedem Stundenwechsel und um Mitternacht, höchstens
     * `limit` Zeitpunkte. Der erste ist `now`.
     */
    static func times(lessons: [Lesson], from now: Date, hours: Double = 26, limit: Int = 48) -> [Date] {
        var times = [now]
        var t = DateTime(date: now)
        let horizon = now.addingTimeInterval(hours * 3600)
        while times.count < limit {
            let next = Rules.nextChange(lessons, t)
            let d = next.date()
            if d > horizon || d <= times.last! { break }
            times.append(d)
            t = next
        }
        return times
    }
}
