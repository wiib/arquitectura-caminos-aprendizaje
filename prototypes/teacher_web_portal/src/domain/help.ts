/**
 * Textos de las ayudas contextuales del portal (PLAN-ayudas-contextuales.md). Lenguaje docente: sin modelos,
 * tokens ni términos técnicos. Todos están aquí para revisarlos y ajustarlos en un solo lugar.
 */
import type { ContentOrigin, PlanReviewAction, PlanStatus, ReviewAction, ReviewStatus } from '../api/types'

export const STATUS_HELP: Record<ReviewStatus, string> = {
  PENDING_REVIEW: 'El contenido está listo y espera su decisión. Los estudiantes todavía no lo ven.',
  CHANGES_REQUESTED: 'Pidió cambios: edite los recursos o adjunte su material y vuelva a decidir.',
  REGENERATION_REQUESTED: 'Se está rehaciendo el contenido con sus instrucciones.',
  APPROVED: 'Publicado. Asígnelo a un curso para que los estudiantes lo reciban al sincronizar la app.',
  REJECTED: 'Descartado: no se publicará. Queda en el historial.',
}

export const PLAN_STATUS_HELP: Record<PlanStatus, string> = {
  PENDING_PLAN_REVIEW: 'La secuencia de nodos espera su revisión. Todavía no se ha redactado contenido.',
  CHANGES_REQUESTED: 'Pidió ajustes: edite la estructura y vuelva a enviarla a revisión.',
  PLAN_APPROVED: 'La estructura está aprobada. Ya puede generar el contenido de cada nodo.',
  MATERIALIZING: 'Se está redactando el contenido de cada nodo. Puede salir de esta pantalla.',
  MATERIALIZED: 'El contenido está listo para su revisión en Borradores.',
  MATERIALIZATION_FAILED: 'La generación se detuvo. Lo ya redactado se conserva: puede reintentar los nodos pendientes.',
  REJECTED: 'Estructura descartada: no se generará contenido.',
}

export const ORIGIN_HELP: Record<ContentOrigin, string> = {
  AI_GENERATED: 'Lo redactó el asistente. Revíselo antes de aprobar.',
  TEACHER_EDITED: 'Contenido del asistente que un docente modificó.',
  TEACHER_MANUAL: 'Su propio material: se conserva aunque el camino se regenere.',
}

export const ACTION_HELP: Record<ReviewAction, string> = {
  APPROVE: 'Publica el camino para asignarlo a sus cursos. Se bloquea si falta subir un video final.',
  REQUEST_CHANGES: 'Deja el camino en edición para que corrija recursos o adjunte su material. No llama al asistente.',
  REQUEST_REGENERATION:
    'El asistente rehace el contenido con sus instrucciones: todo el camino, un nodo o una parte. Su material propio se conserva.',
  REJECT: 'Descarta el camino; no se publicará. Pide un motivo.',
}

export const PLAN_ACTION_HELP: Record<PlanReviewAction, string> = {
  APPROVE: 'Confirma la secuencia de nodos. Después podrá generar el contenido de cada nodo.',
  REQUEST_CHANGES: 'Pide modificar la estructura antes de generar contenido. Pide un comentario.',
  REJECT: 'Descarta esta estructura; no se generará contenido. Pide un motivo.',
}

export const HELP = {
  // Revisión de la estructura (D-04b) y generación (D-05b)
  editStructure: 'Agregue, quite o cambie nodos, recursos y conexiones antes de aprobar.',
  generateContent: 'Redacta los recursos de cada nodo en el orden del camino. Puede tardar unos minutos.',
  retryNodes: 'Vuelve a intentar solo los nodos que fallaron o quedaron pendientes; lo ya listo se conserva.',
  reviewContent: 'Abre el contenido generado para revisarlo, editarlo y aprobarlo.',
  // Revisión del camino (D-07)
  editArtifact: 'Edite el texto, los pasos, las preguntas y las plantillas de retroalimentación de este recurso.',
  replaceWithMaterial: 'Sustituye este recurso por un archivo suyo. Se conserva aunque el camino se regenere.',
  generateScript: 'Crea el guion por escenas y los prompts para producir el video. No se genera el video.',
  viewScript: 'Vea el guion por escenas y copie los prompts en su herramienta de video.',
  downloadScript: 'Descarga el guion y los prompts en un archivo de texto (.md).',
  uploadVideo: 'Suba el video que produjo con el guion. Sin él no se puede aprobar el camino.',
  downloadPackage: 'Descarga el paquete del camino para instalarlo en la app sin internet.',
  newVersion: 'Crea un borrador con versión + 1. La versión aprobada se sigue usando hasta que apruebe la nueva.',
  assignCourse: 'Elija en qué cursos se usará el camino; los estudiantes lo reciben al sincronizar la app.',
  // Asistente (D-04)
  skill: 'La destreza del currículo oficial ancla el contenido y permite encontrar caminos de otros docentes para ella.',
  objective: 'Qué debe lograr el estudiante al final del camino. Sea concreto: el asistente lo usa para elegir los nodos.',
  bloom: 'Nivel de pensamiento que busca alcanzar: de recordar a crear. Los nodos suben de nivel hasta esta meta.',
  artifactTypes: 'Recursos que puede tener cada nodo. El asistente elige entre estos según lo que necesita cada paso.',
  ownMaterial: 'Documentos suyos (PDF, Word…) que orientan la redacción. El currículo oficial prevalece.',
  reviewers: 'Otros docentes que podrán revisar y decidir sobre este camino, además de usted.',
  // Grafo
  conditionalEdge: 'Conexión que se sigue solo si el estudiante cumple la condición, por ejemplo «si dominio < 70 %».',
} as const

/** Etapas del camino (PATH_STEPS), en el mismo orden. */
export const PATH_STEP_HELP = [
  'Elija la destreza, el objetivo y los recursos en el asistente.',
  'Revise la secuencia de nodos antes de que se redacte el contenido.',
  'El asistente redacta los recursos de cada nodo.',
  'Revise, edite o rehaga cada recurso como lo verá el estudiante.',
  'Apruebe el camino y asígnelo a un curso.',
] as const

/** Menú lateral, por ruta. */
export const NAV_HELP: Record<string, string> = {
  '/': 'Resumen de lo pendiente y de los avisos de sus caminos.',
  '/generar': 'Asistente para crear un camino nuevo a partir de una destreza.',
  '/planes': 'Secuencias de nodos generadas: por revisar, aprobadas o en generación.',
  '/borradores': 'Caminos con contenido que esperan su revisión.',
  '/materiales': 'Sus documentos de referencia y su material propio.',
  '/publicacion': 'Caminos aprobados y sus paquetes para la app.',
  '/cursos': 'Sus cursos, sus códigos de clase y los caminos asignados.',
}
