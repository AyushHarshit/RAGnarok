# RAGnarok — Setup Guide

Step-by-step instructions to get the project running from scratch.

---

## Prerequisites

Make sure the following are installed on your machine before you begin.

| Tool       | Minimum Version | Check with            | Install                                                                 |
| ---------- | --------------- | --------------------- | ----------------------------------------------------------------------- |
| **Python** | 3.10+           | `python3 --version`   | [python.org](https://www.python.org/downloads/) or `brew install python` |
| **Node.js**| 18+             | `node --version`      | [nodejs.org](https://nodejs.org/) or `brew install node`                |
| **npm**    | 9+              | `npm --version`       | Bundled with Node.js                                                    |
| **Git**    | any             | `git --version`       | [git-scm.com](https://git-scm.com/)                                    |
| **Ollama** | latest          | `ollama --version`    | See Step 1 below                                                        |

**Hardware recommendations:**
- At least **8 GB RAM** (the `mistral` model alone uses ~4.4 GB)
- ~10 GB free disk space (model weights + Python dependencies + embeddings model)

---

## Step 1 — Install Ollama

Ollama runs LLMs locally on your machine. It is the inference engine this project depends on.

**macOS (Homebrew):**

```bash
brew install ollama
brew services start ollama
```

**macOS / Linux (script):**

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama serve            # start the server (runs on port 11434)
```

**Windows:**

Download the installer from [ollama.com/download](https://ollama.com/download).

### Pull a model

```bash
ollama pull mistral
```

This downloads the Mistral 7B model (~4.4 GB). You only need to do this once.

> **Want a different model?** `llama3` also works — just update `MODEL_NAME` in the backend `.env` file (Step 3).

### Verify Ollama is working

```bash
ollama list              # should show "mistral:latest"
ollama run mistral "ping"   # should return a short response
```

---

## Step 2 — Clone the repository

```bash
git clone <your-repo-url>
cd <project-folder>
```

You should see this structure:

```
.
├── README.md
├── SETUP.md            ← you are here
├── ragnarok-backend/        # FastAPI + LangChain + FAISS + Ollama
└── ragnarok-frontend/       # React (Vite) + Axios
```

---

## Step 3 — Set up the backend

Open a terminal and run:

```bash
cd ragnarok-backend
```

### 3.1 Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows (PowerShell)
```

### 3.2 Install Python dependencies

```bash
pip install -r requirements.txt
```

This installs FastAPI, LangChain, FAISS, SentenceTransformers, PyTorch, and other packages. It may take a few minutes on a fresh install.

### 3.3 Create the environment file

```bash
cp .env.example .env
```

The defaults work out of the box. Here's what each variable controls:

| Variable            | Default                      | Description                                           |
| ------------------- | ---------------------------- | ----------------------------------------------------- |
| `MODEL_NAME`        | `mistral`                    | Ollama model to use for answering questions            |
| `EMBEDDING_MODEL`   | `all-MiniLM-L6-v2`          | SentenceTransformers model for generating embeddings   |
| `OLLAMA_BASE_URL`   | `http://localhost:11434`     | URL where Ollama is running                            |
| `UPLOAD_DIR`        | `./uploads`                  | Where uploaded files are stored                        |
| `VECTORSTORE_DIR`   | `./vectorstore`              | Where FAISS vector indexes are stored                  |
| `MAX_FILES_PER_USER` | `5`                         | Max documents a user can upload                        |
| `CHUNK_SIZE`        | `500`                        | Character count per text chunk                         |
| `CHUNK_OVERLAP`     | `50`                         | Overlap between consecutive chunks                     |
| `TOP_K`             | `4`                          | Number of context chunks retrieved per question        |
| `ALLOWED_ORIGINS`   | `http://localhost:5173,...`   | CORS allowed origins (comma-separated)                 |

### 3.4 Start the backend server

```bash
uvicorn main:app --reload --port 8000
```

You should see:

```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

> **Note:** The first request may be slow because the SentenceTransformers embedding model (`all-MiniLM-L6-v2`, ~90 MB) is downloaded automatically on first use.

### Verify the backend

- Health check: [http://localhost:8000/health](http://localhost:8000/health)
- Interactive API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Step 4 — Set up the frontend

Open a **new terminal** (keep the backend running) and run:

```bash
cd ragnarok-frontend
```

### 4.1 Install Node dependencies

```bash
npm install
```

### 4.2 Create the environment file

```bash
cp .env.example .env
```

This sets the backend API URL:

| Variable              | Default                  | Description                  |
| --------------------- | ------------------------ | ---------------------------- |
| `VITE_API_BASE_URL`   | `http://localhost:8000`  | Backend server URL           |

### 4.3 Start the frontend dev server

```bash
npm run dev
```

You should see:

```
VITE v5.x.x  ready in XXX ms

  ➜  Local:   http://localhost:5173/
```

---

## Step 5 — Use the app

1. Open [http://localhost:5173](http://localhost:5173) in your browser.
2. **Upload documents** — drag or select up to 5 PDF, CSV, TXT, JSON, or Markdown files.
3. **Ask questions** — type a question in the chat box and press Enter.
4. **View answers** — responses stream in token-by-token with source filenames and relevant snippets cited below each answer.

---

## Running tests

The backend has automated tests with Ollama calls mocked (no running model required):

```bash
cd ragnarok-backend
source .venv/bin/activate
pytest -q
```

---

## Quick-start cheat sheet

If you've done the setup before and just want to run everything fast:

```bash
# Terminal 1 — make sure Ollama is running
brew services start ollama       # or: ollama serve

# Terminal 2 — backend
cd ragnarok-backend
source .venv/bin/activate
uvicorn main:app --reload --port 8000

# Terminal 3 — frontend
cd ragnarok-frontend
npm run dev
```

Then open [http://localhost:5173](http://localhost:5173).

---

## Troubleshooting

| Problem                                    | Fix                                                                                         |
| ------------------------------------------ | ------------------------------------------------------------------------------------------- |
| `ollama: command not found`                | Install Ollama (Step 1)                                                                      |
| `Error: connect ECONNREFUSED :11434`       | Ollama server isn't running — run `brew services start ollama` or `ollama serve`             |
| `model "mistral" not found`               | Pull the model: `ollama pull mistral`                                                        |
| Backend crashes on startup                 | Make sure the venv is activated and all dependencies are installed                            |
| CORS errors in the browser console         | Verify `ALLOWED_ORIGINS` in backend `.env` includes `http://localhost:5173`                   |
| Frontend shows "Network Error"             | Confirm the backend is running on port 8000 and `VITE_API_BASE_URL` is set correctly          |
| First query is very slow                   | Normal — the embedding model downloads on first use (~90 MB). Subsequent queries are faster   |
| `No module named 'xyz'`                   | Activate the venv: `source .venv/bin/activate`, then `pip install -r requirements.txt`        |

---

## Tech stack overview

| Layer      | Technology                                                  |
| ---------- | ----------------------------------------------------------- |
| LLM        | Ollama (Mistral 7B) — runs fully local                      |
| Embeddings | SentenceTransformers (`all-MiniLM-L6-v2`)                   |
| Vector DB  | FAISS (CPU) — per-user isolated indexes                     |
| Backend    | FastAPI + LangChain + Python                                |
| Frontend   | React 18 + Vite + Axios                                     |
| File types | PDF (pypdf), CSV (pandas), TXT, JSON (incl. JSON Lines), Markdown |
