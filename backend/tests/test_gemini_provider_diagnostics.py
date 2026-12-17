"""Prova que respostas locais não são rotuladas como respostas do Gemini."""

import httpx
import pytest

from app.services import gemini_service


@pytest.mark.asyncio
async def test_chat_sem_chave_identifica_gerador_local(monkeypatch):
    monkeypatch.setattr(gemini_service.settings, "GEMINI_API_KEY", "")

    _, _, diagnostico = await gemini_service.conversar_guia_ia_async(
        destino="Piripiri",
        mensagem="O que visitar?",
    )

    assert diagnostico["provedor"] == "local"
    assert diagnostico["status"] == "contingencia"
    assert diagnostico["motivo"] == "chave_nao_configurada"


@pytest.mark.asyncio
async def test_chat_sem_chave_sugere_atrativos_e_sabores_reais_do_catalogo(monkeypatch):
    monkeypatch.setattr(gemini_service.settings, "GEMINI_API_KEY", "")

    resposta, _, diagnostico = await gemini_service.conversar_guia_ia_async(
        destino="Parnaíba - PI",
        mensagem="o que fazer",
        ritmo_viagem="Equilibrado",
        acompanhantes="Casal",
        gastronomia=["Regional"],
    )

    assert "Delta do Parnaíba" in resposta
    assert "Porto das Barcas" in resposta
    assert "Torta de Caranguejo" in resposta
    assert "a dois" in resposta
    assert "Regional" not in resposta
    assert "**" not in resposta
    assert "gemini" not in resposta.lower()
    assert diagnostico["provedor"] == "local"


@pytest.mark.asyncio
async def test_chave_configurada_com_erro_http_identifica_contingencia(monkeypatch):
    real_async_client = httpx.AsyncClient

    async def responder(_: httpx.Request) -> httpx.Response:
        return httpx.Response(403)

    transport = httpx.MockTransport(responder)
    monkeypatch.setattr(gemini_service.settings, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(
        gemini_service.httpx,
        "AsyncClient",
        lambda **kwargs: real_async_client(transport=transport, **kwargs),
    )

    _, diagnostico = await gemini_service.gerar_guia_ia_async(destino="Piripiri")

    assert diagnostico["provedor"] == "local"
    assert diagnostico["status"] == "contingencia"
    assert diagnostico["motivo"] == "http_403"


@pytest.mark.asyncio
async def test_chat_somente_marca_gemini_quando_api_retorna_texto(monkeypatch):
    real_async_client = httpx.AsyncClient

    async def responder(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Resposta real do provedor"}]}}]},
        )

    transport = httpx.MockTransport(responder)
    monkeypatch.setattr(gemini_service.settings, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(
        gemini_service.httpx,
        "AsyncClient",
        lambda **kwargs: real_async_client(transport=transport, **kwargs),
    )

    resposta, _, diagnostico = await gemini_service.conversar_guia_ia_async(
        destino="Piripiri",
        mensagem="O que visitar?",
    )

    assert resposta == "Resposta real do provedor"
    assert diagnostico["provedor"] == "gemini"
    assert diagnostico["status"] == "online"
