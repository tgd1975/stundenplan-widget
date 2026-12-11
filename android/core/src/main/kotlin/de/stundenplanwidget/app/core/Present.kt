package de.stundenplanwidget.app.core

import java.time.Instant
import java.util.IdentityHashMap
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

/** Die neun Widget-Arten. [section]: der Bereich, den die Art zeigt (Sammel und Übersicht: keiner allein). */
enum class WidgetKind(val key: String, val title: String, val section: Section? = null) {
    TIMETABLE("timetable", Texte.bereichStundenplan, Section.TIMETABLE),
    HOMEWORK("homework", Texte.bereichHausuebungen, Section.HOMEWORK),
    EXAMS("exams", Texte.bereichTests, Section.EXAMS),
    CLASSREG("classreg", Texte.bereichKlassenbuch, Section.CLASSREG),
    ABSENCES("absences", Texte.bereichAbwesenheiten, Section.ABSENCES),
    MESSAGES("messages", Texte.bereichMitteilungen, Section.MESSAGES),
    COMBINED("all", Texte.widgetSammel),
    OVERVIEW("overview", Texte.bereichUebersicht),
    NEXT("next", Texte.bereichNaechsteStunde);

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
 * Einstellungen eines Widgets: Kind ("alle" oder "konto:schülerId"), Position beim Wechseln
 * und gewählte Bereiche des Sammel-Widgets (leer = alle), das immer eine Liste zeigt.
 * [compact]: Stundenplan (auch im Sammel) in einer Zeile je Stunde; [overdue]: Hausübungen (auch im Sammel) mit den überfälligen.
 * [hideExcused], [hideRead]: entschuldigte Abwesenheiten bzw. gelesene Mitteilungen (auch im Sammel) nach so vielen Tagen
 * ausblenden, 0 = nie ([Rules.HIDE_CHOICES]).
 */
data class WidgetSpec(val kid: String = ALL, val index: Int = 0, val sections: List<String> = emptyList(),
                      val compact: Boolean = false, val overdue: Boolean = false,
                      val hideExcused: Int = Rules.HIDE_EXCUSED_DAYS, val hideRead: Int = Rules.HIDE_READ_DAYS) {
    val isAll: Boolean get() = kid.trim().lowercase() in setOf("", "alle", "all", "*")

    /** Bereiche des Sammel-Widgets in fester Reihenfolge; unbekannte fallen weg, keiner = alle. */
    val shownSections: List<Section> get() = Section.ofKeys(sections).ifEmpty { Section.values().toList() }

    companion object {
        const val ALL = "alle"

        /** „Kompakt“ eines Widgets: der gespeicherte Wert, fehlt er (neues Widget), die Vorgabe der Art – beim Sammelwidget an. */
        fun compactFor(kind: WidgetKind?, stored: Boolean?): Boolean = stored ?: (kind == WidgetKind.COMBINED)
    }
}

/** Gestaltung über das Grunddesign hinaus (Design „Jahreszeiten & Feste“). */
data class Look(val theme: ThemeSettings = ThemeSettings(), val birthdays: Map<String, String> = emptyMap())

/**
 * SECTION: Abschnittsüberschrift der Liste (Sammel) bzw. Überschrift von „Nächste Stunde“, MORE: „+ N weitere“, NOTE: Hinweis
 * eines Abschnitts (leer, Fehler), NEXT: Zeile von „Nächste Stunde“ (Jetzt, Pause, Dann, Danach).
 */
enum class RowType { LESSON, ITEM, SECTION, MORE, NOTE, NEXT }

/**
 * Platz eines Widgets „Nächste Stunde“: wie viele Zeilen es zeigt ([rows]: Klein 2 – Jetzt bzw. Pause und Dann –, Groß alle) und
 * ob es [narrow] ist (dann steht die Beschriftung „Jetzt“, „Dann“ … vor der Zeit statt in einer eigenen Spalte). Aus Breite und
 * Höhe in dp, wie sie der Startbildschirm meldet (0 = unbekannt: groß).
 */
data class NextSize(val rows: Int = ALL_ROWS, val narrow: Boolean = false) {
    /** Die kleinen Formen zeigen den Stand nur, wenn er ab dem Vortag ist. */
    val small: Boolean get() = rows < ALL_ROWS

