"""
Training script for ResearchAI models.
Run once before starting the AI engine:  python train.py
"""
import json
import sys
from pathlib import Path

from config import MODELS_DIR, DATA_DIR
from data.query_dataset import get_query_training_data
from services.query_classifier import QueryClassifier
from services.topic_classifier import TopicClassifier
from services.embedder import Embedder
from services.recommender import Recommender


def load_papers() -> list[dict]:
    for path in [DATA_DIR / "papers.json", DATA_DIR / "papers_fallback.json"]:
        if path.exists():
            with open(path) as f:
                papers = json.load(f)
            print(f"Loaded {len(papers)} papers from {path.name}")
            return papers
    return []


def train_query_classifier():
    print("\n[1/3] Training query intent classifier...")
    texts, labels = get_query_training_data()
    clf = QueryClassifier.train(texts, labels)
    clf.save(MODELS_DIR / "query_classifier.pkl")

    # Quick sanity check
    test_cases = [
        ("summarize this paper", "summarize"),
        ("find similar papers", "find_similar"),
        ("search web for transformers", "web_search"),
        ("what is the methodology", "question"),
    ]
    correct = sum(clf.predict(t) == expected for t, expected in test_cases)
    print(f"  Trained on {len(texts)} examples | Sanity check: {correct}/{len(test_cases)} correct")


def train_topic_classifier(papers: list[dict]):
    print("\n[2/3] Training topic classifier...")
    texts = [p.get("abstract", "") for p in papers if p.get("abstract")]
    labels = [p.get("category", "other") for p in papers if p.get("abstract")]

    if len(set(labels)) < 2:
        print("  Not enough distinct categories — skipping topic classifier.")
        return

    clf = TopicClassifier.train(texts, labels)
    clf.save(MODELS_DIR / "topic_classifier.pkl")
    print(f"  Trained on {len(texts)} abstracts across {len(set(labels))} categories: {sorted(set(labels))}")


def build_paper_index(papers: list[dict]):
    print("\n[3/3] Building paper embeddings and FAISS index...")
    embedder = Embedder()
    recommender = Recommender(embedder)
    recommender.build(papers)
    recommender.save(MODELS_DIR)
    print(f"  FAISS index built with {len(papers)} papers (dim={embedder.dim})")


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    papers = load_papers()
    if not papers:
        print("ERROR: No papers dataset found.")
        print("  Run:  python data/fetch_arxiv.py   (requires internet)")
        print("  Or place a papers.json in ai-engine/data/")
        sys.exit(1)

    train_query_classifier()
    train_topic_classifier(papers)
    build_paper_index(papers)

    print(f"\nAll models saved to: {MODELS_DIR}")
    print("You can now start the AI engine:  uvicorn main:app --port 8000 --reload")


if __name__ == "__main__":
    main()
