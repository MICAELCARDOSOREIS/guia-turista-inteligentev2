"""Roteador principal de planejamento de viagens, mapas, SSE e persistência."""

import asyncio
import hmac
import json
import logging
import time
import uuid
from typing import Annotated, Any

import httpx
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Path,
    Query,
    Request,
    Response,
    status,
)
from fastapi.responses import StreamingResponse

from app.core.catalogo import DESTINOS_CATALOGO
from app.core.config import SUPPORT_API_KEY, get_settings
from app.core.dependencies import Banco, UsuarioAtivo, obter_http_client
from app.models import Roteiro
from app.routers.telemetria import INICIO_SERVIDOR, incrementar_metricas, obter_telemetria
from app.schemas.roteiros import (
    ChatRoteiroRequest,
    ChatRoteiroResponse,
    CompartilharRequest,
    CustosRequest,
    DespacharRoteiroN8NRequest,
    DespacharRoteiroN8NResponse,
    DespachoRoteiroRequest,
    GuiaChatRequest,
    GuiaStreamRequest,
    MapaRotaRequest,
    PostosRecomendadosResponse,
    RoteiroRequest,
    VisitaPatchRequest,
)
from app.services.altimetria_service import obter_perfil_altimetrico_async
from app.services.clima_service import buscar_coordenadas_async, obter_clima_async
from app.services.custos_service import calcular_custos_viagem
from app.services.gemini_service import (
    conversar_guia_ia_async,
    gerar_guia_ia_async,
    gerar_guia_ia_stream_async,
    normalizar_idioma,
)
from app.services.gpx_service import gerar_xml_gpx
from app.services.n8n_service import N8NService
from app.services.postos_service import (
    ANPServiceUnavailable,
    calcular_paradas_autonomia,
    consultar_postos_anp_municipio,
    consultar_postos_anp_rota,
)
from app.services.rota_service import calcular_rota_osrm_async
from app.services.storage_service import listar_viagens_usuario, obter_viagem

settings = get_settings()
logger = logging.getLogger("app.routers.roteiros")
router = APIRouter(prefix="/roteiros", tags=["Roteiros Turísticos"])

REQUISICOES_ATIVAS: set[str] = set()
lock_requisicoes = asyncio.Lock()


async def despachar_compartilhamento_background(roteiro_id: str, canal: str, destinatario: str):
    """Execução assíncrona em segundo plano de webhooks de notificação."""
    await asyncio.sleep(0.1)
    # Log estruturado ou integração externa
    print(
        f"[BACKGROUND] Notificação do roteiro {roteiro_id} despachada via {canal} para {destinatario}."
    )


async def despachar_roteiro_n8n_background(payload_dict: dict[str, Any]):
    """Envia o roteiro para o webhook de despacho multicanal do n8n em segundo plano."""
    url = settings.N8N_DESPACHAR_WEBHOOK_URL or settings.N8N_ROTEIRO_WEBHOOK_URL
    service = N8NService(roteiro_webhook_url=url, timeout=10.0)
    await service.despachar_roteiro(payload_dict)


