"""Router de suporte técnico, Dead Letter Queue (DLQ) e ChatOps Telegram."""

import hmac
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.routers.telemetria import INICIO_SERVIDOR, obter_telemetria

logger = logging.getLogger("app.routers.suporte")
settings = get_settings()

router = APIRouter(prefix="/suporte", tags=["Suporte, DLQ & ChatOps"])

DLQ_EVENTOS_RECENTES: list[dict[str, Any]] = []


class DlqEventoRequest(BaseModel):
    """Payload de falha enviada pelo frontend ou serviços internos para a DLQ."""

    origem: str = Field(default="frontend_spa", min_length=2, max_length=80)
    endpoint: str = Field(default="/", min_length=1, max_length=160)
    erro: str = Field(..., min_length=1, max_length=1000)
    stack_trace: str = Field(default="", max_length=4000)
    payload_resumo: dict[str, Any] = Field(default_factory=dict)
    idioma: str = Field(default="pt-BR", max_length=20)


async def verificar_support_key(
    x_support_key: Annotated[str | None, Header(alias="X-Support-Key")] = None,
) -> str:
    """Autenticação restrita à equipe de suporte para comandos ChatOps."""
    esperada = settings.SUPPORT_API_KEY
    if not x_support_key or not hmac.compare_digest(x_support_key.strip(), esperada):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: X-Support-Key inválida ou ausente.",
        )
    return x_support_key.strip()


async def despachar_evento_dlq_n8n(evento: dict[str, Any]) -> None:
    """Envia evento de falha em segundo plano (BackgroundTasks) para o webhook turismo-dlq no n8n."""
    logger.warning(
        "Despachando incidente DLQ [trace_id=%s] origem=%s endpoint=%s",
        evento["trace_id"],
        evento["origem"],
        evento["endpoint"],
    )
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
            resp = await client.post(
                settings.N8N_DLQ_WEBHOOK_URL,
                json=evento,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "GuiaTuristaInteligente-DLQ/2.0",
                },
            )
            logger.info(
                "Webhook DLQ [trace_id=%s] respondido pelo n8n com status %s",
                evento["trace_id"],
                resp.status_code,
            )
    except Exception as exc:
        logger.error("Falha ao enviar evento DLQ [trace_id=%s] ao n8n: %s", evento["trace_id"], exc)


@router.post(
    "/dlq",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Recebe falha graciosa e despacha para DLQ no n8n em segundo plano",
)
async def registrar_evento_dlq(
    payload: DlqEventoRequest,
    background_tasks: BackgroundTasks,
):
    trace_id = str(uuid.uuid4())
    evento = {
        "trace_id": trace_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "origem": payload.origem,
        "endpoint": payload.endpoint,
        "erro": payload.erro,
        "stack_trace": payload.stack_trace or "Sem stack trace adicional.",
        "payload_resumo": payload.payload_resumo,
        "idioma": payload.idioma,
    }
    DLQ_EVENTOS_RECENTES.insert(0, evento)
    del DLQ_EVENTOS_RECENTES[50:]

    background_tasks.add_task(despachar_evento_dlq_n8n, evento)
    return {
        "status": "accepted",
        "trace_id": trace_id,
        "mensagem": "Incidente encaminhado para análise técnica em segundo plano.",
    }


@router.get("/status", summary="Status operacional autenticado para ChatOps (/status)")
async def chatops_status(_: str = Depends(verificar_support_key)):
    return {
        "status": "online",
        "servico": settings.PROJECT_NAME,
        "versao": settings.VERSION,
        "dlq_registrados": len(DLQ_EVENTOS_RECENTES),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/uptime", summary="Uptime do servidor ASGI para ChatOps (/uptime)")
async def chatops_uptime(_: str = Depends(verificar_support_key)):
    uptime_s = round(time.time() - INICIO_SERVIDOR, 1)
    return {
        "uptime_segundos": uptime_s,
        "status": "healthy",
    }


@router.get("/telemetria", summary="Telemetria interna restrita ao suporte (/telemetria)")
async def chatops_telemetria(_: str = Depends(verificar_support_key)):
    dados = await obter_telemetria()
    return {
        **dados,
        "dlq_ultimos_eventos": len(DLQ_EVENTOS_RECENTES),
    }


@router.post(
    "/testardlq",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Dispara evento sintético de teste na DLQ (/testardlq)",
)
async def chatops_testar_dlq(
    background_tasks: BackgroundTasks,
    _: str = Depends(verificar_support_key),
):
    trace_id = str(uuid.uuid4())
    evento = {
        "trace_id": trace_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "origem": "chatops_telegram",
        "endpoint": "/api/v1/suporte/testardlq",
        "erro": "Teste controlado de alerta DLQ disparado via /testardlq",
        "stack_trace": "SimulatedStackTrace: ChatOpsCommand(/testardlq) -> BackgroundTasks -> n8n",
        "payload_resumo": {"teste": True},
        "idioma": "pt-BR",
    }
    DLQ_EVENTOS_RECENTES.insert(0, evento)
    del DLQ_EVENTOS_RECENTES[50:]

    background_tasks.add_task(despachar_evento_dlq_n8n, evento)
    return {
        "status": "accepted",
        "trace_id": trace_id,
        "mensagem": "Teste DLQ despachado em segundo plano para o Telegram.",
    }
