import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv

# Locate .env file relative to OpsCopilot-ai root
BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict

    class Settings(BaseSettings):
        model_config = SettingsConfigDict(
            env_file=str(ENV_PATH),
            env_file_encoding="utf-8",
            extra="ignore",
        )

        # Server configuration
        APP_NAME: str = "opscopilot-ai"
        APP_ENV: str = "development"
        HOST: str = "0.0.0.0"
        PORT: int = 8000
        INTERNAL_API_SECRET: str = os.getenv("INTERNAL_API_SECRET", "")
        CORS_ORIGINS: List[str] = [
            "http://localhost:5173",
            "http://localhost:3000",
            "http://localhost:5000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5000",
        ]

        # Gemini config
        GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
        EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "gemini-embedding-2")
        EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "768"))
        LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
        FAST_LLM_MODEL: str = os.getenv("FAST_LLM_MODEL", "gemini-3.5-flash-lite")

        # MongoDB config
        MONGODB_URI: str = os.getenv("MONGODB_URI", "")
        MONGODB_PASSWORD: str = os.getenv("MONGODB_PASSWORD", "")
        MONGODB_USERNAME: str = os.getenv("MONGODB_USERNAME", "")
        MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "opscopilot_vectors")
        MONGODB_COLLECTION: str = os.getenv("MONGODB_COLLECTION", "document_chunks")
        CHECKPOINT_DATABASE: str = os.getenv("CHECKPOINT_DATABASE", "opscopilot_ai")

        @property
        def resolved_mongo_uri(self) -> str:
            uri = self.MONGODB_URI
            if "<db_password>" in uri and self.MONGODB_PASSWORD:
                uri = uri.replace("<db_password>", self.MONGODB_PASSWORD)
            return uri

except ImportError:
    # Lightweight fallback if pydantic-settings is not installed
    from pydantic import BaseModel

    class Settings(BaseModel):
        APP_NAME: str = os.getenv("APP_NAME", "opscopilot-ai")
        APP_ENV: str = os.getenv("APP_ENV", "development")
        HOST: str = os.getenv("HOST", "0.0.0.0")
        PORT: int = int(os.getenv("PORT", "8000"))
        INTERNAL_API_SECRET: str = os.getenv("INTERNAL_API_SECRET", "")
        CORS_ORIGINS: List[str] = [
            "http://localhost:5173",
            "http://localhost:3000",
            "http://localhost:5000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5000",
        ]

        # Gemini Configuration
        GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
        EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "gemini-embedding-2")
        EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "768"))
        LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
        FAST_LLM_MODEL: str = os.getenv("FAST_LLM_MODEL", "gemini-3.5-flash-lite")

        # MongoDB Configuration
        MONGODB_URI: str = os.getenv("MONGODB_URI", "")
        MONGODB_PASSWORD: str = os.getenv("MONGODB_PASSWORD", "")
        MONGODB_USERNAME: str = os.getenv("MONGODB_USERNAME", "")
        MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "opscopilot_vectors")
        MONGODB_COLLECTION: str = os.getenv("MONGODB_COLLECTION", "document_chunks")
        CHECKPOINT_DATABASE: str = os.getenv("CHECKPOINT_DATABASE", "opscopilot_ai")

        @property
        def resolved_mongo_uri(self) -> str:
            uri = self.MONGODB_URI
            if "<db_password>" in uri and self.MONGODB_PASSWORD:
                uri = uri.replace("<db_password>", self.MONGODB_PASSWORD)
            return uri


settings = Settings()
