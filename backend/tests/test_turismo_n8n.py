"""Testes do router de turismo e integração assíncrona com n8n webhook."""

from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient


def test_criar_ponto_turistico_sucesso(client: TestClient):
    payload = {
        "nome": "Cânion do Rio Poty",
        "cidade": "Buriti dos Montes",
        "uf": "PI",
        "latitude": -5.3114,
        "longitude": -41.6917,
        "categoria": "Ecoturismo",
        "descricao": "Cânion geológico deslumbrante no semiárido piauiense.",
    }

    mock_response = httpx.Response(status_code=200, json={"message": "Workflow started"})
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        response = client.post("/turismo/pontos", json=payload)

    assert response.status_code == 201
    dados = response.json()
    assert dados["nome"] == "Cânion do Rio Poty"
    assert dados["cidade"] == "Buriti dos Montes"
    assert dados["uf"] == "PI"
    assert dados["webhook_despachado"] is True
    assert dados["webhook_status_code"] == 200


def test_criar_ponto_turistico_uf_invalida(client: TestClient):
    payload = {
        "nome": "Ponto Fake",
        "cidade": "Cidade X",
        "uf": "XX",  # UF inexistente
        "latitude": -5.0,
        "longitude": -40.0,
    }
    response = client.post("/turismo/pontos", json=payload)
    assert response.status_code == 422
    assert "UF inválida" in response.text


def test_criar_ponto_turistico_resiliencia_webhook_timeout(client: TestClient):
    payload = {
        "nome": "Pedra Furada",
        "cidade": "São Raimundo Nonato",
        "uf": "PI",
        "latitude": -9.0436,
        "longitude": -42.6983,
        "categoria": "Arqueologia",
    }

    with patch("httpx.AsyncClient.post", side_effect=httpx.TimeoutException("Timeout n8n")):
        response = client.post("/turismo/pontos", json=payload)

    # O ponto turístico deve ser cadastrado com 201, mesmo com falha no webhook externo
    assert response.status_code == 201
    dados = response.json()
    assert dados["nome"] == "Pedra Furada"
    assert dados["webhook_despachado"] is False
    assert "Timeout" in dados["webhook_mensagem"]


def test_listar_pontos_turisticos(client: TestClient):
    payload = {
        "nome": "Delta do Parnaíba",
        "cidade": "Parnaíba",
        "uf": "PI",
        "latitude": -2.9056,
        "longitude": -41.7767,
        "categoria": "Ecoturismo",
    }
    with patch("httpx.AsyncClient.post", return_value=httpx.Response(status_code=200)):
        client.post("/turismo/pontos", json=payload)

    response = client.get("/turismo/pontos")
    assert response.status_code == 200
    dados = response.json()
    assert "pontos" in dados
    assert dados["total"] >= 1
