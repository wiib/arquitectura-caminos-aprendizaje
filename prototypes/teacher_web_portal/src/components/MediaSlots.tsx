/**
 * Imágenes de los espacios MEDIA de un recurso (ADR-015, RF-29). El docente decide en cada espacio: generar
 * una imagen, subir una propia, aceptar la generada, pedir otra o quitarla. Una imagen generada queda por
 * revisar y bloquea la aprobación hasta que el docente la acepte, pida otra o la quite. El portal no muestra
 * el modelo ni el prompt: solo si la imagen es generada o del docente.
 */

import { useRef, useState } from 'react'

import { api, ApiError } from '../api/client'
import type { DraftMediaItem, EducationalArtifact, LearningPathBundle, MediaBlock } from '../api/types'
import { artifactTypeLabel } from '../domain/catalog'
import { Chip } from './Chip'
import { useToast } from './Toast'

const ACCEPTED_TYPES = 'image/png,image/jpeg,image/webp'

type SlotAction = 'generate' | 'upload' | 'accept' | 'remove'

/** Espacios de imagen de un recurso con identidad asignada por el servidor. */
export function imageSlots(artifact: EducationalArtifact): (MediaBlock & { block_id: string })[] {
  return (artifact.content_payload.blocks ?? []).filter(
    (block): block is MediaBlock & { block_id: string } =>
      block.kind === 'MEDIA' && block.media_kind === 'IMAGE' && Boolean(block.block_id),
  )
}

export interface EmptySlotOption {
  blockId: string
  label: string
}

/** Espacios de imagen vacíos de todo el camino, para colocar una imagen que quedó sin espacio. */
export function emptyImageSlots(bundle: LearningPathBundle): EmptySlotOption[] {
  return bundle.nodes.flatMap((node) =>
    node.artifacts.flatMap((artifact) =>
      imageSlots(artifact)
        .filter((block) => !block.asset)
        .map((block) => ({
          blockId: block.block_id,
          label: `${node.title} · ${artifactTypeLabel(artifact.artifact_type)} · ${shorten(block.request.description)}`,
        })),
    ),
  )
}

function shorten(text: string, max = 60): string {
  return text.length > max ? `${text.slice(0, max - 1)}…` : text
}

function useMediaErrors() {
  const toast = useToast()
  return (caught: unknown) => {
    const apiError = caught as ApiError
    if (apiError?.status === 503) {
      toast.warn('La generación de imágenes no está disponible', 'Por ahora puede subir una imagen propia.')
    } else if (apiError?.status === 502) {
      toast.error('No se pudo generar la imagen', 'El servicio de imágenes no respondió. Intente de nuevo en unos minutos.')
    } else {
      toast.error('La acción no se pudo completar', apiError?.message ?? 'Error desconocido.', apiError?.reasons ?? [])
    }
  }
}

export interface MediaSlotsProps {
  draftId: string
  artifact: EducationalArtifact
  items: DraftMediaItem[]
  urls: Record<string, string>
  editable: boolean
  /** Se llama después de cada acción para recargar el borrador y sus imágenes. */
  onChanged: () => Promise<void>
}

export function MediaSlots({ draftId, artifact, items, urls, editable, onChanged }: MediaSlotsProps) {
  const slots = imageSlots(artifact)
  if (slots.length === 0) return null
  return (
    <section className="stack stack--sm" aria-label="Imágenes del recurso">
      <strong>Imágenes del recurso</strong>
      {slots.map((block, index) => (
        <MediaSlotCard
          key={block.block_id}
          draftId={draftId}
          block={block}
          position={slots.length > 1 ? index + 1 : null}
          asset={items.find((item) => item.asset_id === block.asset?.asset_id) ?? null}
          url={block.asset ? urls[block.asset.asset_id] : undefined}
          editable={editable}
          onChanged={onChanged}
        />
      ))}
    </section>
  )
}

interface MediaSlotCardProps {
  draftId: string
  block: MediaBlock & { block_id: string }
  position: number | null
  asset: DraftMediaItem | null
  url: string | undefined
  editable: boolean
  onChanged: () => Promise<void>
}

