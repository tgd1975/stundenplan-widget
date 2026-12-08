package de.stundenplanwidget.app.core

import java.time.Instant
import java.time.LocalDateTime
import java.time.ZoneId

/*
 * Widget-Inhalte (Kopf, Zeilen, Hinweise) unabhängig von Android – wie render_* in linux/stundenplan.py.
 * Die Android-Seite (WidgetRenderer, WidgetListService) setzt Screen/Row nur noch in RemoteViews um.
 */

/**
 * Statusfarbe einer Zeile, benannt nach dem Token in docs/gestaltung/tokens.json. Die Werte stehen je
 * Design (hell/dunkel) in den Ressourcen (values…/colors.xml, Name = Token); GestaltungTest prüft sie.
 */
enum class Accent(val token: String) {
    NONE(""),
    RED("cancel"),       // Entfall, unentschuldigt, Fehler
    ORANGE("change"),    // Änderung, Vertretung, Raum; Hausübung fällig heute/morgen
    PURPLE("exam"),      // Tests und Schularbeiten
    BLUE("accent"),      // laufende Stunde, Nachrichten, Mitteilungen
    GRAY("muted"),       // Klassenbucheintrag
}

enum class WidgetKind(val key: String, val title: String) {
    TIMETABLE("timetable", "Stundenplan"),
    HOMEWORK("homework", "Hausübungen"),
    EXAMS("exams", "Tests"),
    CLASSREG("classreg", "Klassenbucheinträge"),
    ABSENCES("absences", "Abwesenheiten"),
    MESSAGES("messages", "Mitteilungen"),
    COMBINED("all", "Sammel"),
    OVERVIEW("overview", "Übersicht");

    companion object {
        fun of(key: String?): WidgetKind? = values().firstOrNull { it.key == key }
    }
}

data class Display(val shortNames: Boolean = false, val showTeacher: Boolean = true)

/** Ein Zugang mit seinen zuletzt geladenen Daten (nur vollständig eingerichtete Zugänge). */
data class AccountView(val id: String, val user: String, val data: AccountData)

/** Kind = (Zugang, Schüler-ID); name = Anzeigename (umbenennbar). */
data class Kid(val accountId: String, val user: String, val data: ChildData, val name: String) {
    val key: String get() = "$accountId:${data.child.id}"
    val firstName: String get() = Rules.firstName(name)
}

/**
 * Einstellungen eines Widgets: Kind ("alle" oder "konto:schülerId"), Position beim Wechseln, aktiver Reiter
 * und gewählte Bereiche des Sammel-Widgets (leer = alle) sowie dessen Darstellung (Liste oder Reiter).
 */
data class WidgetSpec(val kid: String = ALL, val index: Int = 0, val section: String = "timetable",
                      val tabs: List<String> = emptyList(), val layout: String = LIST) {
    val isAll: Boolean get() = kid.trim().lowercase() in setOf("", "alle", "all", "*")

    /** Darstellung des Sammel-Widgets: Reiter nur bei "tabs"; fehlt der Wert oder ist er unbekannt, gilt die Liste. */
    val isTabs: Boolean get() = layout.trim().lowercase() == TABS

    /** Reiter des Sammel-Widgets in fester Reihenfolge; unbekannte fallen weg, keiner = alle. */
    val shownTabs: List<String> get() = Rules.SECTIONS.filter { it in tabs }.ifEmpty { Rules.SECTIONS }

    companion object {
        const val ALL = "alle"
        const val LIST = "list"
        const val TABS = "tabs"
    }
}

/** Gestaltung über das Grunddesign hinaus (Design „Jahreszeiten & Feste“). */
data class Look(val theme: ThemeSettings = ThemeSettings(), val birthdays: Map<String, String> = emptyMap())

/** SECTION: Abschnittsüberschrift der Liste (Sammel), MORE: „+ N weitere“, NOTE: Hinweis eines Abschnitts (leer, Fehler). */
enum class RowType { LESSON, ITEM, SECTION, MORE, NOTE }

