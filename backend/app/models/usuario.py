"""Model ORM para usuários da plataforma."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Usuario(Base):
    """Representa um usuário autenticado ou visitante temporário."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(init=False, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(255), unique=True, default=None)
    foto_url: Mapped[str | None] = mapped_column(String(500), default=None)
    is_visitante: Mapped[bool] = mapped_column(Boolean, default=False)
    sessao_id: Mapped[str | None] = mapped_column(String(32), default=None)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), init=False, server_default=func.now()
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), init=False, server_default=func.now(), onupdate=func.now()
    )
