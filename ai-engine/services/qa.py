import numpy as np
from config import TOP_K_CHUNKS


def answer_question(query, chunks, faiss_index, embedder, top_k=TOP_K_CHUNKS):
    """Return top-K relevant chunks. Uses neural search if available, TF-IDF otherwise."""

    if faiss_index is not None and embedder and embedder.available:
        return _neural_answer(query, chunks, faiss_index, embedder, top_k)

    return _tfidf_answer(query, chunks, top_k)


def _neural_answer(query, chunks, faiss_index, embedder, top_k):
    q_emb = embedder.embed([query])
    distances, indices = embedder.search(q_emb, faiss_index, top_k=top_k)
    results = []
    for score, idx in zip(distances, indices):
        if 0 <= int(idx) < len(chunks):
            results.append({
                "chunk_index": int(idx),
                "text": chunks[int(idx)],
                "score": float(score),
            })
    return results


def _tfidf_answer(query, chunks, top_k):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    if not chunks:
        return []

    texts = [query] + chunks
    try:
        vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
        tfidf = vectorizer.fit_transform(texts)
    except ValueError:
        return [{"chunk_index": 0, "text": chunks[0], "score": 1.0}]

    q_vec = tfidf[0]
    chunk_vecs = tfidf[1:]
    sims = cosine_similarity(q_vec, chunk_vecs).flatten()
    top_indices = np.argsort(sims)[::-1][:top_k]
    return [
        {"chunk_index": int(i), "text": chunks[i], "score": float(sims[i])}
        for i in top_indices
        if i < len(chunks)
    ]
