# Design Técnico — Guia do Turista Inteligente v2 (Microsserviço FastAPI e SPA React 19)

**Data:** 2026-10-27  
**Equipe:** Micael, Maria Clara, Carlos e Roger  
**Disciplina:** Automação Web em Python — Unidade II (Prof. Maykol Sampaio)  
**Atividade:** AT04 — Atividade Unidade 2 com FastAPI (Apresentação: 30 de outubro)

---

## 1. Visão Geral e Motivação

O projeto consiste na modernização arquitetural e desacoplamento do monólito Flask da Unidade 1 para uma arquitetura orientada a serviços de alta performance:
1. **Backend ASGI em FastAPI (`:8001`)**: Processamento assíncrono não-bloqueante com `asyncio.gather()` duplo, transmissão de conteúdo via Server-Sent Events (SSE), contratos tipados em Rust com Pydantic v2, proteção com Circuit Breakers, controle de concorrência com `asyncio.Lock()` e métricas OpenMetrics/Prometheus.
2. **Frontend SPA Reativo em React 19 + Vite (`:5173`)**: Interface ergonômica seguindo o Design System Semântico (tokens M3, WCAG 2.1 AA), mapa interativo Leaflet com roteamento e paradas de recarga, cálculo geodésico Haversine (>400 km), telemetria em tempo real e controle de sessão híbrida (Google OAuth + visitante temporário).

---

## 2. Matriz de Responsabilidades da Equipe

| Aluno | Papel | Módulos & Código | Responsabilidade na Apresentação |
|---|---|---|---|
| **Maria Clara** | Aluno 1 — Frontend Developer | `src/services/api.js`, `src/services/geolocation.js`, `src/components/MapaRota.jsx`, `src/App.jsx`, `src/index.css` | Demonstrar a SPA (`:5173`), integração Fetch/SSE, geolocalização com Haversine (>400 km), renderização de rotas e postos no Leaflet, design tokens e fluxo de sessão híbrida. |
| **Micael** | Aluno 2 — Backend Core Engineer | `app/main.py`, `app/routers/roteiros.py` (`/planejar`), `app/core/dependencies.py`, `app/core/circuit_breaker.py` | Demonstrar latência <1.000 ms, arquitetura ASGI/FastAPI, paralelismo `asyncio.gather()`, pool HTTP no lifespan, cancelamento `is_disconnected()`, `CircuitBreaker` e injeção de dependências. |
| **Carlos** | Aluno 3 — Data & Altimetry Engineer | `app/schemas/roteiros.py`, `app/services/altimetria_service.py`, `app/services/postos_service.py`, `app/services/custos_service.py` | Demonstrar validação defensiva Pydantic v2 (HTTP 422 para UF inválida), integração Open-Elevation, perfil de relevo/sanfona, penalização no consumo e calculadora de autonomia/rateio. |
| **Roger** | Aluno 4 — DevOps, QA & Streaming Lead | `/stream-guia` (SSE), `app/services/gemini_service.py`, `app/services/gpx_service.py`, `tests/test_roteiros.py`, `frontend/*.test.jsx` | Demonstrar streaming em tempo real SSE com Gemini, download GPX 1.1, lock de concorrência HTTP 409, métricas Prometheus e 100% de aprovação nos testes pytest e Vitest. |

---

## 3. Arquitetura e Engenharia de Software

### 3.1 Backend FastAPI (`completo/backend/`)
- **Porta:** 8001
- **Lifespan Context:** Inicializa `httpx.AsyncClient` compartilhado em `app.state.http_client` com timeout e limites de conexão, reutilizando sockets TCP/TLS (keep-alive) e fechando graciosamente no shutdown.
- **Middlewares:**
  - `CORSMiddleware` para origens `:5173` e `:3000`.
  - `ProcessTimeMiddleware`: Mede o tempo de processamento com `time.perf_counter()`, injeta o header `X-Process-Time` (ex: `842ms`) e propaga o `X-Request-ID`.
