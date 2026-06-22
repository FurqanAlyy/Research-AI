import joblib
from pathlib import Path
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


class TopicClassifier:
    def __init__(self, pipeline: Pipeline | None = None):
        self.pipeline = pipeline

    def predict(self, text: str) -> str:
        if self.pipeline is None:
            return "Unknown"
        return self.pipeline.predict([text[:3000]])[0]

    def save(self, path: Path):
        joblib.dump(self.pipeline, path)

    @classmethod
    def load(cls, path: Path) -> "TopicClassifier":
        pipeline = joblib.load(path)
        return cls(pipeline)

    @classmethod
    def train(cls, texts: list[str], labels: list[str]) -> "TopicClassifier":
        pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=15000,
                stop_words="english",
                sublinear_tf=True,
            )),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=1.0)),
        ])
        pipeline.fit(texts, labels)
        return cls(pipeline)