function MediaSlotCard({ draftId, block, position, asset, url, editable, onChanged }: MediaSlotCardProps) {
  const [busy, setBusy] = useState<SlotAction | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)
  const toast = useToast()
  const reportError = useMediaErrors()

  const hasFile = Boolean(block.asset)
  const pending = asset?.status === 'PENDING_REVIEW'
  const teacherFile = asset?.origin === 'TEACHER_MANUAL'
  const disabled = !editable || busy !== null
  const title = position ? `Imagen ${position}` : 'Imagen'

  async function run(action: SlotAction, call: () => Promise<unknown>, done: [string, string]) {
    setBusy(action)
    try {
      await call()
      await onChanged()
      toast.ok(done[0], done[1])
    } catch (caught) {
      reportError(caught)
    } finally {
      setBusy(null)
    }
  }

  function upload(file: File | undefined) {
    if (!file) return
    void run('upload', () => api.uploadImage(draftId, block.block_id, file), [
      'Imagen subida',
      'Queda aceptada como material suyo.',
    ])
  }

  const generate = () =>
    run('generate', () => api.generateImage(draftId, block.block_id), [
      'Imagen generada',
      'Revísela: acéptela, pida otra o quítela.',
    ])

  let status: string
  if (!hasFile) status = 'Sin imagen. El estudiante no verá este espacio hasta que usted agregue una.'
  else if (pending) status = 'Imagen generada por revisar. El camino no se puede aprobar mientras esté pendiente.'
  else if (teacherFile) status = 'Imagen subida por usted.'
  else status = 'Imagen generada y aceptada.'

  return (
    <article className="media-slot" aria-label={title}>
      <div className="media-slot__preview">
        {url ? (
          <img src={url} alt={block.accessibility.alt_text} />
        ) : (
          <span className="media-slot__empty" aria-hidden>
            🖼
          </span>
        )}
      </div>
      <div className="stack stack--sm grow">
        <div className="row row--between">
          <strong>{title}</strong>
          {pending ? <Chip tone="warn">Por revisar</Chip> : null}
          {hasFile && !pending ? <Chip tone="ok">{teacherFile ? 'Suya' : 'Aceptada'}</Chip> : null}
        </div>
        <p className="media-slot__request">
          <span className="field__label">Qué debe mostrar</span> {block.request.description}
        </p>
        <p className="media-slot__request">
          <span className="field__label">Para qué sirve</span> {block.request.purpose}
        </p>
        <p className="field__hint" role="status">
          {busy === 'generate' ? 'Generando la imagen… puede tardar unos segundos.' : status}
        </p>
        {editable ? (
          <div className="row" style={{ gap: 'var(--space-2)' }}>
            {pending ? (
              <button
                type="button"
                className="btn btn--sm btn--primary"
                disabled={disabled}
                onClick={() =>
                  asset &&
                  run('accept', () => api.acceptImage(draftId, asset.asset_id), [
                    'Imagen aceptada',
                    'El estudiante la verá en este recurso.',
                  ])
                }
              >
                Aceptar
              </button>
            ) : null}
            {!teacherFile ? (
              <button
                type="button"
                className={`btn btn--sm${hasFile ? '' : ' btn--primary'}`}
                disabled={disabled}
                onClick={() => void generate()}
              >
                {hasFile ? 'Generar otra' : 'Generar imagen'}
              </button>
            ) : null}
            <button type="button" className="btn btn--sm" disabled={disabled} onClick={() => fileInput.current?.click()}>
              {teacherFile ? 'Subir otra imagen' : 'Subir imagen'}
            </button>
            {hasFile ? (
              <button
                type="button"
                className="btn btn--sm btn--ghost"
                disabled={disabled}
                onClick={() =>
                  run('remove', () => api.removeImage(draftId, block.block_id), [
                    'Imagen quitada',
                    'El espacio quedó vacío.',
                  ])
                }
              >
                Quitar
              </button>
            ) : null}
            <input
              ref={fileInput}
              type="file"
              accept={ACCEPTED_TYPES}
              hidden
              aria-label={`Archivo para ${title.toLowerCase()}`}
              onChange={(event) => {
                upload(event.target.files?.[0])
                event.target.value = ''
              }}
            />
          </div>
        ) : null}
        {editable ? (
          <p className="field__hint">PNG, JPEG o WebP. Evite imágenes con texto o con personas reconocibles.</p>
        ) : null}
      </div>
    </article>
  )
}

