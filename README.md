# Guia do Turista Inteligente v2 🚀
### Microsserviço FastAPI ASGI, Arquitetura Orientada a Eventos (EDA) & SPA React 19 + Vite

Projeto prático desenvolvido para a disciplina de **Automação Web em Python (Unidades II e III)** do **Prof. Maykol Sampaio**.

---

## 👥 Equipe e Divisão de Papéis

| Integrante | Papel | Módulos Principais |
|---|---|---|
| **Maria Clara** | Frontend Developer | SPA React 19, Leaflet (pop-ups ANP por clique), Chat multilíngue (`Accept-Language`), despacho multicanal e Design System M3 |
| **Micael** | Backend Core & EDA Engineer | `main.py`, router `/suporte` (DLQ + ChatOps), `BackgroundTasks`, concorrência com `asyncio.gather()` e workflows `n8n/` |
| **Carlos** | Data, ANP & Altimetry Engineer | Ranqueamento regulatório ANP (`postos_service.py`), Pydantic v2 (`@field_validator`), Open-Elevation, Gemini multilíngue e custos |
| **Roger** | DevOps, QA & Observabilidade | Suítes de testes (`pytest` + `vitest`), streaming SSE, GPX 1.1, lock HTTP 409, métricas Prometheus e [`docs/evidencias/README.md`](docs/evidencias/README.md) |

Guias detalhados de apresentação estão em [`docs/apresentacao/`](docs/apresentacao/).

---

## 🏛️ Arquitetura Orientada a Eventos (EDA) e Workflows n8n

O backend FastAPI adota processamento assíncrono em segundo plano via `BackgroundTasks` para desacoplar a resposta HTTP (baixa latência) do despacho de eventos para o orquestrador **n8n**:

```text
[ SPA React 19 ] ──▶ [ FastAPI ASGI (:8001) ] ──(BackgroundTasks)──▶ [ n8n Cloud ]
                             │                                           ├── workflow_turismo_inteligente.json
                             │                                           ├── workflow_dlq.json ──────────────▶ Telegram (Alertas)
                             │                                           ├── workflow_despachar_roteiro.json ▶ E-mail / WhatsApp
                             └◀──(X-Support-Key)───────────────────────────────── workflow_chatops_telegram.json ◀ Telegram (/status, /uptime, /telemetria, /testardlq)
```

### Workflows n8n (`n8n/`)
- [`n8n/workflow_turismo_inteligente.json`](n8n/workflow_turismo_inteligente.json): Webhook `/webhook/turismo-novo-ponto` → normalização de coordenadas → Open-Meteo → decisão climática (`>= 32°C` ou chuva) → Gemini AI.
- [`n8n/workflow_dlq.json`](n8n/workflow_dlq.json): Webhook `/webhook/turismo-dlq` → formatação Markdown com `trace_id` → alerta imediato no Telegram da equipe técnica.
- [`n8n/workflow_chatops_telegram.json`](n8n/workflow_chatops_telegram.json): Gatilho Telegram → validação de chat/comando → chamadas autenticadas (`X-Support-Key`) para `/api/v1/suporte/{status,uptime,telemetria,testardlq}` → resposta no Telegram.
- [`n8n/workflow_despachar_roteiro.json`](n8n/workflow_despachar_roteiro.json): Webhook `/webhook/turismo-despachar-roteiro` → formatação transacional → roteamento por canal (`email` ou `whatsapp`).

Mais detalhes de importação e testes em [`n8n/README.md`](n8n/README.md) e coleta das 7 evidências em [`docs/evidencias/README.md`](docs/evidencias/README.md).

---

## ⚙️ Variáveis de Ambiente

Principais variáveis configuradas via `backend/.env` (gerenciadas em `backend/app/core/config.py`):

| Variável | Descrição | Valor Padrão / Exemplo |
|---|---|---|
| `PORT` / `HOST` | Porta e host do servidor ASGI | `8001` / `0.0.0.0` |
| `SECRET_KEY` | Chave de sessão JWT/visitante | `guia-turista-secret-key-2026-production` |
| `GOOGLE_CLIENT_ID` | Client ID OAuth Google | `mock-google-client-id.apps.googleusercontent.com` |
| `GEMINI_API_KEY` | Chave da API Google Gemini (opcional; há fallback determinístico) | `""` |
| `GEMINI_MODEL` | Modelo Gemini utilizado para guias e chat | `gemini-1.5-flash` |
| `N8N_WEBHOOK_URL` | Webhook de produção para novos pontos turísticos | `https://.../webhook/turismo-novo-ponto` |
| `N8N_WEBHOOK_TEST_URL` | Webhook de depuração do n8n | `https://.../webhook-test/turismo-novo-ponto` |
| `N8N_DLQ_WEBHOOK_URL` | Webhook n8n da Dead Letter Queue | `https://.../webhook/turismo-dlq` |
| `N8N_DESPACHAR_WEBHOOK_URL` | Webhook n8n de despacho multicanal (E-mail/WhatsApp) | `https://.../webhook/turismo-despachar-roteiro` |
| `SUPPORT_API_KEY` | Chave compartilhada no header `X-Support-Key` para ChatOps | `guia-turista-support-key-2026` |
| `CORS_ORIGINS` | Origens permitidas para o frontend | `["http://localhost:5173", ...]` |

