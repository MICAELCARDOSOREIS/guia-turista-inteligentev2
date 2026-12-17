"""Serviço orientado a objetos de mensageria assíncrona e orquestração de eventos no n8n."""

import logging
from typing import Any

import httpx

from app.core.config import (
    N8N_DLQ_WEBHOOK_URL,
    N8N_ROTEIRO_WEBHOOK_URL,
    N8N_WEBHOOK_URL,
)

logger = logging.getLogger("guia_turista.n8n")


class N8NService:
    """Serviço orientado a objetos de mensageria assíncrona e orquestração de eventos no n8n."""

    def __init__(
        self,
        webhook_url: str = N8N_WEBHOOK_URL,
        roteiro_webhook_url: str = N8N_ROTEIRO_WEBHOOK_URL,
        dlq_webhook_url: str = N8N_DLQ_WEBHOOK_URL,
        timeout: float = 5.0,
    ) -> None:
        """Inicializa as URLs de webhooks configuradas e o tempo limite das conexões HTTP."""
        self.webhook_url = webhook_url
        self.roteiro_webhook_url = roteiro_webhook_url
        self.dlq_webhook_url = dlq_webhook_url
        self.timeout = timeout

    async def _enviar_webhook(
        self,
        url: str,
        payload: dict[str, Any],
        client: httpx.AsyncClient | None = None,
    ) -> bool:
        """Envia payload JSON via POST para um webhook do n8n com timeout defensivo."""
        if not url:
            logger.warning("URL de webhook n8n vazia; envio ignorado.")
            return False

        try:
            if client is not None:
                resp = await client.post(url, json=payload, timeout=self.timeout)
            else:
                async with httpx.AsyncClient(timeout=self.timeout) as async_client:
                    resp = await async_client.post(url, json=payload)

            if 200 <= resp.status_code < 300:
                logger.info(
                    "Webhook n8n [%s] aceitou a solicitação (status %s); entrega ao destinatário não confirmada.",
                    url,
                    resp.status_code,
                )
                return True

            logger.warning("Webhook n8n [%s] retornou status %s.", url, resp.status_code)
            return False
        except httpx.TimeoutException:
            logger.error("Timeout (%ss) ao conectar com webhook n8n: %s", self.timeout, url)
            return False
        except Exception as exc:
            logger.error("Falha ao enviar webhook n8n [%s]: %s", url, exc)
            return False

    async def disparar_webhook_ponto(
        self,
        ponto_payload: dict[str, Any],
        client: httpx.AsyncClient | None = None,
    ) -> bool:
        """Envia o payload de um ponto turístico cadastrado para a URL de produção do n8n."""
        return await self._enviar_webhook(self.webhook_url, ponto_payload, client=client)

    async def despachar_roteiro(
        self,
        dados_roteiro: dict[str, Any],
        client: httpx.AsyncClient | None = None,
    ) -> bool:
        """Encaminha o roteiro finalizado para automação multicanal no n8n (WhatsApp e E-mail)."""
        aceito = await self._enviar_webhook(self.roteiro_webhook_url, dados_roteiro, client=client)
        if not aceito:
            await self.notificar_falha_dlq(
                {
                    "origem": "despacho_roteiro",
                    "erro": "Webhook de despacho não confirmou aceite; entrega desconhecida.",
                    "roteiro_id": dados_roteiro.get("roteiro_id"),
                },
                client=client,
            )
        return aceito

    async def notificar_falha_dlq(
        self,
        detalhes_falha: dict[str, Any],
        client: httpx.AsyncClient | None = None,
    ) -> bool:
        """Envia telemetria de erro para a Dead Letter Queue (DLQ) no n8n para alerta no Telegram."""
        return await self._enviar_webhook(self.dlq_webhook_url, detalhes_falha, client=client)
