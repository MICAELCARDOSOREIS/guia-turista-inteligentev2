"""Model ORM para roteiros turísticos planejados."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Roteiro(Base):
    """Representa um roteiro turístico gerado e persistido para um usuário."""

    __tablename__ = "roteiros"

    id: Mapped[int] = mapped_column(init=False, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    origem_cidade: Mapped[str] = mapped_column(String(100))
    origem_uf: Mapped[str] = mapped_column(String(2))
    destino_cidade: Mapped[str] = mapped_column(String(100))
    destino_uf: Mapped[str] = mapped_column(String(2))
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id"), index=True, default=None
    )
    tipo_propulsao: Mapped[str] = mapped_column(String(20), default="combustao")
    dias_estadia: Mapped[int] = mapped_column(Integer, default=3)
    estilo_viagem: Mapped[str] = mapped_column(String(40), default="Cultural")
    idioma: Mapped[str] = mapped_column(String(30), default="pt-BR")
    guia_texto: Mapped[str | None] = mapped_column(Text, default=None)
    dados: Mapped[dict | None] = mapped_column(JSON(none_as_null=True), default=None)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), init=False, server_default=func.now()
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), init=False, server_default=func.now(), onupdate=func.now()
    )
