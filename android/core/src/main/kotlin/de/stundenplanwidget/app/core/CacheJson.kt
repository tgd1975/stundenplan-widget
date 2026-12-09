package de.stundenplanwidget.app.core

import org.json.JSONArray
import org.json.JSONObject

/**
 * (De)Serialisierung des Zwischenspeichers pro Zugang. Feldnamen wie die Dataclasses in
 * linux/untis.py (account_to_json/account_from_json); fetchedAt hier in Millisekunden.
 */
object CacheJson {
    fun toJson(a: AccountData): JSONObject = JSONObject()
        .put("children", JSONArray().apply { a.children.forEach { put(childData(it)) } })
        .put("messages", JSONArray().apply { a.messages.forEach { put(message(it)) } })
        .put("messagesError", a.messagesError)
        .put("fetchedAt", a.fetchedAt)
        .put("error", a.error)
        .put("errorCode", a.errorCode)
        .put("serverVersion", a.serverVersion)

    fun fromJson(o: JSONObject): AccountData = AccountData(
        children = o.arr("children").objects().map { childData(it) },
        messages = o.arr("messages").objects().map { message(it) },
        messagesError = o.s("messagesError"),
        fetchedAt = o.l("fetchedAt"),
        error = o.s("error"),
        errorCode = o.i("errorCode"),
        serverVersion = o.s("serverVersion"),
    )

    private fun childData(c: ChildData): JSONObject = JSONObject()
        .put("child", JSONObject().put("id", c.child.id).put("name", c.child.name)
            .put("classId", c.child.classId).put("className", c.child.className))
        .put("lessons", JSONArray().apply { c.lessons.forEach { put(lesson(it)) } })
        .put("homework", JSONArray().apply { c.homework.forEach { put(homework(it)) } })
        .put("exams", JSONArray().apply { c.exams.forEach { put(exam(it)) } })
        .put("classreg", JSONArray().apply { c.classreg.forEach { put(classreg(it)) } })
        .put("errors", JSONObject().apply { c.errors.forEach { (k, v) -> put(k, v) } })

    private fun childData(o: JSONObject): ChildData {
        val c = o.obj("child") ?: JSONObject()
        val errors = LinkedHashMap<String, String>()
        o.obj("errors")?.let { e -> e.keys().forEach { k -> errors[k] = e.s(k) } }
        return ChildData(
            child = Child(c.i("id"), c.s("name"), c.i("classId"), c.s("className")),
            lessons = o.arr("lessons").objects().map { lesson(it) },
            homework = o.arr("homework").objects().map { homework(it) },
            exams = o.arr("exams").objects().map { exam(it) },
            classreg = o.arr("classreg").objects().map { classreg(it) },
            errors = errors,
        )
    }

    fun lesson(l: Lesson): JSONObject = JSONObject()
        .put("date", l.date).put("start", l.start).put("end", l.end)
        .put("subject", l.subject).put("subjectLong", l.subjectLong)
        .put("teacher", l.teacher).put("teacherLong", l.teacherLong).put("teacherOrg", l.teacherOrg)
        .put("teacherChanged", l.teacherChanged)
        .put("room", l.room).put("roomLong", l.roomLong).put("roomOrg", l.roomOrg).put("roomChanged", l.roomChanged)
        .put("code", l.code).put("lsType", l.lsType).put("info", l.info)
        .put("periodFrom", l.periodFrom).put("periodTo", l.periodTo)
        .put("classId", l.classId).put("className", l.className)

    fun lesson(o: JSONObject) = Lesson(
        date = o.i("date"), start = o.i("start"), end = o.i("end"),
        subject = o.s("subject"), subjectLong = o.s("subjectLong"),
        teacher = o.s("teacher"), teacherLong = o.s("teacherLong"), teacherOrg = o.s("teacherOrg"),
        teacherChanged = truthy(o.opt("teacherChanged")),
        room = o.s("room"), roomLong = o.s("roomLong"), roomOrg = o.s("roomOrg"), roomChanged = truthy(o.opt("roomChanged")),
        code = o.s("code"), lsType = o.s("lsType"), info = o.s("info"),
        periodFrom = o.s("periodFrom"), periodTo = o.s("periodTo"),
        classId = o.i("classId"), className = o.s("className"),
    )

    private fun homework(h: Homework): JSONObject = JSONObject()
        .put("id", h.id).put("subject", h.subject).put("dueDate", h.dueDate).put("date", h.date)
        .put("text", h.text).put("remark", h.remark).put("completed", h.completed)

    private fun homework(o: JSONObject) = Homework(o.l("id"), o.s("subject"), o.i("dueDate"), o.i("date"),
        o.s("text"), o.s("remark"), truthy(o.opt("completed")))

    private fun exam(e: Exam): JSONObject = JSONObject()
        .put("id", e.id).put("date", e.date).put("start", e.start).put("end", e.end)
        .put("subject", e.subject).put("kind", e.kind).put("name", e.name).put("text", e.text)
        .put("rooms", e.rooms).put("teachers", e.teachers)

    private fun exam(o: JSONObject) = Exam(o.l("id"), o.i("date"), o.i("start"), o.i("end"), o.s("subject"),
        o.s("kind"), o.s("name"), o.s("text"), o.s("rooms"), o.s("teachers"))

    private fun classreg(c: ClassregItem): JSONObject = JSONObject()
        .put("kind", c.kind).put("date", c.date).put("start", c.start).put("end", c.end).put("endDate", c.endDate)
        .put("title", c.title).put("text", c.text).put("subject", c.subject).put("status", c.status)
        .put("excused", c.excused ?: JSONObject.NULL)

    private fun classreg(o: JSONObject) = ClassregItem(o.s("kind"), o.i("date"), o.i("start"), o.i("end"), o.i("endDate"),
        o.s("title"), o.s("text"), o.s("subject"), o.s("status"), o.opt("excused") as? Boolean)

    private fun message(m: Message): JSONObject = JSONObject()
        .put("id", m.id).put("kind", m.kind).put("date", m.date).put("time", m.time).put("subject", m.subject)
        .put("sender", m.sender).put("preview", m.preview).put("unread", m.unread)

    private fun message(o: JSONObject) = Message(o.l("id"), o.s("kind"), o.i("date"), o.i("time"), o.s("subject"),
        o.s("sender"), o.s("preview"), truthy(o.opt("unread")))
}
