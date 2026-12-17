"""Serviço assíncrono de topografia, perfil de elevação e penalização altimétrica."""

import logging
from typing import Any

import httpx
from fastapi import HTTPException

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger("guia_turista.altimetria")


def calcular_penalizacao_altimetrica(ganho_elevacao_m: float, distancia_km: float) -> float:
    """Calcula a penalização percentual no consumo provocada por aclives de serra.
    Regra pedagógica: a cada 100m de desnível positivo por 100km, penalização de 1.5% (máx 25%).
    """
    if distancia_km <= 0:
        return 0.0
    razao_inclinacao = ganho_elevacao_m / distancia_km
    penalidade = min(max(razao_inclinacao * 1.5, 0.0), 25.0)
    return round(penalidade, 1)


async def _consultar_open_elevation(
    client: httpx.AsyncClient, amostras: list[list[float]]
) -> tuple[list[float] | None, str | None]:
    """Consulta o provedor principal de elevação."""
    url = f"{settings.OPEN_ELEVATION_BASE_URL}/lookup"
    payload = {"locations": [{"latitude": pt[1], "longitude": pt[0]} for pt in amostras]}

    try:
        resp = await client.post(url, json=payload, timeout=3.5)
        if resp.status_code == 200:
            resultados = resp.json().get("results", [])
            if len(resultados) == len(amostras):
                return [float(item["elevation"]) for item in resultados], "open-elevation"
    except Exception as exc:
        logger.warning("Open-Elevation indisponível: %s", exc)
    return None, None


async def _consultar_open_meteo(
    client: httpx.AsyncClient, amostras: list[list[float]]
) -> tuple[list[float] | None, str | None]:
    """Consulta provedor alternativo de elevação quando o principal falha."""
    url = f"{settings.OPEN_METEO_BASE_URL}/elevation"
    params = {
        "latitude": ",".join(str(pt[1]) for pt in amostras),
        "longitude": ",".join(str(pt[0]) for pt in amostras),
    }

    try:
        resp = await client.get(url, params=params, timeout=4.0)
        if resp.status_code == 200:
            elevacoes = resp.json().get("elevation", [])
            if len(elevacoes) == len(amostras):
                return [float(valor) for valor in elevacoes], "open-meteo"
    except Exception as exc:
        logger.warning("Open-Meteo Elevation indisponível: %s", exc)
    return None, None


async def obter_perfil_altimetrico_async(
    client: httpx.AsyncClient, coordinates: list[list[float]], distancia_km: float
) -> dict[str, Any]:
    """Obtém o perfil topográfico da rota, com fallback entre provedores reais."""
    # Amostramos até 15 pontos representativos
    passo = max(len(coordinates) // 12, 1)
    amostras = coordinates[::passo][:12]

    if not amostras:
        raise HTTPException(503, "Perfil altimétrico indisponível. Tente novamente mais tarde.")

    valores_elev, fonte = await _consultar_open_elevation(client, amostras)
    if valores_elev is None:
        valores_elev, fonte = await _consultar_open_meteo(client, amostras)

    if not valores_elev:
        raise HTTPException(503, "Perfil altimétrico indisponível. Tente novamente mais tarde.")

    alturas: list[dict[str, float]] = []
    for indice, elevacao in enumerate(valores_elev):
        dist_ponto = round((indice / max(len(valores_elev) - 1, 1)) * distancia_km, 1)
        alturas.append({"km": dist_ponto, "elevacao": elevacao})

    alt_max = max(valores_elev)
    alt_min = min(valores_elev)

    ganho = 0.0
    perda = 0.0
    for i in range(1, len(valores_elev)):
        diff = valores_elev[i] - valores_elev[i - 1]
        if diff > 0:
            ganho += diff
        else:
            perda += abs(diff)

    ganho = round(ganho, 1)
    perda = round(perda, 1)
    desnivel_liquido = round(ganho - perda, 1)
    penalizacao = calcular_penalizacao_altimetrica(ganho, distancia_km)

    return {
        "ganho_elevacao_m": ganho,
        "perda_elevacao_m": perda,
        "altitude_maxima_m": round(alt_max, 1),
        "altitude_minima_m": round(alt_min, 1),
        "desnivel_liquido_m": desnivel_liquido,
        "penalizacao_consumo_pct": penalizacao,
        "perfil": alturas,
        "fonte": fonte,
        "medicao_confirmada": True,
    }
