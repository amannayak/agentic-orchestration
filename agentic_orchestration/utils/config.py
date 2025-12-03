from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="LLM_"
    )
    api_key: SecretStr = ""
    endpoint: str = "https://api.openai.com/v1"
    model: str = "gpt-5-nano"
    max_tokens: int = 1000
    temperature: float = 1
    embedding_model: str = "text-embedding-3-small"
    prompts_file_path: str = "agentic_orchestration/services/prompts.yaml"


class QdrantConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="QDRANT_"
    )
    url: str = "http://localhost:6333/"


class RedisConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="REDIS_"
    )
    url: str = "http://localhost:6379/"


class AgentConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="AGENT_"
    )
    chat_history_length: int = 4


class DataAPIConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="DATA_API_"
    )
    url: str = "http://localhost:8001"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm: LLMConfig = LLMConfig()
    qdrant: QdrantConfig = QdrantConfig()
    agent: AgentConfig = AgentConfig()
    data_api: DataAPIConfig = DataAPIConfig()


settings = Settings()
