"""
Modelos Pydantic v2 para Artefactos Educativos, Rúbricas y Plantillas Estáticas.
Conforme a la especificación formal del modelo de datos (VP-04).
"""

from enum import Enum
from typing import Annotated, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Discriminator, Field, Tag, model_validator

from .governance_models import ContentOrigin, VideoProductionBrief


class ArtifactType(str, Enum):
    THEORETICAL_EXPLANATION = "THEORETICAL_EXPLANATION"
    CONTEXTUAL_ANALOGY = "CONTEXTUAL_ANALOGY"
    WORKED_EXAMPLE = "WORKED_EXAMPLE"
    PRACTICE_EXERCISE = "PRACTICE_EXERCISE"
    FORMATIVE_ASSESSMENT = "FORMATIVE_ASSESSMENT"
    VIDEO_LESSON = "VIDEO_LESSON"


class FeedbackCategory(str, Enum):
    CORRECT_REINFORCEMENT = "CORRECT_REINFORCEMENT"
    MISCONCEPTION_REMEDIATION = "MISCONCEPTION_REMEDIATION"
    SOCRATIC_HINT = "SOCRATIC_HINT"
    GENERAL_ENCOURAGEMENT = "GENERAL_ENCOURAGEMENT"


class StaticFeedbackTemplate(BaseModel):
    """
    Plantilla estática pre-aprobada por docentes para degradación controlada
    o reformulación acotada mediante el runtime SLM local.
    """
    template_id: str = Field(..., description="Identificador único de la plantilla.")
    feedback_category: FeedbackCategory = Field(..., description="Categoría pedagógica del mensaje.")
    raw_template_text: str = Field(..., description="Texto base con marcadores {variables}.")
    variables: List[str] = Field(default_factory=list, description="Lista de nombres de variables requeridas.")


class AssessmentOption(BaseModel):
    """
    Opción individual de evaluación formativa. Cada distractor modela un error conceptual (misconception).
    """
    option_id: str = Field(..., description="Identificador de la opción (ej. opt_1).")
    text: str = Field(..., description="Texto visible de la opción.")
    is_correct: bool = Field(..., description="True si es la respuesta correcta; False si es un distractor.")
    pedagogical_explanation: str = Field(..., description="Justificación pedagógica del porqué es correcta o incorrecta.")
    misconception_type: Optional[str] = Field(None, description="Etiqueta pedagógica del error conceptual (solo si is_correct=False).")
    error_summary: Optional[str] = Field(
        None,
        min_length=1,
        description=(
            "Frase breve, en segunda persona y en minúscula, que completa {student_error} en las plantillas "
            "(solo si is_correct=False; ADR-018)."
        ),
    )


class FeedbackVariables(BaseModel):
    """
    Valores aprobados por el docente para los marcadores de las plantillas del artefacto (ADR-018). Cada valor se
    escribe para encajar en la frase de la plantilla («Recuerda que {rule}»). `{student_error}` sale de
    `AssessmentOption.error_summary` de la opción elegida.
    """
    model_config = ConfigDict(extra="forbid")

    rule: Optional[str] = Field(None, min_length=1, description="Regla o propiedad que la plantilla recuerda; completa {rule}.")
    guiding_question: Optional[str] = Field(
        None, min_length=1, description="Acción o pregunta guía, sin la respuesta; completa {guiding_question}."
    )
    concept: Optional[str] = Field(None, min_length=1, description="Nombre del concepto con su artículo; completa {concept}.")


class AssessmentRubric(BaseModel):
    """
    Rúbrica de evaluación formativa que acompaña al ítem de evaluación.
    """
    question_prompt: str = Field(..., min_length=5, description="Enunciado de la pregunta o desafío matemático.")
    options: List[AssessmentOption] = Field(..., min_length=2, max_length=5, description="Opciones de respuesta.")