    companion object {
        const val ALL_ROWS = 5            // Überschrift, Jetzt/Pause, Dann, Danach: nie mehr
        const val SMALL_ROWS = 2
        const val NARROW_BELOW_DP = 190   // schmaler als etwa 3 Zellen
        const val SMALL_BELOW_DP = 200    // niedriger als etwa 3 Zellen

        fun of(widthDp: Int, heightDp: Int) = NextSize(
            if (heightDp in 1 until SMALL_BELOW_DP) SMALL_ROWS else ALL_ROWS, widthDp in 1 until NARROW_BELOW_DP)
    }
}

/** Was Tippen auf den Hinweistext (leere Liste) bewirkt. */
enum class EmptyAction { REFRESH, SETUP, CONFIGURE }

/**
 * Eine Listenzeile. LESSON: Stunde | Beginn/Ende | Fach/Detail | Raum/Markierung. Mit [Row.compact] eine einzige Zeile:
 * Nummer | „von–bis“ (steht in [Row.start]) | Fach | Raum | Pill, ohne Detail.
 * ITEM: links (Datum/Name) | Titel … rechts / Detail.
 */
data class Row(
    val type: RowType,
    val title: String,
    val titleAccent: Accent = Accent.NONE,
    val icon: String = "",              // ITEM: Symbol der Übersicht (★ ✉ ✗ ⇄ ✎ ☐ ⚑ ☰), in iconAccent
    val iconAccent: Accent = Accent.NONE,
    val faded: Boolean = false,         // Rest der Zeile in faded; ein Status (Accent) behält seine Farbe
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
    val extra: String = "",             // NEXT: Lehrkraft, in muted vor dem Raum (im schmalen Widget leer)
    val note: String = "",              // NEXT: Änderung mit Zeichen und Wort („⇄ Raum 112 statt 105“), in noteAccent
    val noteAccent: Accent = Accent.NONE,
    val accountId: String = "",         // Tippen öffnet WebUntis dieses Zugangs (je Zeile, RFB-22)
    val count: Int = 0,                 // MORE: wie viele Einträge weggelassen sind
    val compact: Boolean = false,       // LESSON: kompakte Sicht, eine Zeile; start = „08:00–08:45“, end und detail leer
)

data class Screen(
    val title: String,
    val date: String = "",
    val kidName: String = "",           // "" = Kinderzeile ausblenden
    val kidPos: String = "",            // "1/2"
    val canSwitch: Boolean = false,     // ◀ ▶ anzeigen
    val rows: List<Row> = emptyList(),
    /** Index in [rows] der Stunde, die bei knappem Platz oben stehen soll (Rules.lessonFocus); -1: keine Stundenliste von heute. */
    val focus: Int = -1,
    val empty: String = "",
    val error: String = "",
    val status: String = "",
    val action: EmptyAction = EmptyAction.REFRESH,
    val theme: ThemeState = ThemeState("standard"),
)

object Present {
    val ICONS = mapOf("news" to Texte.symbolNachrichtDesTages, "message" to Texte.symbolMitteilung,
        "cancel" to Texte.symbolEntfall, "change" to Texte.symbolAenderung, "exam" to Texte.symbolTest,
        "homework" to Texte.symbolHausuebung, "absence" to Texte.symbolAbwesenheit, "entry" to Texte.symbolEintrag)
    val KIND_ACCENT = mapOf("news" to Accent.BLUE, "message" to Accent.BLUE, "cancel" to Accent.RED,
        "change" to Accent.ORANGE, "exam" to Accent.PURPLE, "homework" to Accent.ORANGE, "absence" to Accent.RED,
        "entry" to Accent.GRAY)

    fun allKids(accounts: List<AccountView>, aliases: Map<String, String>): List<Kid> =
        accounts.flatMap { a ->
            a.data.children.map { cd ->
                Kid(a.id, a.user, cd, aliases["${a.id}:${cd.child.id}"]?.takeIf { it.isNotBlank() } ?: cd.child.name)
            }
        }