---

## ⚡ Como Executar a Aplicação Completa

Abra dois terminais na raiz do projeto:

### Terminal 1 — Backend FastAPI (`:8001`)
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8001
```
- **API REST Online:** [http://localhost:8001](http://localhost:8001)
- **Documentação Swagger UI:** [http://localhost:8001/docs](http://localhost:8001/docs)
- **Documentação ReDoc:** [http://localhost:8001/redoc](http://localhost:8001/redoc)
- **Probes de Saúde:** [http://localhost:8001/healthz](http://localhost:8001/healthz) e [http://localhost:8001/readyz](http://localhost:8001/readyz)
- **Métricas Prometheus:** [http://localhost:8001/metrics](http://localhost:8001/metrics)

### Terminal 2 — Frontend SPA React 19 (`:5173`)
```bash
cd frontend
npm run dev
```
- **Aplicação Web:** [http://localhost:5173](http://localhost:5173)

---

## 🧪 Como Executar a Suíte de Testes Automatizados

Ambas as suítes contam com 100% de aprovação:

```bash
# 1. Testes do Backend (42 testes):
cd backend
PYTHONPATH=. .venv/bin/pytest tests/ -v

# 2. Testes do Frontend (9 testes):
cd ../frontend
npm test
```

---

## ✨ Funcionalidades Principais

1. **Orquestração Concorrente ASGI:** Duplo `asyncio.gather()` para geocodificação e consulta de clima/rota em paralelo.
2. **Ranqueamento Regulatório ANP:** Postos e eletropostos na rota (ex.: BR-343 em Piripiri) com `cnpj`, `razao_social`, `avaliacao`, `tempo_autorizacao_anp`, `combustiveis` e `rank_regulatorio`, exibidos em pop-ups por clique no Leaflet.
3. **Chat IA Multilíngue & Streaming (SSE):** Suporte a `Accept-Language` em `/planejar`, `/stream-guia` e `/chat` (com `ritmo_viagem`, `acompanhantes` e `gastronomia`).
4. **Despacho Multicanal Assíncrono:** `POST /api/v1/roteiros/despachar` (E-mail e WhatsApp) orquestrado via `BackgroundTasks` + n8n.
5. **Observabilidade, DLQ & ChatOps Telegram:** `POST /api/v1/suporte/dlq` (202 + `trace_id`) e comandos `/status`, `/uptime`, `/telemetria` e `/testardlq` protegidos por `X-Support-Key`.
6. **Altimetria, Custos & Exportação GPX 1.1:** Perfil topográfico Open-Elevation, rateio para até 8 passageiros e download XML GPX.

---

## 📸 Evidências Visuais (`docs/evidencias/`)

- `evidencia-01-n8n-workflows-ativos.png`: *(pendente — captura autenticada no canvas do n8n Cloud com os 4 workflows ativos)*
- `evidencia-02-telegram-alerta-dlq.png`: *(pendente — captura do alerta de incidente DLQ no canal privado do Telegram)*
- `evidencia-03-telegram-chatops-status.png`: *(pendente — captura do comando `/status` ou `/uptime` no bot ChatOps do Telegram)*
- [`evidencia-04-mapa-postos-anp-clique.png`](docs/evidencias/evidencia-04-mapa-postos-anp-clique.png): Pop-up consolidado de parada ANP acionado por clique no marcador do mapa Leaflet.
- [`evidencia-05-chat-gemini-multilingue.png`](docs/evidencias/evidencia-05-chat-gemini-multilingue.png): Chat interativo multilíngue com Google Gemini (`en-US`) preservando toponímia brasileira.
- `evidencia-06-despacho-multicanal-entrega.png`: *(pendente — captura da caixa de entrada do e-mail ou tela do WhatsApp com roteiro entregue)*
- [`evidencia-07-terminal-fastapi-backgroundtasks.png`](docs/evidencias/evidencia-07-terminal-fastapi-backgroundtasks.png): Logs do servidor FastAPI ASGI registrando requisições e despacho não-bloqueante (`202 Accepted`).
