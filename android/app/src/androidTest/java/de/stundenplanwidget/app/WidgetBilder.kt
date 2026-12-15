package de.stundenplanwidget.app

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Rect
import android.view.View
import android.view.ViewGroup
import android.widget.BaseAdapter
import android.widget.FrameLayout
import android.widget.ListView
import android.widget.RemoteViews
import android.widget.TextView
import android.util.Log
import android.util.TypedValue
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.Accent
import de.stundenplanwidget.app.core.Feste
import de.stundenplanwidget.app.core.Row
import de.stundenplanwidget.app.core.Untis
import de.stundenplanwidget.app.core.UntisException
import de.stundenplanwidget.app.core.WidgetKind
import de.stundenplanwidget.app.core.WidgetSpec
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.time.LocalDateTime
import java.time.ZoneId

/**
 * Bilder der Android-Widgets für die Website, gegen tools/mock_untis.py. Läuft nur mit den
 * Argumenten bilder=hell|dunkel und motive=<design>@<JJJJ-MM-TT>T<hh:mm>[,…]; aufgerufen von
 * tools/android_bilder.sh. Je Motiv entsteht files/bilder/android-<widget>-<design>-<hell|dunkel>.png,
 * beim Design „standard“ für alle neun Widgets (das Sammelwidget kompakt, wie es neu eingerichtet wird) samt den Ausschnitten für „Farben und Zeichen“
 * (android-<widget>_<zeichen>-…) und die Einstellung „Design“ der App, sonst für den Stundenplan
 * (Weihnachten und Neujahr: für die Tests).
 *
 * Die Widgets werden wie auf dem Startbildschirm aus ihren RemoteViews aufgebaut; nur die Liste,
 * die dort der RemoteViewsService füllt, füllt der Test selbst mit denselben Zeilen (RowViews).
 */
@RunWith(AndroidJUnit4::class)
class WidgetBilder {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val args get() = InstrumentationRegistry.getArguments()
    private val mock: String get() = args.getString("mock") ?: "http://10.0.2.2:8765"

    /** Name im Dateinamen, Art, größte Höhe in dp, Ausschnitte: Zeichen → passende Zeile. */
    private class Motiv(val name: String, val art: WidgetKind, val hoehe: Int = HOCH, val zeichen: Map<String, (Row) -> Boolean> = emptyMap(),
                        val kompakt: Boolean = false, val ueberfaellig: Boolean = false,
                        val laufendeStundeOben: Boolean = false, val breite: Int = BREITE, val fest: Boolean = false)

    private val widgets = listOf(
        Motiv("stundenplan", WidgetKind.TIMETABLE, zeichen = mapOf(
            "entfall" to { r -> r.pill == "Entfall" }, "vertretung" to { r -> r.pill == "Vertretung" },
            "raum" to { r -> r.pill == "Raum" }, "pruefung" to { r -> r.pill == "Prüfung" },
            "laeuft" to { r -> r.current }, "vorbei" to { r -> r.faded },
        )),
        Motiv("hausuebungen", WidgetKind.HOMEWORK, zeichen = mapOf(
            "bald" to { r -> r.bar == Accent.ORANGE }, "erledigt" to { r -> r.faded },
        )),
        Motiv("tests", WidgetKind.EXAMS, zeichen = mapOf("bald" to { r -> r.bar == Accent.PURPLE })),
        Motiv("klassenbuch", WidgetKind.CLASSREG, zeichen = mapOf("eintrag" to { r -> r.title == "Mitarbeit" })),
        Motiv("abwesenheiten", WidgetKind.ABSENCES, zeichen = mapOf(
            "offen" to { r -> r.bar == Accent.RED }, "verspaetung" to { r -> r.title.startsWith("Verspätung") },
        )),
        Motiv("mitteilungen", WidgetKind.MESSAGES, zeichen = mapOf(
            "nachricht" to { r -> r.icon == "★" }, "ungelesen" to { r -> r.icon == "✉" && r.bar == Accent.BLUE },
            "gelesen" to { r -> r.icon == "✉" && r.bar == Accent.NONE },
        )),
        // Das Sammelwidget kompakt (die Vorgabe für neue Sammelwidgets); die Liste ist lang, das Bild zeigt nur den oberen Teil (660 dp); auf der Website blendet ihn CSS unten aus.
        Motiv("sammelwidget", WidgetKind.COMBINED, hoehe = 660, kompakt = true),
        // Kompakt (eine Zeile je Stunde), Hausübungen mit überfälligen (rot, ganz oben) und der Stundenplan mit wenig Höhe:
        // die laufende Stunde steht oben (der Test scrollt wie das Widget nach dem Zeichnen, setSelectionFromTop)
        Motiv("stundenplan_kompakt", WidgetKind.TIMETABLE, kompakt = true),
        Motiv("hausuebungen_ueberfaellig", WidgetKind.HOMEWORK, ueberfaellig = true, zeichen = mapOf(
            "rot" to { r -> r.bar == Accent.RED },
        )),
        Motiv("stundenplan_laufende_stunde", WidgetKind.TIMETABLE, hoehe = 250, laufendeStundeOben = true),
        // Die Übersicht ist lang: Das Bild zeigt nur die Zeilen, die in 520 dp passen; die Ausschnitte
        // kommen aus der ganzen Liste.
        // Nächste Stunde (Jetzt, Dann mit Entfall, Danach mit Vertretung); die Zustände über den Tag und die kleine Form: naechsteStundeZustaende
        Motiv("naechste_stunde", WidgetKind.NEXT, hoehe = 300, zeichen = mapOf(
            "entfall" to { r -> r.strike }, "aenderung" to { r -> r.note.startsWith("⇄") }, "laeuft" to { r -> r.current },
        )),
        Motiv("uebersicht", WidgetKind.OVERVIEW, hoehe = 520, zeichen = mapOf(
            "nachricht" to "★", "mitteilung" to "✉", "entfall" to "✗", "vertretung" to "⇄",
            "test" to "✎", "hausuebung" to "☐", "abwesenheit" to "⚑", "eintrag" to "☰",
        ).mapValues { (_, symbol) -> { r: Row -> r.icon == symbol } }),
    )

