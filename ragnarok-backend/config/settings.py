from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    MODEL_NAME: str = "mistral"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    UPLOAD_DIR: str = "./uploads"
    VECTORSTORE_DIR: str = "./vectorstore"

    MAX_FILES_PER_USER: int = 5
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 4

    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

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

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def vectorstore_path(self) -> Path:
        p = Path(self.VECTORSTORE_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
