import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Eigener Signaturschlüssel (optional): keystore.properties nach dem Muster von
// keystore.properties.example anlegen. Die Datei und der Schlüssel gehören NICHT ins Repo.
val keystoreFile = rootProject.file("keystore.properties")
val keystoreProps = Properties().apply { if (keystoreFile.exists()) keystoreFile.inputStream().use { load(it) } }

// Lizenztext der Info: res/raw/lizenz.txt entsteht beim Bauen aus ../LICENSE (eine Quelle, keine zweite Datei im Repo).
val generatedRes = layout.buildDirectory.dir("generated/lizenz/res")
val generateLicense = tasks.register<Copy>("generateLicense") {
    from(rootProject.file("../LICENSE"))
    rename { "lizenz.txt" }
    into(generatedRes.map { it.dir("raw") })
}
tasks.named("preBuild") { dependsOn(generateLicense) }

android {
    namespace = "de.stundenplanwidget.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "de.stundenplanwidget.app"
        minSdk = 26
        targetSdk = 35
        // CI: ./gradlew assembleRelease -PversionName=2.0.0 -PversionCode=42
        versionCode = (project.findProperty("versionCode") as String?)?.toIntOrNull() ?: 2
        versionName = (project.findProperty("versionName") as String?) ?: "2.0.0-dev"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        // Fiktiver Servername der Tests: aus tools/mock_untis.py, nicht noch einmal ausgeschrieben (SI-7)
        val mockSource = rootProject.file("../tools/mock_untis.py").readText()
        testInstrumentationRunnerArguments["fiktiverServer"] =
            Regex("""^FIKTIVER_SERVER = "([^"]*)"""", RegexOption.MULTILINE).find(mockSource)!!.groupValues[1]
    }

    signingConfigs {
        if (keystoreFile.exists()) {
            create("release") {
                storeFile = rootProject.file(keystoreProps.getProperty("storeFile"))
                storePassword = keystoreProps.getProperty("storePassword")
                keyAlias = keystoreProps.getProperty("keyAlias")
                keyPassword = keystoreProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            // Ohne eigenen Schlüssel wird mit dem Debug-Schlüssel signiert (installierbar, aber
            // Updates nur vom selben Rechner aus möglich).
            signingConfig = signingConfigs.findByName("release") ?: signingConfigs.getByName("debug")
        }
    }

    sourceSets.getByName("main").res.srcDir(generatedRes)
    // Die gemeinsamen Testfälle der Diagnose (alle Plattformen) laufen auch auf dem Gerät: dort gelten ICU-Regex und Androids org.json
    sourceSets.getByName("androidTest").resources.srcDir("src/test/resources")

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    lint {
        abortOnError = false
        checkReleaseBuilds = false
    }
    testOptions {
        unitTests.all {
            it.systemProperty("untis.mock", System.getProperty("untis.mock") ?: "")
        }
    }
}

dependencies {
    // nur für die Geräte-Tests (Emulator in der CI); die App selbst hat keine Abhängigkeiten
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test:core:1.6.1")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
}
