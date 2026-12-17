"""Serviço de cálculo de autonomia, consulta e ranqueamento regulatório ANP de postos."""

import math
from typing import Any
from app.core.catalogo import (
    POSTOS_ANP_CATALOGO,
    REDES_POSTOS_COMBUSTAO,
    REDES_POSTOS_EV,
)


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


def _calcular_score_regulatorio(posto: dict[str, Any]) -> float:
    """Pontuação regulatória combinando avaliação de usuários e longevidade da autorização ANP."""
    avaliacao = float(posto.get("avaliacao", 4.0))
    tempo_anp = int(posto.get("tempo_autorizacao_anp", 1))
    return round(avaliacao * 20.0 + min(tempo_anp, 30) * 1.5, 2)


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


def _formatar_posto_anp(
    posto: dict[str, Any],
    rank_regulatorio: int,
    km_parada: float = 0.0,
    tempo_estimado_min: int | None = None,
    reserva_restante_pct: int = 18,
) -> dict[str, Any]:
    """Formata um registro de posto no contrato completo da API (eda-spec)."""
    tipo_prop = posto.get("tipo_propulsao", "combustao")
    tipo_label = "Eletroposto de Carga Rápida" if tipo_prop == "ev" else "Posto de Combustível Rodoviário"
    tempo_padrao = 35 if tipo_prop == "ev" else 15
    return {
        "km_parada": round(km_parada, 1),
        "nome": posto["nome"],
        "tipo": tipo_label,
        "lat": round(float(posto["lat"]), 5),
        "lon": round(float(posto["lon"]), 5),
        "tempo_estimado_min": tempo_estimado_min if tempo_estimado_min is not None else tempo_padrao,
        "reserva_restante_pct": reserva_restante_pct,
        "cnpj": posto["cnpj"],
        "razao_social": posto["razao_social"],
        "avaliacao": float(posto["avaliacao"]),
        "tempo_autorizacao_anp": int(posto["tempo_autorizacao_anp"]),
        "combustiveis": list(posto["combustiveis"]),
        "rodovia": posto["rodovia"],
        "municipio": posto["municipio"],
        "rank_regulatorio": rank_regulatorio,
        "codigo_simp": posto.get("codigo_simp", ""),
        "autorizacao_anp": posto.get("autorizacao_anp", ""),
        "bandeira": posto.get("bandeira", ""),
        "fonte_dados": posto.get("fonte_dados", "Dados Abertos ANP"),
    }


def consultar_postos_anp_rota(
    coordinates: list[list[float]] | None = None,
    tipo_propulsao: str = "combustao",
    rodovia: str | None = None,
    municipio: str | None = None,
    limite: int = 10,
    distancia_total_km: float | None = None,
) -> list[dict[str, Any]]:
    """Consulta e ranqueia postos ANP ao longo da rota por conformidade regulatória e proximidade."""
    candidatos = [
        p for p in POSTOS_ANP_CATALOGO
        if p.get("tipo_propulsao") == tipo_propulsao
    ]

    if rodovia:
        rodovia_norm = rodovia.strip().lower()
        candidatos = [p for p in candidatos if rodovia_norm in p["rodovia"].lower()]

    if municipio:
        mun_norm = municipio.strip().lower()
        candidatos = [p for p in candidatos if mun_norm in p["municipio"].lower()]

    if not candidatos:
        return []

    avaliados: list[tuple[float, float, float, dict[str, Any]]] = []
    for p in candidatos:
        score = _calcular_score_regulatorio(p)
        if coordinates and len(coordinates) > 0:
            dist_rota, km_est = _distancia_minima_rota(p["lat"], p["lon"], coordinates, distancia_total_km)
        else:
            dist_rota, km_est = 0.0, 0.0
        avaliados.append((dist_rota, score, km_est, p))

    # Se houver coordenadas, filtramos apenas postos realmente ao longo da rodovia (corredor de 6 km)
    if coordinates and len(coordinates) > 0:
        avaliados = [item for item in avaliados if item[0] <= 6.0]
        if not avaliados:
            return []

    # Ordena pelo maior score regulatório (desempate por menor distância até a rota)
    avaliados.sort(key=lambda item: (-item[1], item[0]))

    resultado: list[dict[str, Any]] = []
    for idx, (_dist, _score, km_est, posto) in enumerate(avaliados[:limite], start=1):
        resultado.append(
            _formatar_posto_anp(
                posto=posto,
                rank_regulatorio=idx,
                km_parada=km_est,
            )
        )
    return resultado


