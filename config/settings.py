import os, re
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "LotoFoot IA"
    DATABASE_URL: str = "sqlite:///data/database/lotofoot.db"
    FOOTBALL_API_KEY: str = ""
    MISTRAL_API_KEY: str = ""
    CLAUDE_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    AI_PROVIDER: str = "mistral"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
if settings.DATABASE_URL.startswith("postgres://"):
    settings.DATABASE_URL = settings.DATABASE_URL.replace("postgres://", "postgresql://", 1)
if settings.DATABASE_URL.startswith("sqlite"):
    m = re.search(r"sqlite:///(.+)", settings.DATABASE_URL)
    if m:
        d = os.path.dirname(m.group(1))
        if d: os.makedirs(d, exist_ok=True)