/** Was Tippen auf den Hinweistext (leere Liste) bewirkt. */
enum class EmptyAction { REFRESH, SETUP, CONFIGURE }

/**
 * Eine Listenzeile. LESSON: Stunde | Beginn/Ende | Fach/Detail | Raum/Markierung.
 * ITEM: links (Datum/Name) | Titel … rechts / Detail.
 */
data class Row(
    val type: RowType,
    val title: String,
    val titleAccent: Accent = Accent.NONE,
    val icon: String = "",              // ITEM: Symbol der Übersicht (★ ✉ ✗ ⇄ ✎ ☐ ⚑ ☰), in iconAccent
    val iconAccent: Accent = Accent.NONE,
    val faded: Boolean = false,
    val current: Boolean = false,
    val bar: Accent = Accent.NONE,
    val period: String? = null,         // LESSON: null = Spalte ausblenden
    val start: String = "",
    val end: String = "",
    val left: String = "",
    val leftAccent: Accent = Accent.NONE,
    val strike: Boolean = false,
    val detail: String = "",
    val detailAccent: Accent = Accent.NONE,
    val right: String = "",
    val rightAccent: Accent = Accent.NONE,
    val pill: String = "",
    val pillAccent: Accent = Accent.NONE,
    val accountId: String = "",         // Tippen öffnet WebUntis dieses Zugangs
    val count: Int = 0,                 // MORE: wie viele Einträge weggelassen sind
)

data class Screen(
    val title: String,
    val date: String = "",
    val kidName: String = "",           // "" = Kinderzeile ausblenden
    val kidPos: String = "",            // "1/2"
    val canSwitch: Boolean = false,     // ◀ ▶ anzeigen
    val section: String = "",           // Sammel: aktiver Reiter
    val tabs: List<String> = emptyList(),   // Sammel: sichtbare Reiter
    val rows: List<Row> = emptyList(),
    val empty: String = "",
    val emptyIsError: Boolean = false,
    val error: String = "",
    val status: String = "",
    val action: EmptyAction = EmptyAction.REFRESH,
    val theme: ThemeState = ThemeState("standard"),
    val kidIndex: Int = 0,
    val kidCount: Int = 0,
)

object Present {
    val ICONS = mapOf("news" to "★", "message" to "✉", "cancel" to "✗", "change" to "⇄", "exam" to "✎",
        "homework" to "☐", "absence" to "⚑", "entry" to "☰")
    val KIND_ACCENT = mapOf("news" to Accent.BLUE, "message" to Accent.BLUE, "cancel" to Accent.RED,
        "change" to Accent.ORANGE, "exam" to Accent.PURPLE, "homework" to Accent.ORANGE, "absence" to Accent.RED,
        "entry" to Accent.GRAY)
    /** Reiter des Sammel-Widgets: kurz, damit sechs auch in ein schmales Widget passen. */
    val TABS = listOf("timetable" to "Plan", "homework" to "HÜ", "exams" to "Tests", "classreg" to "Einträge",
        "absences" to "Abwesend", "messages" to "Mitteil.")

    fun allKids(accounts: List<AccountView>, aliases: Map<String, String>): List<Kid> =
        accounts.flatMap { a ->
            a.data.children.map { cd ->
                Kid(a.id, a.user, cd, aliases["${a.id}:${cd.child.id}"]?.takeIf { it.isNotBlank() } ?: cd.child.name)
            }
        }

    /** "alle" / "" → alle; sonst Schüler-ID, Konto:ID oder Namensanfang (Vor- oder Nachname). */
    fun selectKids(kids: List<Kid>, spec: String): List<Kid> {
        val s = spec.trim().lowercase()
        if (s in setOf("", "alle", "all", "*")) return kids
        val hits = kids.filter { s == it.data.child.id.toString() || s == it.key.lowercase() }
        if (hits.isNotEmpty()) return hits
        return kids.filter { k ->
            val n = k.name.lowercase()
            n.split(Regex("\\s+")).any { it.isNotEmpty() && it.startsWith(s) } || n.startsWith(s)
        }
    }

