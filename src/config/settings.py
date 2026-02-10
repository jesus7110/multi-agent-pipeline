"""Application configuration using Pydantic Settings."""

from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # API Keys
    gemini_api_key: str
    tavily_api_key: str
    
    # Database Configuration
    postgres_url: str
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "multi_agent_db"
    postgres_user: str = "user"
    postgres_password: str = "password"
    
    # Model Configuration
    llm_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-small"
    llm_temperature: float = 0.7
    max_tokens: int = 4096
    
    # Application Settings
    debug: bool = False
    log_level: str = "INFO"
    environment: str = "development"
    
    # Agent Configuration
    rag_top_k: int = 5
    rag_similarity_threshold: float = 0.7
    sql_query_timeout: int = 30
    sql_max_rows: int = 1000
    web_search_max_results: int = 5
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"
    
    @property
    def database_url(self) -> str:
        """Get formatted database URL."""
        return self.postgres_url


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get or create settings instance (singleton pattern).
    
    Returns:
        Settings instance
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
