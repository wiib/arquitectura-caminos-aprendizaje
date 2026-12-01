"""
Cargador y segmentador de documentos curriculares en formato PDF para el módulo RAG.
Utiliza pypdf para extracción de texto y detección de destrezas con criterio de desempeño.
"""

from pathlib import Path
from typing import List, Dict, Any
import re
from pypdf import PdfReader


class PDFCurriculumLoader:
    """
    Lee archivos PDF del currículo oficial de EGB Superior y los segmenta en fragmentos semánticos.
    """

    @staticmethod
    def extract_text_from_pdf(pdf_path: Path) -> str:
        if not pdf_path.exists():
            raise FileNotFoundError(f"No se encontró el archivo PDF en: {pdf_path}")
        
        reader = PdfReader(str(pdf_path))
        full_text = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                full_text.append(text)
        return "\n\n".join(full_text)

    @classmethod
    def load_and_chunk_curriculum_pdf(
        cls, 
        pdf_path: Path, 
        subject: str = "MATHEMATICS", 
        grade_level: str = "EGB_SUPERIOR_9NO"
    ) -> List[Dict[str, Any]]:
        raw_text = cls.extract_text_from_pdf(pdf_path)
        
        # Patrón típico de destrezas del currículo de Ecuador: M.4.1.20, M.4.2.5, etc.
        pattern = re.compile(r"(M\.4\.[1-3]\.\d{1,2})", re.IGNORECASE)
        
        paragraphs = raw_text.split("\n\n")
        chunks = []
        current_code = "MINEDUC-CURRICULUM"
        current_chunk_text = []

        for p in paragraphs:
            cleaned = p.strip()
            if not cleaned or len(cleaned) < 20:
                continue
            
            match = pattern.search(cleaned)
            if match:
                if current_chunk_text:
                    chunks.append({
                        "fragment_id": current_code,
                        "curriculum_standard_code": current_code,
                        "subject": subject,
                        "grade_level": grade_level,
                        "official_source": f"Currículo Oficial PDF: {pdf_path.name}",
                        "content_text": " ".join(current_chunk_text),
                        "key_concepts": cls._extract_keywords(" ".join(current_chunk_text))
                    })
                    current_chunk_text = []
                current_code = match.group(1).upper()
            
            current_chunk_text.append(cleaned)
            
            # Limitar tamaño de chunk (~500 palabras)
            if len(" ".join(current_chunk_text).split()) > 400:
                chunks.append({
                    "fragment_id": f"{current_code}-{len(chunks)+1}",
                    "curriculum_standard_code": current_code,
                    "subject": subject,
                    "grade_level": grade_level,
                    "official_source": f"Currículo Oficial PDF: {pdf_path.name}",
                    "content_text": " ".join(current_chunk_text),
                    "key_concepts": cls._extract_keywords(" ".join(current_chunk_text))
                })
                current_chunk_text = []

        if current_chunk_text:
            chunks.append({
                "fragment_id": f"{current_code}-{len(chunks)+1}",
                "curriculum_standard_code": current_code,
                "subject": subject,
                "grade_level": grade_level,
                "official_source": f"Currículo Oficial PDF: {pdf_path.name}",
                "content_text": " ".join(current_chunk_text),
                "key_concepts": cls._extract_keywords(" ".join(current_chunk_text))
            })

        return chunks

    @staticmethod
    def _extract_keywords(text: str) -> List[str]:
        # Extracción simple de términos matemáticos recurrentes
        math_terms = [
            "ecuación", "igualdad", "incógnita", "álgebra", "término", 
            "lineal", "despeje", "racional", "propiedad", "fracción", 
            "coeficiente", "variable", "balanza", "miembro"
        ]
        text_lower = text.lower()
        return [term for term in math_terms if term in text_lower]
