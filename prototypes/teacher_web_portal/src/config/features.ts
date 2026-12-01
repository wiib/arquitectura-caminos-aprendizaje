/**
 * Banderas de funcionalidad. La ruta clásica (one-shot) sigue disponible mientras el flujo
 * esqueleto-primero se evalúa; se activa con `VITE_SKELETON_FIRST=true`.
 */
export const FEATURES = {
  skeletonFirst: import.meta.env.VITE_SKELETON_FIRST === 'true',
} as const
