from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class OpenAIConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="LLM_OPENAI_"
    )
    api_key: SecretStr
    endpoint: str
    model: str


class GeminiConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="LLM_GEMINI_"
    )
    api_key: SecretStr
    endpoint: str
    model: str


class EmbeddingModelConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="EMBEDDING_MODEL_"
    )
    api_key: SecretStr
    endpoint: str
    model: str


class QdrantConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="QDRANT_"
    )
    url: str


class RedisConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="REDIS_"
    )
    url: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    openai: OpenAIConfig = OpenAIConfig()
    gemini: GeminiConfig = GeminiConfig()
    embedding_model: EmbeddingModelConfig = EmbeddingModelConfig()
    qdrant: QdrantConfig = QdrantConfig()


settings = Settings()