class LinearSeries(BaseModel):
    """
    Serie lineal ``y = slope * x + intercept`` de una visualización.

    Solo se admiten coeficientes numéricos: el modelo no envía expresiones ni código, y el
    renderizador confiable evalúa la recta con estos dos valores (ADR-011).
    """

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=80, description="Etiqueta de la serie en la leyenda.")
    slope: float = Field(..., allow_inf_nan=False, description="Pendiente m de la recta.")
    intercept: float = Field(..., allow_inf_nan=False, description="Intersección b con el eje y.")


class RichContentAccessibility(BaseModel):
    """Textos alternativos obligatorios de una visualización generada."""

    model_config = ConfigDict(extra="forbid")

    alt_text: str = Field(..., min_length=10, max_length=300, description="Alternativa breve para lectores de pantalla.")
    long_description: str = Field(
        ..., min_length=20, max_length=1200, description="Descripción larga que sustituye a la visualización."
    )


class CartesianPlotSpec(BaseModel):
    """
    Especificación declarativa de una gráfica cartesiana de funciones lineales.

    Es el primer tipo de contenido enriquecido (`kind = CARTESIAN_PLOT`). No ejecuta código: el
    servidor valida los rangos y los clientes dibujan las rectas con `slope` e `intercept`.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["CARTESIAN_PLOT"] = "CARTESIAN_PLOT"
    spec_version: int = Field(1, ge=1, description="Versión del contrato de la especificación.")
    x_min: float = Field(..., allow_inf_nan=False, description="Extremo inferior del eje x.")
    x_max: float = Field(..., allow_inf_nan=False, description="Extremo superior del eje x.")
    y_min: float = Field(..., allow_inf_nan=False, description="Extremo inferior del eje y.")
    y_max: float = Field(..., allow_inf_nan=False, description="Extremo superior del eje y.")
    x_label: str = Field(..., min_length=1, max_length=40, description="Etiqueta del eje x.")
    y_label: str = Field(..., min_length=1, max_length=40, description="Etiqueta del eje y.")
    series: List[LinearSeries] = Field(
        ..., min_length=1, max_length=3, description="Entre una y tres rectas."
    )
    interactive: bool = Field(True, description="Habilita los controles de pendiente e intersección.")
    accessibility: RichContentAccessibility = Field(..., description="Textos alternativos obligatorios.")

    @model_validator(mode="after")
    def _valid_ranges(self):
        if self.x_min >= self.x_max:
            raise ValueError("x_min debe ser menor que x_max.")
        if self.y_min >= self.y_max:
            raise ValueError("y_min debe ser menor que y_max.")
        return self


# ---------------------------------------------------------------------------
# Visualizaciones declarativas de ADR-014 §6 (se comprueban en el servidor, se dibujan en los clientes)
# ---------------------------------------------------------------------------

# Límites provisionales (B-O2): se confirman con la corrida R5 de la Fase 6.
MAX_NUMBER_LINE_TICKS = 40
MAX_NUMBER_LINE_POINTS = 8
MAX_NUMBER_LINE_INTERVALS = 4
MAX_NUMBER_LINE_JUMPS = 4
MIN_DIAGRAM_NODES = 2
MAX_DIAGRAM_NODES = 10
MAX_DIAGRAM_EDGES = 14
# Confirmado en la Fase 6 (B-O2): el límite de 60 causó 6 intentos fallidos por sí solo;
# se duplica para cubrir el máximo observado con margen.
MAX_DIAGRAM_NODE_LABEL_CHARS = 120


class NumberLinePoint(BaseModel):
    """Punto marcado sobre la recta; `filled = False` lo dibuja hueco."""

    model_config = ConfigDict(extra="forbid")

    value: float = Field(..., allow_inf_nan=False, description="Posición del punto.")
    label: str = Field(..., min_length=1, max_length=40, description="Rótulo del punto.")
    filled: bool = Field(True, description="Punto lleno (incluido) o hueco (excluido).")


class NumberLineInterval(BaseModel):
    """
    Tramo de la recta; cada extremo puede ser abierto o cerrado.

    Un lado sin cota (`unbounded_start` o `unbounded_end`) representa un conjunto que sigue más allá de la recta
    dibujada (p. ej. x > 1): ese extremo coincide con el borde de la recta, se dibuja con una flecha y su marca de
    abierto o cerrado no se usa (B-D16).
    """

    model_config = ConfigDict(extra="forbid")

    start: float = Field(..., allow_inf_nan=False, description="Extremo izquierdo.")
    end: float = Field(..., allow_inf_nan=False, description="Extremo derecho.")
    start_open: bool = Field(False, description="El extremo izquierdo no pertenece al intervalo.")
    end_open: bool = Field(False, description="El extremo derecho no pertenece al intervalo.")
    unbounded_start: bool = Field(
        False, description="El intervalo sigue hacia la izquierda más allá de la recta; `start` es igual a `x_min`."
    )
    unbounded_end: bool = Field(
        False, description="El intervalo sigue hacia la derecha más allá de la recta; `end` es igual a `x_max`."
    )
    label: Optional[str] = Field(None, min_length=1, max_length=40, description="Rótulo opcional del tramo.")


class NumberLineJump(BaseModel):
    """Salto dibujado como arco entre dos posiciones (p. ej. «+3» al sumar)."""

    model_config = ConfigDict(extra="forbid")

    start: float = Field(..., allow_inf_nan=False, description="Posición de partida.")
    end: float = Field(..., allow_inf_nan=False, description="Posición de llegada.")
    label: str = Field(..., min_length=1, max_length=40, description="Rótulo del salto.")


class NumberLineSpec(BaseModel):
    """Recta numérica con puntos, intervalos y saltos. Sin código: el cliente solo dibuja estos valores."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["NUMBER_LINE"]
    spec_version: int = Field(1, ge=1, description="Versión del contrato de la especificación.")
    x_min: float = Field(..., allow_inf_nan=False, description="Extremo izquierdo de la recta.")
    x_max: float = Field(..., allow_inf_nan=False, description="Extremo derecho de la recta.")
    tick_step: float = Field(..., gt=0, allow_inf_nan=False, description="Distancia entre marcas.")
    points: List[NumberLinePoint] = Field(default_factory=list, max_length=MAX_NUMBER_LINE_POINTS)
    intervals: List[NumberLineInterval] = Field(default_factory=list, max_length=MAX_NUMBER_LINE_INTERVALS)
    jumps: List[NumberLineJump] = Field(default_factory=list, max_length=MAX_NUMBER_LINE_JUMPS)
    accessibility: RichContentAccessibility = Field(..., description="Textos alternativos obligatorios.")

    @model_validator(mode="after")
    def _valid_line(self):
        if self.x_min >= self.x_max:
            raise ValueError("x_min debe ser menor que x_max.")
        ticks = (self.x_max - self.x_min) / self.tick_step
        if ticks > MAX_NUMBER_LINE_TICKS:
            raise ValueError(f"La recta tendría {ticks:.0f} marcas; el máximo es {MAX_NUMBER_LINE_TICKS}.")
        if not (self.points or self.intervals or self.jumps):
            raise ValueError("La recta numérica debe marcar al menos un punto, intervalo o salto.")

        def inside(value: float) -> bool:
            return self.x_min <= value <= self.x_max

        for point in self.points:
            if not inside(point.value):
                raise ValueError(f"El punto '{point.label}' ({point.value}) queda fuera de la recta.")
        for interval in self.intervals:
            if not (inside(interval.start) and inside(interval.end)):
                raise ValueError("Un intervalo queda fuera de la recta.")
            if interval.start >= interval.end:
                raise ValueError("Los extremos de un intervalo deben estar ordenados (start < end).")
            if interval.unbounded_start and interval.start != self.x_min:
                raise ValueError("Un intervalo sin cota a la izquierda debe empezar en x_min.")
            if interval.unbounded_end and interval.end != self.x_max:
                raise ValueError("Un intervalo sin cota a la derecha debe terminar en x_max.")
        for jump in self.jumps:
            if not (inside(jump.start) and inside(jump.end)):
                raise ValueError(f"El salto '{jump.label}' queda fuera de la recta.")
            if jump.start == jump.end:
                raise ValueError(f"El salto '{jump.label}' no avanza.")
        return self


