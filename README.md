# ResearchAI

A single-page research assistant web app. Upload a PDF research paper, then ask questions about it, get a summary, find similar papers, and search the web — all from one interface with no page reloads.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
  - [PDF Upload & Text Extraction](#1-pdf-upload--text-extraction)
  - [Query Intent Classification](#2-query-intent-classification)
  - [Summarization](#3-summarization)
  - [Question Answering](#4-question-answering)
  - [Paper Recommendations](#5-paper-recommendations)
  - [Web Search](#6-web-search)
  - [Topic Classification](#7-topic-classification)
  - [Session Management](#8-session-management)
- [ML Models & Training](#ml-models--training)
  - [Query Intent Classifier](#query-intent-classifier)
  - [Topic Classifier](#topic-classifier)
  - [Embedder (Neural / TF-IDF Fallback)](#embedder-neural--tf-idf-fallback)
  - [Paper Recommender](#paper-recommender)
- [API Reference](#api-reference)
- [Frontend](#frontend)
- [Setup & Running](#setup--running)
- [Configuration](#configuration)
- [Dataset](#dataset)

---

## Overview

ResearchAI is a three-tier web application with no database. All state is held in memory per session. Upload a PDF and the system:

1. Extracts and cleans the text with PyMuPDF
2. Chunks it into overlapping segments
3. Classifies your query intent (summarize / question / find similar / web search)
4. Routes to the appropriate ML service and returns results

Everything happens locally — no external AI APIs, no cloud dependencies.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Browser  (React SPA — port 3000)                           │
│  Vite dev server proxies /api → localhost:3001              │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP /api/*
┌───────────────────────▼─────────────────────────────────────┐
│  Backend  (Node.js + Express — port 3001)                   │
│  · Receives file uploads (multer)                           │
│  · Forwards multipart upload to AI engine                   │
│  · Proxies JSON query requests                              │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP
┌───────────────────────▼─────────────────────────────────────┐
│  AI Engine  (Python + FastAPI — port 8000)                  │
│  · PDF extraction      (PyMuPDF)                            │
│  · Query classification (TF-IDF + Logistic Regression)      │
│  · Summarization       (extractive TF-IDF)                  │
│  · Question answering  (FAISS or TF-IDF cosine similarity)  │
│  · Paper similarity    (FAISS or TF-IDF cosine similarity)  │
│  · Web search          (DuckDuckGo via ddgs)                │
│  · In-memory sessions  (UUID → session dict)                │
└─────────────────────────────────────────────────────────────┘
```

Request flow for a query:
```
User types query
  → POST /api/query (React → Express)
    → POST /query (Express → FastAPI)
      → classify intent
        → route to service
          → return JSON
            → Express forwards → React renders result
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, plain CSS |
| Backend | Node.js, Express 4, Multer, Axios |
| AI Engine | Python 3.14, FastAPI, Uvicorn |
| PDF parsing | PyMuPDF (fitz) |
| ML — classifiers | scikit-learn (TF-IDF + Logistic Regression) |
| ML — embeddings | Sentence Transformers `all-MiniLM-L6-v2` (384-dim) |
| ML — vector search | FAISS (`IndexFlatIP`, inner-product / cosine) |
| ML — summarization | Extractive TF-IDF sentence ranking |
| ML — fallback | scikit-learn TF-IDF + cosine similarity |
| Web search | ddgs (DuckDuckGo Search) |
| Serialization | joblib (models), scipy sparse (TF-IDF matrix) |

---

## Project Structure

```
ai-lab/
├── setup.sh                        # One-command setup script
│
├── ai-engine/                      # Python FastAPI service
│   ├── main.py                     # App entry point, all API endpoints
│   ├── train.py                    # One-time model training script
│   ├── config.py                   # Central configuration constants
│   │
│   ├── data/
│   │   ├── query_dataset.py        # 155 labeled training examples (4 intent classes)
│   │   ├── fetch_arxiv.py          # Optional: fetch papers from arXiv API
│   │   └── papers_fallback.json    # 41 bundled real ML papers (no internet needed)
│   │
│   ├── services/
│   │   ├── pdf_extractor.py        # PyMuPDF text extraction + chunking
│   │   ├── query_classifier.py     # Intent classification (TF-IDF + LogReg)
│   │   ├── topic_classifier.py     # Topic/category classification
│   │   ├── embedder.py             # Sentence Transformer wrapper (TF-IDF fallback)
│   │   ├── summarizer.py           # Extractive TF-IDF summarization
│   │   ├── qa.py                   # Question answering (FAISS or TF-IDF)
│   │   ├── recommender.py          # Paper similarity search (FAISS or TF-IDF)
│   │   └── web_search.py           # DuckDuckGo search wrapper
│   │
│   ├── models/
│   │   └── trained/                # Saved model artifacts (created by train.py)
│   │       ├── query_classifier.pkl
│   │       ├── topic_classifier.pkl
│   │       ├── papers_metadata.json
│   │       ├── papers_vectorizer.pkl   # TF-IDF mode
│   │       └── papers_tfidf.npz        # TF-IDF mode
│   │
│   └── requirements.txt
│
├── backend/                        # Node.js Express API gateway
│   ├── src/
│   │   ├── index.js                # Express server setup
│   │   └── routes/api.js           # /upload, /query, /health routes
│   ├── .env                        # PORT and AI_ENGINE_URL
│   └── package.json
│
└── frontend/                       # React SPA
    ├── src/
    │   ├── App.jsx                 # Root component, state management
    │   ├── App.css                 # All styles (dark theme)
    │   └── components/
    │       ├── Header.jsx          # Top bar with status indicator
    │       ├── PDFUpload.jsx       # Drag-and-drop upload + quick actions
    │       ├── ChatPanel.jsx       # Message list + input
    │       └── ResultsPanel.jsx    # Tabbed results (Summary / Papers / Web)
    ├── vite.config.js
    └── package.json
```

---

## How It Works

### 1. PDF Upload & Text Extraction

**File:** `ai-engine/services/pdf_extractor.py`

When a PDF is uploaded:

1. PyMuPDF (`fitz`) opens the file from raw bytes in memory — no temp files.
2. Text is extracted page by page using `page.get_text("text")`.
3. The raw text is cleaned: excess whitespace collapsed, non-ASCII characters stripped.
4. The cleaned text is split into **overlapping chunks** for downstream processing.

**Chunking parameters** (from `config.py`):
- `CHUNK_SIZE = 800` characters per chunk
- `CHUNK_OVERLAP = 150` characters of overlap between consecutive chunks (preserves context across boundaries)
- `MAX_CHUNKS = 200` maximum chunks per document

Overlapping ensures that a sentence split across a chunk boundary still appears in at least one complete chunk.

---

### 2. Query Intent Classification

**File:** `ai-engine/services/query_classifier.py`

Every user query is classified into one of four intents before being routed:

| Intent | Example queries |
|--------|----------------|
| `summarize` | "summarize this paper", "give me an overview", "tl;dr" |
| `question` | "what is the methodology?", "how does attention work?" |
| `find_similar` | "find similar papers", "what are related works?" |
| `web_search` | "search the web for transformers", "google this topic" |

The classifier is a **scikit-learn pipeline**:
```
TfidfVectorizer(ngram_range=(1,2), max_features=8000, sublinear_tf=True)
  → LogisticRegression(max_iter=1000, class_weight="balanced", C=5.0)
```

It is trained on 155 hand-labeled examples (see `data/query_dataset.py`).

If the trained model is not available, a keyword-based fallback function handles classification using string matching.

---

### 3. Summarization

**File:** `ai-engine/services/summarizer.py`

Uses **extractive summarization** — selects the most important existing sentences rather than generating new text.

Algorithm:
1. Split the document text into sentences (regex on `.`, `!`, `?`).
2. Filter out sentences shorter than 25 characters.
3. Fit a TF-IDF vectorizer on all sentences.
4. Score each sentence by summing its TF-IDF term weights.
5. Always include the **first two sentences** (abstract/intro context).
6. Fill remaining slots (`SUMMARY_SENTENCES = 12` total) with the highest-scored sentences.
7. Return sentences in their original document order.

---

### 4. Question Answering

**File:** `ai-engine/services/qa.py`

Retrieves the most relevant chunks from the uploaded PDF for a given question.

**Neural mode** (when Sentence Transformer is available):
- The query is embedded into a 384-dimensional vector.
- FAISS (`IndexFlatIP`) performs inner-product search (equivalent to cosine similarity on normalized vectors) against all pre-embedded PDF chunks.
- Returns the top-K (`TOP_K_CHUNKS = 5`) chunks with relevance scores.

**TF-IDF fallback mode** (when model cannot be downloaded):
- Fits a fresh TF-IDF vectorizer on the PDF chunks + query.
- Computes cosine similarity between the query vector and all chunk vectors.
- Returns top-K chunks by similarity score.

---

### 5. Paper Recommendations

**File:** `ai-engine/services/recommender.py`

Finds real research papers from the bundled dataset that are most similar to the uploaded PDF.

**Neural mode:**
- Paper abstracts are embedded at training time and stored in a FAISS index.
- At query time, the PDF text (up to 3000 chars) is embedded and searched against the index.

**TF-IDF fallback mode:**
- At training time, a TF-IDF vectorizer is fitted on all paper abstracts and the sparse matrix is saved to `papers_tfidf.npz`.
- At query time, the PDF text is transformed with the same vectorizer and cosine similarity is computed against all papers.

Both modes return up to `TOP_K_PAPERS = 8` papers with a similarity score, title, authors, year, category, and abstract.

---

### 6. Web Search

**File:** `ai-engine/services/web_search.py`

Uses the `ddgs` library (DuckDuckGo Search) to perform a live web search.

- The search query is extracted from the user message by stripping trigger phrases ("search the web for", "google", etc.).
- Results are fetched with `region="wt-wt"` (worldwide, neutral locale) to avoid localized results.
- Returns up to `MAX_WEB_RESULTS = 6` results, each with `title`, `url`, and `snippet`.

---

### 7. Topic Classification

**File:** `ai-engine/services/topic_classifier.py`

Classifies the uploaded paper into a research category (e.g. `cs.CL`, `cs.CV`, `cs.LG`). Uses the same TF-IDF + Logistic Regression pipeline, trained on paper abstracts with their arXiv category labels.

The predicted topic is:
- Shown in the welcome message and file info panel.
- Used as fallback search query if the user asks "search web for this topic" without specifying a term.

---

### 8. Session Management

**File:** `ai-engine/main.py`

There is no database. Each uploaded PDF creates an in-memory session stored in a Python dict:

```python
sessions[session_id] = {
    "filename":         str,
    "text":             str,          # full extracted text
    "chunks":           list[str],    # overlapping text segments
    "chunk_embeddings": np.ndarray,   # neural mode only
    "faiss_index":      faiss.Index,  # neural mode only
    "topic":            str,          # predicted arXiv category
    "metadata":         dict,         # page_count, word_count
}
```

The `session_id` (UUID4) is returned to the frontend on upload and sent with every subsequent query. Sessions persist for the lifetime of the server process.

---

## ML Models & Training

Run training once before starting the server:

```bash
cd ai-engine
.venv/bin/python train.py
```

Training performs three steps in order:

### Query Intent Classifier

- **Input:** 155 labeled (text, intent) pairs from `data/query_dataset.py`
- **Pipeline:** `TfidfVectorizer` → `LogisticRegression`
- **Output:** `models/trained/query_classifier.pkl`
- **Training time:** < 1 second

### Topic Classifier

- **Input:** Paper abstracts + arXiv category labels from the papers dataset
- **Pipeline:** `TfidfVectorizer` → `LogisticRegression`
- **Output:** `models/trained/topic_classifier.pkl`
- **Training time:** < 1 second

### Embedder (Neural / TF-IDF Fallback)

The `Embedder` class (`services/embedder.py`) tries to load `sentence-transformers/all-MiniLM-L6-v2` on initialization. This model produces 384-dimensional dense embeddings optimized for semantic similarity.

If the model cannot be downloaded (e.g. network unavailable, rate-limited), `embedder.available` is set to `False` and all downstream services fall back to TF-IDF + cosine similarity automatically. The app remains fully functional in this fallback mode.

### Paper Recommender

- **Input:** 41 bundled papers from `data/papers_fallback.json` (or fetched from arXiv)
- **Neural mode:** Embeds all abstracts → builds `faiss.IndexFlatIP` → saves `papers.faiss`
- **TF-IDF mode:** Fits `TfidfVectorizer` on abstracts → saves `papers_vectorizer.pkl` + `papers_tfidf.npz`
- **Output:** `models/trained/papers_metadata.json` + index files
- **Training time:** < 5 seconds (TF-IDF) or ~30 seconds (neural, first run downloads model)

---

## API Reference

The AI engine exposes three endpoints directly. The Express backend proxies them under `/api/*`.

### `POST /upload`

Upload a PDF for analysis.

**Request:** `multipart/form-data` with field `file` (PDF).

**Response:**
```json
{
  "session_id": "uuid4-string",
  "filename":   "paper.pdf",
  "page_count": 12,
  "word_count": 4823,
  "topic":      "cs.CL"
}
```

---

### `POST /query`

Send a query against an uploaded PDF session.

**Request:**
```json
{
  "session_id": "uuid4-string",
  "query":      "what is the main contribution of this paper?"
}
```

**Response** varies by detected intent:

**`summarize`**
```json
{
  "type":    "summary",
  "intent":  "summarize",
  "content": "This paper presents...",
  "topic":   "cs.CL"
}
```

**`question`**
```json
{
  "type":     "answer",
  "intent":   "question",
  "question": "what is the methodology?",
  "sections": [
    { "chunk_index": 3, "text": "We use...", "score": 0.42 }
  ]
}
```

**`find_similar`**
```json
{
  "type":   "papers",
  "intent": "find_similar",
  "papers": [
    {
      "title":      "Attention Is All You Need",
      "authors":    ["Ashish Vaswani", "Noam Shazeer"],
      "year":       2017,
      "category":   "cs.CL",
      "abstract":   "...",
      "similarity": 0.847
    }
  ]
}
```

**`web_search`**
```json
{
  "type":    "web_results",
  "intent":  "web_search",
  "query":   "transformer attention papers",
  "results": [
    {
      "title":   "Attention Is All You Need — Explained",
      "url":     "https://...",
      "snippet": "..."
    }
  ]
}
```

---

### `GET /health`

Returns the status of all loaded models.

```json
{
  "status": "ok",
  "active_sessions": 2,
  "models": {
    "query_classifier": true,
    "topic_classifier": true,
    "embedder":         true,
    "recommender":      true
  }
}
```

---

## Frontend

The React SPA (`frontend/`) has four components and no routing library — all views are conditional renders within a single page.

| Component | File | Responsibility |
|-----------|------|----------------|
| `Header` | `components/Header.jsx` | Logo, session status pill |
| `PDFUpload` | `components/PDFUpload.jsx` | Drag-and-drop zone, upload button, file info, quick-action buttons |
| `ChatPanel` | `components/ChatPanel.jsx` | Message list with typed renderers per response type, text input |
| `ResultsPanel` | `components/ResultsPanel.jsx` | Tabbed panel: Summary / Similar Papers / Web Results |

**State** lives in `App.jsx`:
- `session` — the upload response (session_id, filename, topic, etc.)
- `messages` — chat history array, each message has a `type` field that drives the renderer
- `results` — `{ summary, papers, webResults }` mirrored into the results panel
- `loading` — boolean controlling input disable and thinking indicator

**API calls** go to `/api/*` on the same origin. Vite's dev proxy rewrites these to `http://localhost:3001`.

---

## Setup & Running

### Prerequisites

- Python 3.11+ with `python3 -m venv` support
- Node.js 18+
- ~500 MB free disk space

### Quick Setup

```bash
cd ai-lab
chmod +x setup.sh
./setup.sh
```

The setup script:
1. Creates `ai-engine/.venv` and installs Python dependencies
2. Optionally fetches papers from arXiv (skips if offline)
3. Runs `train.py` to build all model artifacts
4. Runs `npm install` in `backend/` and `frontend/`

### Manual Setup

```bash
# 1. Python environment
cd ai-engine
python3 -m venv .venv
.venv/bin/pip install --upgrade pip

# Install CPU-only PyTorch first (avoids downloading 2 GB of CUDA packages)
.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies
.venv/bin/pip install -r requirements.txt

# 2. Train models
.venv/bin/python train.py

# 3. Backend
cd ../backend
cp .env.example .env
npm install

# 4. Frontend
cd ../frontend
npm install
```

### Running

Start each service in a separate terminal:

```bash
# Terminal 1 — AI Engine
cd ai-engine
.venv/bin/uvicorn main:app --port 8000 --reload

# Terminal 2 — Backend
cd backend
npm run dev

# Terminal 3 — Frontend
cd frontend
npm run dev
```

Open **http://localhost:3000** in your browser.

### Port Summary

| Service | Port | Command |
|---------|------|---------|
| Frontend (Vite) | 3000 | `npm run dev` |
| Backend (Express) | 3001 | `npm run dev` |
| AI Engine (FastAPI) | 8000 | `uvicorn main:app --port 8000` |

---

## Configuration

All AI engine constants are in `ai-engine/config.py`:

| Constant | Default | Description |
|----------|---------|-------------|
| `ST_MODEL` | `all-MiniLM-L6-v2` | Sentence Transformer model name |
| `EMBEDDING_DIM` | `384` | Vector dimension for FAISS index |
| `CHUNK_SIZE` | `800` | Characters per text chunk |
| `CHUNK_OVERLAP` | `150` | Overlap between consecutive chunks |
| `MAX_CHUNKS` | `200` | Maximum chunks per document |
| `SUMMARY_SENTENCES` | `12` | Number of sentences in summary |
| `TOP_K_CHUNKS` | `5` | Chunks returned for QA |
| `TOP_K_PAPERS` | `8` | Similar papers returned |
| `MAX_WEB_RESULTS` | `6` | Web search results returned |

Backend environment variables (`backend/.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `3001` | Express server port |
| `AI_ENGINE_URL` | `http://localhost:8000` | FastAPI service URL |

---

## Dataset

`data/papers_fallback.json` contains 41 real ML/AI papers including:

- Attention Is All You Need (Transformer, 2017)
- BERT (2018), GPT-3 (2020), T5 (2019)
- ResNet (2015), GAN (2014), VAE (2013)
- AlphaFold 2 (2021), LLaMA (2023)
- Segment Anything (SAM, 2023)
- CLIP (2021), DALL-E (2021), Stable Diffusion (2022)
- AlphaGo (2016), DQN (2015)

To expand the dataset with live arXiv papers (requires internet):

```bash
cd ai-engine
.venv/bin/python data/fetch_arxiv.py
.venv/bin/python train.py   # retrain with new papers
```

`fetch_arxiv.py` queries 9 arXiv categories (`cs.AI`, `cs.CL`, `cs.CV`, `cs.LG`, `cs.IR`, `cs.RO`, `stat.ML`, `q-bio.BM`, `quant-ph`) and fetches up to 60 papers each.
