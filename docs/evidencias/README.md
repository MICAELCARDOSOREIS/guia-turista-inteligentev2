# Evidências de Entrega — Arquitetura EDA & Observabilidade (Unidade III)

Este documento lista e orienta a coleta das **7 evidências obrigatórias** para comprovação do funcionamento ponta a ponta do **Guia do Turista Inteligente v2** (FastAPI ASGI + n8n + Telegram ChatOps/DLQ + React 19/Leaflet + Gemini AI).

Salve as capturas de tela e logs nesta pasta (`docs/evidencias/`) seguindo a nomenclatura sugerida abaixo.

---

## Checklist das 7 Evidências

| # | Evidência | Arquivo Sugerido | Como Coletar / Validar |
|---|---|---|---|
| 1 | **Workflows ativos no n8n** | `01-workflows-ativos-n8n.png` | Acesse o painel do n8n, importe os 4 arquivos de `n8n/` (`workflow_turismo_inteligente.json`, `workflow_dlq.json`, `workflow_chatops_telegram.json`, `workflow_despachar_roteiro.json`), ative todos (**Active = ON**) e capture a listagem com os toggles verdes. |
| 2 | **Alerta DLQ no Telegram** | `02-alerta-dlq-telegram.png` | Dispare um evento para `POST /api/v1/suporte/dlq` (ou clique em "Reportar Falha" / use `/testardlq`). Capture a mensagem formatada em Markdown recebida no chat técnico do Telegram contendo `trace_id`, `origem`, `endpoint` e `erro`. |
| 3 | **Resposta ChatOps no Telegram** | `03-chatops-telegram.png` | Envie no bot do Telegram os comandos `/status`, `/uptime`, `/telemetria` e `/testardlq`. Capture a resposta devolvida pelo workflow `workflow_chatops_telegram.json` após autenticar no FastAPI com `X-Support-Key`. |
| 4 | **Pop-up de Posto ANP no Mapa** | `04-popup-posto-anp.png` | No frontend (`http://localhost:5173`), planeje uma rota passando pela BR-343 (ex.: Teresina → Parnaíba). Clique em um marcador de posto em Piripiri e capture o pop-up exibindo `razao_social`, `cnpj`, `avaliacao`, `tempo_autorizacao_anp` e `combustiveis` (ativado apenas por clique, sem tooltip no hover). |
| 5 | **Diálogo Multilíngue no Chat Gemini** | `05-chat-multilingue-gemini.png` | Selecione outro idioma no frontend (ou envie header `Accept-Language: en` / `es`), informe `ritmo_viagem`, `acompanhantes` e `gastronomia` no componente `ChatRoteiro` e capture a resposta da IA no idioma escolhido preservando nomes de atrativos locais. |
| 6 | **Roteiro Entregue por E-mail / WhatsApp** | `06-despacho-email-whatsapp.png` | Use os botões de despacho em `BotoesControleViagem` (E-mail ou WhatsApp), dispare `POST /api/v1/roteiros/despachar` e capture a notificação entregue no canal de destino + a execução concluída em `workflow_despachar_roteiro.json`. |
| 7 | **Logs FastAPI de BackgroundTasks** | `07-logs-fastapi-backgroundtasks.png` | Capture a saída do terminal do `uvicorn` mostrando a execução assíncrona sem bloqueio de `BackgroundTasks` (`despachar_evento_dlq_n8n`, `despachar_roteiro_n8n_background`, `salvar_nova_viagem`) junto com `X-Process-Time` e `trace_id`. |

---

## Comandos Rápidos para Gerar as Evidências via API

```bash
# Evidência 2: Simular incidente na DLQ
curl -X POST "http://localhost:8001/api/v1/suporte/dlq" \
  -H "Content-Type: application/json" \
  -d '{
    "origem": "frontend_spa",
    "endpoint": "/api/v1/roteiros/planejar",
    "erro": "Timeout simulado para validação da DLQ",
    "payload_resumo": {"origem": "Teresina", "destino": "Parnaíba"},
    "idioma": "pt-BR"
  }'

# Evidência 3: Validar endpoints ChatOps protegidos por X-Support-Key
curl -H "X-Support-Key: guia-turista-support-key-2026" \
  "http://localhost:8001/api/v1/suporte/status"

curl -X POST -H "X-Support-Key: guia-turista-support-key-2026" \
  "http://localhost:8001/api/v1/suporte/testardlq"

# Evidência 5: Chat multilíngue com preferências
curl -X POST "http://localhost:8001/api/v1/roteiros/chat" \
  -H "Content-Type: application/json" \
  -H "Accept-Language: en-US,en;q=0.9" \
  -d '{
    "destino": "Piripiri - PI",
    "mensagem": "What should we visit in the morning?",
    "ritmo_viagem": "Calmo",
    "acompanhantes": "Família",
    "gastronomia": ["Carne de sol", "Maria Isabel"]
  }'

# Evidência 6: Despacho multicanal (email ou whatsapp)
curl -X POST "http://localhost:8001/api/v1/roteiros/despachar" \
  -H "Content-Type: application/json" \
  -d '{
    "roteiro_id": "rot_demo_01",
    "canal": "email",
    "destinatario": "viajante@exemplo.com",
    "destino": "Parnaíba - PI",
    "guia_texto": "Dia 1: Delta do Parnaíba e Praia de Atalaia.",
    "idioma": "pt-BR"
  }'
```
