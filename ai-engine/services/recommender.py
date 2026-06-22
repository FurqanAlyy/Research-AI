import json
import numpy as np
import joblib
import scipy.sparse as sp
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from config import TOP_K_PAPERS


class Recommender:
    """
    Finds similar papers using either:
      - Neural FAISS search (when embedder is available), or
      - TF-IDF cosine similarity fallback (no model required).
    """

    def __init__(self, embedder=None):
        self.embedder = embedder
        self.papers: list[dict] = []
        # neural
        self.index = None
        # tfidf fallback
        self.vectorizer: TfidfVectorizer | None = None
        self.paper_matrix = None

    def is_loaded(self) -> bool:
        return bool(self.papers) and (
            self.index is not None or self.paper_matrix is not None
        )

    def build(self, papers: list[dict]):
        self.papers = papers
        texts = [f"{p['title']} {p['abstract']}" for p in papers]

        if self.embedder and self.embedder.available:
            embeddings = self.embedder.embed(texts)
            self.index = self.embedder.build_index(embeddings)
            print("  Built neural FAISS index")
        else:
            self.vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=20000,
                stop_words="english",
                sublinear_tf=True,
            )
            self.paper_matrix = self.vectorizer.fit_transform(texts)
            print("  Built TF-IDF similarity index (fallback)")

    def save(self, models_dir: Path):
        models_dir.mkdir(parents=True, exist_ok=True)
        with open(models_dir / "papers_metadata.json", "w") as f:
            json.dump(self.papers, f)

        if self.index is not None:
            import faiss
            faiss.write_index(self.index, str(models_dir / "papers.faiss"))

        if self.vectorizer is not None:
            joblib.dump(self.vectorizer, models_dir / "papers_vectorizer.pkl")
            sp.save_npz(str(models_dir / "papers_tfidf.npz"), self.paper_matrix)

    def load(self, models_dir: Path):
        meta = models_dir / "papers_metadata.json"
        if meta.exists():
            with open(meta) as f:
                self.papers = json.load(f)

        faiss_path = models_dir / "papers.faiss"
        if faiss_path.exists():
            import faiss
            self.index = faiss.read_index(str(faiss_path))

        vec_path = models_dir / "papers_vectorizer.pkl"
        if vec_path.exists():
            self.vectorizer = joblib.load(vec_path)
            npz = models_dir / "papers_tfidf.npz"
            if npz.exists():
                self.paper_matrix = sp.load_npz(str(npz))

    def find_similar(self, text: str, top_k: int = TOP_K_PAPERS) -> list[dict]:
        if self.index is not None and self.embedder and self.embedder.available:
            return self._neural_search(text, top_k)
        if self.vectorizer is not None and self.paper_matrix is not None:
            return self._tfidf_search(text, top_k)
        return []

    def _neural_search(self, text, top_k):
        emb = self.embedder.embed([text[:3000]])
        distances, indices = self.index.search(emb, top_k)
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if 0 <= idx < len(self.papers):
                paper = dict(self.papers[idx])
                paper["similarity"] = round(float(dist), 4)
                results.append(paper)
        return results

    def _tfidf_search(self, text, top_k):
        q_vec = self.vectorizer.transform([text[:3000]])
        sims = cosine_similarity(q_vec, self.paper_matrix).flatten()
        top_indices = np.argsort(sims)[::-1][:top_k]
        results = []
        for idx in top_indices:
            paper = dict(self.papers[int(idx)])
            paper["similarity"] = round(float(sims[idx]), 4)
            results.append(paper)
        return results
