import XCTest
@testable import StundenplanCore

/*
 * Die gemeinsamen Testfälle in gemeinsam/faelle/ gegen den Swift-Kern (RF-5, S5). Die Dateien erzeugt
 * tools/gemeinsam.py aus der Python-Referenz; wer sie neu erzeugt, sieht im Diff jede geänderte Erwartung, und
 * jede Plattform, die nicht nachzieht, wird rot. Wie linux/test_gemeinsam.py: ein leerer Abschnitt ist ein Fehler.
 *
 * Felder mit dem Standardwert fehlen in den Dateien (gemeinsam/README.md, „Schreibweise“): die Modelle werden
 * deshalb aus den Standardwerten des Modells und den Feldern des Falls zusammengesetzt.
 */

// ---------------------------------------------------------------------- Lesen der Fälle

private func laden(_ name: String) -> JSON {
    do { return try JSON.parse(Gemeinsam.text("faelle/" + name)) } catch { fatalError("faelle/\(name): kein JSON") }
}

private func abschnitt(_ doc: JSON, _ name: String, mindestens: Int = 1) -> [JSON] {
    let liste = doc.arr(name) ?? []
    XCTAssertGreaterThanOrEqual(liste.count, mindestens, "\(name): weniger als \(mindestens) Fälle")
    return liste
}

/** Modell aus den Standardwerten (`proto`) und den Feldern des Falls. */
private func model<T: Codable>(_ proto: T, _ fall: JSON?) -> T {
    do {
        guard case .object(var felder) = try JSON.parse(String(decoding: JSONEncoder().encode(proto), as: UTF8.self)),
              case .object(let eigene)? = fall else { fatalError("kein Objekt") }
        for (k, v) in eigene { felder[k] = v }
        return try JSONDecoder().decode(T.self, from: Data(JSON.object(felder).serialized.utf8))
    } catch {
        fatalError("Modell nicht lesbar: \(error) – \(fall?.serialized ?? "")")
    }
}

private func lesson(_ f: JSON?) -> Lesson { model(Lesson(date: 0, start: 0, end: 0), f) }
private func lessons(_ f: JSON?) -> [Lesson] { (f?.arrayValue ?? []).map { lesson($0) } }
private func homework(_ f: JSON?) -> Homework { model(Homework(id: 0, subject: "", dueDate: 0), f) }
private func exam(_ f: JSON?) -> Exam { model(Exam(id: 0, date: 0), f) }
private func classreg(_ f: JSON?) -> ClassregItem { model(ClassregItem(kind: "", date: 0), f) }
private func message(_ f: JSON?) -> Message { model(Message(id: 0, kind: ""), f) }
private func list<T>(_ f: JSON?, _ make: (JSON?) -> T) -> [T] { (f?.arrayValue ?? []).map { make($0) } }

private func kid(_ f: JSON) -> ChildData {
    ChildData(child: model(Child(id: 0, name: ""), f["child"]), lessons: lessons(f["lessons"]),
              homework: list(f["homework"], homework), exams: list(f["exams"], exam), classreg: list(f["classreg"], classreg))
}

private func tag(_ s: JSON?) -> Day { Day.parse(asStr(s))! }
private func zeit(_ s: JSON?) -> DateTime { DateTime.parse(asStr(s))! }

private func overviewItem(_ f: JSON) -> OverviewItem {
    OverviewItem(date: f.i("date"), time: f.i("time"), prio: f.i("prio"), kind: f.s("kind"), title: f.s("title"),
                 detail: f.s("detail"), child: f.s("child"))
}

/** Stunden aus den Rohantworten (gemeinsam/faelle/webuntis/), wie ein Abruf sie zusammensetzt. */
private func webuntisStunden() -> [Lesson] {
    let tt = fixture("timetable.json").arr("result").values.compactMap { Parse.lesson($0) }
    var raster: [TimeUnit] = []
    for d in fixture("timegrid.json").arr("result").objects {
        for u in d.arr("timeUnits").objects {
            raster.append(TimeUnit(day: d.i("day"), name: u.s("name"), start: u.i("startTime"), end: u.i("endTime")))
        }
    }
    return Rules.applyTimegrid(tt, raster)
}

