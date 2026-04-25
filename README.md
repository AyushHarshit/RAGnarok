# RAGnarok

Free, fully-local Retrieval-Augmented Generation web app.

- **Backend** ([ragnarok-backend/](ragnarok-backend/)) — FastAPI · LangChain · FAISS · SentenceTransformers · Ollama
- **Frontend** ([ragnarok-frontend/](ragnarok-frontend/)) — React (Vite) + Axios

No paid APIs. No OpenAI. After one-time setup, everything runs offline.

---

## End-to-end setup

### 1. Install Ollama + pull a model

```bash
curl -fsSL https://ollama.com/install.sh | sh   # macOS / Linux
ollama pull mistral
```

(`llama3` works too — just set `MODEL_NAME=llama3` in the backend `.env`.)

Verify:

```bash
ollama run mistral "ping"
```

### 2. Start the backend

```bash
cd ragnarok-backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 3. Start the frontend

In a **new terminal**:

```bash
cd ragnarok-frontend
npm install
cp .env.example .env
npm run dev
```

App: [http://localhost:5173](http://localhost:5173)

### 4. Use it

1. Upload up to 5 PDF / CSV / TXT files.
2. Ask questions in the chat box.
3. Answers stream in token-by-token. Source filenames and snippets are shown
   under each answer.

---

## How grounding works

- Each chunk stored in FAISS carries `user_id`, `document_id`, and `filename`
  metadata. Each user gets a separate FAISS index file → strict isolation.
- `/ask` retrieves top-k chunks (default 4) for the question, then prompts
  Ollama with a strict system instruction:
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

The Ollama call in `/ask` is mocked, so tests don't require a running model.

---

## Layout

```
.
├── ragnarok-backend/     # FastAPI service
└── ragnarok-frontend/    # React UI
```

See each project's README for details.
