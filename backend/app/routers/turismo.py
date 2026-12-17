"""Router para gestão de pontos turísticos e despacho de webhooks para o n8n."""

import logging
import uuid
from datetime import datetime, timezone
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import PontoTuristico
from app.schemas.turismo import PontoTuristicoCreate, PontoTuristicoResponse

logger = logging.getLogger("app.routers.turismo")
settings = get_settings()

router = APIRouter(tags=["Turismo & Webhooks n8n"])

# Catálogo em memória para pontos cadastrados dinamicamente
PONTOS_CADASTRADOS: list[dict] = []


@router.post(
    "/turismo/pontos",
    response_model=PontoTuristicoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra novo ponto turístico e despacha evento para o n8n Webhook",
    description="Persiste o ponto turístico e envia payload assíncrono para o orquestrador n8n Cloud via POST.",
)
async def criar_ponto_turistico(
    ponto: PontoTuristicoCreate,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    test_mode: Annotated[
        bool,
        Query(
            description="Se True, envia para a rota de teste (/webhook-test/) do n8n; se False, envia para a rota de produção (/webhook/).",
        ),
    ] = False,
):
    novo_id = str(uuid.uuid4())[:8]
    timestamp_iso = datetime.now(timezone.utc).isoformat()

    ponto_orm = PontoTuristico(
        nome=ponto.nome,
        cidade=ponto.cidade,
        uf=ponto.uf,
        latitude=ponto.latitude,
        longitude=ponto.longitude,
        categoria=ponto.categoria,
        descricao=ponto.descricao,
    )
    db.add(ponto_orm)
    db.commit()
    db.refresh(ponto_orm)

    ponto_dict = {
        "id": novo_id,
        "db_id": ponto_orm.id,
        "nome": ponto.nome,
        "cidade": ponto.cidade,
        "uf": ponto.uf,
        "latitude": ponto.latitude,
        "longitude": ponto.longitude,
        "categoria": ponto.categoria,
        "descricao": ponto.descricao,
        "criado_em": timestamp_iso,
    }
    PONTOS_CADASTRADOS.append(ponto_dict)

    # Determina o destino do Webhook no n8n
    webhook_url = settings.N8N_WEBHOOK_TEST_URL if test_mode else settings.N8N_WEBHOOK_URL

    # Payload formatado para o nó Webhook do n8n
    payload_webhook = {
        "id": novo_id,
        "nome": ponto.nome,
        "cidade": ponto.cidade,
        "uf": ponto.uf,
        "latitude": ponto.latitude,
        "longitude": ponto.longitude,
        "categoria": ponto.categoria,
        "descricao": ponto.descricao,
        "timestamp": timestamp_iso,
        "origem_evento": "fastapi_backend_v2",
        "ambiente": "teste" if test_mode else "producao",
    }

    # Despacho via httpx.AsyncClient usando o pool da aplicação se disponível
    client: httpx.AsyncClient = getattr(request.app.state, "http_client", None)
    should_close = False
    if client is None:
        client = httpx.AsyncClient(timeout=httpx.Timeout(5.0))
        should_close = True

    webhook_despachado = False
    status_code = None
    mensagem = ""

    try:
        resp = await client.post(
            webhook_url,
            json=payload_webhook,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "GuiaTuristaInteligente-FastAPI/2.0",
            },
            timeout=5.0,
        )
        status_code = resp.status_code
        if resp.status_code in (200, 201, 204):
            webhook_despachado = True
            mensagem = f"Webhook n8n despachado com sucesso ({resp.status_code})"
            logger.info("Webhook enviado para o n8n [%s]: status %s", webhook_url, resp.status_code)
        else:
            webhook_despachado = False
            mensagem = f"n8n retornou status code inesperado: {resp.status_code}"
            logger.warning(
                "Falha ao entregar webhook n8n [%s]: status %s", webhook_url, resp.status_code
            )
    except httpx.TimeoutException:
        webhook_despachado = False
        mensagem = (
            "Timeout ao conectar com o n8n (o fluxo pode estar inativo ou demorou a responder)"
        )
        logger.error("Timeout de conexão com o webhook n8n: %s", webhook_url)
    except Exception as exc:
        webhook_despachado = False
        mensagem = f"Erro de comunicação com o n8n: {exc}"
        logger.error("Erro inesperado ao despachar webhook n8n: %s", exc)
    finally:
        if should_close:
            await client.aclose()

    return PontoTuristicoResponse(
        id=novo_id,
        nome=ponto.nome,
        cidade=ponto.cidade,
        uf=ponto.uf,
        latitude=ponto.latitude,
        longitude=ponto.longitude,
        categoria=ponto.categoria,
        descricao=ponto.descricao,
        webhook_despachado=webhook_despachado,
        webhook_status_code=status_code,
        webhook_mensagem=mensagem,
        webhook_target_url=webhook_url,
    )


@router.get(
    "/turismo/pontos",
    summary="Lista pontos turísticos cadastrados",
    description="Retorna a lista de pontos turísticos cadastrados no banco relacional.",
)
async def listar_pontos_turisticos(db: Annotated[Session, Depends(get_db)]):
    pontos_db = db.scalars(select(PontoTuristico).order_by(PontoTuristico.id.desc())).all()
    if pontos_db:
        pontos = [
            {
                "id": str(p.id),
                "nome": p.nome,
                "cidade": p.cidade,
                "uf": p.uf,
                "latitude": p.latitude,
                "longitude": p.longitude,
                "categoria": p.categoria,
                "descricao": p.descricao,
                "criado_em": p.criado_em.isoformat() if p.criado_em else None,
            }
            for p in pontos_db
        ]
        return {"total": len(pontos), "pontos": pontos}
    return {"total": len(PONTOS_CADASTRADOS), "pontos": PONTOS_CADASTRADOS}