def calcular_paradas_autonomia(
    distancia_km: float,
    tipo_propulsao: str = "combustao",
    autonomia_nominal_km: float = 500.0,
    coordinates: list[list[float]] | None = None,
) -> list[dict[str, Any]]:
    """Projeta paradas necessárias antes da reserva (~18%) enriquecidas com dados e rank regulatório ANP."""
    limite_seguro_km = max(autonomia_nominal_km * 0.82, 100.0)

    paradas: list[dict[str, Any]] = []
    redes = REDES_POSTOS_EV if tipo_propulsao == "ev" else REDES_POSTOS_COMBUSTAO
    tipo_label = "Eletroposto de Carga Rápida" if tipo_propulsao == "ev" else "Posto de Combustível Rodoviário"
    tempo_medio = 35 if tipo_propulsao == "ev" else 15
    combustiveis_padrao = (
        ["Carga Rápida DC 150kW", "Tipo 2 AC 22kW"]
        if tipo_propulsao == "ev"
        else ["Gasolina Comum", "Gasolina Aditivada", "Etanol", "Diesel S10"]
    )

    postos_rota = consultar_postos_anp_rota(
        coordinates=coordinates,
        tipo_propulsao=tipo_propulsao,
        distancia_total_km=distancia_km,
    )

    km_acumulado = limite_seguro_km
    indice = 0

    while km_acumulado < distancia_km:
        nome_rede = redes[indice % len(redes)]
        frac = km_acumulado / max(distancia_km, 1.0)

        if coordinates and len(coordinates) > 1:
            idx_coord = min(int(frac * (len(coordinates) - 1)), len(coordinates) - 1)
            lon_p, lat_p = coordinates[idx_coord]
        else:
            lat_p = -4.2736 + frac * 1.3
            lon_p = -41.7769 + frac * 0.8

        # Seleciona o posto ANP ranqueado mais próximo do ponto de parada (dentro de 90 km)
        posto_escolhido = None
        menor_dist = float("inf")
        for p in postos_rota:
            d = _distancia_haversine_km(lat_p, lon_p, p["lat"], p["lon"])
            if d < menor_dist:
                menor_dist = d
                posto_escolhido = p

        if posto_escolhido and menor_dist <= 90.0:
            paradas.append({
                **posto_escolhido,
                "km_parada": round(km_acumulado, 1),
                "nome": f"{posto_escolhido['nome']} (km {int(km_acumulado)})",
                "tempo_estimado_min": tempo_medio,
                "reserva_restante_pct": 18,
            })
        else:
            paradas.append({
                "km_parada": round(km_acumulado, 1),
                "nome": f"{nome_rede} (km {int(km_acumulado)})",
                "tipo": tipo_label,
                "lat": round(lat_p, 5),
                "lon": round(lon_p, 5),
                "tempo_estimado_min": tempo_medio,
                "reserva_restante_pct": 18,
                "cnpj": "Não cadastrado no corredor ANP",
                "razao_social": f"{nome_rede} (estimativa sem registro ANP próximo)",
                "avaliacao": 4.5,
                "tempo_autorizacao_anp": 0,
                "combustiveis": list(combustiveis_padrao),
                "rodovia": "Rota estimada",
                "municipio": "Trecho rodoviário",
                "rank_regulatorio": indice + 1,
            })

        km_acumulado += limite_seguro_km
        indice += 1

    return paradas
