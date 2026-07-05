"""
RAG tool: searches the local FAISS index built from files in knowledge_base/.
Run build_index.py once (and again whenever you add new .txt files) before using this.
"""

import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(BASE_DIR, "kb_index.faiss")
DOCS_PATH = os.path.join(BASE_DIR, "kb_docs.npy")

_model = None
_index = None
_docs = None


def _load():
    global _model, _index, _docs
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    if _index is None:
        if not os.path.exists(INDEX_PATH):
            raise FileNotFoundError(
                "kb_index.faiss not found. Run 'python build_index.py' first."
            )
        _index = faiss.read_index(INDEX_PATH)
    if _docs is None:
        _docs = np.load(DOCS_PATH, allow_pickle=True)


def search_knowledge_base(query: str, k: int = 3) -> str:
    """Search the local document knowledge base and return the top matching chunks."""
    _load()
    query_vec = _model.encode([query]).astype("float32")
    distances, indices = _index.search(query_vec, k)

    results = []
    for idx, dist in zip(indices[0], distances[0]):
        if 0 <= idx < len(_docs):
            results.append(f"(relevance score {dist:.2f}) {_docs[idx]}")

    return "\n\n".join(results) if results else "No relevant documents found in the knowledge base."
