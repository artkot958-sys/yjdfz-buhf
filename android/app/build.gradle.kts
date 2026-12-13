plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val appVersion = providers.gradleProperty("appVersion").orElse("1.0.0").get()
val versionParts = appVersion.split(".").map { it.toIntOrNull() ?: 0 }
val versionCodeValue = (versionParts.getOrElse(0) { 1 } * 10000) +
    (versionParts.getOrElse(1) { 0 } * 100) + versionParts.getOrElse(2) { 0 }

android {
    namespace = "ru.pngtuber.mobile"
    compileSdk = 35

    defaultConfig {
        applicationId = "ru.pngtuber.mobile"
        minSdk = 23
        targetSdk = 35
        versionCode = versionCodeValue.coerceAtLeast(1)
        versionName = appVersion
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
        debug {
            applicationIdSuffix = ".debug"
            versionNameSuffix = "-debug"
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}
