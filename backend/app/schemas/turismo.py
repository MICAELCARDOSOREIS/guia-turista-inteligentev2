"""Schemas Pydantic v2 para cadastro de pontos turísticos e integração com n8n."""

from typing import Optional
from pydantic import BaseModel, Field, field_validator


class PontoTuristicoCreate(BaseModel):
    """Payload de entrada para criação de novo ponto turístico."""
    nome: str = Field(..., min_length=2, max_length=100, description="Nome do ponto turístico", examples=["Delta do Parnaíba"])
    cidade: str = Field(..., min_length=2, max_length=100, description="Cidade onde o ponto está localizado", examples=["Parnaíba"])
    uf: str = Field(..., min_length=2, max_length=2, description="Sigla da UF (2 letras)", examples=["PI"])
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude geográfica", examples=[-2.9056])
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude geográfica", examples=[-41.7767])
    categoria: str = Field(default="Geral", max_length=50, description="Categoria do atrativo", examples=["Ecoturismo"])
    descricao: Optional[str] = Field(None, max_length=500, description="Descrição opcional do ponto")

    @field_validator("uf")
    @classmethod
    def validar_uf(cls, v: str) -> str:
        uf_upper = v.strip().upper()
        ufs_validas = {
            "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO",
            "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI",
            "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"
        }
        if uf_upper not in ufs_validas:
            raise ValueError(f"UF inválida: '{v}'. Forneça uma sigla válida de estado brasileiro.")
        return uf_upper


class PontoTuristicoResponse(BaseModel):
    """Resposta com dados do ponto cadastrado e telemetria do webhook despachado para o n8n."""
    id: str
    nome: str
    cidade: str
    uf: str
    latitude: float
    longitude: float
    categoria: str
    descricao: Optional[str] = None
    webhook_despachado: bool
    webhook_status_code: Optional[int] = None
    webhook_mensagem: str
    webhook_target_url: str
