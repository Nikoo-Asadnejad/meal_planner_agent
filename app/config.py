"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    app_env: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql+asyncpg://meal_user:meal_password@localhost:5432/mealmind"

    # LLM
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen3:8b"
    embedding_model: str = "qwen3-embedding"
    embedding_dimension: int = 1024

    # Business rules
    meal_history_window_days: int = 14
    max_agent_iterations: int = 5
    rag_top_k: int = 8

    # Web search
    web_search_enabled: bool = False
    web_search_max_results: int = 5

    # LangSmith
    langchain_tracing_v2: bool = False
    langchain_project: str = "meal-mind"

    # Ranking weights
    semantic_weight: float = 0.40
    ingredient_weight: float = 0.25
    criteria_weight: float = 0.15
    preference_weight: float = 0.20
    dislike_penalty: float = 0.3
    repetition_penalty: float = 0.5


settings = Settings()
