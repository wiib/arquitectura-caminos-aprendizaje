import { useEffect, useMemo } from 'react'
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useNodesInitialized,
  useReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'

import type { LearningEdge, LearningNode, LearningPathBundle } from '../api/types'
import { BloomPill } from './Chip'
import { HELP } from '../domain/help'
import { Tooltip } from './Tooltip'
import { ARTIFACT_TYPE_OPTIONS, EDGE_TYPE_META, NODE_TYPE_META } from '../domain/catalog'
import { DRAFT_SPACING, PLAN_SPACING, edgeConditionLabel, graphHeight, layoutGraph } from '../utils/graph'

interface LearningNodeData extends Record<string, unknown> {
  node: LearningNode
  videoPending: boolean
  edited: boolean
  planMode: boolean
  onSelect: (nodeId: string) => void
}

type LearningFlowNode = Node<LearningNodeData, 'learning'>

const NODE_TYPE_CLASS: Record<LearningNode['node_type'], string> = {
  STANDARD: 'flow-card--standard',
  REMEDIATION: 'flow-card--remediation',
  ACCELERATION: 'flow-card--acceleration',
  CHECKPOINT: 'flow-card--checkpoint',
}

function LearningNodeView({ data, selected }: NodeProps<LearningFlowNode>) {
  const { node, videoPending, edited, planMode, onSelect } = data
  // Cada tarjeta es un botón: se elige con el ratón, el dedo o el teclado (Tab y Enter o Espacio), FR-D1.
  return (
    <div
      className={`flow-card ${NODE_TYPE_CLASS[node.node_type]}${planMode ? ' flow-card--plan' : ''}${selected ? ' flow-card--selected' : ''}`}
      role="button"
      tabIndex={0}
      aria-pressed={selected}
      aria-label={`${node.title}: ver detalle`}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          onSelect(node.node_id)
        }
      }}
    >
      {/* React Flow necesita puntos de anclaje en los nodos propios para poder dibujar las aristas. */}
      <Handle type="target" position={Position.Top} className="flow-card__handle" isConnectable={false} />
      <div className="flow-card__title" title={node.title}>{node.title}</div>
      <div className="flow-card__meta">
        {planMode ? <span className="flow-card__type">{NODE_TYPE_META[node.node_type].label}</span> : null}
        <BloomPill level={node.bloom_level} />
        {planMode ? null : (
          <span className="flow-card__count">
            {node.artifacts.length} {node.artifacts.length === 1 ? 'recurso' : 'recursos'}
          </span>
        )}
      </div>
      {planMode ? (
        <div className="flow-card__chips">
          {[...new Set(node.artifacts.map((artifact) => artifact.artifact_type))].map((type) => (
            <span key={type} className="tag tag--sm">
              {ARTIFACT_TYPE_OPTIONS.find((option) => option.value === type)?.label ?? type}
            </span>
          ))}
        </div>
      ) : null}
      {videoPending || edited ? (
        <div className="flow-card__flags">
          {videoPending ? <span title="Falta subir el video final">⚠ video pendiente</span> : null}
          {edited ? <span title="Contiene contenido revisado o propio">✎ editado</span> : null}
        </div>
      ) : null}
      <Handle type="source" position={Position.Bottom} className="flow-card__handle" isConnectable={false} />
    </div>
  )
}

const NODE_TYPES = { learning: LearningNodeView }

/**
 * Ajusta la vista cuando React Flow ya midió los nodos. El `fitView` de la inicialización
 * no siempre alcanza si el panel todavía no tiene tamaño; esto garantiza ver el camino completo.
 */
function FitViewWhenReady() {
  const nodesInitialized = useNodesInitialized()
  const { fitView } = useReactFlow()

  useEffect(() => {
    if (nodesInitialized) void fitView({ padding: 0.06, maxZoom: 1, duration: 0 })
  }, [nodesInitialized, fitView])

  return null
}

