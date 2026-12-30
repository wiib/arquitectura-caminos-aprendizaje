"""
Configuración global y fixtures compartidas para la suite de pruebas automatizadas.
"""

import pytest
import uuid
from src.shared.models import (
    LearningPathBundle,
    CurriculumMetadata,
    SubjectArea,
    TargetGradeLevel,
    BloomLevel,
    LearningNode,
    NodeType,
    LearningEdge,
    EdgeType,
    EducationalArtifact,
    ArtifactType,
    ArtifactPayload,
    AssessmentRubric,
    AssessmentOption,
    StaticFeedbackTemplate,
    FeedbackCategory,
    PathSkeleton,
    SkeletonNode,
    PlannedArtifact,
    TriggerCondition,
    ComparisonOperator,
)
from src.adaptation_engine.storage.sqlite_repository import SQLiteAdaptationRepository


@pytest.fixture
def sample_math_bundle() -> LearningPathBundle:
    """
    Retorna un camino de aprendizaje completo de Matemáticas para EGB Superior
    con 3 nodos (estándar, remediación y avance).
    """
    return LearningPathBundle(
        bundle_id=str(uuid.uuid4()),
        version=1,
        curriculum_metadata=CurriculumMetadata(
            title="Ecuaciones de Primer Grado con una Incógnita en Q",
            subject=SubjectArea.MATHEMATICS,
            target_level=TargetGradeLevel.EGB_SUPERIOR_9NO,
            learning_objective="Resolver problemas cotidianos mediante ecuaciones lineales aplicando propiedades de la igualdad.",
            bloom_target=BloomLevel.APPLY,
            rag_source_references=["MINEDUC-M.4.1.20"]
        ),
        nodes=[
            LearningNode(
                node_id="node_01_concept",
                title="Balanza e Igualdad",
                node_type=NodeType.STANDARD,
                bloom_level=BloomLevel.UNDERSTAND,
                concept_key="eq_linear_balance",
                mastery_threshold=0.70,
                artifacts=[
                    EducationalArtifact(
                        artifact_id="art_01_intro",
                        artifact_type=ArtifactType.THEORETICAL_EXPLANATION,
                        content_payload=ArtifactPayload(
                            text_content="Una ecuación es una igualdad entre dos expresiones algebraicas que se mantiene en equilibrio.",
                            hints=["Piensa en una balanza de dos platos."],
                            static_templates=[
                                StaticFeedbackTemplate(
                                    template_id="tpl_intro",
                                    feedback_category=FeedbackCategory.GENERAL_ENCOURAGEMENT,
                                    raw_template_text="Bienvenido a la lección de {concept}. Recuerda que {rule}.",
                                    variables=["concept", "rule"]
                                )
                            ]
                        )
                    )
                ]
            ),
            LearningNode(
                node_id="node_02_practice",
                title="Despeje de Ecuaciones Lineales",
                node_type=NodeType.STANDARD,
                bloom_level=BloomLevel.APPLY,
                concept_key="eq_linear_transposition",
                mastery_threshold=0.70,
                artifacts=[
                    EducationalArtifact(
                        artifact_id="art_02_quiz",
                        artifact_type=ArtifactType.FORMATIVE_ASSESSMENT,
                        content_payload=ArtifactPayload(
                            text_content="Resuelve: 2x + 4 = 14. ¿Cuál es el valor de x?",
                            hints=["Resta 4 a ambos lados: 2x = 10.", "Divide ambos lados para 2."],
                            assessment_rubric=AssessmentRubric(
                                question_prompt="¿Cuál es el valor de x en 2x + 4 = 14?",
                                options=[
                                    AssessmentOption(
                                        option_id="opt_correct",
                                        text="x = 5",
                                        is_correct=True,
                                        pedagogical_explanation="Correcto: 2x = 14 - 4 = 10, luego x = 10 / 2 = 5."
                                    ),
                                    AssessmentOption(
                                        option_id="opt_sign_err",
                                        text="x = 9",
                                        is_correct=False,
                                        pedagogical_explanation="Sumaste 4 en lugar de restarlo al despejar (14 + 4 = 18).",
                                        misconception_type="SIGN_CHANGE_TRANSPOSITION_ERROR"
                                    ),
                                    AssessmentOption(
                                        option_id="opt_inv_err",
                                        text="x = 8",
                                        is_correct=False,
                                        pedagogical_explanation="Restaste 2 en lugar de dividir (10 - 2 = 8).",
                                        misconception_type="INVERSE_OPERATION_ERROR"
                                    )
                                ]
                            ),
                            static_templates=[
                                StaticFeedbackTemplate(
                                    template_id="tpl_remedial_quiz",
                                    feedback_category=FeedbackCategory.MISCONCEPTION_REMEDIATION,
                                    raw_template_text="Observamos que {student_error}. Recuerda: {rule}. Te sugerimos {guiding_question}.",
                                    variables=["student_error", "rule", "guiding_question"]
                                ),
                                StaticFeedbackTemplate(
                                    template_id="tpl_correct_quiz",
                                    feedback_category=FeedbackCategory.CORRECT_REINFORCEMENT,
                                    raw_template_text="¡Excelente! Aplicaste correctamente {rule} para hallar {concept}.",
                                    variables=["rule", "concept"]
                                )
                            ]
                        )
                    )
                ]
            ),
            LearningNode(
                node_id="node_02_remediation",
                title="Refuerzo: Operaciones Inversas y Balanza",
                node_type=NodeType.REMEDIATION,
                bloom_level=BloomLevel.UNDERSTAND,
                concept_key="eq_linear_transposition",
                mastery_threshold=0.30,  # Umbral remedial adaptado a refuerzo conceptual
                artifacts=[
                    EducationalArtifact(
                        artifact_id="art_rem_exp",
                        artifact_type=ArtifactType.WORKED_EXAMPLE,
                        content_payload=ArtifactPayload(
                            text_content="Ejemplo resuelto: En 2x + 4 = 14, como 4 está sumando, aplicamos la operación inversa que es restar 4.",
                            hints=["La suma se cancela con la resta."],
                            assessment_rubric=AssessmentRubric(
                                question_prompt="¿Cuál es la operación inversa de sumar 6?",
                                options=[
                                    AssessmentOption(
                                        option_id="opt_rem_ok",
                                        text="Restar 6",
                                        is_correct=True,
                                        pedagogical_explanation="Correcto: la resta es la operación inversa de la suma."
                                    ),
                                    AssessmentOption(
                                        option_id="opt_rem_bad",
                                        text="Multiplicar por 6",
                                        is_correct=False,
                                        pedagogical_explanation="Multiplicar es inverso de dividir.",
                                        misconception_type="INVERSE_OPERATION_ERROR"
                                    )
                                ]
                            ),
                            static_templates=[
                                StaticFeedbackTemplate(
                                    template_id="tpl_rem_done",
                                    feedback_category=FeedbackCategory.CORRECT_REINFORCEMENT,
                                    raw_template_text="¡Comprendiste la regla! Has dominado {rule}.",
                                    variables=["rule"]
                                )
                            ]
                        )
                    )
                ]
            ),
            LearningNode(
                node_id="node_03_advanced",
                title="Modelado de Problemas con Fracciones en Q",
                node_type=NodeType.ACCELERATION,
                bloom_level=BloomLevel.ANALYZE,
                concept_key="eq_linear_transposition",
                mastery_threshold=0.70,
                artifacts=[
                    EducationalArtifact(
                        artifact_id="art_03_accel",
                        artifact_type=ArtifactType.PRACTICE_EXERCISE,
                        content_payload=ArtifactPayload(
                            text_content="Desafío avanzado: Resuelve (3/4)x - 2 = 7.",
                            static_templates=[]
                        )
                    )
                ]
            )
        ],
        edges=[
            LearningEdge(
                source_node_id="node_01_concept",
                target_node_id="node_02_practice",
                edge_type=EdgeType.PREREQUISITE
            ),
            LearningEdge(
                source_node_id="node_02_practice",
                target_node_id="node_02_remediation",
                edge_type=EdgeType.REMEDIATION_BRANCH
            ),
            LearningEdge(
                source_node_id="node_02_practice",
                target_node_id="node_03_advanced",
                edge_type=EdgeType.ACCELERATION_SHORTCUT
            )
        ]
    )


