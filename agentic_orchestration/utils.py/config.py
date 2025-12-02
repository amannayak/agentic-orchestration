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
    temperature: float = 0.1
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


class LocalDataConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="LOCAL_DATA_"
    )
    products_json_path: str = "agentic_orchestration/mock_data/products.json"
    orders_json_path: str = "agentic_orchestration/mock_data/orders.json"


class AgentConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="AGENT_"
    )
    chat_history_length: int = 4


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm: LLMConfig = LLMConfig()
    local_data: LocalDataConfig = LocalDataConfig()
    qdrant: QdrantConfig = QdrantConfig()
    agent: AgentConfig = AgentConfig()


settings = Settings()
