from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class OpenAIConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="LLM_OPENAI_"
    )
    model_name: str
    api_key: SecretStr
    enpoint_url: str


class GeminiConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="LLM_GEMINI_"
    )
    model_name: str
    api_key: SecretStr
    enpoint_url: str


class EmbeddingModelConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="EMBEDDING_MODEL_"
    )
    model_name: str
    api_key: SecretStr
    enpoint_url: str


class QdrantConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="QDRANT_"
    )
    url: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    openai: OpenAIConfig = OpenAIConfig()
    gemini: GeminiConfig = GeminiConfig()


settings = Settings()
