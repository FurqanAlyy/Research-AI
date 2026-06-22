import joblib
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


class QueryClassifier:
    def __init__(self, pipeline: Pipeline | None = None):
        self.pipeline = pipeline

    def predict(self, query: str) -> str:
        if self.pipeline is None:
            return _keyword_fallback(query)
        return self.pipeline.predict([query])[0]

    def save(self, path: Path):
        joblib.dump(self.pipeline, path)

    @classmethod
    def load(cls, path: Path) -> "QueryClassifier":
        pipeline = joblib.load(path)
        return cls(pipeline)

    @classmethod
    def train(cls, texts: list[str], labels: list[str]) -> "QueryClassifier":
        pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=8000, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=5.0)),
        ])
        pipeline.fit(texts, labels)
        return cls(pipeline)


def _keyword_fallback(query: str) -> str:
    q = query.lower()
    if any(w in q for w in ["summarize", "summary", "overview", "tldr", "tl;dr", "gist"]):
        return "summarize"
    if any(w in q for w in ["similar", "related", "recommend", "find paper", "like this"]):
        return "find_similar"
    if any(w in q for w in ["search web", "web search", "google", "internet", "online"]):
        return "web_search"
    return "question"
