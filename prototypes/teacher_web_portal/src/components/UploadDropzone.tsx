import { useRef, useState } from 'react'
import type { DragEvent } from 'react'

export interface UploadDropzoneProps {
  onFiles: (files: File[]) => void
  busy?: boolean
  accept?: string
  label?: string
  hint?: string
}

export function UploadDropzone({
  onFiles,
  busy = false,
  accept,
  label = 'Arrastre un archivo aquí o haga clic para elegirlo',
  hint,
}: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    const files = Array.from(event.dataTransfer.files)
    if (files.length > 0) onFiles(files)
  }

  return (
    <div
      className={`dropzone${dragging ? ' dropzone--active' : ''}`}
      role="button"
      tabIndex={0}
      aria-disabled={busy}
      onClick={() => !busy && inputRef.current?.click()}
      onKeyDown={(event) => {
        if ((event.key === 'Enter' || event.key === ' ') && !busy) {
          event.preventDefault()
          inputRef.current?.click()
        }
      }}
      onDragOver={(event) => {
        event.preventDefault()
        if (!busy) setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
    >
      <input
        ref={inputRef}
        type="file"
        className="hidden"
        accept={accept}
        multiple
        aria-label="Seleccionar archivo"
        onChange={(event) => {
          const files = Array.from(event.target.files ?? [])
          if (files.length > 0) onFiles(files)
          event.target.value = ''
        }}
      />
      {busy ? <span className="spinner" aria-hidden /> : <span className="dropzone__icon" aria-hidden>⇪</span>}
      <span className="dropzone__label">{busy ? 'Subiendo…' : label}</span>
      {hint ? <span className="dropzone__hint">{hint}</span> : null}
    </div>
  )
}