    /** Kinder, die das Widget gerade zeigt (für Geburtstage im Design). */
    fun displayedKids(kind: WidgetKind, kids: List<Kid>, spec: WidgetSpec): List<Kid> =
        if (kind == WidgetKind.OVERVIEW || kind == WidgetKind.MESSAGES || kids.size <= 1) kids else listOf(kids[Math.floorMod(spec.index, kids.size)])

    fun themeFor(kids: List<Kid>, look: Look, now: LocalDateTime): ThemeState =
        Feste.themeFor(now, look.theme, kids.map { it.name to (look.birthdays[it.key] ?: "") })

    fun screen(
        kind: WidgetKind, accounts: List<AccountView>, aliases: Map<String, String>, display: Display,
        spec: WidgetSpec, now: LocalDateTime, loading: Boolean = false, look: Look = Look(),
    ): Screen {
        val today = now.toLocalDate()
        val todayText = Rules.shortDate(today)
        if (accounts.isEmpty())
            return Screen(kind.title, empty = "Tippen, um einen WebUntis-Zugang einzurichten.", action = EmptyAction.SETUP,
                theme = themeFor(emptyList(), look, now))

        val all = allKids(accounts, aliases)
        val kids = selectKids(all, spec.kid)
        val relevant = if (kids.isEmpty() || spec.isAll) accounts else accounts.filter { a -> kids.any { it.accountId == a.id } }
        val status = status(relevant, now, loading)
        val error = if (loading) "" else accountErrors(relevant, accounts.size > 1)
        val noData = when {
            loading -> "Lade Daten …"
            relevant.any { it.data.error.isNotEmpty() } -> "Keine Daten."
            else -> "Tippen zum Laden."
        }
        // Festes Kind nicht (mehr) vorhanden – aber nur, wenn sein Zugang schon Daten hat
        val kidAccount = spec.kid.substringBefore(':', "")
        val missing = !spec.isAll && kids.isEmpty() && all.isNotEmpty() &&
            (accounts.none { it.id == kidAccount } || accounts.any { it.id == kidAccount && it.data.children.isNotEmpty() })
        val theme = themeFor(displayedKids(kind, kids, spec), look, now)

        if (kind == WidgetKind.OVERVIEW) {
            val msgs = (if (spec.isAll) accounts else relevant).flatMap { it.data.messages }.distinctBy { it.kind to it.id }
            val items = Rules.overview(kids.map { it.data.copy(child = it.data.child.copy(name = it.name)) }, msgs, now)
            val names = if (kids.size in 1..3 && all.size > 1) kids.joinToString(", ") { it.firstName } else ""
            val acc = relevant.first().id
            return Screen(
                "Übersicht", todayText, kidName = names, rows = items.map { overviewRow(it, acc) },
                empty = when {
                    missing -> "Kind nicht gefunden – zum Einrichten tippen."
                    all.isEmpty() -> noData
                    else -> "Nichts Besonderes – keine Änderungen, Tests oder offenen Hausübungen."
                },
                action = if (missing) EmptyAction.CONFIGURE else EmptyAction.REFRESH,
                error = error, status = status, theme = theme, kidCount = kids.size,
            )
        }

        if (kind == WidgetKind.MESSAGES) {
            // Mitteilungen gehören zum Zugang: alle gezeigten Zugänge zusammen, ohne Wechsel
            val shown = if (spec.isAll) accounts else relevant
            val rows = messageRows(shown.flatMap { it.data.messages }, now, shown.first().id)
            val names = if (kids.size in 1..3 && all.size > 1 && !spec.isAll) kids.joinToString(", ") { it.firstName } else ""
            val msgError = messagesError(shown, accounts.size > 1)
            return Screen(
                kind.title, todayText, kidName = names, rows = rows,
                empty = when {
                    missing -> "Kind nicht gefunden – zum Einrichten tippen."
                    msgError.isNotEmpty() -> msgError
                    all.isEmpty() -> noData
                    else -> "Keine Mitteilungen in den letzten 30 Tagen."
                },
                emptyIsError = !missing && msgError.isNotEmpty(),
                action = if (missing) EmptyAction.CONFIGURE else EmptyAction.REFRESH,
                error = if (rows.isNotEmpty() && msgError.isNotEmpty()) listOf(msgError, error).filter { it.isNotEmpty() }.joinToString("\n") else error,
                status = status, theme = theme, kidCount = kids.size,
            )
        }

        if (kids.isEmpty()) {
            return Screen(kind.title, if (kind == WidgetKind.TIMETABLE) "" else todayText,
                empty = if (missing) "Kind nicht gefunden – zum Einrichten tippen." else noData,
                action = if (missing) EmptyAction.CONFIGURE else EmptyAction.REFRESH,
                section = if (kind == WidgetKind.COMBINED && spec.isTabs) section(spec) else "",
                tabs = if (kind == WidgetKind.COMBINED && spec.isTabs) spec.shownTabs else emptyList(),
                error = error, status = status, theme = theme)
        }

        val idx = Math.floorMod(spec.index, kids.size)
        val kid = kids[idx]
        val kidName = if (all.size > 1) kid.name else ""
        val kidPos = if (kids.size > 1) "${idx + 1}/${kids.size}" else ""
        if (kind == WidgetKind.COMBINED && !spec.isTabs) {
            // Liste: die gewählten Bereiche untereinander (wie das Sammelwidget unter Linux)
            val rows = ArrayList<Row>()
            var err = error
            for (sec in spec.shownTabs) {
                val d = sectionData(sec, kid, accounts, display, now)
                var empty = d.empty
                var emptyIsError = false
                val sectionError = sectionError(sec, kid, accounts)
                val problems = ArrayList<String>()
                if (sectionError == Rules.CLASSREG_NOT_OFFERED) {
                    empty = sectionError   // kein Fehler, und „keine Einträge“ wüssten wir nicht
                } else if (!sectionError.isNullOrEmpty()) {
                    val msg = "⚠ ${Rules.SECTION_TITLES[sec]}: $sectionError"
                    if (d.rows.isEmpty()) {
                        empty = msg
                        emptyIsError = true
                    } else problems += msg
                }
                rows += Row(RowType.SECTION, d.heading, titleAccent = Accent.BLUE)
                if (d.rows.isEmpty()) {
                    rows += Row(RowType.NOTE, empty, titleAccent = if (emptyIsError) Accent.RED else Accent.GRAY,
                        accountId = kid.accountId)
                } else {
                    val (shown, more) = Rules.listCut(sec, d.rows.size)
                    rows += d.rows.take(shown)
                    if (more > 0) rows += Row(RowType.MORE, Rules.moreText(more), accountId = kid.accountId, count = more)
                }
                if (problems.isNotEmpty()) err = (problems + err).filter { it.isNotEmpty() }.joinToString("\n")
            }
            // Mit Kinderzeile (◀ Name n/m ▶) steht im Kopf „Heute“, der Name nur dort; sonst der Vorname
            return Screen(
                if (kidName.isNotEmpty()) "Heute" else kid.firstName, todayText, kidName = kidName, kidPos = kidPos, canSwitch = kids.size > 1,
                rows = rows, error = err, status = status, theme = theme, kidIndex = idx, kidCount = kids.size,
            )
        }
        val section = if (kind == WidgetKind.COMBINED) section(spec) else kind.key
        val d = sectionData(section, kid, accounts, display, now)
        val title = d.title
        val date = d.date.ifEmpty { if (section == "timetable") "" else todayText }
        val rows = d.rows
        var empty = d.empty
        var err = error
        var emptyIsError = false
        val sectionError = sectionError(section, kid, accounts)
        if (sectionError == Rules.CLASSREG_NOT_OFFERED) {
            empty = sectionError   // kein Fehler, und „keine Einträge“ wüssten wir nicht
        } else sectionError?.takeIf { it.isNotEmpty() }?.let { e ->
            val msg = "⚠ ${Rules.SECTION_TITLES[section]}: $e"
            if (rows.isEmpty()) {
                empty = msg
                emptyIsError = true
            } else {
                err = listOf(msg, err).filter { it.isNotEmpty() }.joinToString("\n")
            }
        }
        return Screen(
            title, date,
            kidName = kidName,
            kidPos = kidPos,
            canSwitch = kids.size > 1,
            section = if (kind == WidgetKind.COMBINED) section else "",
            tabs = if (kind == WidgetKind.COMBINED) spec.shownTabs else emptyList(),
            rows = rows, empty = empty, emptyIsError = emptyIsError, error = err, status = status,
            theme = theme, kidIndex = idx, kidCount = kids.size,
        )
    }

