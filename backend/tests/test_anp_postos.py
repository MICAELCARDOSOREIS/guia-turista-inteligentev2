"""Testes de ranqueamento regulatório ANP e postos da BR-343 em Piripiri."""

import pytest
from httpx import AsyncClient

from app.core.catalogo import POSTOS_ANP_CATALOGO
from app.services.postos_service import (
    _calcular_score_regulatorio,
    calcular_paradas_autonomia,
    consultar_postos_anp_rota,
)

CAMPOS_OBRIGATORIOS_ANP = {
    "km_parada",
    "nome",
    "tipo",
    "lat",
    "lon",
    "tempo_estimado_min",
    "reserva_restante_pct",
    "cnpj",
    "razao_social",
    "avaliacao",
    "tempo_autorizacao_anp",
    "combustiveis",
    "rodovia",
    "municipio",
    "rank_regulatorio",
}


def test_postos_br343_piripiri_contem_campos_regulatorios_completos():
    postos = consultar_postos_anp_rota(
        tipo_propulsao="combustao",
        rodovia="BR-343",
        municipio="Piripiri",
    )
    assert len(postos) >= 2

    for posto in postos:
        assert CAMPOS_OBRIGATORIOS_ANP.issubset(posto.keys())
        assert posto["rodovia"] == "BR-343"
        assert posto["municipio"] == "Piripiri"
        assert len(posto["cnpj"]) >= 14
        assert len(posto["razao_social"]) > 3
        assert 0 < posto["avaliacao"] <= 5.0
        assert isinstance(posto["tempo_autorizacao_anp"], int)
        assert posto["tempo_autorizacao_anp"] > 0
        assert isinstance(posto["combustiveis"], list)
        assert len(posto["combustiveis"]) >= 1
        assert posto["rank_regulatorio"] >= 1


def test_ranqueamento_anp_ordena_por_score_regulatorio():
    postos = consultar_postos_anp_rota(
        tipo_propulsao="combustao",
        rodovia="BR-343",
        municipio="Piripiri",
    )
    ranks = [p["rank_regulatorio"] for p in postos]
    assert ranks == list(range(1, len(postos) + 1))

    scores = [_calcular_score_regulatorio(p) for p in postos]
    assert scores == sorted(scores, reverse=True)
    # Em Piripiri BR-343, PEDRO NERES DE BRITO (4.9, 24 anos, SIMP 1014395) lidera o ranking
    assert "Piripiri" in postos[0]["nome"]
    assert postos[0]["cnpj"] == "06.596.928/0001-67"


def _validar_cnpj_digitos(cnpj: str) -> bool:
    digitos = [int(c) for c in cnpj if c.isdigit()]
    if len(digitos) != 14 or len(set(digitos)) == 1:
        return False
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    p2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    r1 = sum(a * b for a, b in zip(digitos[:12], p1)) % 11
    dv1 = 0 if r1 < 2 else 11 - r1
    r2 = sum(a * b for a, b in zip(digitos[:13], p2)) % 11
    dv2 = 0 if r2 < 2 else 11 - r2
    return digitos[12] == dv1 and digitos[13] == dv2


def test_todos_cnpjs_catalogo_sao_matematicamente_validos():
    assert len(POSTOS_ANP_CATALOGO) > 0
    for posto in POSTOS_ANP_CATALOGO:
        assert _validar_cnpj_digitos(posto["cnpj"]), f"CNPJ inválido: {posto['cnpj']}"


def test_eletroposto_br343_piripiri_retorna_dados_ev():
    postos_ev = consultar_postos_anp_rota(
        tipo_propulsao="ev",
        rodovia="BR-343",
        municipio="Piripiri",
    )
    assert len(postos_ev) >= 1
    ev = postos_ev[0]
    assert ev["municipio"] == "Piripiri"
    assert ev["rodovia"] == "BR-343"
    assert ev["rank_regulatorio"] == 1
    assert any("DC" in c or "AC" in c for c in ev["combustiveis"])


def test_calcular_paradas_autonomia_enriquece_com_dados_anp():
    coords_br343 = [
        [-42.8016, -5.0892],  # Teresina
        [-41.7769, -4.2736],  # Piripiri BR-343
        [-41.7582, -2.9195],  # Parnaíba
    ]
    paradas = calcular_paradas_autonomia(
        distancia_km=340.0,
        tipo_propulsao="combustao",
        autonomia_nominal_km=200.0,
        coordinates=coords_br343,
    )
    assert len(paradas) >= 1
    primeira = paradas[0]
    assert CAMPOS_OBRIGATORIOS_ANP.issubset(primeira.keys())
    assert primeira["reserva_restante_pct"] == 18


@pytest.mark.asyncio
async def test_endpoint_mapa_rota_retorna_postos_anp_ranqueados(async_client: AsyncClient, monkeypatch):
    async def mock_rota(*args, **kwargs):
        return {
            "distancia_km": 320.0,
            "duracao_min": 260,
            "duracao_formatada": "4h 20m",
            "coordinates": [[-42.8016, -5.0892], [-41.7769, -4.2736], [-41.7582, -2.9195]],
            "rotas_alternativas": [],
        }

    monkeypatch.setattr("app.routers.roteiros.calcular_rota_osrm_async", mock_rota)

    payload = {
        "origem_lat": -5.0892,
        "origem_lon": -42.8016,
        "destino_lat": -2.9195,
        "destino_lon": -41.7582,
        "tipo_propulsao": "combustao",
        "autonomia_nominal_km": 220.0,
    }
    res = await async_client.post("/api/v1/roteiros/mapa-rota", json=payload)
    assert res.status_code == 200
    dados = res.json()
    assert "postos_anp" in dados
    assert len(dados["postos_anp"]) >= 1
    assert CAMPOS_OBRIGATORIOS_ANP.issubset(dados["postos_anp"][0].keys())


def test_corredor_rota_exclui_postos_fora_da_rodovia():
    coords_the_phb = [
        [-42.8016, -5.0892],  # Teresina
        [-42.1686, -4.8278],  # Campo Maior
        [-41.7769, -4.2736],  # Piripiri
        [-41.7094, -3.9283],  # Piracuruca
        [-41.7767, -2.9056],  # Parnaíba
    ]
    postos = consultar_postos_anp_rota(
        coordinates=coords_the_phb,
        tipo_propulsao="combustao",
    )
    municipios = {p["municipio"] for p in postos}
    assert "Piripiri" in municipios
    assert "Parnaíba" in municipios
    assert "Luís Correia" not in municipios
