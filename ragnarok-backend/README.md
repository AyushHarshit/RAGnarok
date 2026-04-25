# RAGnarok — Backend

Retrieval-Augmented Generation backend. Fully local. No paid APIs.

**Stack:** FastAPI · LangChain text splitter · FAISS · SentenceTransformers · Ollama

---

## What it does

- `POST /upload` — accept up to 5 PDF / CSV / TXT / JSON / Markdown files per
  user, chunk them, embed with SentenceTransformers, and store the vectors in
  a per-user FAISS index.
- `POST /ask` — embed the user's question, retrieve top-k chunks (default 4)
  from that user's index, build a grounded prompt, and call Ollama for the
  answer. Supports streaming via SSE.
- `GET /documents/{user_id}` — list document IDs uploaded by a user.
- `GET /health` — health check.

Per-chunk metadata records `user_id`, `document_id`, and `filename`. Each user
gets a separate FAISS index on disk, so users cannot see each other's data.

---

## Prerequisites

1. **Python 3.10+**
2. **[Ollama](https://ollama.com/)** — runs the LLM locally.

### Install Ollama

macOS / Linux:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Or download from [ollama.com/download](https://ollama.com/download).

### Pull a model

```bash
ollama pull mistral
# or
ollama pull llama3
```

Make sure `ollama serve` is running (the installer launches it as a service on
macOS; on Linux you may need to run `ollama serve` manually in another shell).

Test it:

```bash
ollama run mistral "Hello"
```

---

## Setup

```bash
cd ragnarok-backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # tweak if you want a different model
```

The first run will download the SentenceTransformers model
(`all-MiniLM-L6-v2`, ~80 MB) into your local HuggingFace cache.

---

## Run

```bash
uvicorn main:app --reload --port 8000
```

Open [http://localhost:8000/docs](http://localhost:8000/docs) for interactive
Swagger UI.

---

## API

### `POST /upload`

`multipart/form-data`:

- `user_id` (string, required)
- `files` (one or more PDF/CSV/TXT, max 5 per user total)

```bash
curl -X POST http://localhost:8000/upload \
  -F "user_id=alice" \
  -F "files=@./mydoc.pdf" \
  -F "files=@./notes.txt"
```

### `POST /ask`

`application/json`:

```json
{
  "user_id": "alice",
  "question": "What did the report say about Q3 revenue?",
  "top_k": 4,
  "stream": false
}
```

When `stream: true`, the response is `text/event-stream` with three event
types: `sources`, `token`, `done` (and `error` on failure).

---

## Configuration (`.env`)

| Var | Default | Purpose |
|---|---|---|
| `MODEL_NAME` | `mistral` | Ollama model tag |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | SentenceTransformers model |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Where Ollama is listening |
| `MAX_FILES_PER_USER` | `5` | Hard cap |
| `CHUNK_SIZE` | `500` | Approx tokens per chunk (×4 chars) |
| `CHUNK_OVERLAP` | `50` | Approx token overlap |
| `TOP_K` | `4` | Default retrieval depth |
| `ALLOWED_ORIGINS` | `http://localhost:5173,...` | CORS allowlist |

---

## Project layout

```
ragnarok-backend/
├── main.py
├── config/settings.py
├── routers/
│   ├── upload.py
│   └── ask.py
├── services/
│   ├── embeddings.py
│   ├── vectorstore.py
│   ├── llm.py
│   └── ingestion.py
├── models/schemas.py
├── utils/
│   ├── file_loader.py
│   └── text_splitter.py
├── tests/
│   ├── test_upload.py
│   └── test_ask.py
├── requirements.txt
└── .env.example
```

---

## Tests

```bash
pytest -q
```

The Ollama call in `/ask` is mocked, so tests run without a live Ollama
server. Tests use a temp directory for the vector store, so they don't touch
your real `vectorstore/` folder.

---

## Notes on grounding

The system prompt instructs the model to answer **only** from the supplied
context and to reply *"I don't know based on the provided documents."* when
the answer isn't there. Sources (filenames) are returned alongside the answer
so the user can verify.