    /** Inhalt eines Bereichs für ein Kind: Kopf, Zeilen, Text ohne Einträge; heading = Überschrift in der Liste. */
    private class SectionData(val title: String, val date: String, val rows: List<Row>, val empty: String,
                              val heading: String)

    private fun sectionData(section: String, kid: Kid, accounts: List<AccountView>, display: Display,
                            now: LocalDateTime): SectionData {
        val head = Rules.SECTION_TITLES[section] ?: section
        return when (section) {
            "timetable" -> {
                val view = Rules.pickDay(kid.data.lessons, now)
                SectionData(view?.title ?: "Stundenplan", view?.dateText ?: "",
                    timetableRows(view, display, now, kid.accountId), "Keine Stunden in den nächsten zwei Wochen.",
                    if (view != null) "$head – ${view.title} (${view.dateText})" else head)
            }
            "homework" -> SectionData(head, "", homeworkRows(kid, now), "Keine offenen Hausübungen.", head)
            "exams" -> SectionData(head, "", examRows(kid, now), "Keine Tests in den nächsten Wochen.", head)
            "absences" -> SectionData(head, "", absenceRows(kid, now), "Keine Abwesenheiten in den letzten 30 Tagen.", head)
            "messages" -> {
                val acc = accounts.first { it.id == kid.accountId }
                SectionData(head, "", messageRows(acc.data.messages, now, kid.accountId),
                    "Keine Mitteilungen in den letzten 30 Tagen.", head)
            }
            else -> SectionData("Klassenbucheinträge", "", classregRows(kid, now),
                "Keine Klassenbucheinträge in den letzten 30 Tagen.", "Klassenbucheinträge")
        }
    }

