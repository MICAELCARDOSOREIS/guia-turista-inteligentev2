"""Roteador de telemetria operacional, auditoria e métricas Prometheus."""

import time

from fastapi import APIRouter, Response

router = APIRouter(tags=["Telemetria"])

METRICAS = {"roteiros": 0, "tempo_ms": 0.0}
INICIO_SERVIDOR = time.time()
ESTADO_PROVEDORES: dict[str, dict] = {}


async def registrar_resposta_provedor(resposta):
    """Registra somente respostas realmente observadas no pool HTTP."""
    ESTADO_PROVEDORES[resposta.request.url.host] = {
        "ultima_resposta": "sucesso" if resposta.is_success else "erro",
        "http_status": resposta.status_code,
        "verificado_em": time.time(),
    }


def incrementar_metricas(tempo_ms: float):
    METRICAS["roteiros"] += 1
    METRICAS["tempo_ms"] += tempo_ms


@router.get("/api/v1/telemetria", summary="Métricas operacionais consolidadas")
async def obter_telemetria():
    media_ms = (
        round(METRICAS["tempo_ms"] / METRICAS["roteiros"], 1) if METRICAS["roteiros"] > 0 else 0.0
    )
    uptime_segundos = round(time.time() - INICIO_SERVIDOR, 1)
    return {
        "roteiros_planejados_total": METRICAS["roteiros"],
        "latencia_media_ms": media_ms,
        "uptime_segundos": uptime_segundos,
        "circuit_breakers": {},
        "provedores_ativos": "não verificado",
        "provedores": dict(ESTADO_PROVEDORES),
    }


@router.get("/metrics", summary="Exportador no padrão Prometheus / OpenMetrics")
async def metricas_prometheus():
    media_ms = (
        round(METRICAS["tempo_ms"] / METRICAS["roteiros"], 1) if METRICAS["roteiros"] > 0 else 0.0
    )
    uptime = int(time.time() - INICIO_SERVIDOR)
    linhas = [
        "# HELP roteiros_total Total de roteiros planejados na API",
        "# TYPE roteiros_total counter",
        f"roteiros_total {METRICAS['roteiros']}",
        "# HELP latencia_media_milissegundos Latencia media do endpoint /planejar",
        "# TYPE latencia_media_milissegundos gauge",
        f"latencia_media_milissegundos {media_ms}",
        "# HELP servidor_uptime_segundos Uptime da aplicacao ASGI em segundos",
        "# TYPE servidor_uptime_segundos counter",
        f"servidor_uptime_segundos {uptime}",
    ]
    return Response(content="\n".join(linhas) + "\n", media_type="text/plain; version=0.0.4")
