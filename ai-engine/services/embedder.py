import numpy as np
from config import ST_MODEL, EMBEDDING_DIM


class Embedder:
    """
    Neural embedder using SentenceTransformer.
    If the model cannot be loaded, `available` is False and callers
    must fall back to TF-IDF similarity (see qa.py / recommender.py).
    """

    def __init__(self, model_name: str = ST_MODEL):
        self.available = False
        self.model = None
        self.dim = EMBEDDING_DIM

        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
            self.available = True
            print("  Neural embedder loaded (sentence-transformers)")
        except Exception as exc:
            print(f"  Neural embedder unavailable ({exc}); using TF-IDF fallback")

    def embed(self, texts) -> np.ndarray:
        if not self.available:
            raise RuntimeError("Embedder not available")
        if isinstance(texts, str):
            texts = [texts]
        return self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).astype(np.float32)

    def build_index(self, embeddings: np.ndarray):
        import faiss
        index = faiss.IndexFlatIP(self.dim)
        index.add(embeddings)
        return index

    def search(self, query_embedding: np.ndarray, index, top_k: int = 5):
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        distances, indices = index.search(query_embedding.astype(np.float32), top_k)
        return distances[0], indices[0]