    private fun sectionError(section: String, kid: Kid, accounts: List<AccountView>): String? =
        if (section == "messages") accounts.first { it.id == kid.accountId }.data.messagesError
        else kid.data.errors[section]

    /** Aktiver Reiter: der zuletzt gewählte, wenn er zu den gezeigten gehört, sonst der erste. */
    private fun section(spec: WidgetSpec) = spec.section.takeIf { it in spec.shownTabs } ?: spec.shownTabs.first()

    /** Fehler beim Laden der Mitteilungen (gilt je Zugang). */
    fun messagesError(accounts: List<AccountView>, multi: Boolean): String =
        accounts.filter { it.data.error.isEmpty() && it.data.messagesError.isNotEmpty() }.take(2)
            .joinToString("\n") { "⚠ Mitteilungen: " + (if (multi) "${it.user}: " else "") + it.data.messagesError }

    fun accountErrors(accounts: List<AccountView>, multi: Boolean): String =
        accounts.filter { it.data.error.isNotEmpty() }.take(2)
            .joinToString("\n") { "⚠ " + (if (multi) "${it.user}: " else "") + it.data.error }

    fun status(accounts: List<AccountView>, now: LocalDateTime, loading: Boolean): String {
        if (loading) return "Aktualisiere …"
        val fetched = accounts.map { it.data.fetchedAt }.filter { it > 0 }.minOrNull() ?: return ""
        val t = Instant.ofEpochMilli(fetched).atZone(ZoneId.systemDefault()).toLocalDateTime()
        val time = Rules.pad2(t.hour) + ":" + Rules.pad2(t.minute)
        return "Stand " + if (t.toLocalDate() == now.toLocalDate()) time
        else "${Rules.pad2(t.dayOfMonth)}.${Rules.pad2(t.monthValue)}. $time"
    }

