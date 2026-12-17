# Guia do Turista Inteligente v2 🚀
### Microsserviço FastAPI ASGI, Arquitetura Orientada a Eventos (EDA) & SPA React 19 + Vite

Projeto prático desenvolvido para a disciplina de **Automação Web em Python (Unidades II e III)** do **Prof. Maykol Sampaio**.

---

## 👥 Equipe e Divisão de Papéis

| Integrante | Papel | Módulos Principais |
|---|---|---|
| **Maria Clara** | Frontend Developer | SPA React 19, Leaflet (pop-ups ANP por clique), Chat multilíngue (`Accept-Language`), despacho multicanal e Design System M3 |
| **Micael** | Backend Core & EDA Engineer | `main.py`, router `/suporte` (DLQ + ChatOps), `BackgroundTasks`, concorrência com `asyncio.gather()` e workflows `n8n/` |
| **Carlos** | Data, ANP & Altimetry Engineer | Consulta à API oficial de revendedores da ANP (`postos_service.py`), Pydantic v2 (`@field_validator`), Open-Elevation, Gemini multilíngue e custos |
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

Mais detalhes de importação e testes em [`n8n/README.md`](n8n/README.md) e coleta das 8 evidências em [`docs/evidencias/README.md`](docs/evidencias/README.md).

---

## ⚙️ Variáveis de Ambiente

Principais variáveis configuradas via `backend/.env` (gerenciadas em `backend/app/core/config.py`):

| Variável | Descrição | Valor Padrão / Exemplo |
|---|---|---|
| `PORT` / `HOST` | Porta e host do servidor ASGI | `8001` / `0.0.0.0` |
| `SECRET_KEY` | Chave de sessão JWT/visitante | `openssl rand -hex 48` |
| `GOOGLE_CLIENT_ID` | Client ID OAuth Google usado pelo backend para validar o token | Mesmo valor público de `VITE_GOOGLE_CLIENT_ID`; configure explicitamente |
| `GEMINI_API_KEY` | Chave da API Google Gemini | Opcional; sem chave ou em erro, a resposta local é marcada como contingência |
| `GEMINI_MODEL` | Modelo Gemini utilizado para guias e chat | `gemini-1.5-flash` |
| `ANP_API_BASE_URL` | API pública de revendedores de combustíveis da ANP | `https://revendedoresapi.anp.gov.br/v1` |
| `N8N_WEBHOOK_URL` | Webhook de produção para novos pontos turísticos | `https://.../webhook/turismo-novo-ponto` |
| `N8N_WEBHOOK_TEST_URL` | Webhook de depuração do n8n | `https://.../webhook-test/turismo-novo-ponto` |
| `N8N_DLQ_WEBHOOK_URL` | Webhook n8n da Dead Letter Queue | `https://.../webhook/turismo-dlq` |
| `N8N_DESPACHAR_WEBHOOK_URL` | Webhook n8n de despacho multicanal (E-mail/WhatsApp) | `https://.../webhook/turismo-despachar-roteiro` |
| `SUPPORT_API_KEY` | Chave compartilhada no header `X-Support-Key` para ChatOps | `openssl rand -hex 32` |
| `CORS_ORIGINS` | Origens permitidas para o frontend | `["http://localhost:5173", ...]` |

---

## ⚡ Como Executar a Aplicação Completa

O backend usa PostgreSQL 16 na porta local 55432. Na primeira instalação, copie `backend/.env.example` para `backend/.env` e `frontend/.env.example` para `frontend/.env`. Preserve arquivos já configurados. Gere a senha com `openssl rand -hex 24`, preencha `POSTGRES_PASSWORD` e substitua `SENHA` em `DATABASE_URL` pelo mesmo valor. Gere valores independentes para `SECRET_KEY` e `SUPPORT_API_KEY` e descomente essas variáveis. Use a mesma chave de suporte no ambiente do n8n.

O login Google usa o Google Identity Services no frontend e a validação do ID token no backend; não há login simulado. Configure explicitamente o mesmo Client ID Web em `VITE_GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_ID`, autorize as origens reais no Google Cloud e teste com uma conta. Sem Client ID, a interface informa que o login está indisponível. O acesso de visitante dispensa conta Google. A configuração hospedada e o login com conta real ainda precisam de validação; registre a evidência indicada em `docs/evidencias/README.md`.

O chat e o guia indicam no diagnóstico e na interface se a resposta veio do Gemini ou do gerador local de contingência. A configuração de uma chave no servidor, por si só, não prova que o Gemini está respondendo.

Para o workflow WhatsApp do n8n, configure `WHATSAPP_API_URL` com o endpoint de um provedor contratado e credenciais/autorização próprias. Sem a variável, o workflow falha explicitamente em vez de chamar um endereço fictício. Configure também a credencial Gmail/SMTP no n8n para e-mail. O endpoint da aplicação retorna apenas `202 Accepted`: isso não confirma a entrega ao destinatário.

Abra dois terminais na raiz do projeto.

