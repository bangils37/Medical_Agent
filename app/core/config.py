import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    QDRANT_URL: str
    QDRANT_API_KEY: str
    QDRANT_COLLECTION_NAME: str = "hpo_annotations"
    
    EMBEDDING_MODEL_NAME: str = "Qwen/Qwen3-Embedding-0.6B"
    GLINER_MODEL_NAME: str = "Ihor/gliner-biomed-bi-small-v1.0"
    
    SQLITE_DB_PATH: str = "data/hpo_annotations.db"
    BATCH_SIZE: int = 256
    
    API_TITLE: str = "HPO Medical Retrieval Service"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
