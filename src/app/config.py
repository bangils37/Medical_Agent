from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    APP_NAME: str = Field("retrieval_service")
    VERSION: str = Field("0.1.0")
    
    # Elasticsearch
    ELASTIC_URL: str = Field("http://localhost:9200")
    ELASTIC_USER: str = Field("")
    ELASTIC_PASS: str = Field("")

    # Qdrant
    QDRANT_URL: str = Field("http://localhost:6333")
    QDRANT_API_KEY: str = Field("")

    # OpenAI
    OPENAI_API_KEY: str = Field("")

    # Chunking - optimized for medical text complexity
    CHUNK_SIZE: int = Field(512) # Standard size for medical contexts
    CHUNK_OVERLAP: int = Field(128) # Increased overlap for better context (Vấp ngã 2 - fixed to 128)

settings = Settings()
