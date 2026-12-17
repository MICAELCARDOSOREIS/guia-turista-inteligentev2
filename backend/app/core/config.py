"""Configurações Pydantic-Settings do Guia do Turista Inteligente v2."""

import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STATIC_DATA_DIR = BASE_DIR / "static" / "data"


class Settings(BaseSettings):
    """Configurações centralizadas com tipagem estrita."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "Guia do Turista Inteligente v2"
    VERSION: str = "2.0.0"
    API_V1_PREFIX: str = "/api/v1"
    PORT: int = 8001
    HOST: str = "0.0.0.0"

    # Banco de Dados (Twelve-Factor via .env)
    DATABASE_URL: str = "postgresql+psycopg://guia@localhost:55432/guia_turista"

    @field_validator("DATABASE_URL")
    @classmethod
    def usar_psycopg(cls, valor: str) -> str:
        if valor.startswith(("postgres://", "postgresql://")):
            return "postgresql+psycopg://" + valor.split("://", 1)[1]
        return valor

    # Segurança e Sessão
    SECRET_KEY: str = secrets.token_urlsafe(48)
    GOOGLE_CLIENT_ID: str = ""
    VISITANTE_TTL_HOURS: int = 2

    # IA e Provedores Externos
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"
    OPEN_METEO_BASE_URL: str = "https://api.open-meteo.com/v1"
    OPEN_METEO_GEO_URL: str = "https://geocoding-api.open-meteo.com/v1"
    OSRM_BASE_URL: str = "https://router.project-osrm.org"
    OPEN_ELEVATION_BASE_URL: str = "https://api.open-elevation.com/api/v1"
    ANP_API_BASE_URL: str = "https://revendedoresapi.anp.gov.br/v1"

    # n8n Orchestrator Webhooks
    N8N_WEBHOOK_URL: str = "https://n8n-363358277608.us-west1.run.app/webhook/turismo-novo-ponto"
    N8N_WEBHOOK_TEST_URL: str = (
        "https://n8n-363358277608.us-west1.run.app/webhook-test/turismo-novo-ponto"
    )
    N8N_DLQ_WEBHOOK_URL: str = "https://n8n-363358277608.us-west1.run.app/webhook/turismo-dlq"
    N8N_DESPACHAR_WEBHOOK_URL: str = (
        "https://n8n-363358277608.us-west1.run.app/webhook/turismo-despachar-roteiro"
    )
    N8N_ROTEIRO_WEBHOOK_URL: str = (
        "https://n8n-363358277608.us-west1.run.app/webhook/turismo-despachar-roteiro"
    )

    # Suporte & ChatOps (Telegram)
    SUPPORT_API_KEY: str = secrets.token_urlsafe(32)

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Armazenamento
    DATA_DIR: Path = STATIC_DATA_DIR


@lru_cache
def get_settings() -> Settings:
    return Settings()


_default_settings = get_settings()
N8N_WEBHOOK_URL: str = _default_settings.N8N_WEBHOOK_URL
N8N_DLQ_WEBHOOK_URL: str = _default_settings.N8N_DLQ_WEBHOOK_URL
N8N_ROTEIRO_WEBHOOK_URL: str = (
    _default_settings.N8N_ROTEIRO_WEBHOOK_URL or _default_settings.N8N_DESPACHAR_WEBHOOK_URL
)
SUPPORT_API_KEY: str = _default_settings.SUPPORT_API_KEY