@router.post("/planejar", summary="Orquestração assíncrona concorrente de roteiros")
async def planejar_roteiro(
    payload: RoteiroRequest,
    request: Request,
    db: Banco,
    usuario: UsuarioAtivo,
    client: httpx.AsyncClient = Depends(obter_http_client),
):
    user_id_ativo = usuario.id
    db.commit()
    inicio_req = time.perf_counter()

    # 1. Detecção precoce de cancelamento do cliente
    if await request.is_disconnected():
        raise HTTPException(status_code=499, detail="Requisição cancelada pelo cliente.")

    # 2. Bloqueio de concorrência e idempotência contra cliques simultâneos duplicados
    chave_requisicao = f"{user_id_ativo}:{payload.origem_cidade}_{payload.origem_uf}->{payload.destino_cidade}_{payload.destino_uf}".lower().strip()
    async with lock_requisicoes:
        if chave_requisicao in REQUISICOES_ATIVAS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Já existe uma requisição em andamento para este mesmo roteiro. Aguarde a conclusão da consulta ativa.",
            )
        REQUISICOES_ATIVAS.add(chave_requisicao)

    try:
        # Estágio 1: Geocodificação paralela de Origem e Destino
        (lat_o, lon_o, nome_o), (lat_d, lon_d, nome_d) = await asyncio.gather(
            buscar_coordenadas_async(client, payload.origem_cidade, payload.origem_uf),
            buscar_coordenadas_async(client, payload.destino_cidade, payload.destino_uf),
        )

        if await request.is_disconnected():
            raise HTTPException(status_code=499, detail="Requisição cancelada pelo cliente.")

        # Estágio 2: Orquestração concorrente de Clima e Rota rodoviária OSRM
        dados_clima, dados_percurso = await asyncio.gather(
            obter_clima_async(client, lat_d, lon_d),
            calcular_rota_osrm_async(
                client, lat_o, lon_o, lat_d, lon_d, preferencia_rota=payload.preferencia_rota
            ),
        )

        distancia_km = dados_percurso["distancia_km"]
        coords = dados_percurso["coordinates"]

        # Estágio 3: Altimetria e postos
        altimetria = await obter_perfil_altimetrico_async(client, coords, distancia_km)

        autonomia_km = payload.consumo_medio * payload.capacidade_tanque_bateria
        localidades_anp = [
            (payload.origem_cidade, payload.origem_uf),
            (payload.destino_cidade, payload.destino_uf),
        ]
        if payload.tipo_propulsao == "ev":
            postos_anp = []
            diagnostico_anp = {
                "status": "eletropostos_indisponiveis",
                "fonte": "API oficial da ANP",
            }
        else:
            diagnostico_anp = {"status": "consultado", "fonte": "API oficial da ANP"}
            try:
                postos_anp = await consultar_postos_anp_rota(
                    client=client,
                    coordinates=coords,
                    localidades=localidades_anp,
                    distancia_total_km=distancia_km,
                )
            except ANPServiceUnavailable:
                logger.warning(
                    "Dados ANP indisponíveis para o roteiro %s -> %s.",
                    payload.origem_cidade,
                    payload.destino_cidade,
                )
                postos_anp = []
                diagnostico_anp = {
                    "status": "indisponivel",
                    "fonte": "API oficial da ANP",
                    "mensagem": "Os postos oficiais não puderam ser consultados; paradas estimadas não representam estabelecimentos reais.",
                }
        paradas = calcular_paradas_autonomia(
            distancia_km=distancia_km,
            tipo_propulsao=payload.tipo_propulsao,
            autonomia_nominal_km=autonomia_km,
            coordinates=coords,
            postos_anp=postos_anp,
        )

        # Custos
        custos = calcular_custos_viagem(
            distancia_km=distancia_km,
            tipo_propulsao=payload.tipo_propulsao,
            consumo_medio=payload.consumo_medio,
            preco_unidade=payload.preco_unidade_energia,
            uf_origem=payload.origem_uf,
            uf_destino=payload.destino_uf,
            num_passageiros=1,
            penalizacao_altimetrica_pct=altimetria["penalizacao_consumo_pct"],
        )

        # Destinos curados
        atrativos = []
        gastronomia = []
        for d in DESTINOS_CATALOGO:
            if d["cidade"].lower() in payload.destino_cidade.lower():
                atrativos = d["atrativos"]
                gastronomia = d["gastronomia"]
                break

        idioma_req = payload.idioma or request.headers.get("Accept-Language") or "pt-BR"

        # Síntese inicial de guia
        guia_texto, diag_ia = await gerar_guia_ia_async(
            destino=nome_d,
            dias_estadia=payload.dias_estadia,
            estilo_viagem=payload.estilo_viagem,
            clima_info=dados_clima,
            atrativos=atrativos,
            gastronomia=gastronomia,
            idioma=idioma_req,
        )

        roteiro_id = f"rot_{uuid.uuid4().hex[:10]}"
        roteiro_orm = Roteiro(
            codigo=roteiro_id,
            usuario_id=user_id_ativo,
            origem_cidade=payload.origem_cidade,
            origem_uf=payload.origem_uf,
            destino_cidade=payload.destino_cidade,
            destino_uf=payload.destino_uf,
            tipo_propulsao=payload.tipo_propulsao,
            dias_estadia=payload.dias_estadia,
            estilo_viagem=payload.estilo_viagem,
            idioma=normalizar_idioma(idioma_req),
            guia_texto=guia_texto,
        )
        resultado = {
            "id": roteiro_id,
            "origem": nome_o,
            "destino": nome_d,
            "origem_coords": {"lat": lat_o, "lon": lon_o},
            "destino_coords": {"lat": lat_d, "lon": lon_d},
            "clima": dados_clima,
            "rota": dados_percurso,
            "altimetria": altimetria,
            "custos": custos,
            "paradas_recarga": paradas,
            "postos_anp": postos_anp,
            "diagnostico_anp": diagnostico_anp,
            "atrativos_sugeridos": atrativos,
            "gastronomia_sugerida": gastronomia,
            "atrativos_visitados": [],
            "guia": guia_texto,
            "idioma": normalizar_idioma(idioma_req),
            "diagnostico_ia": diag_ia,
            "criado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

        roteiro_orm.dados = resultado
        db.add(roteiro_orm)
        db.commit()

        tempo_total_ms = (time.perf_counter() - inicio_req) * 1000.0
        incrementar_metricas(tempo_total_ms)

        return resultado

    finally:
        async with lock_requisicoes:
            REQUISICOES_ATIVAS.discard(chave_requisicao)


@router.post("/mapa-rota", summary="Consulta de traçado e paradas estratégicas")
async def obter_mapa_rota(
    payload: MapaRotaRequest,
    client: httpx.AsyncClient = Depends(obter_http_client),
):
    dados_percurso = await calcular_rota_osrm_async(
        client, payload.origem_lat, payload.origem_lon, payload.destino_lat, payload.destino_lon
    )
    if payload.tipo_propulsao == "ev":
        postos_anp = []
        diagnostico_anp = {
            "status": "eletropostos_indisponiveis",
            "fonte": "API oficial da ANP",
        }
    else:
        localidades = []
        if payload.origem_uf:
            localidades.append((payload.origem_municipio or "", payload.origem_uf))
        if payload.destino_uf:
            localidades.append((payload.destino_municipio or "", payload.destino_uf))
        diagnostico_anp = {
            "status": "consultado" if localidades else "nao_consultado",
            "fonte": "API oficial da ANP",
        }
        try:
            postos_anp = await consultar_postos_anp_rota(
                client=client,
                coordinates=dados_percurso["coordinates"],
                localidades=localidades,
                distancia_total_km=dados_percurso["distancia_km"],
            )
        except ANPServiceUnavailable:
            logger.warning("Dados ANP indisponíveis para consulta de mapa de rota.")
            postos_anp = []
            diagnostico_anp = {
                "status": "indisponivel",
                "fonte": "API oficial da ANP",
                "mensagem": "Os postos oficiais não puderam ser consultados.",
            }
    paradas = calcular_paradas_autonomia(
        distancia_km=dados_percurso["distancia_km"],
        tipo_propulsao=payload.tipo_propulsao,
        autonomia_nominal_km=payload.autonomia_nominal_km,
        coordinates=dados_percurso["coordinates"],
        postos_anp=postos_anp,
    )
    return {
        "rota": dados_percurso,
        "paradas_recarga": paradas,
        "postos_anp": postos_anp,
        "diagnostico_anp": diagnostico_anp,
    }


@router.post("/stream-guia", summary="Geração de Guia por IA em Streaming (SSE)")
async def stream_guia_ia(
    payload: GuiaStreamRequest, request: Request, db: Banco, usuario: UsuarioAtivo
):
    """Endpoint de Server-Sent Events (SSE) para transmissão em tempo real do guia."""
    idioma_req = payload.idioma or request.headers.get("Accept-Language") or "pt-BR"

    salvo = (
        dict(obter_viagem(db, usuario.id, payload.roteiro_id).dados) if payload.roteiro_id else None
    )

    db.commit()

    async def evento_generator():
        if salvo is not None:
            texto = salvo.get("guia", "")
            for inicio in range(0, len(texto), 160):
                if await request.is_disconnected():
                    return
                yield f"data: {json.dumps({'chunk': texto[inicio : inicio + 160], 'done': False})}\n\n"
            yield f"data: {json.dumps({'chunk': '', 'done': True, 'diagnostico_ia': salvo.get('diagnostico_ia', {})})}\n\n"
            return
        diagnostico_ia: dict[str, Any] = {}
        try:
            async for chunk in gerar_guia_ia_stream_async(
                destino=payload.destino,
                dias_estadia=payload.dias_estadia,
                estilo_viagem=payload.estilo_viagem,
                clima_info=payload.clima_info,
                atrativos=payload.atrativos,
                gastronomia=payload.gastronomia,
                idioma=idioma_req,
                diagnostico_out=diagnostico_ia,
            ):
                if await request.is_disconnected():
                    break
                payload_sse = json.dumps({"chunk": chunk, "done": False}, ensure_ascii=False)
                yield f"data: {payload_sse}\n\n"

            # Evento sinalizador de término
            yield f"data: {json.dumps({'chunk': '', 'done': True, 'diagnostico_ia': diagnostico_ia})}\n\n"
        except Exception:
            logger.exception("Falha no streaming do guia")
            erro_sse = json.dumps({"error": "Não foi possível concluir o guia.", "done": True})
            yield f"data: {erro_sse}\n\n"

    return StreamingResponse(
        evento_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/custos", summary="Calculadora dinâmica de custos e rateio")
async def calcular_custos(payload: CustosRequest):
    return calcular_custos_viagem(
        distancia_km=payload.distancia_km,
        tipo_propulsao=payload.tipo_propulsao,
        consumo_medio=payload.consumo_medio,
        preco_unidade=payload.preco_unidade,
        uf_origem=payload.uf_origem,
        uf_destino=payload.uf_destino,
        num_passageiros=payload.num_passageiros,
    )


@router.get("/exportar/gpx", summary="Download de arquivo GPX 1.1")
async def exportar_gpx(
    db: Banco,
    usuario: UsuarioAtivo,
    roteiro_id: Annotated[str, Query(min_length=1)],
):
    roteiro = obter_viagem(db, usuario.id, roteiro_id)
    dados = roteiro.dados
    coords = (dados.get("rota") or {}).get("coordinates", [])
    if len(coords) < 2:
        raise HTTPException(409, "Roteiro sem traçado disponível para exportação.")
    origem = dados.get("origem") or roteiro.origem_cidade
    destino = dados.get("destino") or roteiro.destino_cidade
    conteudo_gpx = gerar_xml_gpx(origem, destino, coords)
    return Response(
        content=conteudo_gpx,
        media_type="application/gpx+xml",
        headers={"Content-Disposition": 'attachment; filename="itinerario.gpx"'},
    )


@router.get("/minhas-viagens", summary="Lista viagens salvas do usuário ativo")
async def minhas_viagens(db: Banco, usuario: UsuarioAtivo):
    return listar_viagens_usuario(db, usuario.id)


@router.delete("/{roteiro_id}", summary="Exclusão pontual de viagem")
async def excluir_viagem(
    roteiro_id: Annotated[str, Path(min_length=1, description="Identificador do roteiro")],
    db: Banco,
    usuario: UsuarioAtivo,
):
    db.delete(obter_viagem(db, usuario.id, roteiro_id))
    db.commit()
    return {"status": "ok", "mensagem": "Roteiro excluído com sucesso."}


@router.patch("/{roteiro_id}/visitas", summary="Marcação de atrativos turísticos visitados")
async def marcar_visita(
    roteiro_id: Annotated[str, Path(min_length=1, description="Identificador do roteiro")],
    payload: VisitaPatchRequest,
    db: Banco,
    usuario: UsuarioAtivo,
):
    roteiro = obter_viagem(db, usuario.id, roteiro_id)
    visitados = set(roteiro.dados.get("atrativos_visitados", []))
    if payload.visitado:
        visitados.add(payload.atrativo)
    else:
        visitados.discard(payload.atrativo)
    roteiro.dados = {**roteiro.dados, "atrativos_visitados": sorted(visitados)}
    db.commit()
    return {"status": "ok", "visitado": payload.visitado, "atualizado": True}


@router.post("/compartilhar", summary="Compartilhamento em segundo plano")
async def compartilhar_roteiro(
    roteiro_id: Annotated[str, Query(min_length=1, description="Identificador do roteiro")],
    payload: CompartilharRequest,
    db: Banco,
    usuario: UsuarioAtivo,
    background_tasks: BackgroundTasks,
):
    obter_viagem(db, usuario.id, roteiro_id)
    background_tasks.add_task(
        despachar_compartilhamento_background,
        roteiro_id=roteiro_id,
        canal=payload.canal,
        destinatario=payload.destinatario or "contato@guiadoturista.com.br",
    )
    return {
        "status": "ok",
        "mensagem": f"Compartilhamento via {payload.canal} despachado em segundo plano.",
    }


@router.post("/chat", summary="Diálogo interativo multilíngue com o Guia IA")
async def chat_guia_ia(payload: GuiaChatRequest, request: Request):
    """Endpoint de chat contextualizado considerando ritmo, acompanhantes, gastronomia e idioma."""
    idioma_req = payload.idioma or request.headers.get("Accept-Language") or "pt-BR"
    resposta, idioma_resolvido, diag_ia = await conversar_guia_ia_async(
        destino=payload.destino,
        mensagem=payload.mensagem,
        historico=payload.historico,
        ritmo_viagem=payload.ritmo_viagem,
        acompanhantes=payload.acompanhantes,
        gastronomia=payload.gastronomia,
        idioma=idioma_req,
    )
    return {
        "resposta": resposta,
        "idioma": idioma_resolvido,
        "diagnostico_ia": diag_ia,
    }


@router.post(
    "/despachar",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Despacho multicanal de roteiro via n8n (Email / WhatsApp)",
)
async def despachar_roteiro(
    payload: DespachoRoteiroRequest,
    db: Banco,
    usuario: UsuarioAtivo,
    background_tasks: BackgroundTasks,
):
    """Agenda o envio do roteiro para o webhook do n8n em segundo plano."""
    roteiro = obter_viagem(db, usuario.id, payload.roteiro_id)
    dados_webhook = payload.model_dump()
    dados_webhook.update(destino=roteiro.dados["destino"], guia_texto=roteiro.dados["guia"])
    background_tasks.add_task(despachar_roteiro_n8n_background, dados_webhook)
    return {
        "status": "solicitado",
        "canal": payload.canal,
        "entrega_confirmada": False,
    }


class RoteirosController:
    """Controlador orientado a objetos para gestão de postos ANP, chat com Gemini e despacho n8n."""

    def __init__(self, n8n_service: N8NService | None = None) -> None:
        """Inicializa o controlador injetando o serviço de mensageria n8n."""
        self.n8n_service = n8n_service or N8NService(
            roteiro_webhook_url=settings.N8N_DESPACHAR_WEBHOOK_URL
            or settings.N8N_ROTEIRO_WEBHOOK_URL
        )

    async def obter_postos_municipio(
        self,
        municipio: str,
        client: httpx.AsyncClient = Depends(obter_http_client),
        uf: str | None = None,
    ) -> PostosRecomendadosResponse:
        """Consulta cadastros publicados pela API oficial da ANP para um município."""
        try:
            postos = await consultar_postos_anp_municipio(client, municipio, uf)
        except ANPServiceUnavailable:
            raise HTTPException(
                502, "Não foi possível consultar os dados oficiais da ANP."
            ) from None
        return PostosRecomendadosResponse(
            municipio=municipio,
            uf=uf.upper() if uf else None,
            total=len(postos),
            postos=postos,
        )

    async def chat_roteiro(
        self,
        payload: ChatRoteiroRequest,
        request: Request | None = None,
    ) -> ChatRoteiroResponse:
        """Chat interativo para refinamento do plano de viagem com Google Gemini e suporte multilíngue."""
        header_lang = request.headers.get("Accept-Language") if request else None
        idioma_req = payload.idioma or header_lang or "pt-BR"
        resposta, idioma_resolvido, diag_ia = await conversar_guia_ia_async(
            destino=payload.destino,
            mensagem=payload.mensagem,
            historico=payload.historico,
            ritmo_viagem=payload.ritmo_viagem,
            acompanhantes=payload.acompanhantes,
            gastronomia=payload.gastronomia,
            idioma=idioma_req,
        )
        return ChatRoteiroResponse(
            resposta=resposta,
            idioma=idioma_resolvido,
            diagnostico_ia=diag_ia,
        )

    async def despachar_roteiro(
        self,
        payload: DespacharRoteiroN8NRequest | DespachoRoteiroRequest,
        db: Banco,
        usuario: UsuarioAtivo,
        background_tasks: BackgroundTasks,
    ) -> DespacharRoteiroN8NResponse:
        """Despacha o roteiro via BackgroundTasks para orquestração multicanal no n8n."""
        roteiro = obter_viagem(db, usuario.id, payload.roteiro_id)
        dados_webhook = payload.model_dump()
        dados_webhook.update(destino=roteiro.dados["destino"], guia_texto=roteiro.dados["guia"])
        background_tasks.add_task(self.n8n_service.despachar_roteiro, dados_webhook)
        return DespacharRoteiroN8NResponse(
            status="solicitado",
            canal=payload.canal,
            entrega_confirmada=False,
        )


class TelemetriaOperacionalController:
    """Controlador operacional orientado a objetos para telemetria de produção, ChatOps e DLQ."""

    def __init__(
        self,
        chave_suporte: str = SUPPORT_API_KEY,
        n8n_service: N8NService | None = None,
    ) -> None:
        """Inicializa o controlador operacional com chave secreta e serviço n8n."""
        self.chave_suporte = chave_suporte
        self.n8n_service = n8n_service or N8NService()

    def verificar_token_suporte(
        self,
        x_support_key: str = Header(..., alias="X-Support-Key"),
    ) -> bool:
        """Garante que apenas requisições autenticadas do n8n ou suporte acessem a telemetria."""
        chave_esperada = settings.SUPPORT_API_KEY or self.chave_suporte
        if not hmac.compare_digest(x_support_key, chave_esperada):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Chave de suporte (X-Support-Key) inválida ou ausente.",
            )
        return True

    async def obter_telemetria_operacional(self) -> dict[str, Any]:
        """Retorna métricas consolidadas de uptime, rotas e provedores externos para o ChatOps."""
        dados = await obter_telemetria()
        dados["uptime_segundos"] = round(time.time() - INICIO_SERVIDOR, 2)
        dados.setdefault(
            "provedores", ["Open-Meteo", "OSRM", "Open-Elevation", "Google Gemini", "ANP"]
        )
        return dados

    async def simular_falha_dlq(
        self,
        background_tasks: BackgroundTasks,
        servico: str = "OSRM-Routing",
    ) -> dict[str, Any]:
        """Dispara incidente simulado despachando telemetria para a DLQ no n8n."""
        codigo_rastreio = str(uuid.uuid4())
        evento = {
            "codigo_rastreio": codigo_rastreio,
            "trace_id": codigo_rastreio,
            "timestamp": time.time(),
            "metodo": "POST",
            "endpoint": "/api/v1/roteiros/telemetria/simular-falha",
            "status_code": 504,
            "erro": f"Simulação controlada de falha/timeout no serviço {servico}",
            "origem": f"chatops:{servico}",
            "ambiente": "produção",
        }
        background_tasks.add_task(self.n8n_service.notificar_falha_dlq, evento)
        return {
            "status": "simulado",
            "codigo_rastreio": codigo_rastreio,
            "servico": servico,
            "status_code": 504,
            "dlq_despachada": True,
        }


controller = RoteirosController()
telemetria_controller = TelemetriaOperacionalController()

router.add_api_route(
    "/postos/municipio/{municipio}",
    controller.obter_postos_municipio,
    methods=["GET"],
    response_model=PostosRecomendadosResponse,
    summary="Consulta postos credenciados pela ANP por município",
)
router.add_api_route(
    "/despachar-n8n",
    controller.despachar_roteiro,
    methods=["POST"],
    status_code=status.HTTP_202_ACCEPTED,
    response_model=DespacharRoteiroN8NResponse,
    summary="Despacho multicanal assíncrono via n8n (WhatsApp / E-mail)",
)
router.add_api_route(
    "/telemetria",
    telemetria_controller.obter_telemetria_operacional,
    methods=["GET"],
    dependencies=[Depends(telemetria_controller.verificar_token_suporte)],
    summary="Telemetria operacional protegida por X-Support-Key",
)
router.add_api_route(
    "/telemetria/simular-falha",
    telemetria_controller.simular_falha_dlq,
    methods=["POST"],
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(telemetria_controller.verificar_token_suporte)],
    summary="Simulação controlada de falha para DLQ protegida por X-Support-Key",
)
