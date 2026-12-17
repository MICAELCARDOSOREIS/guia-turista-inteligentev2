"""Consulta de revendedores oficiais da ANP e cálculo de paradas estimadas."""

import asyncio
import math
import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger("app.services.anp")


class ANPServiceUnavailable(RuntimeError):
    """Falha na consulta ao serviço oficial de revendedores da ANP."""


def _distancia_haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância geodésica aproximada em quilômetros entre dois pontos."""
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _distancia_minima_rota(
    lat: float,
    lon: float,
    coordinates: list[list[float]],
    distancia_total_km: float | None = None,
) -> tuple[float, float]:
    """Retorna (menor_distancia_km_ate_rota, km_estimado_na_rota)."""
    if not coordinates:
        return 0.0, 0.0
    melhor_dist = float("inf")
    melhor_idx = 0
    # Amostragem para rotas muito longas sem perder precisão
    passo = max(1, len(coordinates) // 300)
    indices = list(range(0, len(coordinates), passo))
    if (len(coordinates) - 1) not in indices:
        indices.append(len(coordinates) - 1)

    for idx in indices:
        c_lon, c_lat = coordinates[idx]
        d = _distancia_haversine_km(lat, lon, c_lat, c_lon)
        if d < melhor_dist:
            melhor_dist = d
            melhor_idx = idx

    frac = melhor_idx / max(len(coordinates) - 1, 1)
    km_est = round(frac * distancia_total_km, 1) if distancia_total_km else round(frac * 300.0, 1)
    return melhor_dist, km_est


def _coordenada(valor: Any) -> float | None:
    if valor in (None, ""):
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _formatar_posto_anp(registro: dict[str, Any]) -> dict[str, Any]:
    """Adapta somente os dados publicados pela API oficial da ANP."""
    produtos = registro.get("produtos")
    combustiveis = sorted({
        item["produto"].strip()
        for item in produtos or []
        if isinstance(item, dict) and isinstance(item.get("produto"), str) and item["produto"].strip()
    })
    latitude = _coordenada(registro.get("latitude"))
    longitude = _coordenada(registro.get("longitude"))
    return {
        "codigo_simp": registro.get("codigoSIMP"),
        "nome": registro.get("razaoSocial") or "Revendedor cadastrado na ANP",
        "tipo": "Posto de combustível (cadastro ANP)",
        "lat": latitude,
        "lon": longitude,
        "cnpj": registro.get("cnpj") or None,
        "razao_social": registro.get("razaoSocial") or None,
        "combustiveis": combustiveis,
        "municipio": registro.get("municipio"),
        "uf": registro.get("uf"),
        "endereco": registro.get("endereco"),
        "distribuidora": registro.get("distribuidora") or None,
        "data_publicacao": registro.get("dataPublicacao") or None,
        "status_sigaf": registro.get("statusSIGAF") or None,
        "data_obtencao": registro.get("dataObtencao") or None,
        "origem_informacao": registro.get("origemInformacao") or None,
        "fonte": "ANP",
    }


async def consultar_postos_anp_municipio(
    client: httpx.AsyncClient,
    municipio: str,
    uf: str | None = None,
    limite: int = 100,
) -> list[dict[str, Any]]:
    """Consulta os cadastros publicados pela API pública da ANP para um município."""
    settings = get_settings()
    params: dict[str, str | int] = {"municipio": municipio, "numeropagina": 1}
    if uf:
        params["uf"] = uf.upper()
    try:
        response = await client.get(
            f"{settings.ANP_API_BASE_URL.rstrip('/')}/combustivel",
            params=params,
            timeout=8.0,
        )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Consulta à API da ANP falhou para %s/%s: %s", municipio, uf, type(exc).__name__)
        raise ANPServiceUnavailable("A consulta oficial da ANP falhou.") from exc

    if not isinstance(payload, dict) or payload.get("succeeded") is not True:
        logger.warning("API da ANP retornou resposta inválida para %s/%s.", municipio, uf)
        raise ANPServiceUnavailable("A API oficial da ANP retornou uma resposta inválida.")
    data = payload.get("data")
    if not isinstance(data, list):
        raise ANPServiceUnavailable("Formato de resposta não reconhecido na API da ANP.")
    return [
        _formatar_posto_anp(item)
        for item in data[:limite]
        if isinstance(item, dict)
    ]


async def consultar_postos_anp_rota(
    client: httpx.AsyncClient,
    coordinates: list[list[float]] | None = None,
    localidades: list[tuple[str, str]] | None = None,
    limite: int = 10,
    distancia_total_km: float | None = None,
) -> list[dict[str, Any]]:
    """Consulta ANP nas localidades fornecidas e filtra pontos georreferenciados próximos à rota."""
    unicas = list(dict.fromkeys((nome.strip(), uf.upper()) for nome, uf in localidades or [] if nome.strip()))
    if not unicas:
        return []

    consultas = await asyncio.gather(
        *(consultar_postos_anp_municipio(client, municipio, uf) for municipio, uf in unicas)
    )
    candidatos = {posto["cnpj"]: posto for pagina in consultas for posto in pagina if posto.get("cnpj")}
    resultado = []
    for posto in candidatos.values():
        if posto["lat"] is None or posto["lon"] is None:
            continue
        if coordinates:
            distancia, km_rota = _distancia_minima_rota(
                posto["lat"], posto["lon"], coordinates, distancia_total_km
            )
            if distancia > 6.0:
                continue
        else:
            distancia, km_rota = 0.0, 0.0
        resultado.append({**posto, "distancia_rota_km": round(distancia, 1), "km_parada": km_rota})
    resultado.sort(key=lambda posto: posto["distancia_rota_km"])
    return resultado[:limite]


def calcular_paradas_autonomia(
    distancia_km: float,
    tipo_propulsao: str = "combustao",
    autonomia_nominal_km: float = 500.0,
    coordinates: list[list[float]] | None = None,
    postos_anp: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Projeta pontos de parada; só anexa cadastro ANP quando existe um registro real próximo."""
    limite_seguro_km = max(autonomia_nominal_km * 0.82, 100.0)
    paradas: list[dict[str, Any]] = []
    tempo_medio = 35 if tipo_propulsao == "ev" else 15
    tipo_label = "Ponto de recarga planejado" if tipo_propulsao == "ev" else "Parada de abastecimento planejada"
    postos_rota = postos_anp or []

    km_acumulado = limite_seguro_km

    while km_acumulado < distancia_km:
        frac = km_acumulado / max(distancia_km, 1.0)

        if coordinates and len(coordinates) > 1:
            idx_coord = min(int(frac * (len(coordinates) - 1)), len(coordinates) - 1)
            lon_p, lat_p = coordinates[idx_coord]
        else:
            lat_p = -4.2736 + frac * 1.3
            lon_p = -41.7769 + frac * 0.8

        # A ANP não cadastra eletropostos; não associe esses pontos a revendedores de combustível.
        posto_escolhido = None
        menor_dist = float("inf")
        for p in (postos_rota if tipo_propulsao == "combustao" else []):
            d = _distancia_haversine_km(lat_p, lon_p, p["lat"], p["lon"])
            if d < menor_dist:
                menor_dist = d
                posto_escolhido = p

        if posto_escolhido and menor_dist <= 25.0:
            paradas.append({
                **posto_escolhido,
                "km_parada": round(km_acumulado, 1),
                "nome": posto_escolhido["nome"],
                "tempo_estimado_min": tempo_medio,
                "reserva_restante_pct": 18,
            })
        else:
            paradas.append({
                "km_parada": round(km_acumulado, 1),
                "nome": tipo_label,
                "tipo": tipo_label,
                "lat": round(lat_p, 5),
                "lon": round(lon_p, 5),
                "tempo_estimado_min": tempo_medio,
                "reserva_restante_pct": 18,
                "fonte": "estimativa_de_rota",
            })

        km_acumulado += limite_seguro_km

    return paradas
