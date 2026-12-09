package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.Display
import de.stundenplanwidget.app.core.Look
import de.stundenplanwidget.app.core.Texte
import de.stundenplanwidget.app.core.ThemeSettings

/** Ein WebUntis-Zugang (Schüler- oder Eltern-Konto). Das Passwort liegt nur verschlüsselt vor. */
data class Account(
    val id: String,
    val server: String = "",
    val school: String = "",
    val user: String = "",
    val className: String = "",     // optional: Klassenplan, falls der Schülerplan gesperrt ist
    val passwordEnc: String = "",   // Crypto.encrypt(…)
) {
    val isComplete get() = server.isNotBlank() && school.isNotBlank() && user.isNotBlank()
    val cacheKey get() = "$server|$school|$user|$className"
    val label get() = Texte.zugangBezeichnung(user, school)
}

/** Unveränderliche Momentaufnahme der Einstellungen. */
data class Config(
    val accounts: List<Account> = emptyList(),
    val shortNames: Boolean = false,
    val showTeacher: Boolean = true,
    val refreshMinutes: Int = 30,
    val aliases: Map<String, String> = emptyMap(),     // "konto:schülerId" → Anzeigename
    val theme: String = "standard",                    // eines aus Feste.DESIGNS
    val festival: String = "",                         // "" oder eines aus Feste.FESTIVALS (höchstens ein Fest)
    val islamicOffset: Int = 0,                        // −2 … +2 Tage
    val birthdays: Map<String, String> = emptyMap(),   // "konto:schülerId" → Geburtstag (Tag und Monat, auf Wunsch mit Jahr)
) {
    val complete get() = accounts.filter { it.isComplete }
    val isComplete get() = complete.isNotEmpty()
    val display get() = Display(shortNames, showTeacher)
    val look get() = Look(ThemeSettings(theme, festival, islamicOffset), birthdays)
    fun account(id: String?) = accounts.firstOrNull { it.id == id }
}
