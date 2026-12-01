package ec.edu.ucuenca.tesis.edge.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/** Tokens del design system móvil (docs/10_user_interfaces/01_student_mobile_app_ui.md §6). */
object C {
    val Ground = Color(0xFFF3F5F8)
    val Surface = Color(0xFFFFFFFF)
    val Ink = Color(0xFF13233A)
    val InkSoft = Color(0xFF4A5A70)
    val Line = Color(0xFFE2E7EE)
    val Math = Color(0xFF2F5BD3)
    val MathSoft = Color(0xFFEEF2FF)
    val Success = Color(0xFF1F7A4D)
    val SuccessSoft = Color(0xFFDDF2E6)
    val NotYet = Color(0xFF8A3F07)      // "Todavía no": ámbar, nunca rojo
    val NotYetSoft = Color(0xFFFFF8EC)
    val Challenge = Color(0xFF6B3FC4)
    val ChallengeSoft = Color(0xFFEFE8FB)
}

private val colors = lightColorScheme(
    primary = C.Math, onPrimary = Color.White,
    secondary = C.Challenge, onSecondary = Color.White,
    background = C.Ground, onBackground = C.Ink,
    surface = C.Surface, onSurface = C.Ink, onSurfaceVariant = C.InkSoft,
    outline = C.Line,
)

private val type = Typography(
    headlineMedium = TextStyle(fontSize = 26.sp, fontWeight = FontWeight.ExtraBold, lineHeight = 32.sp),
    titleLarge = TextStyle(fontSize = 21.sp, fontWeight = FontWeight.SemiBold, lineHeight = 27.sp),
    titleMedium = TextStyle(fontSize = 17.sp, fontWeight = FontWeight.Bold, lineHeight = 23.sp),
    bodyLarge = TextStyle(fontSize = 18.sp, lineHeight = 27.sp),
    bodyMedium = TextStyle(fontSize = 16.sp, lineHeight = 23.sp),
    bodySmall = TextStyle(fontSize = 13.sp, lineHeight = 18.sp),
    labelLarge = TextStyle(fontSize = 16.sp, fontWeight = FontWeight.Bold),
)

@Composable
fun EdgeTheme(content: @Composable () -> Unit) = MaterialTheme(colorScheme = colors, typography = type, content = content)