// ---------------------------------------------------------------------- Regeln

final class GemeinsamRegelnTests: XCTestCase {
    private let doc = laden("regeln.json")

    func testListCutUndMoreText() {
        for f in abschnitt(doc, "list_cut") {
            let r = Rules.listCut(f.s("bereich"), f.i("anzahl"))
            XCTAssertEqual([r.shown, r.more], (f.arr("ergebnis") ?? []).map { asInt($0) }, f.serialized)
        }
        for f in abschnitt(doc, "more_text") { XCTAssertEqual(Rules.moreText(f.i("weitere")), f.s("ergebnis")) }
    }

    func testDayLabel() {
        for f in abschnitt(doc, "day_label") {
            XCTAssertEqual(Rules.dayLabel(f.i("datum"), tag(f["heute"])), f.s("ergebnis"), f.serialized)
        }
    }

    func testMerge() {
        for f in abschnitt(doc, "merge") {
            XCTAssertEqual(Rules.merge(lessons(f["eingabe"])), lessons(f["ergebnis"]), f.s("name"))
        }
    }

    func testPickDay() {
        for f in abschnitt(doc, "pick_day") {
            let stunden = f.s("quelle") == "webuntis" ? webuntisStunden() : lessons(f["stunden"])
            let v = Rules.pickDay(stunden, zeit(f["jetzt"]))
            guard let soll = f.obj("ergebnis") else {
                XCTAssertNil(v, f.s("name"))
                continue
            }
            XCTAssertEqual(v?.date.description, soll.s("datum"), f.s("name"))
            XCTAssertEqual(v?.isToday, truthy(soll["ist_heute"]), f.s("name"))
            XCTAssertEqual(v?.title, soll.s("titel"), f.s("name"))
            XCTAssertEqual(v?.dateText, soll.s("datum_text"), f.s("name"))
            XCTAssertEqual(v?.lessons ?? [], lessons(soll["stunden"]), f.s("name"))
        }
    }

    func testListenDerWidgets() {
        for f in abschnitt(doc, "homework_view") {
            XCTAssertEqual(Rules.homeworkView(list(f["eingabe"], homework), tag(f["heute"]), overdue: truthy(f["ueberfaellig"])),
                           list(f["ergebnis"], homework), f.s("name"))
        }
        for f in abschnitt(doc, "homework_accent", mindestens: 5) {
            XCTAssertEqual(Rules.homeworkAccent(homework(f["hausuebung"]), tag(f["heute"])), accent(f.s("ergebnis")), f.s("name"))
        }
        for f in abschnitt(doc, "exams_view") {
            XCTAssertEqual(Rules.examsView(list(f["eingabe"], exam), tag(f["heute"])), list(f["ergebnis"], exam), f.s("name"))
        }
        for f in abschnitt(doc, "exams_week", mindestens: 8) {
            let r = Rules.examsWeek(list(f["eingabe"], exam), tag(f["heute"]))
            XCTAssertEqual(r.count, f.i("anzahl"), f.s("name"))
            if f.has("naechster") { XCTAssertEqual(r.next, exam(f["naechster"]), f.s("name")) } else { XCTAssertNil(r.next, f.s("name")) }
        }
        for f in abschnitt(doc, "homework_soon", mindestens: 10) {
            let r = Rules.homeworkSoon(list(f["eingabe"], homework), tag(f["heute"]), overdue: truthy(f["ueberfaellig"]))
            XCTAssertEqual(r.untilTomorrow, list(f["bis_morgen"], homework), f.s("name"))
            XCTAssertEqual(r.untilFriday, f.i("bis_freitag"), f.s("name"))
        }
        for f in abschnitt(doc, "classreg_view") {
            XCTAssertEqual(Rules.classregView(list(f["eingabe"], classreg), tag(f["heute"]), days: f.i("tage"), entries: truthy(f["eintraege"])),
                           list(f["ergebnis"], classreg), f.s("name"))
        }
        for f in abschnitt(doc, "messages_view") {
            XCTAssertEqual(Rules.messagesView(list(f["eingabe"], message), tag(f["heute"]), days: f.i("tage")),
                           list(f["ergebnis"], message), f.s("name"))
        }
        for f in abschnitt(doc, "classreg_ausblenden", mindestens: 5) {
            XCTAssertEqual(Rules.classregView(list(f["eingabe"], classreg), tag(f["heute"]), days: f.i("tage"), entries: truthy(f["eintraege"]),
                                              hideExcused: f.i("ausblenden")), list(f["ergebnis"], classreg), f.s("name"))
        }
        for f in abschnitt(doc, "messages_ausblenden", mindestens: 4) {
            XCTAssertEqual(Rules.messagesView(list(f["eingabe"], message), tag(f["heute"]), days: f.i("tage"), hideRead: f.i("ausblenden")),
                           list(f["ergebnis"], message), f.s("name"))
        }
    }

