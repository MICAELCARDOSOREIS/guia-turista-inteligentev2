"""Testes para DLQ (Dead Letter Queue) e endpoints autenticados ChatOps Telegram."""

import uuid

import pytest
from httpx import AsyncClient

from app.core.config import get_settings


@pytest.mark.asyncio
async def test_post_dlq_retorna_202_e_trace_id_valido(async_client: AsyncClient, monkeypatch):
    eventos_despachados = []

    async def mock_despachar_dlq(evento):
        eventos_despachados.append(evento)

    monkeypatch.setattr("app.routers.suporte.despachar_evento_dlq_n8n", mock_despachar_dlq)

    payload = {
        "origem": "frontend_spa",
        "endpoint": "/api/v1/roteiros/planejar",
        "erro": "Timeout ao consultar OSRM",
        "stack_trace": "Error: Network timeout",
        "payload_resumo": {"origem": "Teresina", "destino": "Parnaíba"},
        "idioma": "pt-BR",
    }
    res = await async_client.post("/api/v1/suporte/dlq", json=payload)
    assert res.status_code == 202
    dados = res.json()
    assert dados["status"] == "accepted"
    assert "trace_id" in dados
    # Garante que trace_id é um UUID válido
    uuid.UUID(dados["trace_id"])
    assert len(eventos_despachados) == 1
    assert eventos_despachados[0]["trace_id"] == dados["trace_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "metodo,caminho",
    [
        ("GET", "/api/v1/suporte/status"),
        ("GET", "/api/v1/suporte/uptime"),
        ("GET", "/api/v1/suporte/telemetria"),
        ("POST", "/api/v1/suporte/testardlq"),
    ],
)
async def test_chatops_sem_support_key_retorna_403(
    async_client: AsyncClient, metodo: str, caminho: str
):
    res = await async_client.request(metodo, caminho)
    assert res.status_code == 403

    res_invalida = await async_client.request(
        metodo, caminho, headers={"X-Support-Key": "chave-incorreta"}
    )
    assert res_invalida.status_code == 403


@pytest.mark.asyncio
async def test_chatops_status_uptime_telemetria_com_support_key(async_client: AsyncClient):
    settings = get_settings()
    headers = {"X-Support-Key": settings.SUPPORT_API_KEY}

    res_status = await async_client.get("/api/v1/suporte/status", headers=headers)
    assert res_status.status_code == 200
    dados_status = res_status.json()
    assert dados_status["status"] == "online"
    assert "dlq_registrados" in dados_status

    res_uptime = await async_client.get("/api/v1/suporte/uptime", headers=headers)
    assert res_uptime.status_code == 200
    dados_uptime = res_uptime.json()
    assert dados_uptime["status"] == "healthy"
    assert dados_uptime["uptime_segundos"] >= 0

    res_tel = await async_client.get("/api/v1/suporte/telemetria", headers=headers)
    assert res_tel.status_code == 200
    dados_tel = res_tel.json()
    assert "dlq_ultimos_eventos" in dados_tel


@pytest.mark.asyncio
async def test_chatops_testardlq_com_support_key_retorna_202(
    async_client: AsyncClient, monkeypatch
):
    eventos_despachados = []

    async def mock_despachar_dlq(evento):
        eventos_despachados.append(evento)

    monkeypatch.setattr("app.routers.suporte.despachar_evento_dlq_n8n", mock_despachar_dlq)
    settings = get_settings()

    res = await async_client.post(
        "/api/v1/suporte/testardlq",
        headers={"X-Support-Key": settings.SUPPORT_API_KEY},
    )
    assert res.status_code == 202
    dados = res.json()
    assert dados["status"] == "accepted"
    uuid.UUID(dados["trace_id"])
    assert len(eventos_despachados) == 1
    assert eventos_despachados[0]["origem"] == "chatops_telegram"
