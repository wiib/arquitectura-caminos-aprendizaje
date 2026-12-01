"""
Recuperador curricular RAG para el anclaje pedagógico de artefactos educativos STEM.
"""

from typing import List, Dict, Any, Optional
from pathlib import Path
import json
import logging

from .vector_store import EmbeddedVectorStore
from .pdf_loader import PDFCurriculumLoader
from ..config import settings

logger = logging.getLogger(__name__)


class CurriculumRetriever:
    """
    Gestiona la ingesta de documentos curriculares (JSON semillas y PDFs oficiales)
    y provee el método de recuperación contextual para alimentar el prompt del LLM.
    """

    def __init__(self, data_dir: Path = settings.curriculum_data_dir):
        self.data_dir = data_dir
        self.vector_store = EmbeddedVectorStore()
        self._initialize_index()

    def _initialize_index(self):
        docs_to_index = []
        
        # 1. Cargar semillas JSON estructuradas (ej. seed_math_egb.json)
        seed_files = list(self.data_dir.glob("*.json"))
        for sfile in seed_files:
            try:
                with open(sfile, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        docs_to_index.extend(data)
                        logger.info(f"Cargados {len(data)} fragmentos curriculares desde {sfile.name}")
            except Exception as e:
                logger.error(f"Error cargando semilla {sfile.name}: {e}")

        # 2. Cargar PDFs oficiales si existen en la carpeta
        pdf_files = list(self.data_dir.glob("*.pdf"))
        for pfile in pdf_files:
            try:
                chunks = PDFCurriculumLoader.load_and_chunk_curriculum_pdf(pfile)
                docs_to_index.extend(chunks)
                logger.info(f"Indexados {len(chunks)} fragmentos desde PDF {pfile.name}")
            except Exception as e:
                logger.error(f"Error procesando PDF {pfile.name}: {e}")

        if docs_to_index:
            self.vector_store.add_documents(docs_to_index)
            logger.info(f"Índice vectorial inicializado con {len(docs_to_index)} fragmentos totales.")
        else:
            logger.warning("No se encontraron documentos curriculares para indexar.")

    def retrieve_context(
        self,
        learning_objective: str,
        top_k: int = 3,
        *,
        subject: Optional[str] = None,
        grade_level: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Recupera los fragmentos curriculares más relevantes para un objetivo de aprendizaje dado.

        ``subject`` restringe la búsqueda al área solicitada (evita que un objetivo de
        Matemática recupere fragmentos de Ciencias Naturales y viceversa). ``grade_level``
        es una preferencia, no un filtro duro: los fragmentos del mismo grado se ordenan
        primero y el resto se conserva como contexto de prerrequisito.
        """
        subject_value = getattr(subject, "value", subject)
        grade_value = getattr(grade_level, "value", grade_level)

        # El corpus es pequeño; se puntúan todos los documentos antes de filtrar para que
        # un área con pocos fragmentos no quede vacía por el corte de ``top_k``.
        results = self.vector_store.similarity_search(
            learning_objective, top_k=max(len(self.vector_store.documents), top_k)
        )
        if subject_value:
            results = [
                (doc, score)
                for doc, score in results
                if (doc.get("subject") or "").upper() == str(subject_value).upper()
            ]
        # Un fragmento sin coincidencia léxica (score 0) no es contexto recuperado. El
        # umbral relativo evita rellenar ``top_k`` con fragmentos del mismo ámbito que
        # apenas comparten términos con el objetivo.
        results = [(doc, score) for doc, score in results if score > 0]
        if results:
            relevance_floor = results[0][1] * 0.3
            results = [(doc, score) for doc, score in results if score >= relevance_floor]
        if grade_value:
            same_grade = [
                (doc, score)
                for doc, score in results
                if (doc.get("grade_level") or "").upper() == str(grade_value).upper()
            ]
            other_grades = [
                (doc, score)
                for doc, score in results
                if (doc.get("grade_level") or "").upper() != str(grade_value).upper()
            ]
            results = same_grade + other_grades
        results = results[:top_k]

        fragments = []
        for doc, score in results:
            fragments.append({
                "fragment_id": doc.get("fragment_id", "MINEDUC-STANDARD"),
                "curriculum_standard_code": doc.get("curriculum_standard_code", "M.4.1.20"),
                "official_source": doc.get("official_source", "Currículo Nacional de Matemáticas"),
                "content_text": doc.get("content_text", ""),
                "relevance_score": score,
                "documented_misconceptions": doc.get("documented_misconceptions", [])
            })

        return {
            "query_objective": learning_objective,
            "retrieved_fragments": fragments
        }

    # ------------------------------------------------------------------ catálogo para el portal docente
    def list_skills(
        self,
        subject: Optional[str] = None,
        grade_level: Optional[str] = None,
        query: str = "",
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Lista y busca destrezas curriculares indexadas para el buscador del asistente de generación (D-04).
        Sin texto de búsqueda devuelve el catálogo filtrado; con texto ordena por similitud semántica.
        """
        if query and query.strip():
            ranked = self.vector_store.similarity_search(query, top_k=max(limit * 4, 50))
            candidates = [doc for doc, score in ranked if score > 0]
        else:
            candidates = list(self.vector_store.documents)

        selected: Dict[str, Dict[str, Any]] = {}
        for doc in candidates:
            if not doc.get("curriculum_standard_code"):
                continue
            if subject and (doc.get("subject") or "").upper() != subject.upper():
                continue
            if grade_level and (doc.get("grade_level") or "").upper() != grade_level.upper():
                continue
            code = doc["curriculum_standard_code"]
            current = selected.get(code)
            # Se conserva el fragmento más rico (mayor texto) por código de destreza.
            if current is None or len(doc.get("content_text", "")) > len(current.get("content_text", "")):
                selected[code] = doc

        skills = [self._skill_summary(doc) for doc in selected.values()]
        return skills[:limit]

    def get_skill(self, code: str) -> Optional[Dict[str, Any]]:
        """
        Devuelve el fragmento curricular de una destreza por su código oficial (M.4.1.20) o por fragment_id.
        """
        needle = (code or "").strip().lower()
        if not needle:
            return None
        best: Optional[Dict[str, Any]] = None
        for doc in self.vector_store.documents:
            doc_code = (doc.get("curriculum_standard_code") or "").lower()
            doc_fragment = (doc.get("fragment_id") or "").lower()
            if needle in (doc_code, doc_fragment):
                if best is None or len(doc.get("content_text", "")) > len(best.get("content_text", "")):
                    best = doc
        return self._skill_summary(best) if best else None

    @staticmethod
    def _skill_summary(doc: Dict[str, Any]) -> Dict[str, Any]:
        code = doc.get("curriculum_standard_code", "")
        return {
            "fragment_id": doc.get("fragment_id", code),
            "curriculum_standard_code": code,
            "topic": doc.get("topic") or code,
            "subject": doc.get("subject"),
            "grade_level": doc.get("grade_level"),
            "official_source": doc.get("official_source", ""),
            "content_text": doc.get("content_text", ""),
            "key_concepts": doc.get("key_concepts", []),
            "documented_misconceptions": doc.get("documented_misconceptions", []),
        }
