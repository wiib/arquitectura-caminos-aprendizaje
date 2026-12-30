"""
Almacén vectorial embebido ligero con búsqueda de similitud semántica y léxica híbrida.
Indexa destrezas curriculares y fragmentos pedagógicos de EGB Superior.
"""

from typing import List, Dict, Any, Tuple
import math
import re
import json
from pathlib import Path


class EmbeddedVectorStore:
    """
    Almacén de vectores en memoria ligero y determinista, optimizado para ejecución
    sin dependencias externas pesadas en entornos de prueba locales.
    """

    def __init__(self):
        self.documents: List[Dict[str, Any]] = []
        self.vocabulary: Dict[str, int] = {}
        self.doc_vectors: List[Dict[int, float]] = []

    def add_documents(self, docs: List[Dict[str, Any]]):
        for doc in docs:
            self.documents.append(doc)
            tokens = self._tokenize(doc.get("content_text", "") + " " + " ".join(doc.get("key_concepts", [])))
            for t in tokens:
                if t not in self.vocabulary:
                    self.vocabulary[t] = len(self.vocabulary)
        
        self._recompute_vectors()

    def _tokenize(self, text: str) -> List[str]:
        # Normalizar acentos y signos
        text = text.lower()
        text = re.sub(r"[áàä]", "a", text)
        text = re.sub(r"[éèë]", "e", text)
        text = re.sub(r"[íìï]", "i", text)
        text = re.sub(r"[óòö]", "o", text)
        text = re.sub(r"[úùü]", "u", text)
        tokens = re.findall(r"[a-z0-9_]{3,}", text)
        stopwords = {
            "para", "como", "este", "esta", "estos", "estas", "entre", "sobre", 
            "hacia", "desde", "hasta", "donde", "cuando", "criterio", "desempeno"
        }
        return [t for t in tokens if t not in stopwords]

    def _recompute_vectors(self):
        self.doc_vectors = []
        n_docs = len(self.documents)
        if n_docs == 0:
            return

        # Calcular frecuencia de documentos (DF)
        doc_freq: Dict[int, int] = {}
        doc_term_freqs = []

        for doc in self.documents:
            tokens = self._tokenize(doc.get("content_text", "") + " " + " ".join(doc.get("key_concepts", [])))
            tf: Dict[int, int] = {}
            for t in tokens:
                idx = self.vocabulary[t]
                tf[idx] = tf.get(idx, 0) + 1
            doc_term_freqs.append(tf)
            for idx in tf.keys():
                doc_freq[idx] = doc_freq.get(idx, 0) + 1

        # Calcular vectores TF-IDF normalizados
        for tf in doc_term_freqs:
            vec = {}
            norm_sq = 0.0
            for idx, count in tf.items():
                idf = math.log((n_docs + 1) / (doc_freq[idx] + 1)) + 1.0
                val = count * idf
                vec[idx] = val
                norm_sq += val * val
            
            norm = math.sqrt(norm_sq) if norm_sq > 0 else 1.0
            normalized_vec = {k: v / norm for k, v in vec.items()}
            self.doc_vectors.append(normalized_vec)

    def similarity_search(self, query: str, top_k: int = 3) -> List[Tuple[Dict[str, Any], float]]:
        if not self.documents:
            return []

        q_tokens = self._tokenize(query)
        q_vec = {}
        norm_sq = 0.0
        n_docs = len(self.documents)

        for t in q_tokens:
            if t in self.vocabulary:
                idx = self.vocabulary[t]
                q_vec[idx] = q_vec.get(idx, 0.0) + 1.0

        for idx, count in q_vec.items():
            norm_sq += count * count

        norm = math.sqrt(norm_sq) if norm_sq > 0 else 1.0
        normalized_q_vec = {k: v / norm for k, v in q_vec.items()}

        scores = []
        for i, d_vec in enumerate(self.doc_vectors):
            dot_product = 0.0
            for idx, q_val in normalized_q_vec.items():
                if idx in d_vec:
                    dot_product += q_val * d_vec[idx]
            
            # Bonificación si la query menciona directamente el código del estándar (ej. M.4.1.20)
            doc_code = self.documents[i].get("curriculum_standard_code", "")
            if doc_code and doc_code.lower() in query.lower():
                dot_product = min(1.0, dot_product + 0.5)

            scores.append((self.documents[i], round(dot_product, 4)))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
