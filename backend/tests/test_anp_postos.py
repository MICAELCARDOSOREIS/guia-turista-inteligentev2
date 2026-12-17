"""Testes para consulta real da ANP e paradas que não representam estabelecimentos."""

import httpx
import pytest

from app.services.postos_service import (
    ANPServiceUnavailable,
    calcular_paradas_autonomia,
    consultar_postos_anp_municipio,
    consultar_postos_anp_rota,
)


def registro(codigo: str, municipio: str, latitude: str, longitude: str) -> dict:
    return {
        "codigoSIMP": codigo,
        "cnpj": f"12345678000{int(codigo):03d}",
        "razaoSocial": f"POSTO {codigo}",
        "municipio": municipio.upper(),
        "uf": "PI",
        "endereco": "RODOVIA BR-343",
        "distribuidora": "BANDEIRA BRANCA",
        "dataPublicacao": "01/01/2025",
        "latitude": latitude,
        "longitude": longitude,
        "produtos": [{"produto": "GASOLINA C COMUM"}],
    }


@pytest.mark.asyncio
async def test_consulta_municipio_adapta_somente_campos_oficiais_da_anp():
    async def responder(request: httpx.Request) -> httpx.Response:
        assert request.url.params["municipio"] == "Piripiri"
        assert request.url.params["uf"] == "PI"
        return httpx.Response(
            200,
            json={"succeeded": True, "data": [registro("123", "Piripiri", "-4.27", "-41.77")]},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
        postos = await consultar_postos_anp_municipio(client, "Piripiri", "PI")

    assert len(postos) == 1
    posto = postos[0]
    assert posto["fonte"] == "ANP"
    assert posto["cnpj"] == "12345678000123"
    assert posto["combustiveis"] == ["GASOLINA C COMUM"]
    assert posto["lat"] == -4.27
    assert "avaliacao" not in posto
    assert "tempo_autorizacao_anp" not in posto


@pytest.mark.asyncio
async def test_consulta_municipio_preserva_todos_os_registros_retornados():
    chamadas = []

    async def responder(request: httpx.Request) -> httpx.Response:
        pagina = int(request.url.params["numeropagina"])
        chamadas.append(pagina)
        dados = [registro(str(i), "Teresina", "-5.09", "-42.80") for i in range(21)]
        return httpx.Response(200, json={"succeeded": True, "data": dados})

    async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
        postos = await consultar_postos_anp_municipio(client, "Teresina", "PI")

    assert len(postos) == 21
    assert chamadas == [1]


@pytest.mark.asyncio
async def test_consulta_de_rota_filtra_pelo_corredor_e_nao_inventa_estacoes():
    async def responder(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "succeeded": True,
                "data": [
                    registro("123", "Piripiri", "-4.27", "-41.77"),
                    registro("124", "Piripiri", "-3.0", "-40.0"),
                ],
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
        postos = await consultar_postos_anp_rota(
            client,
            coordinates=[[-41.77, -4.27], [-41.70, -4.20]],
            localidades=[("Piripiri", "PI")],
            distancia_total_km=20,
        )

    assert [posto["codigo_simp"] for posto in postos] == ["123"]


def test_paradas_estimadas_nao_recebem_cnpj_ou_dados_ficticios_de_anp():
    parada = calcular_paradas_autonomia(
        distancia_km=700,
        tipo_propulsao="combustao",
        autonomia_nominal_km=500,
    )[0]
    recarga = calcular_paradas_autonomia(
        distancia_km=600,
        tipo_propulsao="ev",
        autonomia_nominal_km=350,
    )[0]

    assert parada["fonte"] == "estimativa_de_rota"
    assert "cnpj" not in parada
    assert "combustiveis" not in parada
    assert "posto" not in parada["nome"].lower()
    assert "eletroposto" not in recarga["nome"].lower()
    assert "cnpj" not in recarga


@pytest.mark.asyncio
async def test_falha_na_api_anp_e_sinalizada_sem_fallback():
    async def responder(_: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
        with pytest.raises(ANPServiceUnavailable):
            await consultar_postos_anp_municipio(client, "Piripiri", "PI")