class SimulationTemplate(str, Enum):
    """Plantillas cerradas: sus ecuaciones viven en los renderizadores, el modelo solo elige y parametriza."""

    NEWTON_SECOND_LAW = "NEWTON_SECOND_LAW"
    DENSITY_FLOAT_SINK = "DENSITY_FLOAT_SINK"


class SimulationParameterName(str, Enum):
    MASS_KG = "mass_kg"
    FORCE_N = "force_n"
    OBJECT_DENSITY_G_CM3 = "object_density_g_cm3"
    FLUID_DENSITY_G_CM3 = "fluid_density_g_cm3"


# Parámetros de cada plantilla y su rango físico (mínimo, máximo). Los clientes copian esta tabla.
SIMULATION_PARAMETER_RANGES = {
    SimulationTemplate.NEWTON_SECOND_LAW: {
        SimulationParameterName.MASS_KG: (0.1, 100.0),
        SimulationParameterName.FORCE_N: (0.0, 500.0),
    },
    SimulationTemplate.DENSITY_FLOAT_SINK: {
        SimulationParameterName.OBJECT_DENSITY_G_CM3: (0.1, 20.0),
        SimulationParameterName.FLUID_DENSITY_G_CM3: (0.5, 14.0),
    },
}


class SimulationParameter(BaseModel):
    """Valor inicial de un parámetro y si el estudiante puede moverlo."""

    model_config = ConfigDict(extra="forbid")

    name: SimulationParameterName = Field(..., description="Parámetro de la plantilla.")
    value: float = Field(..., allow_inf_nan=False, description="Valor inicial, dentro del rango físico.")
    adjustable: bool = Field(True, description="El estudiante puede moverlo con un control.")


