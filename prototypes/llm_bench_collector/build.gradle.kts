// Build script raíz del proyecto. No se agregan dependencias aquí,
// solo se declaran los plugins que usarán los módulos (app/).
//
// Kotlin fijado en 2.4.20 (no 2.0.20) a propósito: la versión 2.0.20
// tiene un bug real del compilador (K2/FIR), reportado como KT-83463
// en el issue tracker de JetBrains, que crashea con
// "IllegalArgumentException: source must not be null" al analizar
// CUALQUIER clase Kotlin que haga override de un método de una clase
// Java de Android (por ejemplo Application.onCreate(), como en
// BenchApplication.kt) — no es un error en el código del proyecto. El
// fix llegó en Kotlin 2.2.0; se usa 2.4.20 (la más reciente estable al
// momento de escribir esto) para tener margen. Si al abrir el proyecto
// Android Studio te ofrece "actualizar" a otra versión, está bien
// aceptar, siempre que sea >= 2.2.0.
plugins {
    id("com.android.application") version "8.5.2" apply false
    id("org.jetbrains.kotlin.android") version "2.4.20" apply false
}
