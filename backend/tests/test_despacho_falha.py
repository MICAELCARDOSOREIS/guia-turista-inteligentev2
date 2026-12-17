"""Falha de despacho gera alerta sem repetir mensagem ao destinatário."""

import httpx
import pytest

from app.services.n8n_service import N8NService


@pytest.mark.asyncio
async def test_despacho_falho_notifica_dlq_sem_repetir():
    chamadas = []

    def responder(request):
        chamadas.append(request.url.path)
        return httpx.Response(503 if request.url.path == "/envio" else 200)

    servico = N8NService(
        roteiro_webhook_url="https://mock.test/envio",
        dlq_webhook_url="https://mock.test/dlq",
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
        assert await servico.despachar_roteiro({"roteiro_id": "teste"}, client) is False
    assert chamadas == ["/envio", "/dlq"]
