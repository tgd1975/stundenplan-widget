plugins {
    id("org.jetbrains.kotlin.jvm")
    id("org.jetbrains.kotlinx.kover")
}

// Der Kern (Abruf, Regeln, Darstellung, Texte) ist ein reines JVM-Modul: ein `import android…` kompiliert hier nicht
// (RFB-38). Die App (:app) hängt von ihm ab; auf dem Gerät gilt Androids org.json, hier nur zum Übersetzen.
java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}
kotlin {
    compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) }
}

dependencies {
    compileOnly("org.json:json:20240303")
    testImplementation("org.json:json:20240303")
    testImplementation("junit:junit:4.13.2")
}

// Gemeinsame Testfälle und fiktive Daten aller Plattformen (gemeinsam/): als Ressourcen der Tests, nichts wird kopiert.
sourceSets.getByName("test").resources.srcDir(rootProject.file("../gemeinsam"))

tasks.test {
    // Mock-Server für die Tests gegen tools/mock_untis.py: ./gradlew test -Duntis.mock=http://127.0.0.1:<Port>
    systemProperty("untis.mock", System.getProperty("untis.mock") ?: "")
    // Der Bericht liegt neben denen der App – die CI lädt android/app/build/reports/tests/ hoch.
    reports.html.outputLocation.set(rootProject.file("app/build/reports/tests/core"))
}

// Die CI ruft `./gradlew testDebugUnitTest` auf (damit die Unit-Tests nicht für Debug und Release laufen). Diesen
// Namen kennt nur die App; ohne den Alias liefen die Tests des Kerns dort nie.
tasks.register("testDebugUnitTest") { dependsOn(tasks.test) }
