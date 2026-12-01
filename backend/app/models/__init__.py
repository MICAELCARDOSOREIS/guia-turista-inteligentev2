"""Exportação centralizada dos models ORM SQLAlchemy 2.0."""

from app.models.base import Base
from app.models.ponto_turistico import PontoTuristico
from app.models.roteiro import Roteiro
from app.models.usuario import Usuario

__all__ = [
    "Base",
    "Usuario",
    "Roteiro",
    "PontoTuristico",
]
