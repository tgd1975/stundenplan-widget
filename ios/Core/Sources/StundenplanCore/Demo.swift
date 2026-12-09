import Foundation

/**
 * Beispieldaten (fiktiv, SI-7): Widget-Galerie und Vorschau auf dem iPhone, solange kein Zugang eingerichtet ist,
 * und `--demo` und `--bildschirmfotos` am Mac. Eine Quelle für beide.
 */
enum Demo {
    /** Fiktive Version der Schule (gemeinsam/fiktiv.json, `webuntis_version`), damit das Bild des Verbindungstests zur Anleitung passt. */
    static let version = "2027.5.4"

    private static let grid = [("1", 800, 845), ("2", 845, 930), ("3", 950, 1035), ("4", 1035, 1120),
                               ("5", 1140, 1225), ("6", 1225, 1310), ("7", 1400, 1445), ("8", 1445, 1530)]

    private struct Slot {
        let from: Int, to: Int, subject: String, long: String, teacher: String, room: String
        var code = ""
        var roomOrg = ""
        var teacherOrg = ""
        var info = ""
    }

    private static func lessons(_ plan: [[Slot]], _ today: Day, _ classId: Int, _ className: String) -> [Lesson] {
        var out: [Lesson] = []
        for off in 0...13 {
            let d = today.plus(off)
            if d.weekday > 5 { continue }
            for s in plan[(d.weekday - 1) % plan.count] {
                for p in s.from...s.to {
                    let g = grid[p]
                    out.append(Lesson(date: d.untis, start: g.1, end: g.2, subject: s.subject, subjectLong: s.long,
                                      teacher: s.teacher, teacherLong: s.teacher, teacherOrg: off == 0 ? s.teacherOrg : "",
                                      teacherChanged: off == 0 && !s.teacherOrg.isEmpty,
                                      room: s.room, roomLong: s.room, roomOrg: off == 0 ? s.roomOrg : "",
                                      roomChanged: off == 0 && !s.roomOrg.isEmpty, code: off == 0 ? s.code : "",
                                      info: off == 0 ? s.info : "", periodFrom: g.0, periodTo: g.0,
                                      classId: classId, className: className))
                }
            }
        }
        return out
    }

    static func accounts(_ now: DateTime = .now) -> [AccountView] {
        let t = now.day
        let max: [[Slot]] = [
            [Slot(from: 0, to: 1, subject: "M", long: "Mathematik", teacher: "Müller", room: "101"),
             Slot(from: 2, to: 2, subject: "D", long: "Deutsch", teacher: "Schmidt", room: "101", code: "cancelled", info: "Entfall wegen Fortbildung"),
             Slot(from: 3, to: 3, subject: "E", long: "Englisch", teacher: "Weber", room: "203", code: "irregular", roomOrg: "101"),
             Slot(from: 4, to: 5, subject: "BIO", long: "Biologie", teacher: "Becker", room: "BIO1"),
             Slot(from: 6, to: 7, subject: "SP", long: "Sport", teacher: "Hoffmann", room: "TH")],
            [Slot(from: 0, to: 0, subject: "GE", long: "Geschichte", teacher: "Schmidt", room: "105"),
             Slot(from: 1, to: 2, subject: "PH", long: "Physik", teacher: "Becker", room: "PH2", code: "irregular", teacherOrg: "Weber"),
             Slot(from: 3, to: 4, subject: "KU", long: "Kunst", teacher: "Hoffmann", room: "KU1"),
             Slot(from: 5, to: 5, subject: "M", long: "Mathematik", teacher: "Müller", room: "101")],
        ]
        let mia: [[Slot]] = [
            [Slot(from: 0, to: 1, subject: "D", long: "Deutsch", teacher: "Schmidt", room: "012"),
             Slot(from: 2, to: 3, subject: "M", long: "Mathematik", teacher: "Hoffmann", room: "012"),
             Slot(from: 4, to: 4, subject: "MU", long: "Musik", teacher: "Hoffmann", room: "MU1", code: "cancelled")],
        ]
        let maxData = ChildData(
            child: Child(id: 1234, name: "Max Muster", classId: 71, className: "8b"),
            lessons: lessons(max, t, 71, "8b"),
            homework: [Homework(id: 1, subject: "Englisch", dueDate: t.plus(1).untis, text: "Vokabeln Unit 4 lernen"),
                       Homework(id: 2, subject: "Mathematik", dueDate: t.plus(3).untis, text: "Buch S. 42, Nr. 3–5"),
                       Homework(id: 3, subject: "Deutsch", dueDate: t.plus(2).untis, text: "Gedicht abschreiben", completed: true),
                       Homework(id: 5, subject: "Biologie", dueDate: t.minus(2).untis, text: "Arbeitsblatt Pflanzenzelle")],
            exams: [Exam(id: 1, date: t.plus(2).untis, start: 800, end: 930, subject: "Mathematik", kind: "Schularbeit", text: "Brüche", rooms: "101"),
                    Exam(id: 2, date: t.plus(9).untis, start: 950, end: 1035, subject: "Englisch", kind: Texte.uebersichtTestVorgabe, text: "Unit 3–4", rooms: "203")],
            classreg: [ClassregItem(kind: "absence", date: t.minus(3).untis, start: 800, end: 1310, title: "Krankheit", status: Texte.abwesenheitOffen, excused: false),
                       ClassregItem(kind: "entry", date: t.minus(5).untis, title: "Hausübung vergessen", subject: "Deutsch"),
                       ClassregItem(kind: "entry", date: t.minus(8).untis, title: "Mitarbeit", text: "Sehr engagiert im Unterricht", subject: "Englisch"),
                       ClassregItem(kind: "late", date: t.minus(12).untis, start: 800, end: 810, title: Texte.abwesenheitVerspaetung, status: Texte.abwesenheitEntschuldigt, excused: true)])
        let miaData = ChildData(
            child: Child(id: 1235, name: "Mia Muster", classId: 52, className: "5a"),
            lessons: lessons(mia, t, 52, "5a"),
            homework: [Homework(id: 4, subject: "Deutsch", dueDate: t.plus(1).untis, text: "Lesetagebuch")],
            exams: [Exam(id: 3, date: t.plus(4).untis, start: 845, end: 930, subject: "Deutsch", kind: Texte.uebersichtTestVorgabe, text: "Diktat", rooms: "012")],
            classreg: [ClassregItem(kind: "entry", date: t.minus(2).untis, title: "Lob", text: "Sehr gute Mitarbeit", subject: "Musik")])
        let fetched = Int64(now.date().timeIntervalSince1970 * 1000) - 600_000
        let data = AccountData(children: [maxData, miaData],
                               messages: [Message(id: 1, kind: "news", date: t.untis, subject: "Schulfrei am Freitag",
                                                  preview: "Wegen der Lehrerkonferenz ist am Freitag schulfrei."),
                                          Message(id: 2, kind: "message", date: t.minus(1).untis, time: 1015, subject: "Elternabend",
                                                  sender: "Schmidt", preview: "Liebe Eltern …", unread: true),
                                          Message(id: 3, kind: "message", date: t.minus(6).untis, time: 900, subject: "Wandertag",
                                                  sender: "Direktion", preview: "Bitte festes Schuhwerk mitbringen.")],
                               fetchedAt: fetched, serverVersion: version)
        return [AccountView(id: "demo", user: "eltern", data: data)]
    }
}
