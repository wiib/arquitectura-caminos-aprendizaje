export const GENERATION_STAGES = [
  'Buscando la destreza en el currículo oficial',
  'Redactando el camino y los recursos',
  'Verificando que todo esté completo',
  'Listo para su revisión',
] as const

/** Etapas del flujo esqueleto-primero: solo se diseña la estructura, aún no el contenido. */
export const SKELETON_STAGES = [
  'Buscando la destreza en el currículo oficial',
  'Diseñando la secuencia de nodos y recursos',
  'Verificando que la estructura sea coherente',
  'Lista para su revisión',
] as const

/**
 * Línea de tiempo en vivo del asistente (D-05). Las etapas se animan mientras la generación
 * está en curso; nunca se muestran términos técnicos (prompt, modelo, tokens).
 */
export function GenerationProgress({
  stageIndex,
  hint,
  stages = GENERATION_STAGES,
  percent,
  remaining,
}: {
  stageIndex: number
  hint?: string
  stages?: readonly string[]
  /** Avance estimado 0–100 (FR-D5); sin él, solo se muestran las etapas. */
  percent?: number
  /** Texto del tiempo restante estimado, p. ej. «quedan unos 20 s». */
  remaining?: string
}) {
  return (
    <div className="progress-card card">
      <div className="card__body stack">
        <div className="row">
          <span className="spinner" aria-hidden />
          <h2>Estamos preparando su camino de aprendizaje</h2>
        </div>
        <p className="muted">
          Puede tomar hasta un minuto. No cierre esta pestaña; al terminar lo llevaremos a la revisión.
        </p>
        {percent !== undefined ? (
          <div className="stack stack--sm">
            <div
              className="materialization-progress"
              role="progressbar"
              aria-label="Avance estimado"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(percent)}
            >
              <span style={{ width: `${percent}%` }} />
            </div>
            <p className="faint" style={{ fontSize: 12.5 }}>
              Aprox. {Math.round(percent)} %{remaining ? ` · ${remaining}` : ''} (estimado según generaciones anteriores)
            </p>
          </div>
        ) : null}
        <ol className="stage-list">
          {stages.map((stage, index) => {
            const state = index < stageIndex ? 'done' : index === stageIndex ? 'active' : 'todo'
            return (
              <li key={stage} className={`stage stage--${state}`}>
                <span className="stage__marker" aria-hidden>
                  {state === 'done' ? '✓' : state === 'active' ? <span className="spinner" /> : index + 1}
                </span>
                <span>{stage}</span>
              </li>
            )
          })}
        </ol>
        {hint ? <p className="callout callout--info">{hint}</p> : null}
      </div>
    </div>
  )
}
