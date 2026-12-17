"""Testes dos contratos OOP da Seção 3 (N8NService, RoteirosController, TelemetriaOperacionalController e i18n)."""

import uuid
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app
from app.services.gemini_service import normalizar_idioma
from app.services.n8n_service import N8NService

client = TestClient(app)
settings = get_settings()


@pytest.mark.asyncio
async def test_n8n_service_metodos_sucesso_e_falha():
    service = N8NService(
        webhook_url="https://n8n.exemplo/ponto",
        roteiro_webhook_url="https://n8n.exemplo/roteiro",
        dlq_webhook_url="https://n8n.exemplo/dlq",
        timeout=2.0,
    )

    mock_client_ok = AsyncMock(spec=httpx.AsyncClient)
    mock_resp_ok = MagicMock(status_code=200)
    mock_client_ok.post.return_value = mock_resp_ok

    assert (
        await service.disparar_webhook_ponto({"nome": "Sete Cidades"}, client=mock_client_ok)
        is True
    )
    assert await service.despachar_roteiro({"canal": "email"}, client=mock_client_ok) is True
    assert await service.notificar_falha_dlq({"erro": "timeout"}, client=mock_client_ok) is True
    assert mock_client_ok.post.await_count == 3

    mock_client_timeout = AsyncMock(spec=httpx.AsyncClient)
    mock_client_timeout.post.side_effect = httpx.TimeoutException("timeout")
    assert (
        await service.notificar_falha_dlq({"erro": "timeout"}, client=mock_client_timeout) is False
    )


def test_get_postos_municipio_piripiri(monkeypatch):
    async def mock_consultar(client, municipio, uf):
        return [
            {
                "codigo_simp": "teste",
                "nome": "Posto de teste",
                "tipo": "Posto de combustível (cadastro ANP)",
                "cnpj": "12345678000199",
                "razao_social": "POSTO DE TESTE",
                "combustiveis": ["GASOLINA C COMUM"],
                "municipio": municipio,
                "uf": uf,
                "fonte": "ANP",
            }
        ]

    monkeypatch.setattr("app.routers.roteiros.consultar_postos_anp_municipio", mock_consultar)
    resp = client.get("/api/v1/roteiros/postos/municipio/Piripiri?uf=PI")
    assert resp.status_code == 200
    data = resp.json()
    assert data["municipio"] == "Piripiri"
    assert data["uf"] == "PI"
    assert data["total"] >= 1
    cnpjs = [p["cnpj"] for p in data["postos"]]
    assert "12345678000199" in cnpjs
    assert data["postos"][0]["fonte"] == "ANP"


def test_post_despachar_n8n_retorna_202(client, criar_roteiro, monkeypatch):
    criar_roteiro(client, "rot_n8n_01")
    monkeypatch.setattr(N8NService, "despachar_roteiro", AsyncMock(return_value=True))
    payload = {
        "roteiro_id": "rot_n8n_01",
        "canal": "whatsapp",
        "destinatario": "+5586999990000",
        "destino": "Piripiri, PI",
        "guia_texto": "Roteiro para Parque Nacional de Sete Cidades",
        "idioma": "pt-BR",
    }
    resp = client.post("/api/v1/roteiros/despachar-n8n", json=payload)
    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "solicitado"
    assert data["canal"] == "whatsapp"
    assert data["entrega_confirmada"] is False


def test_telemetria_operacional_protegida_por_support_key():
    resp_sem_key = client.get("/api/v1/roteiros/telemetria")
    assert resp_sem_key.status_code == 422  # Header obrigatório ausente

    resp_key_errada = client.get(
        "/api/v1/roteiros/telemetria",
        headers={"X-Support-Key": "chave-incorreta"},
    )
    assert resp_key_errada.status_code == 403

    resp_ok = client.get(
        "/api/v1/roteiros/telemetria",
        headers={"X-Support-Key": settings.SUPPORT_API_KEY},
    )
    assert resp_ok.status_code == 200
    data = resp_ok.json()
    assert "uptime_segundos" in data
    assert "provedores" in data


def test_simular_falha_dlq_retorna_202_e_uuid():
    resp = client.post(
        "/api/v1/roteiros/telemetria/simular-falha?servico=OSRM-Routing",
        headers={"X-Support-Key": settings.SUPPORT_API_KEY},
    )
    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "simulado"
    assert data["status_code"] == 504
    assert data["dlq_despachada"] is True
    uuid.UUID(data["codigo_rastreio"])


@pytest.mark.parametrize(
    ("header", "esperado"),
    [
        ("en-US,en;q=0.9", "en"),
        ("zh-CN", "zh"),
        ("hi-IN", "hi"),
        ("ar-SA", "ar"),
        ("bn-BD", "bn"),
        ("ru-RU", "ru"),
        ("ur-PK", "ur"),
        ("id-ID", "id"),
    ],
)
def test_normalizar_idioma_multilingue(header: str, esperado: str):
    assert normalizar_idioma(header) == esperado
