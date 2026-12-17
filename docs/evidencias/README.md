# Evidências de Entrega — Arquitetura EDA & Observabilidade (Unidade III)

Este documento lista e orienta a coleta das **8 evidências de validação** do **Guia do Turista Inteligente v2** (FastAPI ASGI + n8n + Telegram ChatOps/DLQ + React 19/Leaflet + Gemini AI). Código e workflows no repositório, sozinhos, não comprovam configuração ou execução em produção.

Salve as capturas de tela e logs nesta pasta (`docs/evidencias/`) seguindo a nomenclatura sugerida abaixo.

---

## Checklist das 8 Evidências

| # | Evidência | Arquivo Sugerido | Como Coletar / Validar |
|---|---|---|---|
| 1 | **Workflows ativos no n8n** | `01-workflows-ativos-n8n.png` | Acesse o painel do n8n, importe os 4 arquivos de `n8n/` (`workflow_turismo_inteligente.json`, `workflow_dlq.json`, `workflow_chatops_telegram.json`, `workflow_despachar_roteiro.json`), ative todos (**Active = ON**) e capture a listagem com os toggles verdes. |
| 2 | **Alerta DLQ no Telegram** | `02-alerta-dlq-telegram.png` | Dispare um evento para `POST /api/v1/suporte/dlq` (ou clique em "Reportar Falha" / use `/testardlq`). Capture a mensagem formatada em Markdown recebida no chat técnico do Telegram contendo `trace_id`, `origem`, `endpoint` e `erro`. |
| 3 | **Resposta ChatOps no Telegram** | `03-chatops-telegram.png` | Envie no bot do Telegram os comandos `/status`, `/uptime`, `/telemetria` e `/testardlq`. Capture a resposta devolvida pelo workflow `workflow_chatops_telegram.json` após autenticar no FastAPI com `X-Support-Key`. |
| 4 | **Consulta de Revendedores ANP** | `04-popup-posto-anp.png` | Planeje uma rota com município de origem/destino coberto pela API oficial e clique em um marcador que tenha coordenadas oficiais. Capture CNPJ, razão social, endereço, produtos e a identificação da fonte ANP. A API não fornece avaliação de usuários, tempo de autorização ou dados de eletropostos; paradas estimadas não comprovam a existência de estabelecimento. |
| 5 | **Origem da resposta do chat** | `05-chat-multilingue-gemini.png` | Configure `GEMINI_API_KEY`, faça uma consulta e capture a resposta junto do indicador `Gemini · modelo`. Se aparecer `Resposta local de contingência`, o Gemini não respondeu. Repetir teste em produção para comprovar a chave hospedada. |
| 6 | **Entrega por E-mail / WhatsApp** | `06-despacho-email-whatsapp.png` | A API retorna `202 Accepted` e informa que a entrega não está confirmada. Só registre a evidência após verificar mensagem na caixa de entrada/conversa e execução bem-sucedida no provedor; o aceite do webhook n8n sozinho não comprova entrega. |
| 7 | **Logs FastAPI de BackgroundTasks** | `07-logs-fastapi-backgroundtasks.png` | Capture a saída do terminal do `uvicorn` mostrando a execução assíncrona sem bloqueio de `BackgroundTasks` (`despachar_evento_dlq_n8n`, `despachar_roteiro_n8n_background`, `salvar_nova_viagem`) junto com `X-Process-Time` e `trace_id`. |
| 8 | **Login Google com conta real** | `08-login-google-conta-real.png` | Configure o mesmo Client ID Web em `VITE_GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_ID`, autorize a origem real no Google Cloud e conclua o fluxo no ambiente hospedado com uma conta autorizada. Capture o resultado sem expor endereço de e-mail, token ou outros dados pessoais. O botão de visitante não comprova OAuth. |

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
curl -H "X-Support-Key: ${SUPPORT_API_KEY}" \
  "http://localhost:8001/api/v1/suporte/status"

curl -X POST -H "X-Support-Key: ${SUPPORT_API_KEY}" \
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

# Evidência 6: solicitar despacho (202 não comprova entrega)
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
