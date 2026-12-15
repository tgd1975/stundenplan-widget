plugins {
    id("com.android.application") version "8.9.1" apply false
    id("org.jetbrains.kotlin.android") version "2.1.20" apply false
    id("org.jetbrains.kotlin.jvm") version "2.1.20" apply false
    // Abdeckung (GU-3, konzepte/offen/abdeckung.md): misst die Unit-Tests von :core und :app, Berichte als XML (tools/ci/abdeckung.py)
    id("org.jetbrains.kotlinx.kover") version "0.9.11" apply false
}