export interface UnplacedMediaNoticeProps {
  draftId: string
  bundle: LearningPathBundle
  items: DraftMediaItem[]
  urls: Record<string, string>
  editable: boolean
  onChanged: () => Promise<void>
}

/**
 * Imágenes que quedaron sin espacio porque una regeneración o una edición quitó su espacio (ADR-015 §7). El
 * docente las coloca en un espacio de imagen vacío o las descarta; el archivo nunca se borra.
 */
export function UnplacedMediaNotice({ draftId, bundle, items, urls, editable, onChanged }: UnplacedMediaNoticeProps) {
  const unplaced = items.filter((item) => item.unplaced)
  if (unplaced.length === 0) return null
  const options = emptyImageSlots(bundle)
  return (
    <section className="callout callout--warn stack stack--sm" aria-label="Imágenes sin espacio">
      <strong>
        {unplaced.length === 1 ? 'Una imagen quedó sin espacio' : `${unplaced.length} imágenes quedaron sin espacio`}
      </strong>
      <p>
        Su espacio desapareció al rehacer o editar el recurso. Colóquela en un espacio de imagen vacío o descártela;
        el archivo se conserva en el historial.
      </p>
      {unplaced.map((item) => (
        <UnplacedRow
          key={item.asset_id}
          draftId={draftId}
          item={item}
          url={urls[item.asset_id]}
          options={options}
          editable={editable}
          onChanged={onChanged}
        />
      ))}
    </section>
  )
}

function UnplacedRow({
  draftId,
  item,
  url,
  options,
  editable,
  onChanged,
}: {
  draftId: string
  item: DraftMediaItem
  url: string | undefined
  options: EmptySlotOption[]
  editable: boolean
  onChanged: () => Promise<void>
}) {
  const [target, setTarget] = useState('')
  const [busy, setBusy] = useState(false)
  const toast = useToast()
  const reportError = useMediaErrors()
  const chosen = options.some((option) => option.blockId === target) ? target : ''

  async function run(call: () => Promise<unknown>, done: [string, string]) {
    setBusy(true)
    try {
      await call()
      await onChanged()
      toast.ok(done[0], done[1])
    } catch (caught) {
      reportError(caught)
    } finally {
      setBusy(false)
    }
  }

  const label = item.origin === 'TEACHER_MANUAL' ? 'Imagen subida por usted' : 'Imagen generada'
  return (
    <div className="media-slot media-slot--compact">
      <div className="media-slot__preview">
        {url ? <img src={url} alt={label} /> : <span className="media-slot__empty" aria-hidden>🖼</span>}
      </div>
      <div className="stack stack--sm grow">
        <span>
          {label}
          {item.status === 'PENDING_REVIEW' ? ' (por revisar)' : ''}
        </span>
        {editable ? (
          <div className="row" style={{ gap: 'var(--space-2)' }}>
            <select
              className="select"
              value={chosen}
              disabled={busy || options.length === 0}
              aria-label={`Espacio para ${label.toLowerCase()}`}
              onChange={(event) => setTarget(event.target.value)}
            >
              <option value="">{options.length === 0 ? 'No hay espacios de imagen vacíos' : 'Elija un espacio vacío…'}</option>
              {options.map((option) => (
                <option key={option.blockId} value={option.blockId}>
                  {option.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn btn--sm"
              disabled={busy || !chosen}
              onClick={() =>
                run(() => api.placeImage(draftId, item.asset_id, chosen), ['Imagen colocada', 'Ya ocupa el espacio elegido.'])
              }
            >
              Colocar
            </button>
            <button
              type="button"
              className="btn btn--sm btn--ghost"
              disabled={busy}
              onClick={() =>
                run(() => api.discardImage(draftId, item.asset_id), ['Imagen descartada', 'Se conserva en el historial.'])
              }
            >
              Descartar
            </button>
          </div>
        ) : null}
      </div>
    </div>
  )
}
