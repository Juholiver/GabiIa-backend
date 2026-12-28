"""Configuração da aplicação via variáveis de ambiente.

Usa pydantic-settings para leitura tipada e validada de .env / environment.
Nunca inclua valores reais de segredos aqui.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Aplicação
    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"  # noqa: S104
    APP_PORT: int = 8000
    API_PREFIX: str = "/api/v1"

    # CORS (origens separadas por vírgula)
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Provedores de IA
    AI_PROVIDER: str = "nvidia"

    # NVIDIA API (compatível com OpenAI)
    NVIDIA_API_KEY: str = ""
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_MODEL: str = ""

    # Ollama (local)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = ""

    # Limites de chat (Fase 3)
    CHAT_MAX_INPUT_TOKENS: int = 4000
    CHAT_MAX_OUTPUT_TOKENS: int = 2000
    CHAT_TIMEOUT_SECONDS: float = 60.0
    CHAT_MAX_TOOL_CYCLES: int = 5
    CHAT_TEMPERATURE: float = 0.7

    # Skills (Fase 4)
    SKILLS_DIR: str = "app/skills/builtin"
    ALLOWED_TOOLS: str = "search_web,search_news,search_weather,task_reminder"

    @property
    def cors_origins_list(self) -> list[str]:
        """Retorna as origens CORS como lista, ignorando entradas vazias."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def allowed_tools_list(self) -> list[str]:
        """Retorna a lista de ferramentas autorizadas, ignorando entradas vazias."""
        return [tool.strip() for tool in self.ALLOWED_TOOLS.split(",") if tool.strip()]

    # Limites de tool calling (Fase 5)
    TOOL_MAX_CALLS_PER_TURN: int = 5
    TOOL_MAX_EXECUTION_SECONDS: float = 30.0
    TOOL_MAX_RETURN_CHARS: int = 2000

    # Busca web (Fase 6)
    WEB_SEARCH_PROVIDER: str = "none"  # none | brave | tavily
    WEB_SEARCH_API_KEY: str = ""
    WEB_SEARCH_BASE_URL: str = "https://api.search.brave.com/res/v1/web/search"

    # Notícias (Fase 6)
    NEWS_PROVIDER: str = "none"  # none | gnews | newsapi
    NEWS_API_KEY: str = ""
    NEWS_BASE_URL: str = "https://gnews.io/api/v4/search"

    # Banco de dados (Fase 7)
    DATABASE_URL: str = "postgresql+asyncpg://gabizinha:gabizinha@localhost:5432/gabizinha"
    # Conexão DIRETA (sem -pooler) para migrations/DDL no Neon. Se vazio,
    # usa DATABASE_URL. Em produção com Neon, aponte para a URL direta.
    MIGRATIONS_DATABASE_URL: str = ""

    # Tarefas e lembretes (Fase 8)
    DEFAULT_TIMEZONE: str = "America/Sao_Paulo"

    # Segurança (Fase 9)
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    RATE_LIMIT: str = "60/minute"


settings = Settings()
