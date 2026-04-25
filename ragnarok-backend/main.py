import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import _rate_limit_exceeded_handler

from config.settings import get_settings
from routers import ask, upload
from services.rate_limit import limiter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RAGnarok Backend",
        description="RAGnarok — cloud RAG service using Pinecone + HF Inference + Groq.",
        version="2.0.0",
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)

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
            "llm_model": settings.GROQ_MODEL,
            "vector_store": "pinecone",
            "embedding_provider": "huggingface",
        }

    @app.get("/", tags=["meta"])
    def root() -> dict:
        return {"name": "ragnarok-backend", "docs": "/docs", "health": "/health"}

    return app


app = create_app()
