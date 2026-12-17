"""Contratos Pydantic v2 para autenticação Google e Sessão Híbrida."""

from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field


class TokenGoogleRequest(BaseModel):
    credential: Annotated[
        str,
        Field(..., min_length=10, description="Token JWT retornado pelo Google Identity Services"),
    ]


class UsuarioPerfil(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    nome: str
    email: Optional[str] = None
    foto_url: Optional[str] = None
    is_visitante: Annotated[bool, Field(default=False)] = False
    expira_em_segundos: Optional[int] = None


class LoginResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token: str
    usuario: UsuarioPerfil
    mensagem: Annotated[str, Field(default="Autenticação realizada com sucesso")] = (
        "Autenticação realizada com sucesso"
    )