@pytest.fixture
def sample_skeleton() -> PathSkeleton:
    """Esqueleto canónico de 4 nodos que cubre todos los tipos de artefacto del catálogo."""
    return PathSkeleton(
        plan_id="7f3d8a2e-1b4c-4d6f-9a8b-2c5e7f1a3b6d",
        version=1,
        curriculum_metadata=CurriculumMetadata(
            title="Resolución de Ecuaciones Lineales en Q",
            subject=SubjectArea.MATHEMATICS,
            target_level=TargetGradeLevel.EGB_SUPERIOR_9NO,
            learning_objective="Resolver problemas cotidianos mediante ecuaciones lineales aplicando propiedades de la igualdad.",
            bloom_target=BloomLevel.APPLY,
            rag_source_references=["MINEDUC-M.4.1.20"],
        ),
        nodes=[
            SkeletonNode(
                node_id="node_01",
                title="La igualdad como balanza",
                node_type=NodeType.STANDARD,
                bloom_level=BloomLevel.UNDERSTAND,
                concept_key="eq_linear_balance",
                mastery_threshold=0.7,
                rationale="Introduce la igualdad y las propiedades que se conservan al operar en ambos lados.",
                planned_artifacts=[
                    PlannedArtifact(
                        artifact_id="art_01_01",
                        artifact_type=ArtifactType.CONTEXTUAL_ANALOGY,
                        purpose="Dar sentido cotidiano a la igualdad mediante una balanza en equilibrio.",
                    ),
                    PlannedArtifact(
                        artifact_id="art_01_02",
                        artifact_type=ArtifactType.FORMATIVE_ASSESSMENT,
                        purpose="Comprobar si el estudiante distingue una igualdad válida de una alterada.",
                    ),
                ],
            ),
            SkeletonNode(
                node_id="node_02",
                title="Despeje con operaciones inversas",
                node_type=NodeType.STANDARD,
                bloom_level=BloomLevel.APPLY,
                concept_key="eq_linear_transposition",
                mastery_threshold=0.7,
                rationale="Aplica las propiedades de la igualdad para despejar la incógnita en problemas cotidianos.",
                planned_artifacts=[
                    PlannedArtifact(
                        artifact_id="art_02_01",
                        artifact_type=ArtifactType.WORKED_EXAMPLE,
                        purpose="Modelar el despeje paso a paso con un ejemplo resuelto y verificable.",
                    ),
                    PlannedArtifact(
                        artifact_id="art_02_02",
                        artifact_type=ArtifactType.PRACTICE_EXERCISE,
                        purpose="Practicar con ejercicios nuevos y retroalimentación inmediata.",
                    ),
                    PlannedArtifact(
                        artifact_id="art_02_03",
                        artifact_type=ArtifactType.VIDEO_LESSON,
                        purpose="Planificar un video breve que refuerce la transposición de términos.",
                    ),
                ],
            ),
            SkeletonNode(
                node_id="node_03",
                title="Refuerzo: operaciones inversas",
                node_type=NodeType.REMEDIATION,
                bloom_level=BloomLevel.UNDERSTAND,
                concept_key="eq_linear_transposition",
                mastery_threshold=0.4,
                rationale="Refuerza la operación inversa cuando el estudiante aún no domina el despeje.",
                planned_artifacts=[
                    PlannedArtifact(
                        artifact_id="art_03_01",
                        artifact_type=ArtifactType.THEORETICAL_EXPLANATION,
                        purpose="Explicar por qué la suma se cancela con la resta en una igualdad.",
                    )
                ],
            ),
            SkeletonNode(
                node_id="node_04",
                title="Punto de control: ecuaciones en contexto",
                node_type=NodeType.CHECKPOINT,
                bloom_level=BloomLevel.APPLY,
                concept_key="eq_linear_checkpoint",
                mastery_threshold=0.7,
                rationale="Comprueba la transferencia del despeje a un problema contextualizado antes de avanzar.",
                planned_artifacts=[
                    PlannedArtifact(
                        artifact_id="art_04_01",
                        artifact_type=ArtifactType.FORMATIVE_ASSESSMENT,
                        purpose="Verificar la aplicación autónoma del despeje en un problema nuevo.",
                    )
                ],
            ),
        ],
        edges=[
            LearningEdge(
                source_node_id="node_01",
                target_node_id="node_02",
                edge_type=EdgeType.PREREQUISITE,
            ),
            LearningEdge(
                source_node_id="node_02",
                target_node_id="node_03",
                edge_type=EdgeType.REMEDIATION_BRANCH,
                trigger_condition=TriggerCondition(
                    operator=ComparisonOperator.LT,
                    mastery_value=0.5,
                ),
            ),
            LearningEdge(
                source_node_id="node_02",
                target_node_id="node_04",
                edge_type=EdgeType.PREREQUISITE,
            ),
        ],
    )


@pytest.fixture
def in_memory_repo() -> SQLiteAdaptationRepository:
    """Retorna un repositorio SQLite en memoria para tests aislados."""
    repo = SQLiteAdaptationRepository(db_path=":memory:")
    yield repo
    repo.close()
