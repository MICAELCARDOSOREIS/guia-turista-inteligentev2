"""Fixtures compartilhadas para suíte de testes FastAPI, HTTPX e SQLAlchemy."""

import os
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import engine as banco_real
from app.core.database import get_db
from app.main import app
from app.models import Base


@pytest.fixture
def session():
    """Fornece sessão SQLAlchemy isolada em SQLite in-memory com StaticPool."""
    if os.getenv("TESTAR_POSTGRES") == "1":
        assert banco_real.dialect.name == "postgresql"
        with banco_real.connect() as conexao:
            transacao = conexao.begin()
            try:
                with Session(conexao, join_transaction_mode="create_savepoint") as sessao:
                    yield sessao
            finally:
                transacao.rollback()
        return
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as db_session:
        yield db_session

    Base.metadata.drop_all(engine)
    engine.dispose()


@contextmanager
def _mock_db_time(
    *,
    model,
    time: datetime = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc),
):
    """Context manager que injeta timestamp determinístico via hook before_insert."""

    def fake_time_hook(mapper, connection, target):
        if hasattr(target, "criado_em"):
            target.criado_em = time
        if hasattr(target, "atualizado_em"):
            target.atualizado_em = time

    event.listen(model, "before_insert", fake_time_hook)
    try:
        yield time
    finally:
        event.remove(model, "before_insert", fake_time_hook)


@pytest.fixture
def mock_db_time():
    """Fixture fábrica para o context manager _mock_db_time."""
    return _mock_db_time


@pytest.fixture
def client(session: Session):
    """Fornece TestClient com get_db sobrescrito para a sessão in-memory."""

    def get_db_override():
        yield session

    app.dependency_overrides[get_db] = get_db_override
    with TestClient(app) as test_client:
        login = test_client.post("/api/v1/auth/visitante").json()
        test_client.headers["Authorization"] = "Bearer " + login["token"]
        yield test_client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def async_client(session: Session):
    """Fornece AsyncClient HTTPX contra a aplicação ASGI com sessão in-memory."""

    def get_db_override():
        yield session

    app.dependency_overrides[get_db] = get_db_override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login = (await ac.post("/api/v1/auth/visitante")).json()
        ac.headers["Authorization"] = "Bearer " + login["token"]
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def criar_roteiro(session):
    import jwt
    from sqlalchemy import select

    from app.core.config import get_settings
    from app.models import Roteiro, Usuario

    def criar(cliente, codigo):
        token = cliente.headers["Authorization"].split()[1]
        uid = jwt.decode(token, get_settings().SECRET_KEY, algorithms=["HS256"])["sub"]
        dono = session.scalar(select(Usuario).where(Usuario.user_id == uid))
        session.add(
            Roteiro(
                codigo=codigo,
                usuario_id=dono.id,
                origem_cidade="Teresina",
                origem_uf="PI",
                destino_cidade="Piripiri",
                destino_uf="PI",
                dados={"id": codigo, "destino": "Piripiri", "guia": "Guia de Piripiri"},
            )
        )
        session.commit()
        return uid

    return criar
