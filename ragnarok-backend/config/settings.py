from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GROQ_API_KEY: str = ""
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    GROQ_TIMEOUT_SECS: float = 60.0

    HF_API_TOKEN: str = ""
    HF_EMBED_URL: str = (
        "https://router.huggingface.co/hf-inference/models/"
        "sentence-transformers/all-MiniLM-L6-v2/pipeline/feature-extraction"
    )
    HF_TIMEOUT_SECS: float = 30.0
    HF_MAX_RETRIES: int = 3
    HF_BATCH_SIZE: int = 32

    PINECONE_API_KEY: str = ""
    PINECONE_INDEX: str = "ragnarok"
    PINECONE_NAMESPACE_PREFIX: str = ""
    EMBED_DIM: int = 384

    MAX_FILES_PER_USER: int = 5
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 4

    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    RATE_LIMIT_UPLOAD: str = "10/minute"
    RATE_LIMIT_ASK: str = "30/minute"

    ALLOWED_EXTENSIONS: tuple[str, ...] = (
        ".pdf",
        ".csv",
        ".txt",
        ".json",
        ".md",
        ".markdown",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
