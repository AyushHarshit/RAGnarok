# RAGnarok — Backend (lightweight branch)

Cloud-deployable RAG backend. Free-tier only.

**Stack:** FastAPI · LangChain text splitter · Pinecone · HuggingFace Inference · Groq · slowapi

> **Note:** This branch (`lightweight`) replaces the local-only stack
> (FAISS / SentenceTransformers / Ollama) with cloud APIs so the app fits in
> Render's 512 MB free tier. The `main` branch keeps the local-dev version.

---

## What it does

- `POST /upload` — accept up to 5 PDF / CSV / TXT / JSON / Markdown files per
  user, chunk them, embed via HuggingFace Inference, and upsert into a
  per-user Pinecone namespace.
- `POST /ask` — embed the question via HF, query Pinecone for top-k chunks,
  build a grounded prompt, stream the answer from Groq (Llama 3.1 8B Instant
  by default).
- `GET /documents/{user_id}` — list document IDs for a user.
- `GET /health` — health check.

Per-chunk metadata records `user_id`, `document_id`, and `filename`. Each
user gets a separate Pinecone namespace → strict isolation.

---

## Required free accounts

| Service | URL | What you need |
|---|---|---|
| **Pinecone** | https://app.pinecone.io | Index `ragnarok`, dim **384**, metric **cosine**, serverless `us-east-1`. Generate an API key. |
| **Groq** | https://console.groq.com | API key. |
| **HuggingFace** | https://huggingface.co/settings/tokens | Read-scope access token. |

(Render and Vercel signups happen at deploy time — both via GitHub OAuth, no card required.)

---

## Local setup (against the cloud APIs)

```bash
cd ragnarok-backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # fill in GROQ_API_KEY, HF_API_TOKEN, PINECONE_API_KEY
uvicorn main:app --reload --port 8000
```

Open http://localhost:8000/docs for Swagger.

---

## Configuration (`.env`)

| Var | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | _(required)_ | Groq API key |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | Groq model — see [Groq docs](https://console.groq.com/docs/models) for current options |
| `HF_API_TOKEN` | _(required)_ | HuggingFace access token |
| `HF_EMBED_URL` | `…all-MiniLM-L6-v2…` | HF Inference URL — must match Pinecone index dimension |
| `PINECONE_API_KEY` | _(required)_ | Pinecone API key |
| `PINECONE_INDEX` | `ragnarok` | Pinecone index name (dim must match `HF_EMBED_URL` model) |
| `PINECONE_NAMESPACE_PREFIX` | `""` | Optional prefix for shared indexes |
| `MAX_FILES_PER_USER` | `5` | Hard cap |
| `CHUNK_SIZE` | `500` | Approx tokens per chunk |
| `CHUNK_OVERLAP` | `50` | Approx token overlap |
| `TOP_K` | `4` | Default retrieval depth |
| `RATE_LIMIT_UPLOAD` | `10/minute` | slowapi per-user limit on `/upload` |
| `RATE_LIMIT_ASK` | `30/minute` | slowapi per-user limit on `/ask` |
| `ALLOWED_ORIGINS` | `http://localhost:5173,…` | CORS allowlist (add your Vercel URL when deploying) |

---

## Tests

```bash
pytest -q
```

External services are stubbed: Pinecone is replaced with an in-memory fake,
embeddings with a deterministic hash-based stub, and Groq is mocked at the
router level. Tests run in ~1s and don't touch any cloud quota.

---

## Deploying to Render (free tier)

1. Push this branch to GitHub.
2. https://render.com → New → **Web Service** → connect the repo.
3. Settings:
   - **Root directory:** `ragnarok-backend`
   - **Runtime:** Python 3
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. **Environment variables:** add every key from `.env.example` (real values
   from your provider dashboards). Make sure `ALLOWED_ORIGINS` includes your
   Vercel URL once you have one.
5. Deploy. First boot pulls deps; subsequent restarts are quick.

> **Cold starts.** Render's free tier sleeps after 15 minutes idle; the
> first request after that takes 30–60s while the dyno wakes up. Combine
> with HuggingFace Inference cold start (5–20s) and the worst-case first
> request can be ~90s. The frontend shows a "warming up" banner after 5s of
> silence.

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
│   ├── embeddings.py     # HF Inference
│   ├── vectorstore.py    # Pinecone
│   ├── llm.py            # Groq
│   ├── ingestion.py      # tempfile streaming + extraction
│   └── rate_limit.py     # slowapi limiter (per user_id, fallback IP)
├── models/schemas.py
├── utils/
│   ├── file_loader.py    # PDF/CSV/TXT/JSON/Markdown
│   └── text_splitter.py
├── tests/
│   ├── test_upload.py
│   └── test_ask.py
├── requirements.txt
└── .env.example
```
