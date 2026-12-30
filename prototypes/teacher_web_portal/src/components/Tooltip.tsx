import {
  cloneElement,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type CSSProperties,
  type ReactElement,
  type ReactNode,
} from 'react'
import { createPortal } from 'react-dom'

export type TooltipPlacement = 'top' | 'bottom' | 'right'
export type TooltipAlign = 'start' | 'center' | 'end'

export interface TooltipProps {
  /** Texto de ayuda; vacío o ausente = no se muestra nada y el hijo queda igual. */
  content?: ReactNode
  /** Un solo elemento: botón, enlace o etiqueta. Recibe `aria-describedby`. */
  children: ReactElement
  placement?: TooltipPlacement
  /** Alineación horizontal en `top`/`bottom`. */
  align?: TooltipAlign
  /** Espera antes de mostrarse al pasar el ratón (con el teclado aparece de inmediato). */
  delay?: number
  /** También se abre al tocar o hacer clic (para el ícono «ⓘ» en pantallas táctiles). */
  openOnClick?: boolean
  /** Para que la envoltura ocupe todo el ancho (enlaces del menú). */
  block?: boolean
}

const GAP = 8
const MARGIN = 8

/** Posición fija del tooltip junto al elemento, dentro de la pantalla; se voltea si no cabe arriba o abajo. */
export function tooltipPosition(
  anchor: DOMRect,
  tip: { width: number; height: number },
  placement: TooltipPlacement,
  align: TooltipAlign,
  viewport: { width: number; height: number },
): { left: number; top: number } {
  const clampX = (x: number) => Math.min(Math.max(MARGIN, x), Math.max(MARGIN, viewport.width - tip.width - MARGIN))
  const clampY = (y: number) => Math.min(Math.max(MARGIN, y), Math.max(MARGIN, viewport.height - tip.height - MARGIN))
  if (placement === 'right') {
    const fits = anchor.right + GAP + tip.width + MARGIN <= viewport.width
    const left = fits ? anchor.right + GAP : anchor.left - GAP - tip.width
    return { left: clampX(left), top: clampY(anchor.top + anchor.height / 2 - tip.height / 2) }
  }
  const x =
    align === 'start' ? anchor.left : align === 'end' ? anchor.right - tip.width : anchor.left + anchor.width / 2 - tip.width / 2
  const above = anchor.top - GAP - tip.height
  const below = anchor.bottom + GAP
  let top = placement === 'top' ? above : below
  if (placement === 'top' && above < MARGIN) top = below
  if (placement === 'bottom' && below + tip.height > viewport.height - MARGIN && above >= MARGIN) top = above
  return { left: clampX(x), top: clampY(top) }
}

/**
 * Ayuda contextual accesible (PLAN-ayudas-contextuales.md). Aparece al pasar el ratón o al enfocar con el teclado,
 * se cierra al salir, al perder el foco, al desplazarse o con Esc, y el texto queda asociado al elemento con
 * `aria-describedby`, así que los lectores de pantalla lo leen aunque no esté visible. Se dibuja en el `body` con
 * posición fija para que ningún contenedor con desplazamiento lo recorte, y funciona sobre botones deshabilitados
 * (la envoltura recibe el ratón; ver `.tooltip-anchor` en components.css).
 */
export function Tooltip({
  content,
  children,
  placement = 'top',
  align = 'center',
  delay = 300,
  openOnClick = false,
  block = false,
}: TooltipProps) {
  const id = useId()
  const [open, setOpen] = useState(false)
  const [style, setStyle] = useState<CSSProperties>({ left: 0, top: 0 })
  const timer = useRef<number | undefined>(undefined)
  const anchorRef = useRef<HTMLSpanElement | null>(null)
  const tipRef = useRef<HTMLSpanElement | null>(null)

  useEffect(() => () => window.clearTimeout(timer.current), [])

  useEffect(() => {
    if (!open) return
    const close = () => setOpen(false)
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') close()
    }
    document.addEventListener('keydown', onKey)
    window.addEventListener('scroll', close, true)
    window.addEventListener('resize', close)
    return () => {
      document.removeEventListener('keydown', onKey)
      window.removeEventListener('scroll', close, true)
      window.removeEventListener('resize', close)
    }
  }, [open])

  useLayoutEffect(() => {
    if (!open || !anchorRef.current || !tipRef.current) return
    const tip = tipRef.current.getBoundingClientRect()
    setStyle(
      tooltipPosition(
        anchorRef.current.getBoundingClientRect(),
        { width: tip.width, height: tip.height },
        placement,
        align,
        { width: window.innerWidth, height: window.innerHeight },
      ),
    )
  }, [open, placement, align])

  if (content === undefined || content === null || content === '') return children

  const showLater = () => {
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setOpen(true), delay)
  }
  const showNow = () => {
    window.clearTimeout(timer.current)
    setOpen(true)
  }
  const hide = () => {
    window.clearTimeout(timer.current)
    setOpen(false)
  }

  const child = children as ReactElement<Record<string, unknown>>
  const describedBy = [child.props['aria-describedby'], id].filter(Boolean).join(' ')

  return (
    <span
      ref={anchorRef}
      className={`tooltip-anchor${block ? ' tooltip-anchor--block' : ''}`}
      onMouseEnter={showLater}
      onMouseLeave={hide}
      onFocus={showNow}
      onBlur={hide}
      onClick={openOnClick ? showNow : undefined}
    >
      {cloneElement(child, { 'aria-describedby': describedBy })}
      {createPortal(
        <span ref={tipRef} role="tooltip" id={id} className={`tooltip${open ? ' tooltip--open' : ''}`} style={style}>
          {content}
        </span>,
        document.body,
      )}
    </span>
  )
}

/** Ícono «ⓘ» junto a una etiqueta: se abre al pasar el ratón, con el teclado o al tocarlo. */
export function InfoTip({
  label,
  content,
  placement = 'top',
  align = 'start',
}: {
  /** Qué explica, para el lector de pantalla: «Ayuda: <label>». */
  label: string
  content: ReactNode
  placement?: TooltipPlacement
  align?: TooltipAlign
}) {
  return (
    <Tooltip content={content} placement={placement} align={align} delay={0} openOnClick>
      <button type="button" className="info-tip" aria-label={`Ayuda: ${label}`}>
        <span aria-hidden>i</span>
      </button>
    </Tooltip>
  )
}
