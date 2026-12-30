/**
 * Desplazamientos de la revisión docente (PLAN-flujo-revision-docente.md, FR-D1 y FR-D4): la siguiente acción queda
 * a la vista sin que el docente tenga que buscarla ni subir por la página.
 */

/** Ancho a partir del cual el detalle del nodo deja de ir al lado del grafo (`.plan-layout` en screens.css). */
export const NARROW_LAYOUT_QUERY = '(max-width: 1080px)'

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/** Lleva la sección a la vista con un desplazamiento suave (instantáneo si el usuario reduce el movimiento). */
export function scrollToSection(element: Element | null): void {
  if (!element || typeof element.scrollIntoView !== 'function') return
  element.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'start' })
}

/** En pantallas angostas el detalle queda debajo del grafo: se baja hasta él al elegir un nodo. */
export function scrollIntoViewIfNarrow(element: Element | null): void {
  if (typeof window.matchMedia !== 'function' || !window.matchMedia(NARROW_LAYOUT_QUERY).matches) return
  scrollToSection(element)
}
