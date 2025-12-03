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


class RAGConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="RAG_"
    )
    vector_db_url: str = "http://localhost:6333/"
    run_ingestion: bool = False
    num_retrieval: int = 5
    retrival_limit: int = 5 * 3
    data_source_dir: str = "agentic_orchestration/rag_data"
    embedding_dim: int = 1536
    collection_name: str = "product_knowledge"
    sparse_model: str = "Qdrant/bm25"
    reranker_model: str = "ms-marco-TinyBERT-L-2-v2"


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


class MockBackendDataAPIConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="DATA_API_"
    )
    url: str = "http://localhost:8001"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm: LLMConfig = LLMConfig()
    agent: AgentConfig = AgentConfig()
    data_api: MockBackendDataAPIConfig = MockBackendDataAPIConfig()
    rag: RAGConfig = RAGConfig()


settings = Settings()
