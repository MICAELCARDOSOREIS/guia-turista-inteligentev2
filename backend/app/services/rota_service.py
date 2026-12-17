"""Serviço assíncrono de roteamento rodoviário com OSRM."""

from typing import Any

import httpx
from fastapi import HTTPException

from app.core.config import get_settings

settings = get_settings()


async def calcular_rota_osrm_async(
    client: httpx.AsyncClient,
    lat_o: float,
    lon_o: float,
    lat_d: float,
    lon_d: float,
    preferencia_rota: str = "tempo",
) -> dict[str, Any]:
    """Consulta rota e alternativas no OSRM."""
    url = f"{settings.OSRM_BASE_URL}/route/v1/driving/{lon_o},{lat_o};{lon_d},{lat_d}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "alternatives": "true",
        "steps": "true",
    }

    try:
        resp = await client.get(url, params=params, timeout=4.5)
        if resp.status_code == 200:
            dados = resp.json()
            routes = dados.get("routes", [])
            if routes:
                routes.sort(
                    key=lambda rota: rota[
                        "distance" if preferencia_rota == "economia" else "duration"
                    ]
                )
                r1 = routes[0]
                dist_km = round(r1["distance"] / 1000.0, 1)
                duracao_min = round(r1["duration"] / 60.0)
                coords = r1["geometry"]["coordinates"]

                rotas_alternativas = []
                for idx, r in enumerate(routes[:2]):
                    nome_sugestao = (
                        "Sugestão 01 (Rodovia Principal)"
                        if idx == 0
                        else "Sugestão 02 (Mais Econômica)"
                    )
                    rotas_alternativas.append(
                        {
                            "id": f"rota_{idx + 1}",
                            "nome": nome_sugestao,
                            "distancia_km": round(r["distance"] / 1000.0, 1),
                            "duracao_min": round(r["duration"] / 60.0),
                            "descricao": "Alternativa calculada pelo OSRM; pedágios não verificados",
                        }
                    )

                return {
                    "distancia_km": dist_km,
                    "duracao_min": duracao_min,
                    "duracao_formatada": f"{duracao_min // 60}h {duracao_min % 60}min",
                    "coordinates": coords,
                    "rotas_alternativas": rotas_alternativas,
                }
    except Exception:
        pass

    raise HTTPException(503, "Roteamento indisponível. Tente novamente mais tarde.")
