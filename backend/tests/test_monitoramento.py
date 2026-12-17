import asyncio
from http import HTTPStatus
from types import SimpleNamespace
from unittest.mock import Mock

import httpx

from app.main import readyz
from app.routers.telemetria import obter_telemetria, registrar_resposta_provedor


def test_readiness_falha_quando_banco_falha():
    banco = Mock()
    banco.execute.side_effect = RuntimeError("banco offline")
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(http_client=object())))
    assert readyz(banco, request).status_code == HTTPStatus.SERVICE_UNAVAILABLE


def test_telemetria_registra_falha_real():
    resposta = httpx.Response(503, request=httpx.Request("GET", "https://exemplo.test"))
    asyncio.run(registrar_resposta_provedor(resposta))
    dados = asyncio.run(obter_telemetria())
    assert dados["provedores"]["exemplo.test"]["ultima_resposta"] == "erro"
    assert dados["provedores_ativos"] == "não verificado"
    assert dados["circuit_breakers"] == {}
