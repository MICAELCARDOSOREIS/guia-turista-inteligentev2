"""Login Google e visitante com uma sessão ativa por conta."""

import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, HTTPException
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.dependencies import Banco, UsuarioAtivo
from app.models import Usuario
from app.schemas.auth import LoginResponse, TokenGoogleRequest, UsuarioPerfil

router = APIRouter(prefix="/auth", tags=["Autenticação"])
settings = get_settings()


def iniciar_sessao(db: Banco, usuario: Usuario) -> LoginResponse:
    agora = datetime.now(timezone.utc)
    prazo = timedelta(hours=settings.VISITANTE_TTL_HOURS if usuario.is_visitante else 24)
    usuario.sessao_id = uuid.uuid4().hex
    token = jwt.encode(
        {
            "iss": "guia-turista",
            "sub": usuario.user_id,
            "jti": usuario.sessao_id,
            "iat": agora,
            "exp": agora + prazo,
        },
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Conflito ao registrar conta.") from None
    perfil = UsuarioPerfil.model_validate(usuario)
    perfil.expira_em_segundos = int(prazo.total_seconds())
    return LoginResponse(token=token, usuario=perfil)


@router.post("/google", response_model=LoginResponse, summary="Entrar com Google")
def login_google(payload: TokenGoogleRequest, db: Banco):
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(503, "Login Google não configurado.")
    try:
        dados = verify_oauth2_token(payload.credential, Request(), settings.GOOGLE_CLIENT_ID)
    except TransportError:
        raise HTTPException(503, "Google indisponível.") from None
    except (ValueError, GoogleAuthError):
        raise HTTPException(401, "Credencial Google inválida.") from None
    if not dados.get("sub") or dados.get("email_verified") is not True:
        raise HTTPException(401, "Conta Google não verificada.")
    uid = f"google_{dados['sub']}"
    usuario = db.scalar(select(Usuario).where(Usuario.user_id == uid))
    if usuario is None:
        usuario = Usuario(user_id=uid, nome="Usuário Google")
    usuario.nome = (dados.get("name") or "Usuário Google")[:120]
    usuario.email = dados.get("email")
    usuario.foto_url = dados.get("picture")
    return iniciar_sessao(db, usuario)


@router.post("/visitante", response_model=LoginResponse, summary="Criar sessão temporária")
def login_visitante(db: Banco):
    return iniciar_sessao(
        db,
        Usuario(
            user_id=f"guest_{uuid.uuid4().hex}",
            nome="Viajante Visitante",
            is_visitante=True,
        ),
    )


@router.post("/logout", summary="Revogar sessão")
def logout(db: Banco, usuario: UsuarioAtivo):
    usuario.sessao_id = None
    db.commit()
    return {"status": "ok"}
