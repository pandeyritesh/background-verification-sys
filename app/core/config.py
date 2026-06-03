"""Application configuration using Pydantic BaseSettings."""

from pydantic_settings import BaseSettings
import os, sys
from dotenv import load_dotenv


sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
load_dotenv()



class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = os.getenv("APP_NAME")
    APP_VERSION: str = os.getenv("APP_VERSION")
    DEBUG: bool = os.getenv("DEBUG")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL")

    # Server
    HOST: str = os.getenv("HOST")
    PORT: int = os.getenv("PORT")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL")
    DATABASE_URL_SYNC: str= os.getenv("DATABASE_URL_SYNC")

    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB")

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