    /** "alle" / "" → alle; sonst Schüler-ID, Konto:ID oder Namensanfang (Vor- oder Nachname). */
    fun selectKids(kids: List<Kid>, kidSpec: String): List<Kid> {
        val s = Rules.kidForWidget(kids.map { it.key }, kidSpec).trim().lowercase()   // genau ein Kind: dieses, was auch gespeichert ist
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

    /** Hauptsatz und Bedienhinweis (Texte.hinweis…): mit einem Leerzeichen, ein leerer Hinweis entfällt. */
    private fun mitHinweis(haupt: String, hinweis: String) = if (hinweis.isEmpty()) haupt else "$haupt $hinweis"

    /** Was alle Arten brauchen, einmal aus den Daten gerechnet. */
    private class Base(
        val kind: WidgetKind, val accounts: List<AccountView>, aliases: Map<String, String>, val display: Display,
        val spec: WidgetSpec, val now: LocalDateTime, val loading: Boolean, look: Look,
    ) {
        val todayText = Rules.shortDate(now.toLocalDate())
        val all = allKids(accounts, aliases)
        val kids = selectKids(all, spec.kid)
        val relevant = if (kids.isEmpty() || spec.isAll) accounts else accounts.filter { a -> kids.any { it.accountId == a.id } }
        val status = status(relevant, now, loading)
        /** Fehler aller Zugänge, nicht nur der gezeigten: ein kaputter Zugang fällt in jedem Widget auf (TD-54). */
        val error = if (loading) "" else accountErrors(accounts, accounts.size > 1)
        val noData = mitHinweis(Texte.leerKeineDaten, Texte.hinweisZumLaden)
        val missingText = mitHinweis(Texte.leerKeinKind, Texte.hinweisKind)
        /** Festes Kind nicht (mehr) vorhanden – aber nur, wenn sein Zugang schon Daten hat. */
        val missing: Boolean = run {
            val kidAccount = spec.kid.substringBefore(':', "")
            !spec.isAll && kids.isEmpty() && all.isNotEmpty() &&
                (accounts.none { it.id == kidAccount } || accounts.any { it.id == kidAccount && it.data.children.isNotEmpty() })
        }
        val theme = themeFor(displayedKids(kind, kids, spec), look, now)
        val action = if (missing) EmptyAction.CONFIGURE else EmptyAction.REFRESH

        /** Das Kind fehlt: immer der Hinweis, nie die Einträge anderer Zugänge (RFB-22). */
        fun missingScreen(date: String) =
            Screen(kind.title, date, empty = missingText, action = EmptyAction.CONFIGURE, error = error, status = status, theme = theme)
    }

    fun screen(
        kind: WidgetKind, accounts: List<AccountView>, aliases: Map<String, String>, display: Display,
        spec: WidgetSpec, now: LocalDateTime, loading: Boolean = false, look: Look = Look(), size: NextSize = NextSize(),
    ): Screen {
        if (accounts.isEmpty())
            return Screen(kind.title, empty = mitHinweis(Texte.leerNichtEingerichtet, Texte.hinweisNichtEingerichtet),
                action = EmptyAction.SETUP, theme = themeFor(emptyList(), look, now))
        val b = Base(kind, accounts, aliases, display, spec, now, loading, look)
        return when (kind) {
            WidgetKind.OVERVIEW -> overviewScreen(b)
            WidgetKind.MESSAGES -> messagesScreen(b)
            WidgetKind.COMBINED -> listScreen(b)
            WidgetKind.NEXT -> nextScreen(b, size)
            WidgetKind.TIMETABLE, WidgetKind.HOMEWORK, WidgetKind.EXAMS, WidgetKind.CLASSREG, WidgetKind.ABSENCES ->
                sectionScreen(b, requireNotNull(kind.section))
        }
    }

    // ------------------------------------------------------------------ eine Funktion je Widget-Art

    private fun overviewScreen(b: Base): Screen {
        if (b.missing) return b.missingScreen(b.todayText)
        val shown = if (b.spec.isAll) b.accounts else b.relevant
        // Jeder Eintrag merkt sich seinen Zugang: ein Tipp öffnet das WebUntis dieses Zugangs (RFB-22)
        val kidSource = IdentityHashMap<ChildData, String>()
        val data = b.kids.map { k -> k.data.copy(child = k.data.child.copy(name = k.name)).also { kidSource[it] = k.accountId } }
        val msgSource = IdentityHashMap<Message, String>()
        for (a in shown) for (m in a.data.messages) msgSource[m] = a.id
        val msgs = shown.flatMap { it.data.messages }.distinctBy { it.kind to it.id }
        val items = Rules.overview(data, msgs, b.now, sourceOfChild = { kidSource[it].orEmpty() }, sourceOfMessage = { msgSource[it].orEmpty() })
        val names = if (b.kids.size in 1..3 && b.all.size > 1) b.kids.joinToString(", ") { it.firstName } else ""
        return Screen(
            Texte.bereichUebersicht, b.todayText, kidName = names, rows = items.map { overviewRow(it, it.source) },
            empty = if (b.all.isEmpty()) b.noData else Texte.leerUebersicht,
            error = b.error, status = b.status, theme = b.theme,
        )
    }

    private fun messagesScreen(b: Base): Screen {
        if (b.missing) return b.missingScreen(b.todayText)
        // Mitteilungen gehören zum Zugang: alle gezeigten Zugänge zusammen, ohne Wechsel
        val shown = if (b.spec.isAll) b.accounts else b.relevant
        val rows = messageRowsOf(shown.flatMap { a -> a.data.messages.map { a.id to it } }, b.now, b.spec.hideRead)
        val names = if (b.kids.size in 1..3 && b.all.size > 1 && !b.spec.isAll) b.kids.joinToString(", ") { it.firstName } else ""
        val msgError = messagesError(shown, b.accounts.size > 1)
        return Screen(
            b.kind.title, b.todayText, kidName = names, rows = rows,
            // Hinweis, darunter die rote Zeile (TD-54)
            empty = if (b.all.isEmpty() && msgError.isEmpty()) b.noData else emptyText(Section.MESSAGES, b.spec),
            error = listOf(msgError, b.error).filter { it.isNotEmpty() }.joinToString("\n"),
            status = b.status, theme = b.theme,
        )
    }

    /** Kein Kind zu zeigen (keins eingerichtet oder gewählt): Hinweis statt Zeilen. */
    private fun noKidScreen(b: Base): Screen =
        Screen(b.kind.title, if (b.kind == WidgetKind.TIMETABLE) "" else b.todayText,
            empty = if (b.missing) b.missingText else b.noData, action = b.action,
            error = b.error, status = b.status, theme = b.theme)

    /** Die Kinderzeile im Kopf: Name nur bei mehreren Kindern insgesamt, Stand „n/m“ nur bei mehreren gezeigten. */
    private class KidHead(val kid: Kid, val name: String, val pos: String, val canSwitch: Boolean)

    private fun kidHead(b: Base): KidHead {
        val idx = Math.floorMod(b.spec.index, b.kids.size)
        return KidHead(b.kids[idx], if (b.all.size > 1) b.kids[idx].name else "",
            if (b.kids.size > 1) Texte.kopfKindNummer(idx + 1, b.kids.size) else "", b.kids.size > 1)
    }

    /** Ein Bereich: Stundenplan, Hausübungen, Tests, Klassenbuch oder Abwesenheiten, je Kind (Wechsel mit ◀ ▶). */
    private fun sectionScreen(b: Base, section: Section): Screen {
        if (b.kids.isEmpty()) return noKidScreen(b)
        val h = kidHead(b)
        val d = sectionData(section, h.kid, b.accounts, b.display, b.spec, b.now)
        var empty = d.empty
        var err = b.error
        val sectionError = sectionError(section, h.kid, b.accounts)
        if (sectionError == Rules.CLASSREG_NOT_OFFERED) {
            empty = sectionError   // kein Fehler, und „keine Einträge“ wüssten wir nicht
        } else if (!sectionError.isNullOrEmpty()) {
            // Hinweis bleibt, die rote Zeile steht darunter (TD-54, wie Linux und Windows)
            err = listOf(Texte.fehlerBereichZeile(section.title, sectionError), err).filter { it.isNotEmpty() }.joinToString("\n")
            if (noTimetableAndError(section, h.kid)) empty = ""
        }
        return Screen(
            d.title, d.date.ifEmpty { if (section == Section.TIMETABLE) "" else b.todayText },
            kidName = h.name, kidPos = h.pos, canSwitch = h.canSwitch,
            rows = d.rows, focus = d.focus, empty = empty, error = err, status = b.status, theme = b.theme,
        )
    }

    /** Sammel: die gewählten Bereiche untereinander (wie das Sammelwidget unter Linux). */
    private fun listScreen(b: Base): Screen {
        if (b.kids.isEmpty()) return noKidScreen(b)
        val h = kidHead(b)
        val rows = ArrayList<Row>()
        var focus = -1
        for (sec in b.spec.shownSections) {
            val d = sectionData(sec, h.kid, b.accounts, b.display, b.spec, b.now)
            var empty = d.empty
            var problem = ""
            val sectionError = sectionError(sec, h.kid, b.accounts)
            if (sectionError == Rules.CLASSREG_NOT_OFFERED) {
                empty = sectionError   // kein Fehler, und „keine Einträge“ wüssten wir nicht
            } else if (!sectionError.isNullOrEmpty()) {
                problem = Texte.fehlerBereichZeile(sec.title, sectionError)
                if (noTimetableAndError(sec, h.kid)) empty = ""
            }
            rows += Row(RowType.SECTION, d.heading, titleAccent = Accent.BLUE)
            if (d.focus >= 0) focus = rows.size + d.focus   // der Stundenplan zeigt alle Stunden (list_cut)
            if (d.rows.isEmpty()) {
                if (empty.isNotEmpty()) rows += Row(RowType.NOTE, empty, titleAccent = Accent.GRAY, accountId = h.kid.accountId)
            } else {
                val (shown, more) = Rules.listCut(sec.key, d.rows.size)
                rows += d.rows.take(shown)
                if (more > 0) rows += Row(RowType.MORE, Rules.moreText(more), accountId = h.kid.accountId, count = more)
            }
            // Je Abschnitt unter seinem Hinweis bzw. seiner Liste, nicht gesammelt am Ende (TD-54)
            if (problem.isNotEmpty()) rows += Row(RowType.NOTE, problem, titleAccent = Accent.RED, accountId = h.kid.accountId)
        }
        // Mit Kinderzeile (◀ Name n/m ▶) steht im Kopf „Heute“, der Name nur dort; sonst der Vorname
        return Screen(
            if (h.name.isNotEmpty()) Texte.tagtitelHeute else h.kid.firstName, b.todayText,
            kidName = h.name, kidPos = h.pos, canSwitch = h.canSwitch,
            rows = rows, focus = focus, error = b.error, status = b.status, theme = b.theme,
        )
    }

    /**
     * Nächste Stunde: Jetzt, Pause, Dann und Danach des Kindes (Rules.nextLesson), je Kind mit ◀ ▶ wie der Stundenplan. Die
     * kleinen Formen ([size]) zeigen weniger Zeilen und den Stand nur ab dem Vortag.
     */
    private fun nextScreen(b: Base, size: NextSize): Screen {
        if (b.kids.isEmpty()) return noKidScreen(b)
        val h = kidHead(b)
        val view = Rules.nextLesson(h.kid.data.lessons, b.now, b.display.shortNames, fetchedAt(b.relevant))
        val timetableError = h.kid.data.errors[Section.TIMETABLE.key].orEmpty()
        // Ohne Stunden und mit Fehler wüssten wir nicht, dass nichts ansteht: dann steht nur die rote Zeile (wie der Stundenplan)
        val unknown = view.state == "none" && h.kid.data.lessons.isEmpty() && timetableError.isNotEmpty()
        val rows = if (unknown) emptyList() else nextRows(view, b.display, size, h.kid.accountId)
        val err = if (timetableError.isEmpty()) b.error
        else listOf(Texte.fehlerBereichZeile(Section.TIMETABLE.title, timetableError), b.error).filter { it.isNotEmpty() }.joinToString("\n")
        return Screen(
            b.kind.title, b.todayText, kidName = if (size.narrow) Rules.firstName(h.name) else h.name, kidPos = h.pos, canSwitch = h.canSwitch,
            rows = rows, error = err,
            status = if (b.loading || !size.small || view.standOld) b.status else "", theme = b.theme,
        )
    }

    /**
     * Wann sich ein Widget „Nächste Stunde“ mit dieser Einstellung das nächste Mal ändert (Rules.nextChange für das Kind, das es
     * gerade zeigt), ohne neue Daten – der Zeitpunkt für den Wecker. Ohne Kind: Mitternacht.
     */
    fun nextChangeOf(accounts: List<AccountView>, aliases: Map<String, String>, spec: WidgetSpec, now: LocalDateTime): LocalDateTime {
        val kids = selectKids(allKids(accounts, aliases), spec.kid)
        if (kids.isEmpty()) return now.toLocalDate().plusDays(1).atStartOfDay()
        return Rules.nextChange(kids[Math.floorMod(spec.index, kids.size)].data.lessons, now)
    }

    /** Die Zeilen von „Nächste Stunde“: Überschrift (Schluss, keine Stunden bis …), dann Jetzt/Pause, Dann, Danach – höchstens [NextSize.rows]. */
    fun nextRows(view: NextView, display: Display, size: NextSize, accountId: String = ""): List<Row> {
        val rows = ArrayList<Row>()
        // fett in ink wie auf allen Plattformen (kein Akzent: die Überschriften des Sammelwidgets bleiben blau); auch allein, wenn nichts mehr ansteht
        if (view.head.isNotEmpty()) rows += Row(RowType.SECTION, view.head, titleAccent = Accent.NONE, accountId = accountId)
        for (r in view.rows) {
            val now = r.key == "now"
            val label = if (size.narrow) "" else r.label
            if (r.key == "pause") {
                rows += Row(RowType.NEXT, if (size.narrow) "${r.label} ${r.whenText}" else r.whenText, titleAccent = Accent.GRAY,
                    left = label, accountId = accountId)
                continue
            }
            val changed = r.sign.isNotEmpty() && !r.strike
            // schmal: „Jetzt · bis 09:35“ in einer Zeile (ohne die Nummer der Stunde), sonst die Zeit der Zeile
            val time = if (size.narrow && now) Texte.naechsteBis(Rules.hhmm(r.end)) else r.whenText
            // schmal und entfallen oder geändert: eine Zeile unter dem Fach mit Beschriftung, Zeichen und Wort (ohne „statt …“,
            // ohne Zeit, ohne Trennpunkt, sonst bricht sie um), damit jede Zeile höchstens zwei Zeilen hoch ist
            val stacked = size.narrow && (r.strike || changed)
            // schmal nach Schluss oder vor der Schule trägt die Überschrift das „Dann“: dann steht nur die Zeit („morgen 08:00“)
            val labelled = size.narrow && !(view.head.isNotEmpty() && !now && time.isNotEmpty())
            val where = if (size.narrow) listOf(if (labelled) r.label else "", time).filter { it.isNotEmpty() }.joinToString(" · ") else time
            val word = "${r.sign} ${r.change}"
            rows += Row(
                RowType.NEXT, r.subject, titleAccent = if (r.strike) Accent.RED else Accent.NONE, current = now,
                bar = when { r.strike -> Accent.RED; changed -> Accent.ORANGE; now -> Accent.BLUE; else -> Accent.NONE },
                left = label, strike = r.strike,
                extra = if (display.showTeacher && !r.strike && !size.narrow) r.teacher else "",
                right = if (r.strike) (if (stacked) "" else word) else r.room,
                rightAccent = when { r.strike -> Accent.RED; r.roomAccent == "change" -> Accent.ORANGE; else -> Accent.NONE },
                detail = if (stacked) "" else where,
                note = when {
                    stacked -> "${r.label} ${r.sign} ${r.change.substringBefore(" statt")}"
                    changed -> word
                    else -> ""
                },
                noteAccent = if (r.strike) Accent.RED else Accent.ORANGE, accountId = accountId,
            )
        }
        return rows.take(size.rows)
    }

    // ------------------------------------------------------------------ Inhalt eines Bereichs

    /** Inhalt eines Bereichs für ein Kind: Kopf, Zeilen, Text ohne Einträge; heading = Überschrift in der Liste. */
    private class SectionData(val title: String, val date: String, val rows: List<Row>, val empty: String,
                              val heading: String, val focus: Int = -1)

    /**
     * Text eines Bereichs ohne Einträge. Wird etwas ausgeblendet, behauptet er nicht „in den letzten 30 Tagen“.
     */
    private fun emptyText(section: Section, spec: WidgetSpec): String = when {
        section == Section.ABSENCES && spec.hideExcused > 0 -> Texte.leerAbwesenheitenAktuell
        section == Section.MESSAGES && spec.hideRead > 0 -> Texte.leerMitteilungenNeu
        else -> section.empty
    }

    private fun sectionData(section: Section, kid: Kid, accounts: List<AccountView>, display: Display, spec: WidgetSpec,
                            now: LocalDateTime): SectionData = when (section) {
        Section.TIMETABLE -> {
            val view = Rules.pickDay(kid.data.lessons, now)
            SectionData(view?.title ?: section.title, view?.dateText ?: "",
                timetableRows(view, display, now, kid.accountId, spec.compact), section.empty,
                if (view != null) Texte.sammelStundenplanTitel(view.title, view.dateText) else section.title,
                if (view != null && view.isToday) Rules.lessonFocus(view.lessons, now) else -1)
        }
        Section.HOMEWORK -> SectionData(section.title, "", homeworkRows(kid, now, spec.overdue), section.empty, section.title)
        Section.EXAMS -> SectionData(section.title, "", examRows(kid, now), section.empty, section.title)
        Section.CLASSREG -> SectionData(section.title, "", classregRows(kid, now), section.empty, section.title)
        Section.ABSENCES -> SectionData(section.title, "", absenceRows(kid, now, spec.hideExcused), emptyText(section, spec), section.title)
        Section.MESSAGES -> {
            val acc = accounts.first { it.id == kid.accountId }
            SectionData(section.title, "", messageRows(acc.data.messages, now, kid.accountId, spec.hideRead),
                emptyText(section, spec), section.title)
        }
    }

    /**
     * Stundenplan ohne eine einzige Stunde und mit Fehler: „Keine Stunden in den nächsten zwei Wochen“ wüssten wir nicht,
     * deshalb steht nur die rote Zeile (wie Linux und Windows).
     */
    private fun noTimetableAndError(section: Section, kid: Kid): Boolean =
        section == Section.TIMETABLE && kid.data.lessons.isEmpty()

    private fun sectionError(section: Section, kid: Kid, accounts: List<AccountView>): String? =
        if (section == Section.MESSAGES) accounts.first { it.id == kid.accountId }.data.messagesError
        else kid.data.errors[section.key]

    // ------------------------------------------------------------------ Fehler und Stand

    /** Fehler beim Laden der Mitteilungen (gilt je Zugang). */
    fun messagesError(accounts: List<AccountView>, multi: Boolean): String =
        accounts.filter { it.data.error.isEmpty() && it.data.messagesError.isNotEmpty() }.take(2)
            .joinToString("\n") { if (multi) Texte.fehlerMitteilungenZeileKonto(it.user, it.data.messagesError) else Texte.fehlerMitteilungenZeile(it.data.messagesError) }

    fun accountErrors(accounts: List<AccountView>, multi: Boolean): String =
        accounts.filter { it.data.error.isNotEmpty() }.take(2)
            .joinToString("\n") { if (multi) Texte.fehlerKontoZeile(it.user, it.data.error) else Texte.fehlerZeile(it.data.error) }

    /** Zeitpunkt des letzten Abrufs, bei mehreren Zugängen des ältesten; ohne Abruf null. */
    fun fetchedAt(accounts: List<AccountView>): LocalDateTime? =
        accounts.map { it.data.fetchedAt }.filter { it > 0 }.minOrNull()
            ?.let { Instant.ofEpochMilli(it).atZone(ZoneId.systemDefault()).toLocalDateTime() }

    /** Der Stand-Text eines Widgets (Rules.standText) und ob er ab dem Vortag ist; läuft ein Abruf, „Aktualisiere …“. */
    fun standOf(accounts: List<AccountView>, now: LocalDateTime, loading: Boolean): Pair<String, Boolean> =
        if (loading) Texte.statusAktualisiere to false else Rules.standText(fetchedAt(accounts), now)

    fun status(accounts: List<AccountView>, now: LocalDateTime, loading: Boolean): String = standOf(accounts, now, loading).first

    // ------------------------------------------------------------------ Zeilen

    /**
     * Stunden. Entfall (RFE-3, wie unter Linux): Fach durchgestrichen und rot, Balken und Pill rot, der Rest der Zeile
     * (Uhrzeit, Lehrkraft, Raum) in faded; das Fach einer entfallenen, schon vergangenen Stunde bleibt rot. Sonst
     * vergangene Stunden: die Zeile in faded, nur die Raumänderung bleibt orange (wie room_col unter Linux).
     */
    fun timetableRows(view: DayView?, display: Display, now: LocalDateTime, accountId: String = "", compact: Boolean = false): List<Row> {
        val v = view ?: return emptyList()
        val nowMin = now.hour * 60 + now.minute
        val grid = v.lessons.any { it.periodFrom.isNotEmpty() }
        if (compact) return v.lessons.map { l ->
            val c = Rules.compactLine(l, now, display.shortNames, grid)
            Row(RowType.LESSON, c.subject, titleAccent = c.subjectAccent, faded = c.faded, current = c.current, bar = c.bar,
                period = if (grid) c.period else null, start = c.time, strike = c.strike, right = c.room, rightAccent = c.roomAccent,
                pill = c.pill, pillAccent = c.pillAccent, accountId = accountId, compact = true)
        }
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
            else if (l.periodTo.isEmpty() || l.periodTo == l.periodFrom) l.periodFrom else Texte.vonBis(l.periodFrom, l.periodTo)
            val subject = if (display.shortNames) l.subject.ifEmpty { l.subjectLong } else l.subjectLong.ifEmpty { l.subject }
            val parts = ArrayList<String>()
            if (display.showTeacher) {
                var t = if (display.shortNames) l.teacher.ifEmpty { l.teacherLong } else l.teacherLong.ifEmpty { l.teacher }
                if (l.teacherChanged && l.teacherOrg.isNotEmpty()) t = (if (t.isNotEmpty()) "$t " else "") + Texte.stundeLehrkraftStatt(l.teacherOrg)
                if (t.isNotEmpty()) parts += t
            }
            if (l.roomChanged && l.roomOrg.isNotEmpty() && l.roomOrg != l.room) parts += Texte.stundeRaumStatt(l.roomOrg)
            if (l.info.isNotEmpty()) parts += l.info
            val tag = Rules.lessonTag(l)
            val pillAccent = when {
                l.cancelled -> Accent.RED
                l.exam -> Accent.PURPLE
                tag.isNotEmpty() -> Accent.ORANGE
                else -> Accent.NONE
            }
            Row(
                RowType.LESSON, subject, titleAccent = if (l.cancelled) Accent.RED else Accent.NONE,
                faded = past || l.cancelled, current = isNow, bar = bar, period = period,
                start = Rules.hhmm(l.start), end = Rules.hhmm(l.end), strike = l.cancelled,
                detail = parts.joinToString(" · "),
                detailAccent = if (l.changed && !l.cancelled && !past) Accent.ORANGE else Accent.NONE,
                right = l.room.ifEmpty { l.roomLong },
                rightAccent = if (l.roomChanged && !l.cancelled) Accent.ORANGE else Accent.NONE,
                pill = if (tag == Texte.tagRaumaenderung) Texte.stundeMarkeRaumKurz else tag, pillAccent = pillAccent,
                accountId = accountId,
            )
        }
    }

