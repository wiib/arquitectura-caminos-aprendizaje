"""
Módulo RAG para anclaje curricular oficial en Educación General Básica Superior.
"""

from .retriever import CurriculumRetriever
from .pdf_loader import PDFCurriculumLoader
from .vector_store import EmbeddedVectorStore

__all__ = ["CurriculumRetriever", "PDFCurriculumLoader", "EmbeddedVectorStore"]