    @Test
    fun bilder() {
        val modus = args.getString("bilder")
        assumeTrue("nur mit -e bilder hell|dunkel", modus == "hell" || modus == "dunkel")
        val motive = checkNotNull(args.getString("motive")) { "-e motive <design>@<JJJJ-MM-TT>T<hh:mm>[,…]" }

        val ordner = File(ctx.filesDir, "bilder").apply { mkdirs() }
        try {
            for (motiv in motive.split(",")) {
                val (name, zeit) = motiv.split("@")
                aufnehmen(name, LocalDateTime.parse(zeit), "$modus", ordner)
            }
            args.getString("zustaende")?.takeIf { it.isNotEmpty() }?.let { naechsteStundeZustaende(modus!!, it, ordner) }
        } finally {
            mockStellen("bilder=0&heute=0")
        }
    }

    /** motiv: das Design, bei einem zweiten Bild mit Zusatz („advent_werktag“ → android-stundenplan_werktag-advent-…). */
    private fun aufnehmen(motiv: String, jetzt: LocalDateTime, modus: String, ordner: File) {
        val design = motiv.substringBefore('_')
        val zusatz = motiv.removePrefix(design)
        val env = umgebung(design, jetzt)

        // Weihnachten und Neujahr liegen in den Ferien: dort die Tests, kein voller Stundenplan
        val einzeln = if (design == "weihnachten" || design == "neujahr") "tests" else "stundenplan"
        val auswahl = if (design == "standard") widgets else widgets.filter { it.name == einzeln }
        for ((i, m) in auswahl.withIndex()) {
            if (m.kompakt || m.ueberfaellig)
                WidgetPrefs.save(ctx, 9000 + i, WidgetSpec(compact = m.kompakt, overdue = m.ueberfaellig))
            val screen = WidgetRenderer.screen(ctx, env, 9000 + i, m.art)
            val erwartet = if (design == "advent") "weihnachten" else design
            check(screen.theme.key == erwartet) { "$design am $jetzt zeigt das Design ${screen.theme.key}" }
            val zeichen = if (design == "standard") m.zeichen else emptyMap()
            zeichnen(env, 9000 + i, Motiv(m.name + zusatz, m.art, m.hoehe, laufendeStundeOben = m.laufendeStundeOben), zeichen, "$design-$modus", ordner)
        }
        if (design == "standard") einstellung("$design-$modus", ordner)
    }

    /** Konto, Abruf (mit dem Stichtag als „heute“ und „Stand 09:50“), Design und Zeitpunkt wie auf dem Startbildschirm. */
    private var geladen: List<Any>? = null   // Design, Tag und Abruf, für die Konto und Zwischenspeicher schon stehen