    private func accent(_ token: String) -> Accent {
        ["cancel": .red, "change": .orange, "exam": .purple, "accent": .blue][token] ?? .none
    }

    func testKompakteZeile() {
        for f in abschnitt(doc, "compact_line", mindestens: 20) {
            let o = f.obj("ergebnis") ?? JSON.object([:])
            let soll = Rules.CompactLine(
                period: o.s("period"), time: o.s("time"), subject: o.s("subject"), subjectAccent: accent(o.s("subject_accent")),
                strike: truthy(o["strike"]), room: o.s("room"), roomAccent: accent(o.s("room_accent")), pill: o.s("pill"),
                pillAccent: accent(o.s("pill_accent")), bar: accent(o.s("bar")), current: truthy(o["current"]), faded: truthy(o["faded"]))
            let raster = f["raster"] == nil ? true : truthy(f["raster"])
            XCTAssertEqual(Rules.compactLine(lesson(f["stunde"]), zeit(f["jetzt"]), shortNames: truthy(f["kurznamen"]), grid: raster),
                           soll, f.s("name"))
        }
    }

    func testObenStehendeStunde() {
        for f in abschnitt(doc, "first_visible", mindestens: 15) {
            let stunden = lessons(f["stunden"])
            let jetzt = zeit(f["jetzt"])
            let soll = f.obj("ergebnis") ?? JSON.object([:])
            XCTAssertEqual([Rules.lessonFocus(stunden, jetzt), Rules.firstVisible(stunden, jetzt, capacity: f.i("kapazitaet"))],
                           [soll.i("fokus"), soll.i("erste")], f.s("name"))
        }
    }

    func testKindAuswahl() {
        for f in abschnitt(doc, "kid_choice", mindestens: 8) {
            let kinder = (f.arr("kinder") ?? []).map { asStr($0) }
            let soll = f.obj("ergebnis") ?? JSON.object([:])
            let gespeichert: String? = f["gespeichert"] == nil ? nil : f.s("gespeichert")
            XCTAssertEqual(Rules.kidChoiceShown(kinder), truthy(soll["auswahl"]), f.s("name"))
            XCTAssertEqual(Rules.kidForWidget(kinder, stored: gespeichert), soll.s("kind"), f.s("name"))
        }
    }

    // ---- Nächste Stunde und Stand (docs/DESIGN.md): die Stunden der Fälle stehen einmal in next_lesson_plaene

    private func plaene() -> [String: [Lesson]] {
        var out: [String: [Lesson]] = [:]
        for p in abschnitt(doc, "next_lesson_plaene", mindestens: 10) { out[p.s("name")] = lessons(p["stunden"]) }
        return out
    }

    private func nextRow(_ f: JSON) -> NextRow {
        NextRow(key: f.s("key"), label: f.s("label"), subject: f.s("subject"), teacher: f.s("teacher"), room: f.s("room"),
                roomAccent: f.s("room_accent") == "change" ? .orange : .none, strike: truthy(f["strike"]), sign: f.s("sign"),
                change: f.s("change"), when: f.s("when"), date: f.i("date"), start: f.i("start"), end: f.i("end"))
    }

