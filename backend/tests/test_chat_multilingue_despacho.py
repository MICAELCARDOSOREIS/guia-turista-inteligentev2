"""Testes para suporte multilíngue (Accept-Language), Chat IA contextual e despacho multicanal."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_planejar_respeita_header_accept_language_en(async_client: AsyncClient, monkeypatch):
    async def mock_geo(client, cidade, uf):
        if "teresina" in cidade.lower():
            return (-5.0892, -42.8016, "Teresina - PI")
        return (-2.9056, -41.7767, "Parnaíba - PI")

    async def mock_clima(client, lat, lon):
        return {"temperatura": 30.0, "condicao": "Ensolarado", "umidade": 65}

    async def mock_rota(client, lat_o, lon_o, lat_d, lon_d, preferencia_rota="tempo"):
        return {
            "distancia_km": 330.0,
            "duracao_min": 270,
            "duracao_formatada": "4h 30m",
            "coordinates": [[-42.8016, -5.0892], [-41.7769, -4.2736], [-41.7767, -2.9056]],
            "rotas_alternativas": [],
        }

    async def mock_altimetria(client, coords, distancia_km):
        return {
            "ganho_elevacao_m": 120.0,
            "perda_elevacao_m": 190.0,
            "altitude_maxima_m": 210.0,
            "altitude_minima_m": 12.0,
            "desnivel_liquido_m": -70.0,
            "penalizacao_consumo_pct": 0.0,
            "perfil": [],
        }

    async def mock_anp(*args, **kwargs):
        return []

    monkeypatch.setattr("app.routers.roteiros.buscar_coordenadas_async", mock_geo)
    monkeypatch.setattr("app.routers.roteiros.obter_clima_async", mock_clima)
    monkeypatch.setattr("app.routers.roteiros.calcular_rota_osrm_async", mock_rota)
    monkeypatch.setattr("app.routers.roteiros.obter_perfil_altimetrico_async", mock_altimetria)
    monkeypatch.setattr("app.routers.roteiros.consultar_postos_anp_rota", mock_anp)

    payload = {
        "origem_cidade": "Teresina",
        "origem_uf": "PI",
        "destino_cidade": "Parnaíba",
        "destino_uf": "PI",
        "dias_estadia": 2,
        "estilo_viagem": "Cultural",
    }
    res = await async_client.post(
        "/api/v1/roteiros/planejar",
        json=payload,
        headers={"Accept-Language": "en-US,en;q=0.9"},
    )
    assert res.status_code == 200
    dados = res.json()
    assert dados["idioma"] == "en"
    assert "Suggested Itinerary" in dados["guia"] or "Morning" in dados["guia"]


@pytest.mark.asyncio
async def test_chat_multilingue_considera_preferencias_e_accept_language(
    async_client: AsyncClient, monkeypatch
):
    monkeypatch.setattr("app.services.gemini_service.settings.GEMINI_API_KEY", "")
    payload = {
        "destino": "Piripiri - PI",
        "mensagem": "What should we visit in the morning?",
        "historico": [{"role": "user", "content": "Hi"}],
        "ritmo_viagem": "Calmo",
        "acompanhantes": "Família com crianças",
        "gastronomia": ["Carne de sol", "Maria Isabel"],
    }
    res = await async_client.post(
        "/api/v1/roteiros/chat",
        json=payload,
        headers={"Accept-Language": "es-ES,es;q=0.9"},
    )
    assert res.status_code == 200
    dados = res.json()
    assert dados["idioma"] == "es"
    assert isinstance(dados["resposta"], str)
    assert len(dados["resposta"]) > 10
    assert "Piripiri" in dados["resposta"]
    assert "diagnostico_ia" in dados
    assert dados["diagnostico_ia"]["provedor"] == "local"
    assert dados["diagnostico_ia"]["motivo"] == "chave_nao_configurada"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "canal,destinatario",
    [
        ("email", "viajante@exemplo.com"),
        ("whatsapp", "+5586999990000"),
    ],
)
async def test_despachar_roteiro_email_e_whatsapp(
    async_client: AsyncClient, monkeypatch, criar_roteiro, canal: str, destinatario: str
):
    criar_roteiro(async_client, "rot_abc123")
    webhooks_enviados = []

    async def mock_despachar_n8n(payload_dict):
        webhooks_enviados.append(payload_dict)

    monkeypatch.setattr("app.routers.roteiros.despachar_roteiro_n8n_background", mock_despachar_n8n)

    payload = {
        "roteiro_id": "rot_abc123",
        "canal": canal,
        "destinatario": destinatario,
        "destino": "Parnaíba - PI",
        "guia_texto": "Dia 1: Delta do Parnaíba e Praia de Atalaia.",
        "idioma": "pt-BR",
    }
    res = await async_client.post("/api/v1/roteiros/despachar", json=payload)
    assert res.status_code == 202
    dados = res.json()
    assert dados["status"] == "solicitado"
    assert dados["canal"] == canal
    assert dados["entrega_confirmada"] is False
    assert len(webhooks_enviados) == 1
    assert webhooks_enviados[0]["destinatario"] == destinatario


@pytest.mark.asyncio
async def test_despachar_roteiro_canal_invalido_retorna_422(async_client: AsyncClient):
    payload = {
        "roteiro_id": "rot_abc123",
        "canal": "telegram",
        "destinatario": "usuario",
        "destino": "Parnaíba - PI",
        "guia_texto": "Roteiro",
    }
    res = await async_client.post("/api/v1/roteiros/despachar", json=payload)
    assert res.status_code == 422
