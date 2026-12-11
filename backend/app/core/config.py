from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    PROJECT_NAME: str = "AccessHire AI Backend"
    API_V1_STR: str = "/api"
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,http://127.0.0.1:5174"

    # Database
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "accesshire_db"

    # Security
    JWT_SECRET: str = "accesshire_jwt_dev_secret_key_change_in_production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # AI Orchestrator & LLM
    LLM_PROVIDER: str = "gemini"  # gemini, openai, groq, ollama
    LLM_MODEL: str = "gemini-1.5-flash"
    LLM_API_KEY: str = ""

    # RAG & Vector Search (MongoDB Atlas)
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSIONS: int = 768
    RAG_BATCH_SIZE: int = 50
    VECTOR_SEARCH_INDEX_NAME: str = "interview_questions_vector_idx"

    # Storage & Datasets
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    DATASET_STORAGE_DIR: str = "./data/datasets"
    STORAGE_BACKEND: str = "local"  # "local", "s3", "gcs" (extensible for cloud object storage)

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