    private fun umgebung(design: String, jetzt: LocalDateTime, vortag: Boolean = false, benutzer: String = "eltern", nachmittags: Boolean = false): WidgetRenderer.Env {
        val tag = jetzt.toLocalDate()
        // Die Zustände eines Tages teilen sich den Abruf (er dauert im Emulator Sekunden): nur die Uhrzeit ist anders
        if (geladen == listOf(design, tag, vortag, benutzer, nachmittags)) {
            val cfg = Settings.load(ctx)
            return WidgetRenderer.Env(cfg, Repository.views(ctx, cfg), false, jetzt)
        }
        geladen = listOf(design, tag, vortag, benutzer, nachmittags)
        mockStellen("bilder=1&ueberfaellig=1&heute=" + (tag.year * 10000 + tag.monthValue * 100 + tag.dayOfMonth))

        ctx.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().clear().commit()
        val acc = Settings.saveAccount(ctx, Account(Settings.newAccountId(ctx), mock, "gym-musterstadt", benutzer), "geheim")
        // Wie Repository.refresh, aber mit dem Stichtag als „heute“ und „Stand 09:50“
        val stand = tag.minusDays(if (vortag) 1 else 0).atTime(if (vortag) 16 else if (nachmittags) 15 else 9, if (vortag) 30 else 50).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
        val daten = beiNetzfehlerNochmal("Abruf") { Untis.fetchAccount(mock, "gym-musterstadt", benutzer, "geheim", today = tag, nowMillis = stand) }
        check(daten.error.isEmpty() && daten.children.all { it.errors.isEmpty() }) { "Abruf vom Mock-Server fehlgeschlagen" }
        Repository.save(ctx, acc, daten)

        val fest = when (design) {
            "advent", "weihnachten" -> "weihnachten"
            "chanukka" -> "chanukka"
            "ramadan", "zuckerfest" -> "ramadan"
            else -> ""
        }
        Settings.saveTheme(ctx, if (design == "standard" || design in Feste.COLOR_THEMES) design else "saisonal", fest, 0)
        if (design == "geburtstag") {
            val max = daten.children.first().child
            Settings.saveKid(ctx, "${acc.id}:${max.id}", null, "%02d.%02d.".format(tag.dayOfMonth, tag.monthValue))
        }
        val cfg = Settings.load(ctx)
        return WidgetRenderer.Env(cfg, Repository.views(ctx, cfg), false, jetzt)
    }

    /**
     * „Nächste Stunde“ über den Tag und in der kleinen Form: das Argument zustaende=<name>@<JJJJ-MM-TT>T<hh:mm>:<Breite>x<Höhe>[,…]
     * (Breite und Höhe in dp, wie sie der Startbildschirm meldet); je Zustand android-naechste_stunde_<name>-<design>-<hell|dunkel>.png, mit „design“
     * nach dem ersten „-“ im Namen (<name>-<design>, sonst standard). Teil des einen Tests [bilder] (tools/android_bilder.sh erwartet „OK (1 test)“).
     */
private fun naechsteStundeZustaende(modus: String, zustaende: String, ordner: File) {
        try {
            for ((i, z) in zustaende.split(",").withIndex()) {
                val (name, rest) = z.split("@")
                val (zeit, groesse) = rest.substringBeforeLast(":").let { it to rest.substringAfterLast(":") }
                val (b, h) = groesse.split("x").map { it.toInt() }
                val design = name.substringAfter('-', "standard")
                val env = umgebung(design, LocalDateTime.parse(zeit), vortag = name.substringBefore('-').endsWith("gestern"),   // Abruf gestern 16:30
                    benutzer = if ("einkind" in name.substringBefore('-')) "max" else "eltern",   // Schülerkonto: ein Kind, keine Kindzeile
                    nachmittags = name.substringBefore('-').contains("schluss"))   // Schluss: Abruf 15:50, nicht 09:50
                val id = 9500 + i
                WidgetRenderer.sizeOverride[id] = b to h
                zeichnen(env, id, Motiv("naechste_stunde_${name.substringBefore('-')}", WidgetKind.NEXT, h, breite = b, fest = true), emptyMap(), "$design-$modus", ordner)
            }
        } finally {
            WidgetRenderer.sizeOverride.clear()
            mockStellen("bilder=0&heute=0")
        }
    }