class SimulationSpec(BaseModel):
    """Simulación a partir de una plantilla cerrada. El modelo no envía ecuaciones, solo parámetros."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["SIMULATION"]
    spec_version: int = Field(1, ge=1, description="Versión del contrato de la especificación.")
    template: SimulationTemplate = Field(..., description="Plantilla de la lista cerrada.")
    parameters: List[SimulationParameter] = Field(..., min_length=2, max_length=2)
    accessibility: RichContentAccessibility = Field(..., description="Textos alternativos obligatorios.")

    @model_validator(mode="after")
    def _valid_parameters(self):
        ranges = SIMULATION_PARAMETER_RANGES[self.template]
        names = [parameter.name for parameter in self.parameters]
        if sorted(n.value for n in names) != sorted(n.value for n in ranges):
            expected = ", ".join(sorted(n.value for n in ranges))
            raise ValueError(f"La plantilla {self.template.value} usa exactamente estos parámetros: {expected}.")
        for parameter in self.parameters:
            low, high = ranges[parameter.name]
            if not low <= parameter.value <= high:
                raise ValueError(
                    f"{parameter.name.value}={parameter.value} queda fuera del rango físico [{low}, {high}] "
                    f"de {self.template.value}."
                )
        return self


class DiagramShape(str, Enum):
    START = "START"
    STEP = "STEP"
    DECISION = "DECISION"
    END = "END"


class DiagramLayout(str, Enum):
    CHAIN = "CHAIN"
    CYCLE = "CYCLE"
    BRANCH = "BRANCH"


class DiagramNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(..., pattern=r"^[A-Za-z0-9_-]{1,20}$", description="Etiqueta local; no es identidad del sistema.")
    label: str = Field(..., min_length=1, max_length=MAX_DIAGRAM_NODE_LABEL_CHARS, description="Texto del bloque.")
    shape: DiagramShape = Field(..., description="Forma con la que se dibuja.")


class DiagramEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(..., description="`key` del nodo de origen.")
    target: str = Field(..., description="`key` del nodo de destino.")
    label: Optional[str] = Field(None, min_length=1, max_length=80, description="Rótulo de la flecha (p. ej. «Sí»).")


class BlockDiagramSpec(BaseModel):
    """Diagrama de bloques para procedimientos encadenados, ciclos y bifurcaciones."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["BLOCK_DIAGRAM"]
    spec_version: int = Field(1, ge=1, description="Versión del contrato de la especificación.")
    layout: DiagramLayout = Field(..., description="Disposición: cadena, ciclo o bifurcación.")
    nodes: List[DiagramNode] = Field(..., min_length=MIN_DIAGRAM_NODES, max_length=MAX_DIAGRAM_NODES)
    edges: List[DiagramEdge] = Field(..., min_length=1, max_length=MAX_DIAGRAM_EDGES)
    accessibility: RichContentAccessibility = Field(..., description="Textos alternativos obligatorios.")

    @model_validator(mode="after")
    def _valid_graph(self):
        keys = [node.key for node in self.nodes]
        if len(set(keys)) != len(keys):
            raise ValueError("Las claves de los nodos del diagrama deben ser únicas.")
        known = set(keys)
        seen = set()
        for edge in self.edges:
            if edge.source not in known or edge.target not in known:
                raise ValueError(f"La flecha {edge.source} → {edge.target} apunta a un nodo que no existe.")
            if edge.source == edge.target:
                raise ValueError(f"La flecha de '{edge.source}' vuelve sobre sí misma.")
            if (edge.source, edge.target) in seen:
                raise ValueError(f"La flecha {edge.source} → {edge.target} está repetida.")
            seen.add((edge.source, edge.target))

        outgoing = {key: [] for key in keys}
        incoming = {key: 0 for key in keys}
        for edge in self.edges:
            outgoing[edge.source].append(edge.target)
            incoming[edge.target] += 1

        if self.layout is DiagramLayout.CYCLE:
            # Un único ciclo que pasa por todos los nodos: cada uno tiene una entrada y una salida.
            if any(len(targets) != 1 for targets in outgoing.values()) or any(n != 1 for n in incoming.values()):
                raise ValueError("Un diagrama CYCLE tiene una sola flecha de entrada y una de salida por nodo.")
            current, visited = keys[0], 0
            while True:
                current = outgoing[current][0]
                visited += 1
                if current == keys[0]:
                    break
            if visited != len(keys):
                raise ValueError("Un diagrama CYCLE debe ser un único ciclo que pase por todos los nodos.")
            return self

        if self._has_cycle(outgoing):
            raise ValueError(f"Un diagrama {self.layout.value} no puede tener ciclos.")
        roots = [key for key in keys if incoming[key] == 0]
        if len(roots) != 1:
            raise ValueError(f"Un diagrama {self.layout.value} tiene un solo nodo inicial (sin flechas de entrada).")
        if self.layout is DiagramLayout.CHAIN and (
            any(len(targets) > 1 for targets in outgoing.values()) or any(n > 1 for n in incoming.values())
        ):
            raise ValueError("Un diagrama CHAIN es una sola línea: cada nodo tiene una entrada y una salida como máximo.")
        reached, pending = {roots[0]}, [roots[0]]
        while pending:
            for target in outgoing[pending.pop()]:
                if target not in reached:
                    reached.add(target)
                    pending.append(target)
        if reached != known:
            raise ValueError("Todos los nodos del diagrama deben poder alcanzarse desde el nodo inicial.")
        return self

    @staticmethod
    def _has_cycle(outgoing) -> bool:
        state = {}

        def visit(key) -> bool:
            state[key] = 1
            for target in outgoing[key]:
                if state.get(target) == 1 or (target not in state and visit(target)):
                    return True
            state[key] = 2
            return False

        return any(key not in state and visit(key) for key in outgoing)


