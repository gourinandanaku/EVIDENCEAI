
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from backend directory
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)


class Config:
    """Application configuration and cost/limit controls."""

    # Server Settings
    PORT = int(os.getenv("PORT", "5000"))
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "t")
    SECRET_KEY = os.getenv(
        "FLASK_SECRET_KEY",
        "evidence-ai-default-secret-key-2026"
    )

    # Groq API
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-120b"
    ).strip()

    # Tavily Search API
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()

    # Database
    MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
    DATABASE_NAME = os.getenv("DATABASE_NAME", "evidence_ai").strip()

    # Cost, Token, and Rate Optimization Limits
    MAX_CLAIMS_PER_ARTICLE = int(
        os.getenv("MAX_CLAIMS_PER_ARTICLE", "5")
    )
    MAX_SEARCH_RESULTS_PER_CLAIM = int(
        os.getenv("MAX_SEARCH_RESULTS_PER_CLAIM", "4")
    )
    MAX_OUTPUT_TOKENS = int(
        os.getenv("MAX_OUTPUT_TOKENS", "2048")
    )
    CACHE_TTL_HOURS = int(os.getenv("CACHE_TTL_HOURS", "24"))

    # Security & Network Limits
    REQUEST_TIMEOUT_SECONDS = int(
        os.getenv("REQUEST_TIMEOUT_SECONDS", "15")
    )
    MAX_ARTICLE_DOWNLOAD_BYTES = int(
        os.getenv("MAX_ARTICLE_DOWNLOAD_BYTES", "2097152")
    )

    # Retry and Backoff Settings
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    INITIAL_BACKOFF_SECONDS = float(
        os.getenv("INITIAL_BACKOFF_SECONDS", "1.5")
    )
    BACKOFF_FACTOR = float(os.getenv("BACKOFF_FACTOR", "2.0"))

    @classmethod
    def has_groq_key(cls):
        """Check whether a Groq API key is configured."""
        return bool(
            cls.GROQ_API_KEY
            and not cls.GROQ_API_KEY.startswith("your_")
        )

    @classmethod
    def has_tavily_key(cls):
        """Check whether a Tavily API key is configured."""
        return bool(
            cls.TAVILY_API_KEY
            and not cls.TAVILY_API_KEY.startswith("your_")
        )
