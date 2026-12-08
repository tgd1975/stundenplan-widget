package de.stundenplanwidget.app

/** Ressourcen des Designs „Jahreszeiten & Feste“. */
object Themes {
    /** Getönter Hintergrund je Design (drawable/ = hell, drawable-night/ = dunkel). */
    fun background(key: String): Int = when (key) {
        "winter" -> R.drawable.bg_winter
        "fruehling" -> R.drawable.bg_fruehling
        "sommer" -> R.drawable.bg_sommer
        "herbst" -> R.drawable.bg_herbst
        "weihnachten" -> R.drawable.bg_weihnachten
        "chanukka" -> R.drawable.bg_chanukka
        "ramadan" -> R.drawable.bg_ramadan
        "zuckerfest" -> R.drawable.bg_zuckerfest
        "geburtstag" -> R.drawable.bg_geburtstag
        "neujahr" -> R.drawable.bg_neujahr
        "weltraum" -> R.drawable.bg_weltraum
        "ozean" -> R.drawable.bg_ozean
        "dschungel" -> R.drawable.bg_dschungel
        "einhorn" -> R.drawable.bg_einhorn
        "lava" -> R.drawable.bg_lava
        "goth" -> R.drawable.bg_goth
        else -> R.drawable.widget_bg
    }

    /** Hintergrund der laufenden Stunde: Farbvorlagen und Jahreszeiten haben ihren eigenen, sonst `now`. */
    fun current(key: String): Int = when (key) {
        "weltraum" -> R.drawable.row_current_weltraum
        "ozean" -> R.drawable.row_current_ozean
        "dschungel" -> R.drawable.row_current_dschungel
        "einhorn" -> R.drawable.row_current_einhorn
        "lava" -> R.drawable.row_current_lava
        "goth" -> R.drawable.row_current_goth
        "winter" -> R.drawable.row_current_winter
        "fruehling" -> R.drawable.row_current_fruehling
        "sommer" -> R.drawable.row_current_sommer
        "herbst" -> R.drawable.row_current_herbst
        else -> R.drawable.row_current
    }

    /** Schmuckbild (drawable-nodpi/<name>.png), 0 = keins. */
    fun ornament(name: String): Int = when (name) {
        "winter" -> R.drawable.winter
        "fruehling" -> R.drawable.fruehling
        "sommer" -> R.drawable.sommer
        "herbst" -> R.drawable.herbst
        "weihnachten" -> R.drawable.weihnachten
        "ramadan" -> R.drawable.ramadan
        "zuckerfest" -> R.drawable.zuckerfest
        "geburtstag" -> R.drawable.geburtstag
        "neujahr" -> R.drawable.neujahr
        "ramadan_laterne" -> R.drawable.ramadan_laterne
        "ramadan_datteln" -> R.drawable.ramadan_datteln
        "ramadan_kalender" -> R.drawable.ramadan_kalender
        "ramadan_girlande" -> R.drawable.ramadan_girlande
        "ramadan_kekse" -> R.drawable.ramadan_kekse
        "ramadan_fenster" -> R.drawable.ramadan_fenster
        "ramadan_pide" -> R.drawable.ramadan_pide
        "ramadan_vollmond" -> R.drawable.ramadan_vollmond
        "ramadan_tee" -> R.drawable.ramadan_tee
        "ramadan_suppe" -> R.drawable.ramadan_suppe
        "ramadan_kaffee" -> R.drawable.ramadan_kaffee
        "ramadan_laternen" -> R.drawable.ramadan_laternen
        "ramadan_sterne" -> R.drawable.ramadan_sterne
        "ramadan_lokum" -> R.drawable.ramadan_lokum
        "zuckerfest_suesses" -> R.drawable.zuckerfest_suesses
        "zuckerfest_geschenk" -> R.drawable.zuckerfest_geschenk
        "advent1" -> R.drawable.advent1
        "advent2" -> R.drawable.advent2
        "advent3" -> R.drawable.advent3
        "advent4" -> R.drawable.advent4
        "krippe" -> R.drawable.krippe
        "engel" -> R.drawable.engel
        "stern" -> R.drawable.stern
        "stiefel" -> R.drawable.stiefel
        "tanne" -> R.drawable.tanne
        "schneemann" -> R.drawable.schneemann
        "geschenk" -> R.drawable.geschenk
        "glocke" -> R.drawable.glocke
        "kerze" -> R.drawable.kerze
        "vanillekipferl" -> R.drawable.vanillekipferl
        "strohstern" -> R.drawable.strohstern
        "kugel" -> R.drawable.kugel
        "schlitten" -> R.drawable.schlitten
        "bratapfel" -> R.drawable.bratapfel
        "faeustlinge" -> R.drawable.faeustlinge
        "chanukka1" -> R.drawable.chanukka1
        "chanukka2" -> R.drawable.chanukka2
        "chanukka3" -> R.drawable.chanukka3
        "chanukka4" -> R.drawable.chanukka4
        "chanukka5" -> R.drawable.chanukka5
        "chanukka6" -> R.drawable.chanukka6
        "chanukka7" -> R.drawable.chanukka7
        "chanukka8" -> R.drawable.chanukka8
        else -> 0
    }
}
