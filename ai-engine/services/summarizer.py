import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from config import SUMMARY_SENTENCES


def extractive_summarize(text: str, n_sentences: int = SUMMARY_SENTENCES) -> str:
    sentences = _split_sentences(text)

    if len(sentences) <= n_sentences:
        return ' '.join(sentences)

    try:
        vectorizer = TfidfVectorizer(stop_words='english', max_features=5000)
        tfidf = vectorizer.fit_transform(sentences)
        scores = np.asarray(tfidf.sum(axis=1)).flatten()
    except ValueError:
        return ' '.join(sentences[:n_sentences])

    # Always include the first two sentences (intro context)
    forced = {0, 1}
    remaining_slots = n_sentences - len(forced)

    ranked = np.argsort(scores)[::-1]
    top_indices = set()
    for idx in ranked:
        if idx not in forced and len(top_indices) < remaining_slots:
            top_indices.add(int(idx))

    selected = sorted(forced | top_indices)
    return ' '.join(sentences[i] for i in selected)


def _split_sentences(text: str) -> list[str]:
    raw = re.split(r'(?<=[.!?])\s+', text)
    cleaned = [s.strip() for s in raw if len(s.strip()) > 25]
    return cleaned
