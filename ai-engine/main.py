import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import MODELS_DIR, TOP_K_CHUNKS
from services.pdf_extractor import extract_pdf_text, chunk_text
from services.query_classifier import QueryClassifier
from services.topic_classifier import TopicClassifier
from services.embedder import Embedder
from services.summarizer import extractive_summarize
from services.qa import answer_question
from services.recommender import Recommender
from services.web_search import web_search

# In-memory session store: session_id → session data
sessions: dict = {}

# Singletons loaded at startup
query_clf: QueryClassifier | None = None
topic_clf: TopicClassifier | None = None
embedder: Embedder | None = None
recommender: Recommender | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global query_clf, topic_clf, embedder, recommender

    print("Loading models...")
    embedder = Embedder()

    qc_path = MODELS_DIR / "query_classifier.pkl"
    if qc_path.exists():
        query_clf = QueryClassifier.load(qc_path)
        print("  Query classifier loaded")
    else:
        print("  Query classifier not found — using keyword fallback (run train.py)")

    tc_path = MODELS_DIR / "topic_classifier.pkl"
    if tc_path.exists():
        topic_clf = TopicClassifier.load(tc_path)
        print("  Topic classifier loaded")

    recommender = Recommender(embedder)
    meta_path = MODELS_DIR / "papers_metadata.json"
    if meta_path.exists():
        recommender.load(MODELS_DIR)
        print(f"  Paper recommender loaded ({len(recommender.papers)} papers)")
    else:
        print("  Paper recommender not found (run train.py)")

    yield


app = FastAPI(title="ResearchAI Engine", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    session_id: str
    query: str


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")

    content = await file.read()

    try:
        text, metadata = extract_pdf_text(content)
    except Exception as exc:
        raise HTTPException(400, f"PDF extraction failed: {exc}") from exc

    if not text.strip():
        raise HTTPException(400, "PDF appears empty or has no extractable text")

    chunks = chunk_text(text)
    if not chunks:
        chunks = [text[:1000]]  # ensure at least one chunk

    chunk_embeddings = None
    session_index = None
    if embedder and embedder.available:
        chunk_embeddings = embedder.embed(chunks)
        session_index = embedder.build_index(chunk_embeddings)

    topic = None
    if topic_clf:
        topic = topic_clf.predict(text[:3000])

    session_id = str(uuid.uuid4())
    sessions[session_id] = {
        "filename": file.filename,
        "text": text,
        "chunks": chunks,
        "chunk_embeddings": chunk_embeddings,
        "faiss_index": session_index,
        "topic": topic,
        "metadata": metadata,
    }

    return {
        "session_id": session_id,
        "filename": file.filename,
        "page_count": metadata.get("page_count", 0),
        "word_count": metadata.get("word_count", 0),
        "topic": topic,
    }


@app.post("/query")
async def handle_query(request: QueryRequest):
    session = sessions.get(request.session_id)
    if not session:
        raise HTTPException(404, "Session not found. Please re-upload your PDF.")

    query = request.query.strip()
    if not query:
        raise HTTPException(400, "Query cannot be empty")

    # Classify intent
    if query_clf:
        intent = query_clf.predict(query)
    else:
        from services.query_classifier import _keyword_fallback
        intent = _keyword_fallback(query)

    # --- Summarize ---
    if intent == "summarize":
        summary = extractive_summarize(session["text"])
        return {
            "type": "summary",
            "intent": intent,
            "content": summary,
            "topic": session.get("topic"),
        }

    # --- Find similar papers ---
    if intent == "find_similar":
        if not (recommender and recommender.is_loaded()):
            return {
                "type": "papers",
                "intent": intent,
                "papers": [],
                "message": "Paper index not loaded. Run train.py first.",
            }
        papers = recommender.find_similar(session["text"][:3000])
        return {"type": "papers", "intent": intent, "papers": papers}

    # --- Web search ---
    if intent == "web_search":
        search_query = query
        for trigger in ["search the web for", "search web for", "google", "look up", "search for", "find online"]:
            search_query = search_query.lower().replace(trigger, "").strip()
        if len(search_query) < 3:
            search_query = session.get("topic") or "research AI paper"
        results = web_search(search_query)
        return {
            "type": "web_results",
            "intent": intent,
            "query": search_query,
            "results": results,
        }

    # --- Question answering (default) ---
    # answer_question handles both neural (FAISS) and TF-IDF fallback modes
    sections = answer_question(
        query,
        session["chunks"],
        session.get("faiss_index"),
        embedder,
        top_k=TOP_K_CHUNKS,
    )
    return {"type": "answer", "intent": intent, "question": query, "sections": sections}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "active_sessions": len(sessions),
        "models": {
            "query_classifier": query_clf is not None,
            "topic_classifier": topic_clf is not None,
            "embedder": embedder is not None,
            "recommender": recommender.is_loaded() if recommender else False,
        },
    }
