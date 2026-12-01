/** Marca del portal: un camino con una bifurcación. Es decorativa; el nombre va en texto al lado. */
export function BrandMark({ size = 20 }: { size?: number }) {
  return (
    <div className="sidebar__logo" aria-hidden>
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        <path d="M6 7v10M6 12c0-3 3-4 6-4h3M6 12c0 3 3 4 6 4h3" />
        <circle cx="6" cy="5" r="2.2" fill="currentColor" stroke="none" />
        <circle cx="18" cy="8" r="2.2" fill="currentColor" stroke="none" />
        <circle cx="18" cy="16" r="2.2" fill="currentColor" stroke="none" />
        <circle cx="6" cy="19" r="2.2" fill="currentColor" stroke="none" />
      </svg>
    </div>
  )
}
