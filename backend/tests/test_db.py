"""Testes de persistência real SQLAlchemy 2.0 com SQLite in-memory, mock_db_time e IntegrityError."""

from dataclasses import asdict
from datetime import datetime, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import PontoTuristico, Roteiro, Usuario


def test_criar_usuario_com_mock_db_time_e_asdict(session: Session, mock_db_time):
    tempo_esperado = datetime(2026, 12, 1, 15, 30, 0, tzinfo=timezone.utc)
    with mock_db_time(model=Usuario, time=tempo_esperado) as tempo:
        usuario = Usuario(
            user_id="usr_roger_01",
            nome="Roger QA",
            email="roger@guiaturista.com.br",
            foto_url="https://example.com/roger.png",
            is_visitante=False,
        )
        session.add(usuario)
        session.commit()
        session.refresh(usuario)

    salvo = session.scalar(select(Usuario).where(Usuario.user_id == "usr_roger_01"))
    assert salvo is not None
    dados = asdict(salvo)
    assert dados["user_id"] == "usr_roger_01"
    assert dados["nome"] == "Roger QA"
    assert dados["email"] == "roger@guiaturista.com.br"
    assert dados["is_visitante"] is False
    assert dados["id"] >= 1
    assert salvo.criado_em.replace(tzinfo=timezone.utc) == tempo
    assert salvo.atualizado_em.replace(tzinfo=timezone.utc) == tempo


def test_usuario_unique_constraints_disparam_integrity_error(session: Session):
    u1 = Usuario(user_id="usr_dup_01", nome="Usuário 1", email="dup@guiaturista.com.br")
    session.add(u1)
    session.commit()

    # Mesmo user_id -> IntegrityError
    u_dup_id = Usuario(user_id="usr_dup_01", nome="Usuário 2", email="outro@guiaturista.com.br")
    session.add(u_dup_id)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    # Mesmo email -> IntegrityError
    u_dup_email = Usuario(user_id="usr_dup_02", nome="Usuário 3", email="dup@guiaturista.com.br")
    session.add(u_dup_email)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_criar_roteiro_e_constraint_unique_codigo(session: Session, mock_db_time):
    usuario = Usuario(user_id="usr_rot_01", nome="Viajante", email="viajante@guiaturista.com.br")
    session.add(usuario)
    session.commit()
    session.refresh(usuario)

    with mock_db_time(model=Roteiro) as tempo:
        roteiro = Roteiro(
            codigo="rot_piripiri_001",
            origem_cidade="Teresina",
            origem_uf="PI",
            destino_cidade="Piripiri",
            destino_uf="PI",
            usuario_id=usuario.id,
            tipo_propulsao="combustao",
            dias_estadia=2,
            estilo_viagem="Ecoturismo",
            idioma="pt-BR",
            guia_texto="Parque Nacional de Sete Cidades.",
        )
        session.add(roteiro)
        session.commit()
        session.refresh(roteiro)

    dados = asdict(roteiro)
    assert dados["codigo"] == "rot_piripiri_001"
    assert dados["usuario_id"] == usuario.id
    assert dados["destino_cidade"] == "Piripiri"
    assert roteiro.criado_em.replace(tzinfo=timezone.utc) == tempo

    # Código duplicado -> IntegrityError
    roteiro_dup = Roteiro(
        codigo="rot_piripiri_001",
        origem_cidade="Teresina",
        origem_uf="PI",
        destino_cidade="Parnaíba",
        destino_uf="PI",
    )
    session.add(roteiro_dup)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_criar_ponto_turistico_com_mock_db_time_e_integrity_error(session: Session, mock_db_time):
    with mock_db_time(model=PontoTuristico) as tempo:
        ponto = PontoTuristico(
            nome="Parque Nacional de Sete Cidades",
            cidade="Piripiri",
            uf="PI",
            latitude=-4.0994,
            longitude=-41.7092,
            categoria="Ecoturismo",
            descricao="Formações rochosas milenares e pinturas rupestres.",
        )
        session.add(ponto)
        session.commit()
        session.refresh(ponto)

    dados = asdict(ponto)
    assert dados["nome"] == "Parque Nacional de Sete Cidades"
    assert dados["cidade"] == "Piripiri"
    assert dados["uf"] == "PI"
    assert ponto.criado_em.replace(tzinfo=timezone.utc) == tempo

    # Violação de NOT NULL (nome=None) -> IntegrityError
    ponto_invalido = PontoTuristico(
        nome=None,  # type: ignore[arg-type]
        cidade="Piripiri",
        uf="PI",
        latitude=-4.1,
        longitude=-41.7,
    )
    session.add(ponto_invalido)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