    /** Die Einstellung „Design“ aus der App, mit gewähltem Ramadan, damit auch die Verschiebung da ist. */
    private fun einstellung(ende: String, ordner: File) {
        geladen = null   // ändert das Design
        Settings.saveTheme(ctx, "saisonal", "ramadan", 0)
        ActivityScenario.launch(SettingsActivity::class.java).use { szene ->
            InstrumentationRegistry.getInstrumentation().waitForIdleSync()
            szene.onActivity { a ->
                val kasten = a.findViewById<View>(R.id.festivals_box)
                val inhalt = kasten.parent as ViewGroup
                val ueberschrift = inhalt.getChildAt(inhalt.indexOfChild(a.findViewById(R.id.theme_group)) - 1)
                val feste = a.findViewById<View>(R.id.festivals)
                val verschiebung = a.findViewById<View>(R.id.offset_box)

                val faktor = 2f / a.resources.displayMetrics.density
                val grund = TypedValue().also { a.theme.resolveAttribute(android.R.attr.colorBackground, it, true) }.data
                val ganz = Bitmap.createBitmap((inhalt.width * faktor).toInt(), (inhalt.height * faktor).toInt(), Bitmap.Config.ARGB_8888)
                Canvas(ganz).apply { drawColor(grund); scale(faktor, faktor); inhalt.draw(this) }
                fun streifen(oben: Int, unten: Int) = Bitmap.createBitmap(
                    ganz, 0, (oben * faktor).toInt(), ganz.width, ((unten - oben) * faktor).toInt())
                speichern(streifen(ueberschrift.top, kasten.top + feste.bottom), ordner, "android-einstellung_design-$ende")
                speichern(streifen(kasten.top + verschiebung.top, kasten.top + verschiebung.bottom), ordner,
                    "android-einstellung_verschiebung-$ende")
            }
        }
    }