def _visual_spec_kind(value) -> str:
    """Una especificación sin `kind` es la gráfica cartesiana, como en `rich_content` (ADR-011)."""
    if isinstance(value, dict):
        return value.get("kind", "CARTESIAN_PLOT")
    return getattr(value, "kind", "CARTESIAN_PLOT")


VisualSpec = Annotated[
    Union[
        Annotated[CartesianPlotSpec, Tag("CARTESIAN_PLOT")],
        Annotated[NumberLineSpec, Tag("NUMBER_LINE")],
        Annotated[SimulationSpec, Tag("SIMULATION")],
        Annotated[BlockDiagramSpec, Tag("BLOCK_DIAGRAM")],
    ],
    Discriminator(_visual_spec_kind),
]


# ---------------------------------------------------------------------------
# Cuerpo por bloques (ADR-014)
# ---------------------------------------------------------------------------

BLOCK_ID_PATTERN = r"^[A-Za-z0-9_-]+$"
MAX_BLOCKS_PER_ARTIFACT = 12  # Fase 6 (B-O2): máximo observado 8 de 12; se mantiene.
# Confirmado en la Fase 6 (B-O2): una respuesta válida alcanzó 295 de 300 caracteres (≥ 90 %).
MAX_FINAL_ANSWER_CHARS = 500


