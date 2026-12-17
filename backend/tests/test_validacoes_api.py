"""Bateria parametrizada de validações Annotated, Path, Query e DB em memória via TestClient."""

from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import PontoTuristico


@pytest.mark.parametrize("uf_invalida", ["XX", "12", "Z", "   ", "BRASIL_INVALIDA"])
def test_validacao_uf_invalida_planejar_e_turismo(client: TestClient, uf_invalida: str):
    res_planejar = client.post(
        "/api/v1/roteiros/planejar",
        json={
            "origem_cidade": "Teresina",
            "origem_uf": uf_invalida,
            "destino_cidade": "Piripiri",
            "destino_uf": "PI",
        },
    )
    assert res_planejar.status_code == 422

    res_ponto = client.post(
        "/turismo/pontos",
        json={
            "nome": "Mirante Teste",
            "cidade": "Piripiri",
            "uf": uf_invalida,
            "latitude": -4.27,
            "longitude": -41.77,
        },
    )
    assert res_ponto.status_code == 422


def test_validacao_query_roteiro_id_invalido_gpx(client: TestClient):
    res = client.get("/api/v1/roteiros/exportar/gpx", params={"roteiro_id": ""})
    assert res.status_code == 422

    res = client.get("/api/v1/roteiros/exportar/gpx")
    assert res.status_code == 422


@pytest.mark.parametrize(
    "roteiro_id,coords",
    [
        ("gpx-1", [[-42.8016, -5.0892], [-41.7769, -4.2733]]),
        ("gpx-2", [[-41.7769, -4.2733], [-41.7766, -2.9038]]),
    ],
)
def test_exportar_gpx_com_query_valida_retorna_200(
    client: TestClient, session, criar_roteiro, roteiro_id: str, coords
):
    from sqlalchemy import select

    from app.models import Roteiro

    criar_roteiro(client, roteiro_id)
    roteiro = session.scalar(select(Roteiro).where(Roteiro.codigo == roteiro_id))
    roteiro.dados = {**(roteiro.dados or {}), "rota": {"coordinates": coords}}
    session.commit()

    res = client.get("/api/v1/roteiros/exportar/gpx", params={"roteiro_id": roteiro_id})
    assert res.status_code == 200
    assert "application/gpx+xml" in res.headers["content-type"]


@pytest.mark.parametrize(
    "roteiro_id_curto",
    [
        "",
    ],
)
def test_validacao_query_roteiro_id_curto_compartilhar(client: TestClient, roteiro_id_curto: str):
    res = client.post(
        "/api/v1/roteiros/compartilhar",
        params={"roteiro_id": roteiro_id_curto},
        json={"canal": "whatsapp", "destinatario": "+5586999990000"},
    )
    assert res.status_code == 422


@pytest.mark.parametrize("roteiro_id_inexistente", ["r", "id-curto", "rot_nao_existe"])
def test_path_roteiro_id_delete_inexistente_retorna_404(
    client: TestClient, roteiro_id_inexistente: str
):
    res = client.delete(
        f"/api/v1/roteiros/{roteiro_id_inexistente}",
    )
    assert res.status_code == 404


@pytest.mark.parametrize("test_mode", [True, False])
def test_turismo_pontos_com_client_db_memoria_e_test_mode(
    client: TestClient, session: Session, test_mode: bool
):
    settings = get_settings()
    url_esperada = settings.N8N_WEBHOOK_TEST_URL if test_mode else settings.N8N_WEBHOOK_URL

    payload = {
        "nome": f"Açude Caldeirão ({'teste' if test_mode else 'prod'})",
        "cidade": "Piripiri",
        "uf": "PI",
        "latitude": -4.2912,
        "longitude": -41.7345,
        "categoria": "Ecoturismo",
        "descricao": "Ponto turístico em Piripiri.",
    }

    mock_resp = httpx.Response(status_code=200, json={"ok": True})
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_resp
        res = client.post("/turismo/pontos", params={"test_mode": test_mode}, json=payload)

    assert res.status_code == 201
    dados = res.json()
    assert dados["webhook_despachado"] is True
    assert mock_post.call_args.args[0] == url_esperada

    # Confirma persistência real no SQLite in-memory da fixture session
    ponto_db = session.scalar(select(PontoTuristico).where(PontoTuristico.nome == payload["nome"]))
    assert ponto_db is not None
    assert ponto_db.cidade == "Piripiri"

    # Confirma listagem via GET /turismo/pontos usando o mesmo DB em memória
    res_lista = client.get("/turismo/pontos")
    assert res_lista.status_code == 200
    nomes = [p["nome"] for p in res_lista.json()["pontos"]]
    assert payload["nome"] in nomes
