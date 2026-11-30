from pathlib import Path
import os
from pydantic_settings import BaseSettings, SettingsConfigDict

# Locate .env from root or local dir
ROOT_ENV = Path(__file__).resolve().parent.parent / ".env"
LOCAL_ENV = Path(__file__).resolve().parent / ".env"
ENV_FILE = str(ROOT_ENV if ROOT_ENV.exists() else LOCAL_ENV)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "Kultura AI Inference Gateway"
    VERSION: str = "1.0.0"

    # Strict PostgreSQL Configuration
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "kultura")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "kultura")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "kultura")
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "db")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"postgresql+asyncpg://{os.getenv('POSTGRES_USER', 'kultura')}:{os.getenv('POSTGRES_PASSWORD', 'kultura')}@{os.getenv('POSTGRES_HOST', 'db')}:{os.getenv('POSTGRES_PORT', '5432')}/{os.getenv('POSTGRES_DB', 'kultura')}"
    )

    # Storage paths
    MODELS_DIR: str = os.getenv("MODELS_DIR", "/models")

    # Docker Socket
    DOCKER_SOCKET: str = os.getenv("DOCKER_HOST", "unix:///var/run/docker.sock")

    # Provider Endpoints
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    LLAMACPP_BASE_URL: str = os.getenv("LLAMACPP_BASE_URL", "http://llamacpp:8080")
    KOBOLDCPP_BASE_URL: str = os.getenv("KOBOLDCPP_BASE_URL", "http://koboldcpp:5001")
    LMSTUDIO_BASE_URL: str = os.getenv("LMSTUDIO_BASE_URL", "http://host.docker.internal:1234")
    JAN_BASE_URL: str = os.getenv("JAN_BASE_URL", "http://host.docker.internal:1337")

    # Optional Capability Sidecars (Voice, RAG, MCP)
    WHISPER_BASE_URL: str = os.getenv("WHISPER_BASE_URL", "http://whisper:9000")
    KOKORO_BASE_URL: str = os.getenv("KOKORO_BASE_URL", "http://kokoro:8880")
    EMBEDDINGS_BASE_URL: str = os.getenv("EMBEDDINGS_BASE_URL", "http://embeddings:8000")
    DOCLING_BASE_URL: str = os.getenv("DOCLING_BASE_URL", "http://docling:5001")
    MCP_BASE_URL: str = os.getenv("MCP_BASE_URL", "http://mcp:3000")

    # Local fallback endpoints if not running in Docker
    LOCAL_OLLAMA_URL: str = os.getenv("LOCAL_OLLAMA_URL", "http://localhost:11434")
    LOCAL_LLAMACPP_URL: str = os.getenv("LOCAL_LLAMACPP_URL", "http://localhost:8080")
    LOCAL_KOBOLDCPP_URL: str = os.getenv("LOCAL_KOBOLDCPP_URL", "http://localhost:5001")
    LOCAL_LMSTUDIO_URL: str = os.getenv("LOCAL_LMSTUDIO_URL", "http://localhost:1234")
    LOCAL_JAN_URL: str = os.getenv("LOCAL_JAN_URL", "http://localhost:1337")
    LOCAL_WHISPER_URL: str = os.getenv("LOCAL_WHISPER_URL", "http://localhost:9000")
    LOCAL_KOKORO_URL: str = os.getenv("LOCAL_KOKORO_URL", "http://localhost:8880")
    LOCAL_EMBEDDINGS_URL: str = os.getenv("LOCAL_EMBEDDINGS_URL", "http://localhost:8001")
    LOCAL_DOCLING_URL: str = os.getenv("LOCAL_DOCLING_URL", "http://localhost:5002")
    LOCAL_MCP_URL: str = os.getenv("LOCAL_MCP_URL", "http://localhost:3001")

    # Orchestrator & VRAM
    AUTO_UNLOAD_MINUTES: int = int(os.getenv("AUTO_UNLOAD_MINUTES", "10"))
    GPU_TOTAL_VRAM_MB: int = int(os.getenv("GPU_TOTAL_VRAM_MB", "4096"))

    # Phase 1: Joule Meter & Energy Economics
    TARIFF_PER_KWH: float = float(os.getenv("TARIFF_PER_KWH", "0.15"))
    CURRENCY: str = os.getenv("CURRENCY", "USD")
    GPU_AMORT_PER_HOUR: float = float(os.getenv("GPU_AMORT_PER_HOUR", "0.0"))
    IDLE_POWER_WATTS: float = float(os.getenv("IDLE_POWER_WATTS", "25.0"))
    IDLE_CALIBRATION_SEC: int = int(os.getenv("IDLE_CALIBRATION_SEC", "60"))
    POWER_SAMPLE_INTERVAL_SEC: float = float(os.getenv("POWER_SAMPLE_INTERVAL_SEC", "0.1"))

    # Phase 2: Economics & Per-Key Budgets
    CLOUD_REFERENCE_MODEL: str = os.getenv("CLOUD_REFERENCE_MODEL", "GPT-4o / Claude 3.5 Sonnet")
    CLOUD_PRICE_PER_1M_TOKENS: float = float(os.getenv("CLOUD_PRICE_PER_1M_TOKENS", "5.00"))
    GPU_CAPEX_USD: float = float(os.getenv("GPU_CAPEX_USD", "1500.0"))
    GPU_LIFETIME_HOURS: float = float(os.getenv("GPU_LIFETIME_HOURS", "17520.0"))
    DEFAULT_KEY_MONTHLY_BUDGET_USD: float = float(os.getenv("DEFAULT_KEY_MONTHLY_BUDGET_USD", "0.0"))

    # Web Search Providers
    SEARXNG_URL: str | None = os.getenv("SEARXNG_URL", None)
    TAVILY_API_KEY: str | None = os.getenv("TAVILY_API_KEY", None)
    BRAVE_API_KEY: str | None = os.getenv("BRAVE_API_KEY", None)

    # Admin & Authentication Credentials
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", os.getenv("KULTURA_ENV", "development"))
    KULTURA_OFFLINE: bool = os.getenv("KULTURA_OFFLINE", "false").lower() in ("true", "1", "yes")
    INSECURE_PASSWORDS: set[str] = {"ucantrustme", "admin", "password", "12345678", "admin123", "kultura", "root"}

    ADMIN_ID: str = os.getenv("ADMIN_ID", "omchoksi99@gmail.com")
    ADMIN_PASS: str = os.getenv("ADMIN_PASS", "")
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "kultura-super-secure-jwt-secret-key-32chars-min-change-in-prod")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # CORS
    CORS_ORIGINS: list[str] = ["*"]


settings = Settings()

