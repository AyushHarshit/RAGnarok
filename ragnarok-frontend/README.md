# RAGnarok — Frontend

React (Vite) UI for the RAGnarok backend. Upload up to 5 documents, ask
questions, watch streamed answers with source citations.

---

## Setup

```bash
cd ragnarok-frontend
npm install
cp .env.example .env     # adjust VITE_API_BASE_URL if your backend isn't on :8000
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

---

## Configuration

| Var | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | ragnarok-backend URL |

---

## How it works

1. The app generates a stable `user_id` on first load and stores it in
   `localStorage`. All upload + ask calls send that ID, so the backend keeps
   each browser's vectors isolated.
2. **FileUploader** posts to `POST /upload` (multipart). The backend caps at 5
   files per user and rejects unsupported extensions.
3. **ChatBox** posts to `POST /ask`. By default it streams via SSE: sources
   arrive first, then tokens are appended live. Toggle the `stream` checkbox
   to use the non-streaming path instead.
4. Source filenames + score + a snippet are shown collapsed under each answer.

---

## Project layout

```
ragnarok-frontend/
├── index.html
├── package.json
├── vite.config.js
├── .env.example
└── src/
    ├── main.jsx
    ├── pages/App.jsx
    ├── components/
    │   ├── FileUploader.jsx
    │   ├── ChatBox.jsx
    │   ├── ChatMessage.jsx
    │   └── ErrorBanner.jsx
    ├── services/api.js
    ├── hooks/useUserId.js
    └── styles/index.css
```

---

## Build for production

```bash
npm run build
npm run preview
```
