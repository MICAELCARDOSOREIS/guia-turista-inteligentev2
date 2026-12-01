import pytest
import pytest_asyncio
import httpx
from httpx import AsyncClient, ASGITransport
from app.core.config import get_settings
from app.main import app


@pytest.fixture(autouse=True)
def isolar_viagens_file(tmp_path, monkeypatch):
    """Isola settings.VIAGENS_FILE em diretório temporário para não sujar static/data/viagens.json."""
    settings = get_settings()
    arquivo_teste = tmp_path / "viagens.json"
    monkeypatch.setattr(settings, "VIAGENS_FILE", arquivo_teste)
    yield arquivo_teste


@pytest_asyncio.fixture
async def async_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