export function buildEdges(edges: LearningEdge[]): Edge[] {
  return edges.map((edge, index) => {
    const meta = EDGE_TYPE_META[edge.edge_type]
    const isSequential = edge.edge_type === 'PREREQUISITE'
    // La secuencia normal no se rotula: repetida en cada conexión solo tapa el recorrido.
    const label = edgeConditionLabel(edge) || (isSequential ? undefined : meta.label)
    return {
      id: `${edge.source_node_id}-${edge.target_node_id}-${index}`,
      source: edge.source_node_id,
      target: edge.target_node_id,
      type: 'smoothstep',
      label,
      animated: !isSequential,
      style: {
        stroke: isSequential ? '#94a3b8' : edge.edge_type === 'REMEDIATION_BRANCH' ? 'var(--warn)' : 'var(--ok)',
        strokeWidth: 1.8,
        strokeDasharray: meta.dashed ? '6 4' : undefined,
      },
      labelStyle: { fontSize: 12, fill: 'var(--text-muted)' },
      labelBgStyle: { fill: 'var(--surface)', fillOpacity: 0.95 },
      markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16, color: '#94a3b8' },
    }
  })
}

export interface PathGraphProps {
  bundle: LearningPathBundle
  selectedNodeId: string | null
  onSelectNode: (nodeId: string) => void
  /** `plan` muestra la estructura planificada: sin avisos de video ni de contenido editado. */
  mode?: 'draft' | 'plan'
}

export function PathGraph({ bundle, selectedNodeId, onSelectNode, mode = 'draft' }: PathGraphProps) {
  const spacing = mode === 'plan' ? PLAN_SPACING : DRAFT_SPACING
  const positions = useMemo(
    () => layoutGraph(bundle.nodes, bundle.edges, spacing),
    [bundle.nodes, bundle.edges, spacing],
  )

  const nodes = useMemo<LearningFlowNode[]>(
    () =>
      bundle.nodes.map((node) => {
        const videoPending =
          mode === 'draft' &&
          node.artifacts.some(
            (artifact) =>
              artifact.artifact_type === 'VIDEO_LESSON' && !artifact.content_payload.media_material_id,
          )
        const edited = mode === 'draft' && node.artifacts.some((artifact) => artifact.origin !== 'AI_GENERATED')
        return {
          id: node.node_id,
          type: 'learning',
          position: positions[node.node_id] ?? { x: 0, y: 0 },
          data: { node, videoPending, edited, planMode: mode === 'plan', onSelect: onSelectNode },
          selected: node.node_id === selectedNodeId,
          draggable: false,
          connectable: false,
          sourcePosition: Position.Bottom,
          targetPosition: Position.Top,
        }
      }),
    [bundle.nodes, mode, positions, selectedNodeId, onSelectNode],
  )

  const edges = useMemo(() => buildEdges(bundle.edges), [bundle.edges])

  return (
    <div>
      <div
        className="path-graph"
        style={{ height: graphHeight(positions, spacing.layerGap) }}
        role="group"
        aria-label={`${mode === 'plan' ? 'Estructura del camino de aprendizaje' : 'Grafo del camino de aprendizaje'}. Elija un nodo para ver su detalle.`}
      >
        <ReactFlowProvider>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            nodeTypes={NODE_TYPES}
            onNodeClick={(_, node) => onSelectNode(node.id)}
            fitView
            fitViewOptions={{ padding: 0.06, maxZoom: 1 }}
            nodesDraggable={false}
            nodesConnectable={false}
            nodesFocusable={false}
            elementsSelectable
            minZoom={0.3}
            maxZoom={1.6}
          >
            <FitViewWhenReady />
            <Background color="#dfe4ec" gap={18} />
            <Controls showInteractive={false} />
          </ReactFlow>
        </ReactFlowProvider>
      </div>
      <GraphLegend />
    </div>
  )
}

function GraphLegend() {
  return (
    <div className="path-graph-legend">
      {(['standard', 'remediation', 'acceleration', 'checkpoint'] as const).map((kind) => (
        <Tooltip key={kind} content={NODE_TYPE_META[kind.toUpperCase() as LearningNode['node_type']].hint}>
          <span className="path-graph-legend__item">
            <span className={`path-graph-legend__swatch path-graph-legend__swatch--${kind}`} aria-hidden />
            {NODE_TYPE_META[kind.toUpperCase() as LearningNode['node_type']].label}
          </span>
        </Tooltip>
      ))}
      <Tooltip content={HELP.conditionalEdge} align="end">
        <span className="path-graph-legend__item">
          <span className="path-graph-legend__line" aria-hidden />
          Solo si cumple la condición
        </span>
      </Tooltip>
    </div>
  )
}
