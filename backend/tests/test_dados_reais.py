import httpx
import pytest
from fastapi import HTTPException

from app.services.altimetria_service import obter_perfil_altimetrico_async
from app.services.clima_service import buscar_coordenadas_async, obter_clima_async
from app.services.rota_service import calcular_rota_osrm_async


@pytest.mark.asyncio
async def test_indisponibilidade_nao_inventa_dados():
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(503))
    ) as client:
        chamadas = [
            buscar_coordenadas_async(client, "Recife", "PE"),
            obter_clima_async(client, -8, -35),
            calcular_rota_osrm_async(client, -8, -35, -5, -35),
            obter_perfil_altimetrico_async(client, [[-35, -8], [-35, -5]], 300),
        ]
        for chamada in chamadas:
            with pytest.raises(HTTPException) as erro:
                await chamada
            assert erro.value.status_code == 503


@pytest.mark.asyncio
async def test_altimetria_usa_provedor_alternativo_quando_principal_falha():
    def responder(request):
        if request.url.path.endswith("/lookup"):
            return httpx.Response(503)
        return httpx.Response(200, json={"elevation": [80.0, 120.0]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as client:
        perfil = await obter_perfil_altimetrico_async(client, [[-35, -8], [-35, -5]], 300)

    assert perfil["fonte"] == "open-meteo"
    assert perfil["medicao_confirmada"] is True
    assert [ponto["elevacao"] for ponto in perfil["perfil"]] == [80.0, 120.0]


@pytest.mark.asyncio
async def test_catalogo_respeita_uf():
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"results": []}))
    ) as client:
        with pytest.raises(HTTPException):
            await buscar_coordenadas_async(client, "Fortaleza", "PI")
        assert (await buscar_coordenadas_async(client, "São Paulo", "SP"))[0] == -23.5505


@pytest.mark.asyncio
async def test_gpx_exporta_geometria_salva_e_exige_proprietario(
    async_client, session, criar_roteiro
):
    from xml.etree import ElementTree

    from sqlalchemy import select

    from app.models import Roteiro

    criar_roteiro(async_client, "recife-natal")
    roteiro = session.scalar(select(Roteiro).where(Roteiro.codigo == "recife-natal"))
    roteiro.dados = {
        "origem": "Recife",
        "destino": "Natal",
        "rota": {"coordinates": [[-34.9, -8.05], [-35.2, -5.8]]},
    }
    session.commit()
    resposta = await async_client.get(
        "/api/v1/roteiros/exportar/gpx", params={"roteiro_id": "recife-natal"}
    )
    assert resposta.status_code == 200
    pontos = ElementTree.fromstring(resposta.text).findall(".//{*}trkpt")
    assert [p.attrib for p in pontos] == [
        {"lat": "-8.05", "lon": "-34.9"},
        {"lat": "-5.8", "lon": "-35.2"},
    ]
    outra_sessao = (await async_client.post("/api/v1/auth/visitante")).json()
    resposta = await async_client.get(
        "/api/v1/roteiros/exportar/gpx",
        params={"roteiro_id": "recife-natal"},
        headers={"Authorization": "Bearer " + outra_sessao["token"]},
    )
    assert resposta.status_code == 404
