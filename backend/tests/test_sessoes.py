import jwt

from app.core.config import get_settings

BASE = "/api/v1/roteiros"
LISTA = BASE + "/minhas-viagens"


def test_isolamento_e_crud(client, criar_roteiro):
    uid = criar_roteiro(client, "rot_privado")
    recurso = BASE + "/rot_privado"
    visita = {"atrativo": "Parque", "visitado": True}
    outro = client.post("/api/v1/auth/visitante").json()
    headers = {"Authorization": "Bearer " + outro["token"], "X-User-Id": uid}
    assert client.get(LISTA, headers=headers).json() == []
    assert client.delete(recurso, headers=headers).status_code == 404
    assert client.patch(recurso + "/visitas", json=visita, headers=headers).status_code == 404
    assert (
        client.post(
            BASE + "/compartilhar?roteiro_id=rot_privado", json={"canal": "maps"}, headers=headers
        ).status_code
        == 404
    )
    assert client.patch(recurso + "/visitas", json=visita).status_code == 200
    assert client.get(LISTA).json()[0]["atrativos_visitados"] == ["Parque"]
    assert client.delete(recurso).status_code == 200
    assert client.get(LISTA).json() == []


def test_exige_assinatura_validade_e_sessao_ativa(client):
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get(LISTA).status_code == 401
    client.headers.pop("Authorization")
    assert client.get(LISTA, headers={"X-User-Id": "usuario"}).status_code == 401
    token = client.post("/api/v1/auth/visitante").json()["token"]
    chave = get_settings().SECRET_KEY
    dados = jwt.decode(token, chave, algorithms=["HS256"])
    for invalido in [jwt.encode(dados, "x" * 48), jwt.encode({**dados, "exp": 1}, chave)]:
        assert client.get(LISTA, headers={"Authorization": "Bearer " + invalido}).status_code == 401


def test_google_verifica_audiencia_e_renova_sessao(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "GOOGLE_CLIENT_ID", "audiencia")

    def verificar(token, request, audience):
        assert audience == "audiencia"
        if token != "credencial_valida":
            raise ValueError()
        return {"sub": "conta123", "email_verified": True, "name": "Teste"}

    monkeypatch.setattr("app.routers.auth.verify_oauth2_token", verificar)
    url = "/api/v1/auth/google"
    assert client.post(url, json={"credential": "credencial_invalida"}).status_code == 401
    login = client.post(url, json={"credential": "credencial_valida"}).json()
    client.headers["Authorization"] = "Bearer " + login["token"]
    assert client.get(LISTA).status_code == 200
    assert client.post(url, json={"credential": "credencial_valida"}).status_code == 200
    assert client.get(LISTA).status_code == 401