class TextRole(str, Enum):
    """Función pedagógica de un bloque de texto."""

    INTRO = "INTRO"
    CONTEXT = "CONTEXT"
    DEFINITION = "DEFINITION"
    EXPLANATION = "EXPLANATION"
    PROBLEM = "PROBLEM"
    COMMON_MISTAKE = "COMMON_MISTAKE"
    SUMMARY = "SUMMARY"


class MediaKind(str, Enum):
    """Medio que puede ocupar un espacio `MEDIA`. No hay `AUDIO`: el audio lee los demás bloques."""

    IMAGE = "IMAGE"
    VIDEO = "VIDEO"


class TextBlock(BaseModel):
    """Prosa con una función pedagógica; la notación matemática es texto plano."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["TEXT"]
    block_id: Optional[str] = Field(
        None, pattern=BLOCK_ID_PATTERN, description="Asignado por el servidor; el modelo no lo envía."
    )
    role: TextRole = Field(..., description="Función pedagógica del texto.")
    text: str = Field(..., min_length=1, max_length=3000, description="Texto con saltos de párrafo.")


class Step(BaseModel):
    """Paso de un procedimiento; la etiqueta nombra su submeta."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=80, description="Submeta del paso.")
    text: str = Field(..., min_length=1, max_length=600, description="Explicación del paso.")
    expression: Optional[str] = Field(None, max_length=400, description="Expresión resultante del paso.")


class StepsBlock(BaseModel):
    """
    Ejemplo resuelto o procedimiento. Los pasos van antes que el resultado final para que el
    razonamiento preceda a la conclusión en la salida del modelo.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["STEPS"]
    block_id: Optional[str] = Field(
        None, pattern=BLOCK_ID_PATTERN, description="Asignado por el servidor; el modelo no lo envía."
    )
    steps: List[Step] = Field(..., min_length=1, max_length=12, description="Pasos en orden.")
    final_answer: Optional[str] = Field(
        None, min_length=1, max_length=MAX_FINAL_ANSWER_CHARS, description="Resultado final del procedimiento."
    )


class VisualBlock(BaseModel):
    """Visualización declarativa que dibuja un componente confiable (ADR-011, ADR-014)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["VISUAL"]
    block_id: Optional[str] = Field(
        None, pattern=BLOCK_ID_PATTERN, description="Asignado por el servidor; el modelo no lo envía."
    )
    spec: VisualSpec = Field(
        ..., description="Especificación de la visualización, discriminada por `kind` (ADR-014 §6)."
    )


