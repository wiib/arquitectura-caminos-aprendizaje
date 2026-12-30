/**
 * «Nodo 2 de 5» con Anterior y Siguiente para recorrer el camino desde el panel de detalle, sin volver al grafo
 * (PLAN-flujo-revision-docente.md, FR-D1).
 */
export function NodeStepper({
  order,
  selectedId,
  onSelect,
}: {
  order: string[]
  selectedId: string | null
  onSelect: (nodeId: string) => void
}) {
  const index = selectedId ? order.indexOf(selectedId) : -1
  if (order.length === 0 || index < 0) return null
  return (
    <div className="node-stepper" role="group" aria-label="Recorrer los nodos">
      <button
        type="button"
        className="btn btn--sm"
        onClick={() => onSelect(order[index - 1])}
        disabled={index === 0}
        aria-label="Nodo anterior"
      >
        ← Anterior
      </button>
      <span className="node-stepper__count">
        Nodo {index + 1} de {order.length}
      </span>
      <button
        type="button"
        className="btn btn--sm"
        onClick={() => onSelect(order[index + 1])}
        disabled={index === order.length - 1}
        aria-label="Nodo siguiente"
      >
        Siguiente →
      </button>
    </div>
  )
}
