import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import java.net.URI
import java.security.MessageDigest

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("org.jetbrains.kotlin.plugin.serialization")
}

// Kernels de llama.cpp: por defecto ARMv8.2 con dotprod/fp16, la compilación de todas las mediciones previas.
// Para CPU ARMv8.0 sin dotprod (Galaxy J4+, HONOR X7b) se compila con `-PedgeCpu=armv80`; la columna
// llama_system_info del CSV registra entonces DOTPROD = 0.
val edgeCpu = (findProperty("edgeCpu") as String?) ?: "armv82"
val edgeGgmlArmArch = when (edgeCpu) {
    "armv82" -> "armv8.2-a+dotprod+fp16"
    "armv80" -> "armv8-a"
    else -> throw GradleException("edgeCpu debe ser armv82 o armv80, no '$edgeCpu'")
}

android {
    namespace = "ec.edu.ucuenca.tesis.edge"
    compileSdk = 36

    defaultConfig {
        applicationId = "ec.edu.ucuenca.tesis.edge"
        minSdk = 29          // Android 10+: cifrado del almacenamiento interno garantizado (ADR-022, CB-D3); el J4+ (Android 9) quedó fuera de la muestra
        targetSdk = 36
        versionCode = 1
        versionName = if (edgeCpu == "armv80") "0.1.0-armv80" else "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        // La comprobación previa de dotprod (CpuInfo) solo aplica si los kernels de llama.cpp lo usan.
        buildConfigField("boolean", "LLAMA_REQUIRES_DOTPROD", (edgeCpu == "armv82").toString())

        // llama.cpp (modelos GGUF como Ternary Bonsai 2 2B) se compila desde app/src/main/cpp.
        // arm64-v8a para teléfonos; x86_64 solo para emuladores.
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        externalNativeBuild {
            cmake {
                arguments += listOf(
                    "-DEDGE_LLAMA_JNI_CLASS=ec/edu/ucuenca/tesis/edge/slm/LlamaCpp",
                    "-DCMAKE_BUILD_TYPE=Release",
                    "-DEDGE_GGML_ARM_ARCH=$edgeGgmlArmArch",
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
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    // Los modelos (.litertlm ~2.6 GB, .gguf ~0.5 GB) NO se empaquetan en el APK: se copian al dispositivo (ver README).
    androidResources {
        noCompress += listOf("litertlm", "gguf")
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

// Kokoro-82M (condición D1 del protocolo de síntesis de voz, AR4b): sherpa-onnx 1.13.8, la última versión que aún
// incluye espeak-ng (AU-D10). Aprobada solo para la evaluación, no para el producto. El AAR viene del release oficial
// de GitHub, se descarga a app/libs/ (fuera de git) y se comprueba su SHA-256 antes de compilar.
val sherpaOnnxVersion = "1.13.8"
val sherpaOnnxSha256 = "633c24321e06b1fe79feafa03ea16cbc0f8a286641e2da3559bac91bdb13bd96"
val sherpaOnnxAar = file("libs/sherpa-onnx-$sherpaOnnxVersion.aar")

fun sha256Of(f: File): String = MessageDigest.getInstance("SHA-256").let { digest ->
    f.inputStream().use { input ->
        val buffer = ByteArray(1 shl 16)
        while (true) {
            val read = input.read(buffer)
            if (read < 0) break
            digest.update(buffer, 0, read)
        }
    }
    digest.digest().joinToString("") { "%02x".format(it) }
}

val downloadSherpaOnnx by tasks.registering {
    description = "Descarga sherpa-onnx $sherpaOnnxVersion (AAR) y comprueba su SHA-256."
    outputs.file(sherpaOnnxAar)
    doLast {
        if (!sherpaOnnxAar.exists() || sha256Of(sherpaOnnxAar) != sherpaOnnxSha256) {
            sherpaOnnxAar.parentFile.mkdirs()
            val url = "https://github.com/k2-fsa/sherpa-onnx/releases/download/v$sherpaOnnxVersion/sherpa-onnx-$sherpaOnnxVersion.aar"
            URI(url).toURL().openStream().use { input -> sherpaOnnxAar.outputStream().use { input.copyTo(it) } }
            val actual = sha256Of(sherpaOnnxAar)
            if (actual != sherpaOnnxSha256) {
                sherpaOnnxAar.delete()
                throw GradleException("SHA-256 de ${sherpaOnnxAar.name} no coincide: $actual")
            }
        }
    }
}
tasks.named("preBuild") { dependsOn(downloadSherpaOnnx) }

dependencies {
    implementation(files(sherpaOnnxAar))
    // Runtime on-device de Google AI Edge para Gemma 4 (LiteRT-LM).
    // La documentación oficial usa "latest.release"; fija la versión exacta que resuelva Gradle
    // (p. ej. la del release v0.16.0 de github.com/google-ai-edge/LiteRT-LM) para reproducibilidad experimental.
    implementation("com.google.ai.edge.litertlm:litertlm-android:0.18.0")

    implementation(platform("androidx.compose:compose-bom:2025.09.00"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.ui:ui-tooling-preview")
    debugImplementation("androidx.compose.ui:ui-tooling")

    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.9.3")

    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.9.0")

    // Sincronización descendente con el servidor (PLAN-consumo-material.md, CM-D5; aprobada por el autor).
    implementation("com.squareup.okhttp3:okhttp:4.12.0")

    testImplementation("junit:junit:4.13.2")
    // Servidor HTTP falso para las pruebas JVM de la sincronización (CM-D5).
    testImplementation("com.squareup.okhttp3:mockwebserver:4.12.0")

    // Prueba en el dispositivo con los modelos reales (OnDeviceInferenceTest): se ejecuta con am instrument.
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
}
