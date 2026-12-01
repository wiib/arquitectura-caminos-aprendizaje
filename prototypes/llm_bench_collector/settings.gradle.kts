pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        // "google()" es obligatorio: el motor de inferencia LiteRT-LM
        // (com.google.ai.edge.litertlm:litertlm-android) se publica en el
        // repositorio Maven de Google, no en Maven Central.
        google()
        mavenCentral()
    }
}

rootProject.name = "LLMBenchCollector"
include(":app")
