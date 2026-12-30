import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.example.llmbenchcollector"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.example.llmbenchcollector"
        // minSdk 26 porque BatteryManager.BATTERY_PROPERTY_CURRENT_NOW (energía)
        // y un runtime moderno de Kotlin/coroutines se comportan mejor desde
        // Android 8. El estado térmico categórico (PowerManager) solo existe
        // desde API 29 y se verifica en tiempo de ejecución (ver
        // ThermalReader.kt), por lo que en un Ultra-Budget con Android más
        // viejo simplemente ese campo queda vacío.
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1-mvp"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"

        // llama.cpp (modelos .gguf como Ternary Bonsai 2 2B) se compila desde app/src/main/cpp, el mismo
        // código nativo que el prototipo. arm64-v8a para teléfonos; x86_64 para los AVD (modalidad emulador).
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        externalNativeBuild {
            cmake {
                arguments += listOf(
                    "-DEDGE_LLAMA_JNI_CLASS=com/example/llmbenchcollector/inference/LlamaCpp",
                    "-DCMAKE_BUILD_TYPE=Release",
                )
            }
        }
    }

    ndkVersion = "26.1.10909125"
    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
        debug {
            isDebuggable = true
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        viewBinding = true
    }
}

// Kotlin 2.0+ deprecó el bloque `kotlinOptions {}` dentro de `android {}`,
// y desde 2.4.x usarlo es directamente un error ("Please migrate to the
// compilerOptions DSL"). La configuración equivalente ahora va en este
// bloque `kotlin {}` de nivel superior (fuera de `android {}`).
kotlin {
    compilerOptions {
        jvmTarget = JvmTarget.fromTarget("17")
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("com.google.android.material:material:1.12.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.4")
    implementation("androidx.activity:activity-ktx:1.9.1")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1")

    // Motor de inferencia embebido (ver "Protocolo" del documento):
    // API Kotlin estable de LiteRT-LM para Android. Soporta Gemma, Llama,
    // Phi-4 y Qwen entre otros, que son justamente las familias evaluadas
    // en el estudio. Fijada en 0.18.0, la misma versión que el prototipo:
    // LlmEngineWrapper usa EngineConfig.maxNumTokens y
    // ConversationConfig.maxOutputToken, y "latest.release" podía cambiar la
    // API o el comportamiento entre corridas. Si la subes, súbela también en
    // el prototipo y regístralo en la tesis.
    implementation("com.google.ai.edge.litertlm:litertlm-android:0.18.0")
}
