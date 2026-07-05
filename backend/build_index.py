"""
Run this once to build the FAISS index from the .txt files in knowledge_base/.
Re-run it any time you add or change documents in that folder.

Usage:
    python build_index.py
"""

import os
import glob
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
KB_DIR = "knowledge_base"
CHUNK_WORDS = 100


def load_and_chunk_docs():
    chunks = []
    for filepath in glob.glob(os.path.join(KB_DIR, "*.txt")):
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()
        words = text.split()
        for i in range(0, len(words), CHUNK_WORDS):
            chunk = " ".join(words[i : i + CHUNK_WORDS])
            if chunk.strip():
                chunks.append(chunk)
    return chunks


def main():
    print("Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME)

    print("Reading and chunking documents from knowledge_base/...")
    chunks = load_and_chunk_docs()
    print(f"Found {len(chunks)} chunks.")

    if not chunks:
        print("No documents found. Add .txt files to knowledge_base/ and re-run.")
        return

    print("Encoding chunks into embeddings...")
    embeddings = model.encode(chunks)
    embeddings = np.array(embeddings).astype("float32")

    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)

    faiss.write_index(index, "kb_index.faiss")
    np.save("kb_docs.npy", np.array(chunks, dtype=object))

    print("Done. Created kb_index.faiss and kb_docs.npy")


if __name__ == "__main__":
    main()
