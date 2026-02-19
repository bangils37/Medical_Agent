from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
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

    class Config:
        env_file = ".env"

settings = Settings()