    func testNaechsteStunde() {
        let plaene = plaene()
        for f in abschnitt(doc, "next_lesson", mindestens: 40) {
            let soll = f.obj("ergebnis") ?? JSON.object([:])
            let ist = NextLesson.view(plaene[f.s("plan")] ?? [], zeit(f["jetzt"]), shortNames: truthy(f["kurznamen"]),
                                      fetched: f.has("abruf") ? zeit(f["abruf"]) : nil)
            let erwartet = NextView(state: NextState(rawValue: soll.s("state")) ?? .none, head: soll.s("head"),
                                    rows: (soll.arr("rows") ?? []).map { nextRow($0) }, stand: soll.s("stand"),
                                    standOld: truthy(soll["stand_old"]))
            XCTAssertEqual(ist, erwartet, f.s("name"))
        }
    }

    func testNaechsterWechsel() {
        let plaene = plaene()
        for f in abschnitt(doc, "next_change", mindestens: 10) {
            XCTAssertEqual(NextLesson.change(plaene[f.s("plan")] ?? [], zeit(f["jetzt"])), zeit(f["ergebnis"]), f.s("name"))
        }
    }

    func testStandText() {
        for f in abschnitt(doc, "stand_text", mindestens: 10) {
            let soll = f.obj("ergebnis") ?? JSON.object([:])
            let ist = Rules.standText(f["abruf"] == .null ? nil : zeit(f["abruf"]), zeit(f["jetzt"]))
            XCTAssertEqual([ist.text, "\(ist.old)"], [soll.s("text"), "\(truthy(soll["ab_dem_vortag"]))"], f.s("name"))
        }
    }

    func testOverview() {
        for f in abschnitt(doc, "overview") {
            let kinder = (f.arr("kinder") ?? []).map { kid($0) }
            let nachrichten = list(f["nachrichten"], message)
            let jetzt = zeit(f["jetzt"])
            let ist = f.has("limit") ? Rules.overview(kinder, nachrichten, jetzt, limit: f.i("limit"))
                                     : Rules.overview(kinder, nachrichten, jetzt)
            XCTAssertEqual(ist, (f.arr("ergebnis") ?? []).map { overviewItem($0) }, f.s("name"))
        }
    }
}

// ---------------------------------------------------------------------- Auslesen

final class GemeinsamAuslesenTests: XCTestCase {
    private let doc = laden("auslesen.json")

    /** Eingabe → Ergebnis; `nil` im Fall heißt „nichts“. */
    private func vergleich<T: Equatable>(_ name: String, _ funktion: (JSON?) -> T?, _ modell: (JSON?) -> T) {
        for f in abschnitt(doc, name) {
            let soll: T? = (f["ergebnis"] == nil || f["ergebnis"] == .null) ? nil : modell(f["ergebnis"])
            XCTAssertEqual(funktion(f["eingabe"]), soll, "\(name): \(f.s("name")) \(f["eingabe"]?.serialized ?? "")")
        }
    }

    func testParseDate() { vergleich("parse_date", { Parse.date($0) }, { asInt($0) }) }
    func testParseTime() { vergleich("parse_time", { Parse.time($0) }, { asInt($0) }) }
    func testStripHtml() {
        for f in abschnitt(doc, "strip_html") {
            let eingabe = f["eingabe"]
            XCTAssertEqual(Parse.stripHtml(eingabe == .null ? nil : eingabe.map { asStr($0) }), f.s("ergebnis"), f["eingabe"]?.serialized ?? "")
        }
    }
    func testParseLesson() { vergleich("parse_lesson", { Parse.lesson($0) }, { lesson($0) }) }
    func testParseHomework() { vergleich("parse_homework", { Parse.homework($0) }, { homework($0) }) }
    func testParseExamRest() { vergleich("parse_exam_rest", { $0.map { Parse.examRest($0) } }, { exam($0) }) }
    func testParseExamLegacy() { vergleich("parse_exam_legacy", { $0.map { Parse.examLegacy($0) } }, { exam($0) }) }
    func testParseAbsence() { vergleich("parse_absence", { Parse.absence($0) }, { classreg($0) }) }

    func testStundenAusDenRohantworten() {
        let f = abschnitt(doc, "webuntis_stunden")[0]
        XCTAssertEqual(webuntisStunden(), lessons(f["ergebnis"]))
        XCTAssertGreaterThan(webuntisStunden().count, 10)
    }
}