    fun homeworkRows(kid: Kid, now: LocalDateTime, overdue: Boolean = false): List<Row> {
        val today = now.toLocalDate()
        return Rules.homeworkView(kid.data.homework, today, overdue).map { h ->
            val accent = Rules.homeworkAccent(h, today)
            Row(RowType.ITEM, if (h.completed) Texte.hausuebungErledigt(h.subject) else h.subject, faded = h.completed, bar = accent,
                left = Rules.dayLabel(h.dueDate, today), leftAccent = accent,
                detail = if (h.remark.isNotEmpty()) Texte.hausuebungTextMitBemerkung(h.text, h.remark) else h.text, accountId = kid.accountId)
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
            Row(RowType.ITEM, c.title.ifEmpty { Texte.klassenbuchEintragStandard }, left = Rules.dayLabel(c.date, today), right = c.subject,
                detail = c.text, accountId = kid.accountId)
        }
    }

    /** Abwesenheiten und Verspätungen der letzten 30 Tage; nicht entschuldigte in Rot. [hideExcused]: Tage, 0 = nie. */
    fun absenceRows(kid: Kid, now: LocalDateTime, hideExcused: Int = Rules.HIDE_EXCUSED_DAYS): List<Row> {
        val today = now.toLocalDate()
        return Rules.classregView(kid.data.classreg, today, entries = false, hideExcused = hideExcused).map { c ->
            val accent = if (c.excused == false) Accent.RED else Accent.NONE
            val time = if (c.start != 0) Texte.vonBis(Rules.hhmm(c.start), Rules.hhmm(c.end)) else ""
            val art = if (c.kind == "late") Texte.abwesenheitVerspaetung else Texte.abwesenheitAbwesend
            val title = if (c.title.isNotEmpty() && c.title != Texte.abwesenheitVerspaetung) Texte.abwesenheitMitTitel(art, c.title) else art
            Row(RowType.ITEM, title, bar = accent, left = Rules.dayLabel(c.date, today), right = c.status,
                rightAccent = accent, detail = listOf(time, c.text).filter { it.isNotEmpty() }.joinToString(" · "),
                accountId = kid.accountId)
        }
    }

