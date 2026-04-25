# RAGnarok (`lightweight` branch)

Free, cloud-hosted Retrieval-Augmented Generation web app.

- **Backend** ([ragnarok-backend/](ragnarok-backend/)) — FastAPI · LangChain · Pinecone · HuggingFace Inference · Groq · slowapi
- **Frontend** ([ragnarok-frontend/](ragnarok-frontend/)) — React (Vite) + Axios

> This branch is the deploy-ready version. The `main` branch is the
> local-only version (Ollama + SentenceTransformers + FAISS) — see its
> README for local-dev instructions.

---

## End-to-end setup (cloud-backed local dev)

### 1. Create the free accounts

| Service | URL | What to do |
|---|---|---|
| Pinecone | https://app.pinecone.io | Create index `ragnarok`, dim **384**, metric **cosine**, serverless `us-east-1`. Copy API key. |
| Groq | https://console.groq.com | Create API key. |
| HuggingFace | https://huggingface.co/settings/tokens | Create access token (Read scope). |

### 2. Start the backend

```bash
cd ragnarok-backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # paste your three API keys
uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 3. Start the frontend

In a new terminal:

```bash
cd ragnarok-frontend
npm install
cp .env.example .env
npm run dev
```

App: http://localhost:5173

### 4. Use it

1. Upload up to 5 PDF / CSV / TXT / JSON / Markdown files.
2. Ask questions. Answers stream in token-by-token.
3. Source filenames and snippets show under each answer.

---

## How grounding works

- Each chunk in Pinecone carries `user_id`, `document_id`, and `filename`
  metadata. **Each user has their own Pinecone namespace** → strict isolation.
- `/ask` retrieves top-k chunks (default 4) for the question, then prompts
  Groq with a strict system instruction:
  > Answer **only** from the provided context. If the answer isn't there,
  > reply: "I don't know based on the provided documents." Cite source
  > filenames.

So the model can't easily hallucinate outside the uploaded documents.

---

## Test the backend

```bash
cd ragnarok-backend
pytest -q
```

Pinecone is replaced with an in-memory fake, embeddings with a deterministic
stub, and Groq is mocked at the router level — tests run in ~1s and don't
touch any cloud quota.

---

## Deploying to free hosting

- **Backend → Render free tier.** Connect the GitHub repo, set root
  directory to `ragnarok-backend/`, build with
  `pip install -r requirements.txt`, start with
  `uvicorn main:app --host 0.0.0.0 --port $PORT`. Add all `.env` keys as
  env vars. **Add your Vercel URL to `ALLOWED_ORIGINS`.**
- **Frontend → Vercel.** Connect the repo, set root directory to
  `ragnarok-frontend/`, set `VITE_API_BASE_URL` to your Render URL.

> **Cold starts.** Render free tier sleeps after 15 min idle; first request
> after that takes 30–60s. HuggingFace Inference adds 5–20s if its model is
> also cold. Frontend shows a warming-up banner after 5s of silence.

---

## Layout

```
.
├── ragnarok-backend/     # FastAPI service (Pinecone + HF + Groq)
└── ragnarok-frontend/    # React UI
```

See each project's README for details.
