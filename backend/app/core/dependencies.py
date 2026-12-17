"""Injeção de dependências do FastAPI (pool HTTP compartilhado, identificador de usuário)."""

from typing import Annotated

import httpx
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Usuario


async def obter_http_client(request: Request) -> httpx.AsyncClient:
    """Injeta a instância do AsyncClient compartilhado no contexto do lifespan."""
    client: httpx.AsyncClient = getattr(request.app.state, "http_client", None)
    if client is None:
        client = httpx.AsyncClient(timeout=6.0)
    return client


Banco = Annotated[Session, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)


def obter_usuario_ativo(
    db: Banco,
    credencial: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Usuario:
    erro = HTTPException(
        401, "Sessão inválida ou expirada.", headers={"WWW-Authenticate": "Bearer"}
    )
    if not credencial:
        raise erro
    try:
        dados = jwt.decode(
            credencial.credentials,
            get_settings().SECRET_KEY,
            algorithms=["HS256"],
            issuer="guia-turista",
            options={"require": ["exp", "iat", "sub", "jti"]},
        )
    except jwt.InvalidTokenError:
        raise erro from None
    usuario = db.scalar(
        select(Usuario).where(Usuario.user_id == dados["sub"], Usuario.sessao_id == dados["jti"])
    )
    if not usuario:
        raise erro
    return usuario


UsuarioAtivo = Annotated[Usuario, Depends(obter_usuario_ativo)]