    // ------------------------------------------------------------------ Zeilen

    fun timetableRows(view: DayView?, display: Display, now: LocalDateTime, accountId: String = ""): List<Row> {
        val v = view ?: return emptyList()
        val nowMin = now.hour * 60 + now.minute
        val grid = v.lessons.any { it.periodFrom.isNotEmpty() }
        return v.lessons.map { l ->
            val isNow = v.isToday && Rules.minutes(l.start) <= nowMin && nowMin < Rules.minutes(l.end)
            val past = v.isToday && nowMin >= Rules.minutes(l.end)
            val bar = when {
                l.cancelled -> Accent.RED
                l.exam -> Accent.PURPLE
                l.changed -> Accent.ORANGE
                isNow -> Accent.BLUE
                else -> Accent.NONE
            }
            val period = if (!grid) null
            else if (l.periodTo.isEmpty() || l.periodTo == l.periodFrom) l.periodFrom else "${l.periodFrom}–${l.periodTo}"
            val subject = if (display.shortNames) l.subject.ifEmpty { l.subjectLong } else l.subjectLong.ifEmpty { l.subject }
            val parts = ArrayList<String>()
            if (display.showTeacher) {
                var t = if (display.shortNames) l.teacher.ifEmpty { l.teacherLong } else l.teacherLong.ifEmpty { l.teacher }
                if (l.teacherChanged && l.teacherOrg.isNotEmpty()) t = (if (t.isNotEmpty()) "$t " else "") + "statt ${l.teacherOrg}"
                if (t.isNotEmpty()) parts += t
            }
            if (l.roomChanged && l.roomOrg.isNotEmpty() && l.roomOrg != l.room) parts += "Raum statt ${l.roomOrg}"
            if (l.info.isNotEmpty()) parts += l.info
            val (pill, pillAccent) = when {
                l.cancelled -> "Entfall" to Accent.RED
                l.exam -> "Prüfung" to Accent.PURPLE
                l.teacherChanged -> "Vertretung" to Accent.ORANGE
                l.roomChanged -> "Raum" to Accent.ORANGE
                l.irregular -> "Änderung" to Accent.ORANGE
                else -> "" to Accent.NONE
            }
            Row(
                RowType.LESSON, subject, titleAccent = if (l.cancelled && !past) Accent.RED else Accent.NONE,
                faded = past, current = isNow, bar = bar, period = period,
                start = Rules.hhmm(l.start), end = Rules.hhmm(l.end), strike = l.cancelled,
                detail = parts.joinToString(" · "),
                detailAccent = if (l.changed && !l.cancelled && !past) Accent.ORANGE else Accent.NONE,
                right = l.room.ifEmpty { l.roomLong },
                rightAccent = if (l.roomChanged && !l.cancelled) Accent.ORANGE else Accent.NONE,
                pill = pill, pillAccent = pillAccent, accountId = accountId,
            )
        }
    }

