import type { ReactNode } from 'react'

import type { BloomLevel, ContentOrigin, NodeType, PlanStatus, ReviewStatus } from '../api/types'
import { BLOOM_OPTIONS, NODE_TYPE_META, ORIGIN_META, PLAN_STATUS_META, STATUS_META, type Tone } from '../domain/catalog'
import { ORIGIN_HELP, PLAN_STATUS_HELP, STATUS_HELP } from '../domain/help'
import { Tooltip } from './Tooltip'

/** Etiqueta de color; con `title`, muestra esa ayuda como tooltip accesible (antes, el `title` del navegador). */
export function Chip({ tone, children, title }: { tone: Tone; children: ReactNode; title?: string }) {
  return (
    <Tooltip content={title}>
      <span className={`chip chip--${tone}`}>{children}</span>
    </Tooltip>
  )
}

export function StatusChip({ status }: { status: ReviewStatus }) {
  const meta = STATUS_META[status]
  return (
    <Chip tone={meta.tone} title={STATUS_HELP[status]}>
      {meta.label}
    </Chip>
  )
}

export function PlanStatusChip({ status }: { status: PlanStatus }) {
  const meta = PLAN_STATUS_META[status]
  return (
    <Chip tone={meta.tone} title={PLAN_STATUS_HELP[status]}>
      {meta.label}
    </Chip>
  )
}

export function OriginBadge({ origin }: { origin: ContentOrigin }) {
  const meta = ORIGIN_META[origin]
  return (
    <Chip tone={meta.tone} title={ORIGIN_HELP[origin]}>
      {meta.label}
    </Chip>
  )
}

export function BloomPill({ level }: { level: BloomLevel }) {
  const option = BLOOM_OPTIONS.find((item) => item.value === level)
  return (
    <Tooltip content={option?.hint ? `Nivel de Bloom: ${option.hint}` : undefined}>
      <span className="tag">{option?.label ?? level}</span>
    </Tooltip>
  )
}

export function NodeTypeBadge({ nodeType }: { nodeType: NodeType }) {
  const meta = NODE_TYPE_META[nodeType]
  return (
    <Chip tone={meta.tone} title={meta.hint}>
      {meta.label}
    </Chip>
  )
}
