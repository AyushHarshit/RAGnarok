# RAGnarok — Setup Guide (`lightweight` branch)

This guide is for the **cloud-backed** version of RAGnarok on the
`lightweight` branch. For the local-only version (Ollama + SentenceTransformers
+ FAISS) check out the `main` branch and follow its `SETUP.md` instead.

---

## Prerequisites

| Tool | Min version | Check | Install |
|---|---|---|---|
| Python | 3.10+ | `python3 --version` | [python.org](https://www.python.org/downloads/) or `brew install python` |
| Node.js | 18+ | `node --version` | [nodejs.org](https://nodejs.org/) or `brew install node` |
| Git | any | `git --version` | [git-scm.com](https://git-scm.com/) |

---

## Step 1 — Create the three free accounts

### 1.1 Pinecone

1. Sign up at [app.pinecone.io](https://app.pinecone.io).
2. **Create Index**:
   - Name: `ragnarok`
   - Dimensions: **384**
   - Metric: **cosine**
   - Type: **Serverless**, AWS, **us-east-1** (only free option).
3. Go to **API Keys** → copy the key.

### 1.2 Groq

1. Sign up at [console.groq.com](https://console.groq.com).
2. Go to **API Keys** → create one → copy.

### 1.3 HuggingFace

1. Sign up at [huggingface.co](https://huggingface.co).
2. **Settings → Access Tokens** → create token with **Read** scope.

---

## Step 2 — Backend

```bash
cd ragnarok-backend
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and paste your three keys:

```env
GROQ_API_KEY=...
HF_API_TOKEN=...
PINECONE_API_KEY=...
```

Run:

```bash
uvicorn main:app --reload --port 8000
```

- Health: http://localhost:8000/health
- Docs:   http://localhost:8000/docs

---

## Step 3 — Frontend

In a new terminal:

```bash
cd ragnarok-frontend
npm install
cp .env.example .env
npm run dev
```

Open http://localhost:5173.

---

## Step 4 — Use the app

1. Upload up to 5 PDF / CSV / TXT / JSON / Markdown files.
2. Ask questions in the chat box.
3. Watch answers stream in with source citations.

---

## Tests

```bash
cd ragnarok-backend
source .venv/bin/activate
pytest -q
```

External services are stubbed — tests run in ~1s without touching any cloud
quota.

---

## Deploying for free

### 4.1 Render (backend)

1. Push the `lightweight` branch to GitHub.
2. https://render.com → New → **Web Service** → connect repo.
3. Settings:
   - **Branch:** `lightweight`
   - **Root directory:** `ragnarok-backend`
   - **Runtime:** Python 3
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. **Environment**: copy every value from your `.env` into the Render env
   var UI. Set `ALLOWED_ORIGINS=http://localhost:5173,https://YOUR_VERCEL_URL`
   once you have the Vercel URL from step 4.2.

### 4.2 Vercel (frontend)

1. https://vercel.com → New Project → import the repo.
2. Settings:
   - **Branch:** `lightweight`
   - **Root directory:** `ragnarok-frontend`
   - **Framework preset:** Vite (auto-detected)
   - **Environment variables:** `VITE_API_BASE_URL=https://YOUR_RENDER_URL`
3. Deploy.

After both are deployed, go back to Render and update `ALLOWED_ORIGINS` to
include your `https://*.vercel.app` URL, then trigger a redeploy.

---

## Cold-start expectations on the free tier

| Service | Cold start | When it happens |
|---|---|---|
| Render free dyno | 30–60s | After 15 min idle |
| HuggingFace Inference | 5–20s | If the model has been idle ~hours |
| Pinecone | <1s warm, ~10s if paused | Index pauses after 7 days of zero queries |
| Groq | <1s | Doesn't really go cold |

The frontend shows a "warming up" banner after 5s of waiting on a request.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `PINECONE_API_KEY is not set` | Confirm `.env` has the key, re-run uvicorn |
| `ValueError: Vector dimension X does not match the dimension of the index Y` | Index dim ≠ embedding dim. Recreate index with **dim=384** for `all-MiniLM-L6-v2`. |
| HF returns 503 repeatedly | Free tier model is loading — retry happens automatically (3 attempts, 2/4/8s backoff). If it persists, the model may be down on HF; check status. |
| `RateLimitExceeded: 30 per 1 minute` | You're hitting the slowapi limit. Either raise `RATE_LIMIT_ASK` in `.env` or wait. |
| Browser CORS error after deploy | Add your Vercel URL to `ALLOWED_ORIGINS` on Render and redeploy. |
| Frontend "Network Error" | Check `VITE_API_BASE_URL` matches the Render URL. Render URLs change if the service is recreated. |

---

## Tech stack

| Layer | Tech |
|---|---|
| LLM | Groq (Llama 3.1 8B Instant) |
| Embeddings | HuggingFace Inference (`all-MiniLM-L6-v2`, 384-d) |
| Vector DB | Pinecone Serverless (per-user namespace) |
| Backend | FastAPI + slowapi + Python 3.10+ |
| Frontend | React 18 + Vite + Axios |
| File types | PDF (pypdf), CSV (pandas), TXT, JSON (incl. JSON Lines), Markdown |
| Hosting | Render (backend) + Vercel (frontend) |