- **Roteadores Modulares:**
  - `/api/v1/auth`: Validação de Google JWT via `oauth2.googleapis.com/tokeninfo`, geração de sessão de visitante com TTL de 2 horas e encerramento seguro.
  - `/api/v1/roteiros`:
    - `POST /planejar`: Estágio 1 (`asyncio.gather` para geocodificar origem e destino) + Estágio 2 (`asyncio.gather` para clima Open-Meteo e percurso OSRM) + Estágio 3 (síntese rápida de guia). Protegido por `asyncio.Lock()` e `request.is_disconnected()`. BackgroundTask para persistência atômica.
    - `POST /mapa-rota`: Geometria OSRM, sugestão 01 (menor tempo) e sugestão 02 (mais econômica), cálculo de postos de recarga/combustível com base na autonomia nominal e margem de 18%.
    - `POST /stream-guia`: Server-Sent Events com `StreamingResponse` (`text/event-stream`), entregando chunks JSON progressivos (`{"chunk": "...", "done": false}` e finalizador `{"chunk": "", "done": true}`).
    - `POST /custos`: Calculadora dinâmica de despesas com combustível/energia, pedágios regionais e divisão por passageiro (1 a 8 pessoas).
    - `GET /exportar/gpx`: Geração e download de arquivo XML GPX 1.1 válido com waypoints e perfil altimétrico.
    - `GET /minhas-viagens`: Leitura isolada por `X-User-Id`.
    - `DELETE /{roteiro_id}`: Exclusão pontual com sincronização reativa.
    - `PATCH /{roteiro_id}/visitas`: Marcação de atrativos turísticos visitados.
  - `/api/v1/telemetria`: Métricas operacionais, contagem de roteiros, estado dos Circuit Breakers e endpoint `/metrics` formatado para Prometheus.
  - Probes `/healthz` e `/readyz` para governança e orquestração.
- **Camada de Serviços:**
  - `clima_service.py`: Open-Meteo forecast.
  - `rota_service.py`: OSRM routing assíncrono.
  - `altimetria_service.py`: Open-Elevation API com cálculo de ganho/perda e penalização percentual no consumo.
  - `postos_service.py`: Algoritmo de projeção de consumo ao longo da rota e marcação de postos de parada antes do limite de reserva.
  - `custos_service.py`: Regras financeiras para motores a combustão e elétricos (EV).
  - `gemini_service.py`: Integração com Google Gemini com calibração ultra-concisa (máximo 20 palavras de intro, 1 frase de 15 palavras por turno manhã/tarde/noite). Modo fallback automático inteligente caso a chave não esteja configurada.
  - `storage_service.py`: Armazenamento atômico em `static/data/viagens.json` com lock garantindo integridade em arquivo.
- **Contratos Pydantic v2:**
  - Validações estritas de tipos, limites numéricos (`ge`, `le`) e `@field_validator` normalizando siglas de UF brasileiras e cidades, gerando HTTP 422 padronizado em falhas.

### 3.2 Frontend SPA (`completo/frontend/`)
- **Porta:** 5173 (Vite + React 19)
- **Componentes:**
  - `Header.jsx`: Topbar com seletor Dark/Light, Google Sign-In e suporte a sessão híbrida (alternância para visitante com restauração em 1 clique "Voltar para [Nome]").
  - `RoteiroForm.jsx`: Formulário com validação de UF, botões de atalho por geolocalização e fórmula de Haversine (>400 km), alternador Combustão vs EV, duração (1 a 5 dias), estilos de viagem e botão idempotente com bloqueio de duplo clique.
  - `MapaRota.jsx`: Mapa Leaflet, traçado OSRM, marcadores de postos/eletropostos estratégicos, abas de rotas alternativas, sanfona de relevo topográfico, painel de custos e rateio entre passageiros.
  - `RoteiroResult.jsx`: Banner meteorológico com dados do Open-Meteo, leitor de streaming SSE para o guia, catálogo de pontos turísticos com marcação de visita (PATCH).
  - `TelemetriaCard.jsx`: Exibição de latência da API (`X-Process-Time`), tempo total cliente, Correlation-ID e status dos 4 provedores.
  - `HistoricoViagens.jsx`: Lista lateral de viagens com exclusão pontual instantânea.
  - `BotoesControleViagem.jsx`: Atalhos para Google Maps, WhatsApp e download de GPX 1.1.
  - `Toast.jsx` e `ErrorBoundary.jsx`: Tratamento resiliente de falhas de renderização e rede.