### Terminal 1 — Backend FastAPI (`:8001`)
```bash
cd backend
uv sync
docker compose up -d --wait db
source .venv/bin/activate
python -m alembic upgrade head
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
npm ci
npm run dev
```
- **Aplicação Web:** [http://localhost:5173](http://localhost:5173)

---

## Demonstração no Swagger

1. Abra `/docs` e execute `POST /api/v1/auth/visitante`. Copie o campo `token` e cole em **Authorize**.
2. Execute `POST /api/v1/roteiros/planejar`. Consulte `GET /api/v1/roteiros/minhas-viagens` e anote o identificador. A tabela `roteiros` guarda o proprietário em `usuario_id` e o conteúdo completo em `dados`.
3. Crie outro visitante e troque o token em **Authorize**. A lista será independente. Excluir o roteiro anterior retorna 404.
4. Execute `POST /api/v1/auth/logout` e consulte a lista com o token revogado. O resultado esperado é 401.

Os tokens duram duas horas para visitantes e 24 horas para contas Google. Um novo login Google substitui a sessão anterior da conta. A interface guarda a sessão na aba atual. Para retornar ao histórico em outra sessão, planeje a viagem autenticado com Google.

### Migração opcional da versão local anterior

Execute `python migrar_legado.py` dentro de `backend` somente após o Alembic e antes do primeiro uso de um PostgreSQL vazio. O script lê `guia_turista.db` e `static/data/viagens.json` sem alterá-los. Históricos antigos sem identidade comprovada ficam em contas isoladas com prefixo `legado_`. A API não consulta os arquivos antigos.

## 🧪 Como Executar a Suíte de Testes Automatizados

```bash
# 1. Testes do Backend:
cd backend
.venv/bin/python -m pytest -q
# Usar PostgreSQL com reversão das transações de teste
TESTAR_POSTGRES=1 .venv/bin/python -m pytest -q

# 2. Testes do Frontend:
cd ../frontend
npm test
```

---

## ✨ Funcionalidades Principais

1. **Orquestração Concorrente ASGI:** Duplo `asyncio.gather()` para geocodificação e consulta de clima/rota em paralelo.
2. **Consulta de Revendedores ANP:** Consulta à API pública oficial pelas UFs de origem e destino, filtra revendedores georreferenciados próximos ao trajeto e exibe até 20 pontos distribuídos pela rota. Exibe apenas dados cadastrais publicados pela ANP (CNPJ, razão social, endereço, distribuidora, produtos e coordenadas quando disponíveis). A ANP não fornece avaliação de usuários nem cadastro de eletropostos; paradas sugeridas pela autonomia podem não ser estabelecimentos confirmados.
3. **Chat IA Multilíngue & Streaming (SSE):** Suporte a `Accept-Language` em `/planejar`, `/stream-guia` e `/chat` (com `ritmo_viagem`, `acompanhantes` e `gastronomia`).
4. **Solicitação de Despacho Multicanal:** `POST /api/v1/roteiros/despachar` enfileira a solicitação via `BackgroundTasks` + n8n e retorna `202 Accepted`; a API não confirma entrega de E-mail ou WhatsApp.
5. **Observabilidade, DLQ & ChatOps Telegram:** `POST /api/v1/suporte/dlq` (202 + `trace_id`) e comandos `/status`, `/uptime`, `/telemetria` e `/testardlq` protegidos por `X-Support-Key`.
6. **Altimetria, Custos & Exportação GPX 1.1:** Perfil topográfico Open-Elevation, rateio para até 8 passageiros e download XML GPX.

---

## 📸 Evidências Visuais (`docs/evidencias/`)

- `evidencia-01-n8n-workflows-ativos.png`: *(pendente — captura autenticada no canvas do n8n Cloud com os 4 workflows ativos)*
- `evidencia-02-telegram-alerta-dlq.png`: *(pendente — captura do alerta de incidente DLQ no canal privado do Telegram)*
- `evidencia-03-telegram-chatops-status.png`: *(pendente — captura do comando `/status` ou `/uptime` no bot ChatOps do Telegram)*
- `evidencia-04-mapa-postos-anp-clique.png`: *(pendente — captura de dados consultados na API oficial; somente campos realmente fornecidos pela ANP)*
- `evidencia-05-chat-gemini-multilingue.png`: *(pendente — captura da resposta com diagnóstico indicando `provedor: gemini`; resposta local de contingência não comprova integração)*
- `evidencia-06-despacho-multicanal-entrega.png`: *(pendente — captura da caixa de entrada do e-mail ou tela do WhatsApp com roteiro entregue)*
- [`evidencia-07-terminal-fastapi-backgroundtasks.png`](docs/evidencias/evidencia-07-terminal-fastapi-backgroundtasks.png): Logs do servidor FastAPI ASGI registrando requisições e despacho não-bloqueante (`202 Accepted`).
- `08-login-google-conta-real.png`: *(pendente — login concluído no ambiente hospedado com conta Google autorizada; ocultar dados pessoais)*
