"""Fixtures compartilhadas para suíte de testes FastAPI, HTTPX e SQLAlchemy."""

from contextlib import contextmanager
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.database import get_db
from app.main import app
from app.models import Base


@pytest.fixture(autouse=True)
def isolar_viagens_file(tmp_path, monkeypatch):
    """Isola settings.VIAGENS_FILE em diretório temporário para não sujar static/data/viagens.json."""
    settings = get_settings()
    arquivo_teste = tmp_path / "viagens.json"
    monkeypatch.setattr(settings, "VIAGENS_FILE", arquivo_teste)
    yield arquivo_teste


@pytest.fixture
def session():
    """Fornece sessão SQLAlchemy isolada em SQLite in-memory com StaticPool."""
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
        yield test_client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def async_client(session: Session):
    """Fornece AsyncClient HTTPX contra a aplicação ASGI com sessão in-memory."""
    def get_db_override():
        yield session

    app.dependency_overrides[get_db] = get_db_override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
