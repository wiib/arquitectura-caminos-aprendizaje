package ec.edu.ucuenca.tesis.edge.ui

import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ec.edu.ucuenca.tesis.edge.data.ArtifactBlock
import ec.edu.ucuenca.tesis.edge.data.ArtifactPayload
import ec.edu.ucuenca.tesis.edge.data.BundleMedia
import ec.edu.ucuenca.tesis.edge.data.MediaBlock
import ec.edu.ucuenca.tesis.edge.data.StepsBlock
import ec.edu.ucuenca.tesis.edge.data.TextBlock
import ec.edu.ucuenca.tesis.edge.data.VisualBlock

/** Imágenes empaquetadas del bundle abierto (ADR-015); vacío mientras la app use el bundle de ejemplo. */
internal val LocalBundleMedia = staticCompositionLocalOf { BundleMedia.EMPTY }

/**
 * Cuerpo de un artefacto (ADR-014). Con `blocks` dibuja cada parte en su orden; sin ellos conserva el
 * comportamiento anterior: `text_content` y, si existe, `rich_content`. La pregunta no se dibuja aquí:
 * [ArtifactScreen] la presenta con su lógica de respuesta. Los bloques de un `kind` desconocido se omiten.
 */
@Composable
internal fun ArtifactBody(payload: ArtifactPayload, showText: Boolean = true) {
    if (payload.blocks != null) {
        payload.bodyBlocks.forEach { BlockView(it) }
    } else {
        if (showText && payload.textContent.isNotBlank()) {
            Text(payload.textContent, style = MaterialTheme.typography.bodyLarge)
        }
        payload.richContent?.let { CartesianPlot(it) }
    }
}

@Composable
private fun BlockView(block: ArtifactBlock) {
    when (block) {
        is TextBlock -> if (block.role == "COMMON_MISTAKE") {
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.NotYetSoft)
                    .border(1.dp, C.NotYet.copy(alpha = 0.25f), RoundedCornerShape(14.dp)).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                Text("Error frecuente", color = C.NotYet, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                Text(block.text, style = MaterialTheme.typography.bodyMedium)
            }
        } else {
            Text(
                block.text,
                style = MaterialTheme.typography.bodyLarge,
                fontWeight = if (block.role == "PROBLEM") FontWeight.SemiBold else null,
            )
        }
        is StepsBlock -> Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            block.steps.forEachIndexed { i, step ->
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text("${i + 1}", color = C.Math, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 1.dp))
                    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text(step.label, style = MaterialTheme.typography.titleMedium)
                        Text(step.text, style = MaterialTheme.typography.bodyMedium)
                        step.expression?.let {
                            Text(it, fontFamily = FontFamily.Monospace, color = C.Math, style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
            }
            block.finalAnswer?.let {
                Text("Resultado: $it", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold, color = C.Success)
            }
        }
        is VisualBlock -> VisualSpecView(block.spec)
        is MediaBlock -> MediaView(block)
        else -> Unit
    }
}

/**
 * Espacio `MEDIA`: la imagen empaquetada si el bundle la trae y su suma coincide (sin conexión, RNF-06); si no,
 * una tarjeta con el texto alternativo. El video sigue la ruta de RF-24 y siempre muestra la tarjeta.
 */
@Composable
private fun MediaView(block: MediaBlock) {
    val media = LocalBundleMedia.current
    val assetId = block.asset?.assetId?.takeIf { block.mediaKind == "IMAGE" }
    val bitmap = remember(media, assetId) {
        assetId?.let { media.imageBytes(it) }
            ?.let { bytes -> runCatching { BitmapFactory.decodeByteArray(bytes, 0, bytes.size) }.getOrNull() }
            ?.asImageBitmap()
    }
    if (bitmap != null) {
        Image(
            bitmap = bitmap,
            contentDescription = block.accessibility.altText,
            contentScale = ContentScale.FillWidth,
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)),
        )
        return
    }
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.MathSoft).padding(14.dp)
            .semantics { contentDescription = block.accessibility.altText },
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text(if (block.mediaKind == "VIDEO") "Video" else "Imagen", color = C.Math, fontSize = 13.sp, fontWeight = FontWeight.Bold)
        Text(block.accessibility.altText, style = MaterialTheme.typography.bodyMedium)
    }
}
