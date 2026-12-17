"""Serviço assíncrono de geocodificação e meteorologia via Open-Meteo."""

import unicodedata
from typing import Any

import httpx
from fastapi import HTTPException

from app.core.catalogo import ESTADOS_NOMES
from app.core.config import get_settings

settings = get_settings()

COORDENADAS_FALLBACK = {
    "teresina": (-5.0892, -42.8016, "Teresina - PI"),
    "parnaiba": (-2.9038, -41.7766, "Parnaíba - PI"),
    "luis correia": (-2.8794, -41.6669, "Luís Correia - PI"),
    "pedro ii": (-4.4258, -41.4586, "Pedro II - PI"),
    "piripiri": (-4.2733, -41.7769, "Piripiri - PI"),
    "fortaleza": (-3.7172, -38.5433, "Fortaleza - CE"),
    "jericoacoara": (-2.7958, -40.5142, "Jericoacoara - CE"),
    "sao paulo": (-23.5505, -46.6333, "São Paulo - SP"),
    "rio de janeiro": (-22.9068, -43.1729, "Rio de Janeiro - RJ"),
    "brasilia": (-15.7975, -47.8919, "Brasília - DF"),
}


async def buscar_coordenadas_async(
    client: httpx.AsyncClient, cidade: str, uf: str = ""
) -> tuple[float, float, str]:
    """Consulta geocodificação na Open-Meteo com filtro Brasil e fallback resiliente."""
    chave = "".join(
        c
        for c in unicodedata.normalize("NFD", cidade.strip().lower())
        if not unicodedata.combining(c)
    )
    if chave in COORDENADAS_FALLBACK and (
        not uf or COORDENADAS_FALLBACK[chave][2].endswith(uf.upper())
    ):
        lat, lon, nome = COORDENADAS_FALLBACK[chave]
        return lat, lon, nome

    url = f"{settings.OPEN_METEO_GEO_URL}/search"
    params = {"name": cidade, "count": 100, "language": "pt", "country_codes": "BR"}

    try:
        resp = await client.get(url, params=params, timeout=4.0)
        if resp.status_code == 200:
            dados = resp.json()
            for res in dados.get("results", []):
                sigla = ESTADOS_NOMES.get(res.get("admin1", "").lower(), "")
                if uf and sigla != uf.upper():
                    continue
                return float(res["latitude"]), float(res["longitude"]), f"{res['name']} - {sigla}"
    except Exception:
        pass

    # Fallback determinístico
    raise HTTPException(503, "Não foi possível confirmar as coordenadas da cidade e UF.")


async def obter_clima_async(client: httpx.AsyncClient, lat: float, lon: float) -> dict[str, Any]:
    """Obtém previsão meteorológica atual na Open-Meteo."""
    url = f"{settings.OPEN_METEO_BASE_URL}/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "weather_code",
            "wind_speed_10m",
        ],
        "timezone": "America/Fortaleza",
    }

    try:
        resp = await client.get(url, params=params, timeout=4.0)
        if resp.status_code == 200:
            dados = resp.json().get("current", {})
            temp = dados["temperature_2m"]
            sensacao = dados["apparent_temperature"]
            umidade = dados["relative_humidity_2m"]
            vento = dados["wind_speed_10m"]
            return {
                "temperatura": temp,
                "sensacao_termica": sensacao,
                "umidade": umidade,
                "velocidade_vento": vento,
                "condicao": f"Código meteorológico WMO {dados['weather_code']}",
            }
    except Exception:
        pass

    raise HTTPException(503, "Dados meteorológicos indisponíveis. Tente novamente mais tarde.")
