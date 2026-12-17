"""O guia transmitido deve coincidir com o histórico e exigir seu proprietário."""

import json


def test_stream_reproduz_guia_salvo(client, criar_roteiro):
    criar_roteiro(client, "sse-salvo")
    resposta = client.post(
        "/api/v1/roteiros/stream-guia",
        json={
            "roteiro_id": "sse-salvo",
            "destino": "Piripiri",
            "dias_estadia": 2,
            "estilo_viagem": "Ecoturismo",
            "clima_info": {},
            "atrativos": [],
            "gastronomia": [],
        },
    )
    assert resposta.status_code == 200
    eventos = [
        json.loads(linha[6:]) for linha in resposta.text.splitlines() if linha.startswith("data: ")
    ]
    assert "".join(evento.get("chunk", "") for evento in eventos) == "Guia de Piripiri"
    assert eventos[-1]["done"] is True


def test_stream_exige_sessao(client):
    client.headers.pop("Authorization")
    resposta = client.post(
        "/api/v1/roteiros/stream-guia",
        json={
            "destino": "Piripiri",
            "dias_estadia": 2,
            "estilo_viagem": "Ecoturismo",
            "clima_info": {},
            "atrativos": [],
            "gastronomia": [],
        },
    )
    assert resposta.status_code == 401