// ---------------------------------------------------------------------- Feste

final class GemeinsamFesteTests: XCTestCase {
    private let doc = laden("feste.json")

    private func tage(_ f: JSON?) -> [String] { (f?.arrayValue ?? []).map { asStr($0) } }

    func testKalender() {
        let jahre = abschnitt(doc, "kalender", mindestens: 13)
        XCTAssertEqual(jahre.map { $0.i("jahr") }, Array(2023...2035))
        for k in jahre {
            let j = k.i("jahr")
            XCTAssertEqual(tage(k["advent"]), (1...4).map { Feste.adventSunday(j, $0).description }, "Advent \(j)")
            XCTAssertEqual(k.s("chanukka_erster_tag"), Feste.hanukkahFirstDay(j).description, "Chanukka \(j)")
            XCTAssertEqual((k.arr("ramadan") ?? []).map { tage($0) },
                           Feste.ramadanRanges(j).map { [$0.0.description, $0.1.description] }, "Ramadan \(j)")
            XCTAssertEqual(tage(k["zuckerfest_erster_tag"]), Feste.eidAlFitrDays(j).map { $0.description }, "Zuckerfest \(j)")
        }
    }

    private func kinder(_ f: JSON?) -> [(String, String)] { (f?.arrayValue ?? []).map { (asStr($0.arrayValue?[0]), asStr($0.arrayValue?[1])) } }

    func testGeburtstage() {
        for f in abschnitt(doc, "geburtstage") {
            let ist = Feste.birthdayToday(kinder(f["kinder"]), tag(f["tag"]))
            // Ergebnis: [[Name, Alter-oder-0]] – der Kern liefert nur die Namen
            XCTAssertEqual(ist, (f.arr("ergebnis") ?? []).map { asStr($0.arrayValue?[0]) }, f.serialized)
        }
        for f in abschnitt(doc, "design_am_geburtstag") {
            let t = Feste.themeFor(DateTime(tag(f["tag"]), 12, 0), ThemeSettings(theme: "saisonal", festival: f.s("fest")), kinder(f["kinder"]))
            XCTAssertEqual([t.key, t.ornament], (f.arr("ergebnis") ?? []).map { asStr($0) }, f.serialized)
        }
    }

    func testVerlaeufeTagFuerTag() {
        for v in abschnitt(doc, "verlaeufe", mindestens: 9) {
            let einst = ThemeSettings(theme: v.s("design"), festival: v.s("fest"), islamicOffset: v.i("versatz"))
            let stunde = Int(v.s("uhrzeit").prefix(2)) ?? 12
            var erwartet = Day(2023, 1, 1)
            for z in v.arr("zeitraeume") ?? [] {
                let teile = z.arrayValue ?? []
                XCTAssertEqual(erwartet, tag(teile[0]), "\(v.s("name")): Lücke oder Überlappung")
                var d = tag(teile[0])
                let bis = tag(teile[1])
                while !(bis < d) {
                    let t = Feste.themeFor(DateTime(d, stunde, 0), einst)
                    if t.key != asStr(teile[2]) || t.ornament != asStr(teile[3]) {
                        XCTFail("\(v.s("name")) \(d): \(t.key)/\(t.ornament) statt \(asStr(teile[2]))/\(asStr(teile[3]))")
                        return
                    }
                    d = d.plus(1)
                }
                erwartet = d
            }
            XCTAssertEqual(erwartet, Day(2036, 1, 1), "\(v.s("name")): die Zeiträume enden nicht am 31.12.2035")
        }
    }

    func testJedesBildExistiert() throws {
        let bilder = Set(try FileManager.default.contentsOfDirectory(atPath: repoRoot.appendingPathComponent("assets/decor").path)
            .filter { $0.hasSuffix(".png") }.map { String($0.dropLast(4)) })
        var fehlt: Set<String> = []
        for v in doc.arr("verlaeufe") ?? [] {
            for z in v.arr("zeitraeume") ?? [] {
                let bild = asStr(z.arrayValue?[3])
                if !bild.isEmpty && !bilder.contains(bild) { fehlt.insert(bild) }
            }
        }
        XCTAssertEqual(fehlt, [])
    }
}