- **Design System (`index.css`):**
  - Variáveis CSS nativas, Material Design 3 tokens, contraste WCAG 2.1 AA, layouts responsivos CSS Grid/Flexbox sem inchaço de dependências.

---

## 4. Abordagens Consideradas

1. **Abordagem 1 (Escolhida): Monorepo Full-Stack Integrado com Roteiro de Defesa**
   - Criação da árvore de pastas idêntica à do gabarito oficial (`backend/` e `frontend/`).
   - Implementação de 100% dos requisitos dos 4 alunos.
   - Inclusão de um roteiro de apresentação passo a passo para cada integrante da equipe (Micael, Maria Clara, Carlos e Roger).
2. **Abordagem 2 (Descartada): Desenvolvimento Isolado de Backend**
   - Apenas o backend seria feito inicialmente. Descartada pois deixaria o Aluno 1 sem o código da SPA para apresentar e testar no prazo de 30 de outubro.

---

## 5. Estrutura de Arquivos do Projeto

```
/home/usermicael/Projetos/guia-turista-inteligente-v2/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── dependencies.py
│   │   │   ├── logging_config.py
│   │   │   ├── catalogo.py
│   │   │   ├── cache.py
│   │   │   └── circuit_breaker.py
│   │   ├── routers/
│   │   │   ├── auth.py
│   │   │   ├── roteiros.py
│   │   │   └── telemetria.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   └── roteiros.py
│   │   ├── services/
│   │   │   ├── altimetria_service.py
│   │   │   ├── clima_service.py
│   │   │   ├── custos_service.py
│   │   │   ├── gemini_service.py
│   │   │   ├── gpx_service.py
│   │   │   ├── postos_service.py
│   │   │   ├── rota_service.py
│   │   │   └── storage_service.py
│   │   └── main.py
│   ├── static/data/viagens.json
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_roteiros.py
│   │   └── test_settings.py
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
├── frontend/
│   ├── public/
│   │   ├── favicon.svg
│   │   ├── icons.svg
│   │   └── manifest.webmanifest
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   │   ├── Header.jsx
│   │   │   ├── RoteiroForm.jsx
│   │   │   ├── MapaRota.jsx
│   │   │   ├── RoteiroResult.jsx
│   │   │   ├── TelemetriaCard.jsx
│   │   │   ├── HistoricoViagens.jsx
│   │   │   ├── BotoesControleViagem.jsx
│   │   │   ├── ErrorBoundary.jsx
│   │   │   ├── Toast.jsx
│   │   │   └── Footer.jsx
│   │   ├── hooks/
│   │   │   ├── useAuth.js
│   │   │   ├── useTheme.js
│   │   │   ├── useToasts.js
│   │   │   ├── useNetworkStatus.js
│   │   │   ├── useSessionTimer.js
│   │   │   └── useViagem.js
│   │   ├── services/
│   │   │   ├── api.js
│   │   │   ├── geolocation.js
│   │   │   └── visitanteStorage.js
│   │   ├── types/schemas.js
│   │   ├── App.jsx
│   │   ├── index.css
│   │   ├── config.js
│   │   ├── setupTests.js
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docs/
│   ├── apresentacao/
│   │   ├── 01_aluno_maria_clara_frontend.md
│   │   ├── 02_aluno_micael_backend_core.md
│   │   ├── 03_aluno_carlos_data_altimetria.md
│   │   └── 04_aluno_roger_devops_streaming.md
│   └── ARQUITETURA.md
└── README.md
```

---

## 6. Decisões de Engenharia e Resoluções Técnicas (Builder Review)

Todas as questões técnicas levantadas na revisão independente foram resolvidas conforme o padrão do projeto e o gabarito oficial:

1. **Origem dos postos de recarga/combustível (`postos_service.py`):**
   - **Decisão:** Projeção geométrica determinística ao longo das coordenadas da polyline do OSRM. As paradas são calculadas quando o veículo consome 82% da autonomia nominal (mantendo a margem de segurança de ~18% exigida pelo professor), associadas a marcas/redes reais do catálogo (`app/core/catalogo.py`). Isso garante execução em <10 ms, estabilidade nos testes automatizados e preservação absoluta do SLA de 1.000 ms.
2. **Ciclo de vida e orquestração (`/planejar` e `/stream-guia`):**
   - **Decisão:** O `POST /planejar` executa em paralelo a geocodificação, clima e rota rodoviária OSRM com `asyncio.gather()`, gerando um resumo inicial rápido do roteiro em <800 ms e persistindo o registro em `viagens.json` em segundo plano (`BackgroundTasks`). Em seguida, a SPA consome o endpoint dedicado `POST /stream-guia` via Server-Sent Events (SSE) para receber o streaming fluido da IA parágrafo por parágrafo, conforme os exemplos do professor.
3. **Controle de concorrência e Lock HTTP 409 (`roteiros.py`):**
   - **Decisão:** Conforme o gabarito oficial do professor (Seção 4.3 da especificação), o lock utiliza a chave:
     `chave_requisicao = f"{user_id_ativo}:{origem_cidade}_{origem_uf}->{destino_cidade}_{destino_uf}".lower().strip()`
     registrada em um `set` global com `asyncio.Lock()` e liberada no bloco `finally`. Requisições concorrentes idênticas do mesmo usuário recebem imediatamente `HTTP 409 Conflict`.
4. **Regra de negócio Haversine (>400 km) (`geolocation.js` e `RoteiroForm.jsx`):**
   - **Decisão:** O cálculo geodésico de Haversine a partir do GPS do navegador filtra e sugere os 4 destinos turísticos mais próximos em distância rodoviária viável (>400 km de raio de viagem rodoviária), preenchendo o formulário com um clique e alertando visualmente quando o roteiro configura uma viagem longa que exige paradas de recarga.
5. **Persistência de Sessão de Visitante (TTL 2 horas):**
   - **Decisão:** Ao selecionar "Continuar como Visitante", a rota `/api/v1/auth/visitante` gera um identificador `guest_XXXX` com validade de 2 horas. O frontend armazena no `localStorage` via `visitanteStorage.js` preservando a conta Google salva em `guia_turista_saved_google_user`. As viagens geradas pelo visitante são persistidas em `viagens.json` identificadas pelo `guest_XXXX`, e o temporizador regressivo na interface exibe o tempo restante.
6. **Cálculo de Pedágios Regionais (`custos_service.py`):**
   - **Decisão:** Mapeamento de praças e tarifas regionais parametrizadas por estado e concessionária federal/estadual em `app/core/catalogo.py` combinadas com o cálculo de distância do percurso OSRM, fornecendo estimativa realista com divisão exata por passageiro (1 a 8 cotas).

---

## 7. Plano de Verificação e Testes

- **Backend:**
  - Execução de `pytest tests/ -v`:
    - Teste de concorrência com `asyncio.gather()`.
    - Teste de validação Pydantic com erro HTTP 422 para UF inválida.
    - Teste de bloqueio por idempotência HTTP 409.
    - Teste do streaming SSE `/stream-guia`.
    - Teste de métricas Prometheus `/metrics` e probes `/healthz`, `/readyz`.
    - Teste de integridade de configurações em `test_settings.py`.
- **Frontend:**
  - Execução de `npm test` (Vitest):
    - Teste de renderização do formulário e cálculo de Haversine.
    - Teste do leitor de streaming SSE.
    - Teste de sessão híbrida e tema.
  - Verificação estática de lint (`npm run lint`).
- **Verificação E2E:**
  - Subida do backend em `:8001` e frontend em `:5173`.
  - Execução do fluxo completo de planejamento de viagem entre cidades reais (ex: Teresina -> Parnaíba).