    /** Nachrichten des Tages (★) und Mitteilungen (✉); Ungelesenes mit Balken in accent. Alle Zeilen für einen Zugang. */
    fun messageRows(messages: List<Message>, now: LocalDateTime, accountId: String = "", hideRead: Int = Rules.HIDE_READ_DAYS): List<Row> =
        messageRowsOf(messages.map { accountId to it }, now, hideRead)

    /** Wie [messageRows] für Nachrichten mehrerer Zugänge: jede Zeile trägt ihren eigenen Zugang (RFB-22). */
    fun messageRowsOf(messages: List<Pair<String, Message>>, now: LocalDateTime, hideRead: Int = Rules.HIDE_READ_DAYS): List<Row> {
        val today = now.toLocalDate()
        return Rules.messagesViewOf(messages, today, hideRead = hideRead) { it.second }.map { (accountId, m) ->
            val news = m.kind == "news"
            val accent = if (news || m.unread) Accent.BLUE else Accent.NONE
            Row(RowType.ITEM, m.subject.ifEmpty { if (news) Texte.mitteilungNachrichtDesTages else Texte.mitteilungStandard },
                icon = ICONS[m.kind] ?: Texte.symbolMitteilung, iconAccent = if (accent == Accent.NONE) Accent.GRAY else accent, bar = accent,
                left = Rules.dayLabel(m.date, today), leftAccent = accent,
                right = m.sender, detail = m.preview, accountId = accountId)
        }
    }

    fun overviewRow(it: OverviewItem, accountId: String = ""): Row {
        val accent = KIND_ACCENT[it.kind] ?: Accent.GRAY
        return Row(RowType.ITEM, it.title, icon = ICONS[it.kind] ?: Texte.symbolStandard, iconAccent = accent, bar = accent,
            left = Rules.cut(it.child, 7), leftAccent = accent, detail = it.detail, accountId = accountId)
    }
}
