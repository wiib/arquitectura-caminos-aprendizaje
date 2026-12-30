package ec.edu.ucuenca.tesis.edge.tts

import java.util.Random

/** Una síntesis del calendario: ítem, repetición y posición en el orden barajado (desde 1). */
data class TtsJob(val itemId: String, val category: String, val repetition: Int, val order: Int)

/**
 * Calendario de las sesiones de `D0` (§2.5 y decisiones 6 y 7 del plan): latencia con los ítems `L1`, `L2` y `C`
 * × 3 y archivos con los 60 ítems × 1, cada uno barajado con una semilla fija; la misma semilla da el mismo orden.
 */
object TtsSchedule {
    const val DEFAULT_SEED = 20261104L
    const val LATENCY_REPETITIONS = 3
    const val FILE_REPETITION = 1

    fun latency(items: List<TtsCorpusItem>, seed: Long = DEFAULT_SEED, repetitions: Int = LATENCY_REPETITIONS): List<TtsJob> =
        shuffled(
            items.filter { it.category in TtsCorpusReader.LATENCY_CATEGORIES }
                .flatMap { item -> (1..repetitions).map { item to it } },
            seed,
        )

    fun files(items: List<TtsCorpusItem>, seed: Long = DEFAULT_SEED): List<TtsJob> =
        shuffled(items.map { it to FILE_REPETITION }, seed + 1)

    private fun shuffled(pairs: List<Pair<TtsCorpusItem, Int>>, seed: Long): List<TtsJob> =
        pairs.toMutableList().also { it.shuffle(Random(seed)) }
            .mapIndexed { index, (item, repetition) -> TtsJob(item.itemId, item.category, repetition, index + 1) }
}
