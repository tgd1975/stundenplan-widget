import Foundation

/*
 * Kalenderdatum und Ortszeit ohne Zeitzone – entspricht LocalDate/LocalDateTime im Android-Kern.
 * Reine Arithmetik (proleptischer gregorianischer Kalender), damit Regeln und Tests nicht von
 * Calendar/TimeZone abhängen. Nur DateTime.now/DateTime(date:) lesen die Systemzeit.
 */

func floorDiv(_ a: Int, _ b: Int) -> Int {
    let q = a / b
    return (a % b != 0 && ((a < 0) != (b < 0))) ? q - 1 : q
}

func floorMod(_ a: Int, _ b: Int) -> Int { a - floorDiv(a, b) * b }

struct Day: Hashable, Comparable, Codable, CustomStringConvertible {
    let year: Int
    let month: Int
    let day: Int

    init(_ year: Int, _ month: Int, _ day: Int) {
        self.year = year
        self.month = month
        self.day = day
    }

    /** yyyymmdd → Datum (ohne Prüfung). */
    init(untis i: Int) { self.init(i / 10000, i / 100 % 100, i % 100) }

    /** Tage seit 1970-01-01 (H. Hinnant, days_from_civil). */
    init(epochDay: Int) {
        let z = epochDay + 719468
        let era = floorDiv(z, 146097)
        let doe = z - era * 146097
        let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
        let doy = doe - (365 * yoe + yoe / 4 - yoe / 100)
        let mp = (5 * doy + 2) / 153
        let d = doy - (153 * mp + 2) / 5 + 1
        let m = mp < 10 ? mp + 3 : mp - 9
        self.init(yoe + era * 400 + (m <= 2 ? 1 : 0), m, d)
    }

    var epochDay: Int {
        let y = month <= 2 ? year - 1 : year
        let era = floorDiv(y, 400)
        let yoe = y - era * 400
        let doy = (153 * (month + (month > 2 ? -3 : 9)) + 2) / 5 + day - 1
        let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy
        return era * 146097 + doe - 719468
    }

    /** yyyymmdd */
    var untis: Int { year * 10000 + month * 100 + day }

    /** ISO: 1 = Montag … 7 = Sonntag. */
    var weekday: Int { floorMod(epochDay + 3, 7) + 1 }

    func plus(_ days: Int) -> Day { Day(epochDay: epochDay + days) }
    func minus(_ days: Int) -> Day { plus(-days) }

    /** Tage von self bis other (other − self). */
    func days(to other: Day) -> Int { other.epochDay - epochDay }

    func at(_ hour: Int, _ minute: Int) -> DateTime { DateTime(self, hour, minute) }
    var startOfDay: DateTime { DateTime(self, 0, 0) }

    static func isLeap(_ y: Int) -> Bool { y % 4 == 0 && (y % 100 != 0 || y % 400 == 0) }

    static func daysIn(_ y: Int, _ m: Int) -> Int {
        switch m {
        case 2: return isLeap(y) ? 29 : 28
        case 4, 6, 9, 11: return 30
        default: return 31
        }
    }

    static func isValid(_ y: Int, _ m: Int, _ d: Int) -> Bool { (1...12).contains(m) && d >= 1 && d <= daysIn(y, m) }

    /** "2026-12-07" */
    static func parse(_ s: String) -> Day? {
        let p = s.split(separator: "-").compactMap { Int($0) }
        guard p.count == 3, isValid(p[0], p[1], p[2]) else { return nil }
        return Day(p[0], p[1], p[2])
    }

    var description: String { String(format: "%04d-%02d-%02d", year, month, day) }

    static func < (a: Day, b: Day) -> Bool { a.untis < b.untis }
}

struct DateTime: Hashable, Comparable, CustomStringConvertible {
    let day: Day
    let hour: Int
    let minute: Int
    let second: Int

    init(_ day: Day, _ hour: Int, _ minute: Int, _ second: Int = 0) {
        self.day = day
        self.hour = hour
        self.minute = minute
        self.second = second
    }

    init(_ y: Int, _ m: Int, _ d: Int, _ hour: Int, _ minute: Int) { self.init(Day(y, m, d), hour, minute) }

    /** Ortszeit eines Zeitpunkts (Systemzeitzone). */
    init(date: Date, calendar: Calendar = .current) {
        let c = calendar.dateComponents([.year, .month, .day, .hour, .minute, .second], from: date)
        self.init(Day(c.year ?? 1970, c.month ?? 1, c.day ?? 1), c.hour ?? 0, c.minute ?? 0, c.second ?? 0)
    }

    init(millis: Int64) { self.init(date: Date(timeIntervalSince1970: Double(millis) / 1000)) }

    static var now: DateTime { DateTime(date: Date()) }

    /** Zeitpunkt in der Systemzeitzone. */
    func date(calendar: Calendar = .current) -> Date {
        var c = DateComponents()
        c.year = day.year; c.month = day.month; c.day = day.day
        c.hour = hour; c.minute = minute; c.second = second
        return calendar.date(from: c) ?? Date()
    }

    var minuteOfDay: Int { hour * 60 + minute }

    private var key: Int { (day.epochDay * 86400) + hour * 3600 + minute * 60 + second }

    static func < (a: DateTime, b: DateTime) -> Bool { a.key < b.key }

    var description: String { "\(day)T" + String(format: "%02d:%02d", hour, minute) }

    /** "2026-12-07T08:00" bzw. "2026-12-07 08:00" (für Tests). */
    static func parse(_ s: String) -> DateTime? {
        let parts = s.replacingOccurrences(of: " ", with: "T").split(separator: "T")
        guard parts.count == 2, let d = Day.parse(String(parts[0])) else { return nil }
        let t = parts[1].split(separator: ":").compactMap { Int($0) }
        guard t.count >= 2 else { return nil }
        return DateTime(d, t[0], t[1])
    }
}
