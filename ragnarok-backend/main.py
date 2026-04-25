import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import get_settings
from routers import ask, upload

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RAGnarok Backend",
        description="RAGnarok — local RAG service using FAISS + SentenceTransformers + Ollama.",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(upload.router)
    app.include_router(ask.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {
            "status": "ok",
            "model": settings.MODEL_NAME,
            "embedding_model": settings.EMBEDDING_MODEL,
        }

    @app.get("/", tags=["meta"])
    def root() -> dict:
        return {"name": "ragnarok-backend", "docs": "/docs", "health": "/health"}

    return app


app = create_app()