    private fun zeichnen(env: WidgetRenderer.Env, id: Int, m: Motiv, zeichen: Map<String, (Row) -> Boolean>,
                         ende: String, ordner: File) {
        val screen = WidgetRenderer.screen(ctx, env, id, m.art)
        val rv = WidgetRenderer.build(ctx, env, id, m.art)
        breite = m.breite

        val dp = ctx.resources.displayMetrics.density
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val parent = FrameLayout(ctx)
            val view = rv.apply(ctx, parent)
            val liste = view.findViewById<ListView>(R.id.list)
            liste.adapter = object : BaseAdapter() {
                override fun getCount() = screen.rows.size
                override fun getItem(position: Int) = screen.rows[position]
                override fun getItemId(position: Int) = position.toLong()
                override fun getView(position: Int, convertView: View?, p: ViewGroup): View =
                    RowViews.build(ctx, screen.rows[position], screen.theme).apply(ctx, p)
            }
            parent.addView(view)

            if (m.fest) {   // so groß, wie der Startbildschirm es dem Widget gibt (die Liste scrollt, was nicht hineinpasst)
                auslegen(parent, view, (m.hoehe * dp).toInt())
                speichern(bild(parent), ordner, "android-${m.name}-$ende")
                return@runOnMainSync
            }

            // Erst sehr hoch auslegen: Dann sind alle Zeilen da, und die passende Höhe steht fest.
            auslegen(parent, view, (HOCH * dp).toInt())
            check(liste.childCount == screen.rows.size) { "${m.name}: nicht alle Zeilen ausgelegt" }
            val ganz = bild(parent)
            for ((name, passt) in zeichen) {
                val i = screen.rows.indexOfFirst(passt)
                check(i >= 0) { "${m.name}: keine Zeile für „$name“" }
                speichern(ausschnitt(ganz, parent, liste.getChildAt(i)), ordner, "android-${m.name}_$name-$ende")
            }

            // So hoch wie die Zeilen, die ganz unter die größte Höhe passen
            val rahmen = (HOCH * dp).toInt() - liste.height   // Kopf, „Stand“ und Rand
            val unten = (0 until liste.childCount).map { liste.getChildAt(it).bottom }
                .lastOrNull { rahmen + it <= m.hoehe * dp } ?: 0
            auslegen(parent, view, rahmen + unten)
            if (m.laufendeStundeOben) {
                check(screen.focus > 0) { "${m.name}: keine laufende Stunde unterhalb der ersten Zeile" }
                liste.setSelectionFromTop(screen.focus, 0)   // das Widget scrollt nach dem Zeichnen dorthin (WidgetRenderer.scrollTarget)
                auslegen(parent, view, rahmen + unten)
                check(liste.firstVisiblePosition == screen.focus) { "${m.name}: die laufende Stunde steht nicht oben" }
            }
            speichern(bild(parent), ordner, "android-${m.name}-$ende")
        }
    }

    private var breite = BREITE   // dp, vom Motiv gesetzt (zeichnen)

    private fun auslegen(parent: FrameLayout, view: View, h: Int) {
        val w = (breite * ctx.resources.displayMetrics.density).toInt()
        view.layoutParams = FrameLayout.LayoutParams(w, h)
        parent.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY),
            View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY))
        parent.layout(0, 0, w, h)
        vorZeichnen(parent)
    }

    /** Das Widget in doppelter Auflösung: 2 Pixel je dp, außerhalb der runden Ecken durchsichtig. */
    private fun bild(v: View): Bitmap {
        val faktor = 2f / ctx.resources.displayMetrics.density
        val bmp = Bitmap.createBitmap(breite * 2, (v.height * faktor).toInt(), Bitmap.Config.ARGB_8888)
        Canvas(bmp).apply { scale(faktor, faktor); v.draw(this) }
        return bmp
    }

    /** Der Teil des Bilds, den `teil` einnimmt, in voller Breite des Widgets innerhalb seines Rands. */
    private fun ausschnitt(ganz: Bitmap, parent: ViewGroup, teil: View): Bitmap {
        val r = Rect(0, 0, teil.width, teil.height)
        parent.offsetDescendantRectToMyCoords(teil, r)
        val faktor = 2f / ctx.resources.displayMetrics.density
        val x = (r.left * faktor).toInt()
        val y = (r.top * faktor).toInt()
        return Bitmap.createBitmap(ganz, x, y, minOf((r.width() * faktor).toInt(), ganz.width - x),
            minOf((r.height() * faktor).toInt(), ganz.height - y))
    }

    private fun speichern(bmp: Bitmap, ordner: File, name: String) {
        File(ordner, "$name.png").outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }

    /**
     * Was Android sonst kurz vor dem Zeichnen im Fenster erledigt: einzeilige, zentrierte Texte
     * an ihren Platz schieben. Ohne Fenster bleibt der Text
     * sonst weit außerhalb des sichtbaren Bereichs.
     */
    private fun vorZeichnen(v: View) {
        if (v is TextView) v.onPreDraw()
        if (v is ViewGroup) for (i in 0 until v.childCount) vorZeichnen(v.getChildAt(i))
    }

    private fun mockStellen(parameter: String) = beiNetzfehlerNochmal("Mock stellen") {
        val c = URL("$mock/_config?$parameter").openConnection() as HttpURLConnection
        c.connectTimeout = 10_000
        c.readTimeout = 20_000
        try {
            check(c.responseCode == 200) { "Mock-Server: ${c.responseCode}" }
        } finally {
            c.disconnect()
        }
    }

    /**
     * Das Netz des Emulators zum Rechner (10.0.2.2) setzt auf Android 15 manchmal für eine Verbindung aus („failed to connect … after
     * 15000ms“), während der Mock längst antwortet (tools/ci/emulator_netz.sh schreibt es mit: das Netz-Protokoll im Bericht der
     * Geräte-Tests). Der Test misst nicht das Netz: Scheitert nur die Verbindung, wird der Aufruf wiederholt (höchstens dreimal,
     * jeder Fehlversuch steht im Logcat); jeder andere Fehler gilt sofort.
     */
    private fun <T> beiNetzfehlerNochmal(was: String, aufruf: () -> T): T {
        var versuch = 1
        while (true) {
            try {
                return aufruf()
            } catch (e: UntisException) {
                if (!e.connection || versuch >= VERSUCHE) throw e
                Log.w("WidgetBilder", "$was: keine Verbindung zum Mock (Versuch $versuch von $VERSUCHE): ${e.message}")
            } catch (e: java.io.IOException) {
                if (versuch >= VERSUCHE) throw e
                Log.w("WidgetBilder", "$was: keine Verbindung zum Mock (Versuch $versuch von $VERSUCHE): ${e.message}")
            }
            versuch++
        }
    }

    private companion object {
        const val VERSUCHE = 3
        const val BREITE = 300   // dp
        const val HOCH = 1600    // dp, höher als jede Liste
    }
}
