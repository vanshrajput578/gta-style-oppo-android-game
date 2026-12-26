import java.util.Properties

plugins { id("com.android.application") }

// Signing details live only in keystore.properties, which is never committed.
val signingFile = rootProject.file("keystore.properties")
val signing = Properties().apply { if (signingFile.exists()) signingFile.inputStream().use { load(it) } }

android {
    namespace = "com.vanshstudio.monsoonmile"
    compileSdk = 37
    buildToolsVersion = "37.0.0"

    defaultConfig {
        applicationId = "com.vanshstudio.monsoonmile"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"
        ndk { abiFilters += "arm64-v8a" }
    }

    signingConfigs {
        create("release") {
            if (signingFile.exists()) {
                storeFile = rootProject.file(signing.getProperty("storeFile"))
                storePassword = signing.getProperty("storePassword")
                keyAlias = signing.getProperty("keyAlias")
                keyPassword = signing.getProperty("keyPassword")
            }
            enableV1Signing = false
            enableV2Signing = true
            enableV3Signing = true
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = if (signingFile.exists()) signingConfigs.getByName("release") else null
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // Godot stores its imported files in a hidden folder (.godot), which aapt would otherwise skip.
    androidResources {
        ignoreAssetsPattern = "!.svn:!.git:!.gitignore:!.ds_store:!*.scc:!CVS:!thumbs.db:!picasa.ini:!*~"
        noCompress += listOf("ctex", "ctexarray", "oggvorbisstr")
    }

    packaging { jniLibs { useLegacyPackaging = false } }

    lint { abortOnError = true; checkReleaseBuilds = true }
}

dependencies {
    implementation("org.godotengine:godot:4.8.0.stable")
    implementation("androidx.fragment:fragment:1.8.6")
    implementation("androidx.core:core:1.16.0")
    testImplementation("junit:junit:4.13.2")
}