class MediaRequest(BaseModel):
    """Lo que el modelo pide para un espacio de medio: qué debe mostrar y para qué."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(..., min_length=10, max_length=600, description="Qué debe mostrar el medio.")
    purpose: str = Field(..., min_length=10, max_length=300, description="Para qué sirve en la secuencia.")


class MediaAssetRef(BaseModel):
    """Referencia al archivo aceptado que llena el espacio (ADR-015)."""

    model_config = ConfigDict(extra="forbid")

    asset_id: str = Field(..., pattern=BLOCK_ID_PATTERN, description="Identificador asignado por el servidor.")


class MediaBlock(BaseModel):
    """
    Espacio para una imagen o un video. El modelo escribe `request` y `accessibility`; el archivo
    (`asset`) solo lo agrega el servidor cuando el docente genera o sube un medio.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["MEDIA"]
    block_id: Optional[str] = Field(
        None, pattern=BLOCK_ID_PATTERN, description="Asignado por el servidor; el modelo no lo envía."
    )
    media_kind: MediaKind = Field(..., description="Tipo de medio del espacio.")
    request: MediaRequest = Field(..., description="Descripción y propósito del medio.")
    accessibility: RichContentAccessibility = Field(..., description="Textos alternativos obligatorios.")
    asset: Optional[MediaAssetRef] = Field(None, description="Archivo aceptado; vacío hasta que el docente actúe.")


class QuestionBlock(BaseModel):
    """La pregunta de la evaluación dentro de la secuencia."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["QUESTION"]
    block_id: Optional[str] = Field(
        None, pattern=BLOCK_ID_PATTERN, description="Asignado por el servidor; el modelo no lo envía."
    )
    rubric: AssessmentRubric = Field(..., description="Enunciado y opciones de la pregunta.")


ArtifactBlock = Annotated[
    Union[TextBlock, StepsBlock, VisualBlock, MediaBlock, QuestionBlock],
    Field(discriminator="kind"),
]


class ArtifactPayload(BaseModel):
    """
    Contenido textual y complementario del artefacto educativo.
    """
    text_content: str = Field(..., min_length=10, description="Cuerpo explicativo o enunciado del artefacto.")
    hints: List[str] = Field(default_factory=list, description="Pistas socráticas graduadas.")
    assessment_rubric: Optional[AssessmentRubric] = Field(None, description="Rúbrica de evaluación (si aplica).")
    static_templates: List[StaticFeedbackTemplate] = Field(
        default_factory=list, 
        description="Plantillas estáticas de retroalimentación para este artefacto."
    )
    feedback_variables: Optional[FeedbackVariables] = Field(
        None,
        description="Valores de {rule}, {guiding_question} y {concept} para las plantillas de este artefacto (ADR-018).",
    )
    video_brief: Optional[VideoProductionBrief] = Field(
        None, description="Guía de producción manual de video (solo VIDEO_LESSON generado por IA)."
    )
    media_material_id: Optional[str] = Field(
        None, description="ID del material FINAL (video/PDF) subido por el docente que sustituye al contenido IA."
    )
    rich_content: Optional[CartesianPlotSpec] = Field(
        None,
        description=(
            "Visualización interactiva declarativa (opcional). El texto sigue siendo obligatorio y "
            "autosuficiente; no se admite en VIDEO_LESSON."
        ),
    )
    blocks: Optional[List[ArtifactBlock]] = Field(
        None,
        min_length=1,
        max_length=MAX_BLOCKS_PER_ARTIFACT,
        description=(
            "Cuerpo como secuencia ordenada de bloques (ADR-014). Si existe, el servidor deriva de él "
            "`text_content` y `assessment_rubric`."
        ),
    )
    speech_text: Optional[str] = Field(
        None,
        min_length=1,
        description="Texto para lectura en voz alta, derivado por el servidor al empaquetar (ADR-014).",
    )


class EducationalArtifact(BaseModel):
    """
    Artefacto educativo estructurado contenido en un nodo del camino de aprendizaje.
    """
    artifact_id: str = Field(..., pattern=r"^[A-Za-z0-9_-]+$", description="Identificador único del artefacto.")
    artifact_type: ArtifactType = Field(..., description="Tipo didáctico del artefacto.")
    content_payload: ArtifactPayload = Field(..., description="Carga útil con contenido, rúbrica o plantillas.")
    origin: ContentOrigin = Field(
        ContentOrigin.AI_GENERATED, description="Procedencia del contenido (IA, editado o manual por el docente)."
    )
