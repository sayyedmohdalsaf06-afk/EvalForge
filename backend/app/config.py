from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    database_url: str
    groq_api_key: SecretStr | None = None
    groq_model: str = ""
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