    fun homeworkRows(kid: Kid, now: LocalDateTime): List<Row> {
        val today = now.toLocalDate()
        val soonLimit = Rules.toUntis(today.plusDays(1))
        return Rules.homeworkView(kid.data.homework, today).map { h ->
            val soon = !h.completed && h.dueDate <= soonLimit
            val accent = if (soon) Accent.ORANGE else Accent.NONE
            Row(RowType.ITEM, (if (h.completed) "✓ " else "") + h.subject, faded = h.completed, bar = accent,
                left = Rules.dayLabel(h.dueDate, today), leftAccent = accent,
                detail = h.text + (if (h.remark.isNotEmpty()) " (${h.remark})" else ""), accountId = kid.accountId)
        }
    }

    fun examRows(kid: Kid, now: LocalDateTime): List<Row> {
        val today = now.toLocalDate()
        val soonLimit = Rules.toUntis(today.plusDays(3))
        return Rules.examsView(kid.data.exams, today).map { e ->
            val accent = if (e.date <= soonLimit) Accent.PURPLE else Accent.NONE
            Row(RowType.ITEM, e.subject, bar = accent, left = Rules.dayLabel(e.date, today), leftAccent = accent,
                right = if (e.start != 0) Rules.hhmm(e.start) else "",
                detail = listOf(e.kind, e.text.ifEmpty { e.name }, e.rooms).filter { it.isNotEmpty() }.joinToString(" · "),
                accountId = kid.accountId)
        }
    }

    /** Klassenbucheinträge der letzten 30 Tage. */
    fun classregRows(kid: Kid, now: LocalDateTime): List<Row> {
        val today = now.toLocalDate()
        return Rules.classregView(kid.data.classreg, today).map { c ->
            Row(RowType.ITEM, c.title.ifEmpty { "Eintrag" }, left = Rules.dayLabel(c.date, today), right = c.subject,
                detail = c.text, accountId = kid.accountId)
        }
    }

    /** Abwesenheiten und Verspätungen der letzten 30 Tage; nicht entschuldigte in Rot. */
    fun absenceRows(kid: Kid, now: LocalDateTime): List<Row> {
        val today = now.toLocalDate()
        return Rules.classregView(kid.data.classreg, today, entries = false).map { c ->
            val accent = if (c.excused == false) Accent.RED else Accent.NONE
            val time = if (c.start != 0) "${Rules.hhmm(c.start)}–${Rules.hhmm(c.end)}" else ""
            val title = (if (c.kind == "late") "Verspätung" else "Abwesend") +
                (if (c.title.isNotEmpty() && c.title != "Verspätung") ": ${c.title}" else "")
            Row(RowType.ITEM, title, bar = accent, left = Rules.dayLabel(c.date, today), right = c.status,
                rightAccent = accent, detail = listOf(time, c.text).filter { it.isNotEmpty() }.joinToString(" · "),
                accountId = kid.accountId)
        }
    }

    /** Nachrichten des Tages (★) und Mitteilungen (✉); Ungelesenes mit Balken in accent. */
    fun messageRows(messages: List<Message>, now: LocalDateTime, accountId: String = ""): List<Row> {
        val today = now.toLocalDate()
        return Rules.messagesView(messages, today).map { m ->
            val news = m.kind == "news"
            val accent = if (news || m.unread) Accent.BLUE else Accent.NONE
            Row(RowType.ITEM, m.subject.ifEmpty { if (news) "Nachricht des Tages" else "Mitteilung" },
                icon = ICONS[m.kind] ?: "✉", iconAccent = if (accent == Accent.NONE) Accent.GRAY else accent, bar = accent,
                left = Rules.dayLabel(m.date, today), leftAccent = accent,
                right = m.sender, detail = m.preview, accountId = accountId)
        }
    }

    fun overviewRow(it: OverviewItem, accountId: String = ""): Row {
        val accent = KIND_ACCENT[it.kind] ?: Accent.GRAY
        return Row(RowType.ITEM, it.title, icon = ICONS[it.kind] ?: "•", iconAccent = accent, bar = accent,
            left = Rules.cut(it.child, 7), leftAccent = accent, detail = it.detail, accountId = accountId)
    }
}
