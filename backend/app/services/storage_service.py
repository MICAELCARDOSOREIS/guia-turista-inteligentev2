"""Consultas sempre limitadas ao proprietário autenticado."""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Roteiro


def obter_viagem(db: Session, usuario_id: int, codigo: str) -> Roteiro:
    roteiro = db.scalar(
        select(Roteiro)
        .where(Roteiro.usuario_id == usuario_id, Roteiro.codigo == codigo)
        .with_for_update()
    )
    if roteiro is None or roteiro.dados is None:
        raise HTTPException(404, "Roteiro não encontrado.")
    return roteiro


def listar_viagens_usuario(db: Session, usuario_id: int) -> list[dict]:
    consulta = (
        select(Roteiro.dados)
        .where(Roteiro.usuario_id == usuario_id, Roteiro.dados.is_not(None))
        .order_by(Roteiro.id.desc())
    )
    return list(db.scalars(consulta))
