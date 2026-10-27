# Guia do Turista Inteligente v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir o ecossistema completo do Guia do Turista Inteligente v2 desacoplado (Backend FastAPI ASGI na porta 8001 e Frontend SPA React 19 na porta 5173), com 100% dos requisitos do Prof. Maykol Sampaio implementados e testados, além dos roteiros de apresentação individuais para Maria Clara, Micael, Carlos e Roger.

**Architecture:** Arquitetura orientada a serviços com backend assíncrono em FastAPI integrando Open-Meteo, OSRM, Open-Elevation e Gemini AI sobre pool de conexões compartilhado `httpx.AsyncClient` e duplo `asyncio.gather()`, acompanhado de frontend SPA em React 19 + Vite com Leaflet, cálculo de Haversine, telemetria em tempo real, streaming SSE e sessão híbrida.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic v2, Uvicorn, httpx, google-genai, pytest, React 19, Vite, Leaflet, Vitest, Material Design 3 Tokens.

**Spec:** `docs/superpowers/specs/2026-10-27-guia-turista-inteligente-v2-design.md`

## Global Constraints

- Backend rodando obrigatoriamente na porta `:8001` via ASGI Uvicorn (`app.main:app`).
- Frontend rodando na porta `:5173` via Vite.
- Latência da API em `/planejar` com duplo `asyncio.gather()` inferior a 1.000 ms no cabeçalho `X-Process-Time`.
- Contratos estritos validados com Pydantic v2 retornando HTTP 422 para siglas de UF inválidas.
- Bloqueio de cliques concorrentes duplicados retornando HTTP 409 via `asyncio.Lock()`.
- Transmissão do guia em tempo real via Server-Sent Events (`text/event-stream`) no endpoint `/stream-guia`.
- Margem de segurança de autonomia de ~18% para cálculo de postos de recarga e combustível.
- Sessão de visitante com TTL de 2 horas e preservação da conta Google salva no `localStorage`.
- Suíte de testes automatizados com 100% de aprovação no `pytest` e `Vitest`.

## Review Focus

1. **UF em minúsculas ou inválida:** O Pydantic deve normalizar automaticamente siglas em minúsculas (ex: `"pi"` -> `"PI"`) e rejeitar siglas inexistentes (ex: `"XX"`) com HTTP 422.
2. **Queda de conexão do cliente:** Quando o cliente fecha a aba ou cancela o request, `request.is_disconnected()` deve abortar a execução e evitar escrita desnecessária em disco.
3. **Cliques rápidos repetidos:** Duas requisições simultâneas com a mesma origem e destino para o mesmo usuário devem resultar em HTTP 409 na segunda.
4. **Viagem de longa distância (>400 km):** A geolocalização com fórmula de Haversine deve calcular corretamente a distância geodésica e indicar a necessidade de paradas no percurso.
5. **Divisão de custos por zero ou passageiros inválidos:** A calculadora de rateio deve aceitar de 1 a 8 passageiros com validação de limites numéricos.

---

### Task 1: Estrutura Base e Configuração do Backend FastAPI

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/.env.example`
- Create: `backend/.env`
- Create: `backend/app/__init__.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/logging_config.py`
- Create: `backend/app/core/catalogo.py`
- Create: `backend/app/core/cache.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/test_settings.py`

**Interfaces:**
- Produces: `get_settings() -> Settings` em `app.core.config`, com `PORT=8001`, `CORS_ORIGINS`, `GEMINI_API_KEY`, `GOOGLE_CLIENT_ID`, `SECRET_KEY`.
- Produces: `DESTINOS_CATALOGO`, `PRACAS_PEDAGIO`, `REDES_POSTOS` em `app.core.catalogo`.
- Produces: `TTLCache` em `app.core.cache`.

- [ ] **Step 1: Write the failing test for settings**
`backend/tests/test_settings.py`:
```python
from app.core.config import get_settings

def test_settings_default_values():
    settings = get_settings()
    assert settings.PORT == 8001
    assert "http://localhost:5173" in settings.CORS_ORIGINS
```

- [ ] **Step 2: Run test to verify it fails**
Run: `pytest backend/tests/test_settings.py -v`
Expected: FAIL with `ModuleNotFoundError` or missing files.

- [ ] **Step 3: Implement dependencies, config, catalogo, cache and logging**
Implementar `requirements.txt` com `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `httpx`, `google-genai`, `pytest`, `pytest-asyncio`.
Implementar `app/core/config.py` com `pydantic_settings.BaseSettings`, `app/core/catalogo.py` com cidades polo do Nordeste e Brasil (Teresina, Parnaíba, Luís Correia, Fortaleza, Jericoacoara, etc.), e `app/core/cache.py` com TTL em memória.

- [ ] **Step 4: Run test to verify it passes**
Run: `pytest backend/tests/test_settings.py -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/
git commit -m "feat(backend): setup base structure, configuration, catalog and cache"
```

---

### Task 2: Contratos Pydantic v2 e Validações Defensivas (Aluno 3: Carlos)

**Files:**
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/roteiros.py`
- Create: `backend/app/schemas/auth.py`
- Create: `backend/tests/test_schemas.py`

**Interfaces:**
- Produces: `RoteiroRequest`, `GuiaStreamRequest`, `MapaRotaRequest`, `CustosRequest`, `AltimetriaInfo`, `ParadaRecarga` em `app.schemas.roteiros`.
- Produces: `TokenGoogleRequest`, `LoginResponse`, `UsuarioPerfil` em `app.schemas.auth`.

- [ ] **Step 1: Write the failing tests for schemas**
`backend/tests/test_schemas.py`:
```python
import pytest
from pydantic import ValidationError
from app.schemas.roteiros import RoteiroRequest

def test_roteiro_request_valid():
    req = RoteiroRequest(
        origem_cidade="Teresina",
        origem_uf="pi",
        destino_cidade="Parnaíba",
        destino_uf="PI",
        tipo_propulsao="combustao",
        consumo_medio=12.5,
        capacidade_tanque_bateria=50.0,
        preco_unidade_energia=5.89,
        dias_estadia=3,
        estilo_viagem="Cultural",
    )
    assert req.origem_uf == "PI"
    assert req.destino_uf == "PI"

def test_roteiro_request_invalid_uf():
    with pytest.raises(ValidationError):
        RoteiroRequest(
            origem_cidade="Teresina",
            origem_uf="XX",
            destino_cidade="Parnaíba",
            destino_uf="PI",
        )
```

- [ ] **Step 2: Run test to verify it fails**
Run: `pytest backend/tests/test_schemas.py -v`
Expected: FAIL

- [ ] **Step 3: Implement schemas with Pydantic v2 and `@field_validator`**
Implementar validações defensivas em `app/schemas/roteiros.py` e `app/schemas/auth.py`, normalizando siglas de UF (maiúsculas) e rejeitando siglas fora da lista dos 27 estados da federação.

- [ ] **Step 4: Run test to verify it passes**
Run: `pytest backend/tests/test_schemas.py -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/app/schemas/ backend/tests/test_schemas.py
git commit -m "feat(schemas): implement strict Pydantic v2 validation and UF sanitization"
```

---

### Task 3: Circuit Breaker e Serviços de Altimetria, Rota, Postos e Custos (Alunos 2 e 3: Micael e Carlos)

**Files:**
- Create: `backend/app/core/circuit_breaker.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/clima_service.py`
- Create: `backend/app/services/rota_service.py`
- Create: `backend/app/services/altimetria_service.py`
- Create: `backend/app/services/postos_service.py`
- Create: `backend/app/services/custos_service.py`
- Create: `backend/tests/test_services.py`

**Interfaces:**
- Produces: `CircuitBreaker` em `app.core.circuit_breaker`.
- Produces: `buscar_coordenadas_async`, `obter_clima_async` em `app.services.clima_service`.
- Produces: `calcular_rota_osrm_async` em `app.services.rota_service`.
- Produces: `obter_perfil_altimetrico_async` em `app.services.altimetria_service`.
- Produces: `calcular_paradas_autonomia` em `app.services.postos_service`.
- Produces: `calcular_custos_viagem` em `app.services.custos_service`.

- [ ] **Step 1: Write the failing tests for services**
`backend/tests/test_services.py`:
```python
from app.services.postos_service import calcular_paradas_autonomia
from app.services.custos_service import calcular_custos_viagem

def test_calculo_paradas_autonomia():
    # Rota de 700 km, autonomia nominal de 500 km (reserva de 18% -> parada a cada 410 km)
    paradas = calcular_paradas_autonomia(distancia_km=700.0, tipo_propulsao="combustao", autonomia_nominal_km=500.0)
    assert len(paradas) >= 1
    assert paradas[0]["km_parada"] <= 410.0

def test_calculo_custos_rateio():
    resultado = calcular_custos_viagem(
        distancia_km=340.0,
        tipo_propulsao="combustao",
        consumo_medio=10.0,
        preco_unidade=6.0,
        uf_origem="PI",
        uf_destino="PI",
        num_passageiros=4
    )
    assert resultado["custo_combustivel"] == 204.0
    assert resultado["custo_por_passageiro"] > 0
```

- [ ] **Step 2: Run test to verify it fails**
Run: `pytest backend/tests/test_services.py -v`
Expected: FAIL

- [ ] **Step 3: Implement services and circuit breakers**
Implementar `circuit_breaker.py`, `clima_service.py`, `rota_service.py`, `altimetria_service.py`, `postos_service.py` e `custos_service.py`. Adicionar fallbacks locais seguros para quando as APIs externas estiverem inatingíveis.

- [ ] **Step 4: Run test to verify it passes**
Run: `pytest backend/tests/test_services.py -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/app/services/ backend/app/core/circuit_breaker.py backend/tests/test_services.py
git commit -m "feat(services): implement routing, altimetry, autonomy stations and cost breakdown"
```

---

### Task 4: Serviços de IA Gemini, Streaming SSE e GPX 1.1 (Aluno 4: Roger)

**Files:**
- Create: `backend/app/services/gemini_service.py`
- Create: `backend/app/services/gpx_service.py`
- Create: `backend/app/services/storage_service.py`
- Create: `backend/static/data/viagens.json`
- Create: `backend/tests/test_streaming_gpx.py`

**Interfaces:**
- Produces: `gerar_guia_ia_async`, `gerar_guia_ia_stream_async` em `app.services.gemini_service`.
- Produces: `gerar_xml_gpx` em `app.services.gpx_service`.
- Produces: `salvar_nova_viagem`, `listar_viagens_usuario`, `remover_viagem`, `atualizar_visita_atrativo` em `app.services.storage_service`.

- [ ] **Step 1: Write the failing tests for streaming, gpx and storage**
`backend/tests/test_streaming_gpx.py`:
```python
import pytest
from app.services.gpx_service import gerar_xml_gpx
from app.services.gemini_service import gerar_guia_ia_stream_async

@pytest.mark.asyncio
async def test_gerar_guia_stream():
    chunks = []
    async for chunk in gerar_guia_ia_stream_async(
        destino="Parnaíba - PI",
        dias_estadia=2,
        estilo_viagem="Ecoturismo",
        clima_info={"temperatura": 28.5, "condicao": "Ensolarado"},
        atrativos=["Delta do Parnaíba"],
        gastronomia=["Torta de Caranguejo"],
    ):
        chunks.append(chunk)
    assert len(chunks) > 0
    assert "Parnaíba" in "".join(chunks)

def test_gerar_xml_gpx():
    gpx = gerar_xml_gpx("Teresina", "Parnaíba", [(-5.089, -42.801), (-2.903, -41.776)])
    assert "<gpx" in gpx
    assert "<trkpt" in gpx
```

- [ ] **Step 2: Run test to verify it fails**
Run: `pytest backend/tests/test_streaming_gpx.py -v`
Expected: FAIL

- [ ] **Step 3: Implement gemini, gpx and storage services**
Implementar o gerador ultra-conciso com streaming SSE, conversor de rota para GPX 1.1 e persistência thread-safe com file lock em `viagens.json`.

- [ ] **Step 4: Run test to verify it passes**
Run: `pytest backend/tests/test_streaming_gpx.py -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/app/services/gemini_service.py backend/app/services/gpx_service.py backend/app/services/storage_service.py backend/tests/test_streaming_gpx.py
git commit -m "feat(services): implement gemini SSE streaming, GPX 1.1 and thread-safe persistence"
```

---

### Task 5: Roteadores da API, Concorrência ASGI e Lifespan (Aluno 2: Micael)

**Files:**
- Create: `backend/app/core/dependencies.py`
- Create: `backend/app/routers/__init__.py`
- Create: `backend/app/routers/auth.py`
- Create: `backend/app/routers/roteiros.py`
- Create: `backend/app/routers/telemetria.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_roteiros.py`

**Interfaces:**
- Produces: `app` em `app.main`.
- Produces: Endpoints `/api/v1/auth/*`, `/api/v1/roteiros/*`, `/api/v1/telemetria/*`, `/healthz`, `/readyz`, `/metrics`.

- [ ] **Step 1: Write the failing tests for API endpoints**
`backend/tests/test_roteiros.py`:
```python
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_probes_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/healthz")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_planejar_roteiro_concorrencia_e_tempo():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        payload = {
            "origem_cidade": "Teresina",
            "origem_uf": "PI",
            "destino_cidade": "Parnaíba",
            "destino_uf": "PI",
            "tipo_propulsao": "combustao",
            "consumo_medio": 12.0,
            "capacidade_tanque_bateria": 50.0,
            "preco_unidade_energia": 5.9,
            "dias_estadia": 2,
            "estilo_viagem": "Cultural"
        }
        res = await client.post("/api/v1/roteiros/planejar", json=payload, headers={"X-User-Id": "test_user"})
        assert res.status_code == 200
        assert "X-Process-Time" in res.headers
        assert "clima" in res.json()
        assert "rota" in res.json()
```

- [ ] **Step 2: Run test to verify it fails**
Run: `pytest backend/tests/test_roteiros.py -v`
Expected: FAIL

- [ ] **Step 3: Implement dependencies, routers and main app**
Implementar `dependencies.py`, `auth.py`, `roteiros.py` (com duplo `asyncio.gather()`, cancelamento `request.is_disconnected()`, lock `asyncio.Lock()` HTTP 409, streaming SSE e background tasks), `telemetria.py` e `main.py` com lifespan e middleware `X-Process-Time`.

- [ ] **Step 4: Run test to verify it passes**
Run: `pytest backend/tests/test_roteiros.py -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/app/routers/ backend/app/core/dependencies.py backend/app/main.py backend/tests/
git commit -m "feat(api): implement ASGI routers, concurrency gather, SSE and middleware"
```

---

### Task 6: Setup do Frontend React 19 + Vite e Design System Semântico (Aluna 1: Maria Clara)

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.js`
- Create: `frontend/index.html`
- Create: `frontend/public/favicon.svg`
- Create: `frontend/public/icons.svg`
- Create: `frontend/public/manifest.webmanifest`
- Create: `frontend/src/index.css`
- Create: `frontend/src/config.js`
- Create: `frontend/src/setupTests.js`
- Create: `frontend/src/main.jsx`

**Interfaces:**
- Produces: Design tokens em `src/index.css` (M3 variables, `--md-sys-color-*`, data-theme="dark/light", WCAG 2.1 AA).
- Produces: `API_BASE_URL` e `GOOGLE_CLIENT_ID` em `src/config.js`.

- [ ] **Step 1: Write test for theme tokens and config**
`frontend/src/config.test.js`:
```javascript
import { describe, it, expect } from 'vitest';
import { API_BASE_URL } from './config';

describe('Config', () => {
  it('aponta para a porta correta do backend', () => {
    expect(API_BASE_URL).toContain('8001');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**
Run: `npm --prefix frontend test`
Expected: FAIL

- [ ] **Step 3: Implement frontend structure, package.json, vite.config.js and index.css**
Configurar dependências no `package.json` (`react`, `react-dom`, `leaflet`, `vitest`, `jsdom`), criar `vite.config.js`, `index.html` com folha de estilos do Leaflet e Google Identity, e `index.css` com Design System Semântico responsivo.

- [ ] **Step 4: Run test to verify it passes**
Run: `npm --prefix frontend test`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add frontend/
git commit -m "feat(frontend): setup React 19 + Vite, Leaflet, Vitest and M3 Design System"
```

---

### Task 7: Serviços Cliente, Geolocalização Haversine e Hooks Customizados (Aluna 1: Maria Clara)

**Files:**
- Create: `frontend/src/services/api.js`
- Create: `frontend/src/services/geolocation.js`
- Create: `frontend/src/services/visitanteStorage.js`
- Create: `frontend/src/hooks/useAuth.js`
- Create: `frontend/src/hooks/useTheme.js`
- Create: `frontend/src/hooks/useToasts.js`
- Create: `frontend/src/hooks/useNetworkStatus.js`
- Create: `frontend/src/hooks/useSessionTimer.js`
- Create: `frontend/src/hooks/useViagem.js`
- Create: `frontend/src/services/geolocation.test.js`

**Interfaces:**
- Produces: `calcularDistanciaHaversine`, `obterDestinosProximos` em `src/services/geolocation.js`.
- Produces: `planejarViagemApi`, `consumirStreamGuiaSSE`, `obterMinhasViagensApi`, `excluirViagemApi` em `src/services/api.js`.

- [ ] **Step 1: Write the failing test for Haversine**
`frontend/src/services/geolocation.test.js`:
```javascript
import { describe, it, expect } from 'vitest';
import { calcularDistanciaHaversine } from './geolocation';

describe('Geolocalização Haversine', () => {
  it('calcula corretamente a distância entre Teresina e Parnaíba (~270 a 300 km)', () => {
    // Teresina (-5.0892, -42.8016) e Parnaíba (-2.9038, -41.7766)
    const dist = calcularDistanciaHaversine(-5.0892, -42.8016, -2.9038, -41.7766);
    expect(dist).toBeGreaterThan(250);
    expect(dist).toBeLessThan(350);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**
Run: `npm --prefix frontend test`
Expected: FAIL

- [ ] **Step 3: Implement geolocation, api client and hooks**
Implementar o cálculo geodésico Haversine (>400 km), o cliente de API Fetch com `X-User-Id` e leitor assíncrono de streaming SSE (`ReadableStream`), e os hooks de controle de estado reativo.

- [ ] **Step 4: Run test to verify it passes**
Run: `npm --prefix frontend test`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add frontend/src/services/ frontend/src/hooks/
git commit -m "feat(frontend): implement geolocation haversine, SSE reader and reactive hooks"
```

---

### Task 8: Componentes Reativos da Interface e Mapa Leaflet (Aluna 1: Maria Clara)

**Files:**
- Create: `frontend/src/components/Header.jsx`
- Create: `frontend/src/components/RoteiroForm.jsx`
- Create: `frontend/src/components/MapaRota.jsx`
- Create: `frontend/src/components/RoteiroResult.jsx`
- Create: `frontend/src/components/TelemetriaCard.jsx`
- Create: `frontend/src/components/HistoricoViagens.jsx`
- Create: `frontend/src/components/BotoesControleViagem.jsx`
- Create: `frontend/src/components/ErrorBoundary.jsx`
- Create: `frontend/src/components/Toast.jsx`
- Create: `frontend/src/components/Footer.jsx`
- Create: `frontend/src/App.jsx`
- Create: `frontend/src/components/RoteiroForm.test.jsx`

**Interfaces:**
- Produces: Componente mestre `App.jsx` orquestrando o fluxo unificado.
- Produces: `MapaRota` desenhando Leaflet, marcadores de postos por autonomia e sanfona de relevo topográfico.

- [ ] **Step 1: Write test for RoteiroForm**
`frontend/src/components/RoteiroForm.test.jsx`:
```javascript
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import RoteiroForm from './RoteiroForm';

describe('RoteiroForm', () => {
  it('renderiza os campos de município, UF e propulsão', () => {
    render(<RoteiroForm onSubmit={() => {}} carregando={false} />);
    expect(screen.getByLabelText(/Origem/i)).toBeDefined();
    expect(screen.getByLabelText(/Destino/i)).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**
Run: `npm --prefix frontend test`
Expected: FAIL

- [ ] **Step 3: Implement all UI components and App.jsx**
Construir os componentes visuais acessíveis seguindo o Design System Semântico, o mapa Leaflet com alternador de rotas e marcadores de postos, os cards de telemetria, streaming SSE e histórico de viagens.

- [ ] **Step 4: Run test to verify it passes**
Run: `npm --prefix frontend test`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add frontend/src/components/ frontend/src/App.jsx
git commit -m "feat(ui): implement accessible components, Leaflet route map and main App orchestrator"
```

---

### Task 9: Verificação Integrada E2E e Roteiros de Defesa Técnica da Equipe

**Files:**
- Create: `docs/apresentacao/01_aluno_maria_clara_frontend.md`
- Create: `docs/apresentacao/02_aluno_micael_backend_core.md`
- Create: `docs/apresentacao/03_aluno_carlos_data_altimetria.md`
- Create: `docs/apresentacao/04_aluno_roger_devops_streaming.md`
- Create: `docs/ARQUITETURA.md`
- Create: `README.md`

**Interfaces:**
- Produces: 4 roteiros de arguição técnica com passo a passo de telas, arquivos e comandos para a apresentação de 20 a 30 minutos.
- Produces: Documentação de arquitetura e instruções unificadas de execução.

- [ ] **Step 1: Execute full backend test suite**
Run: `pytest backend/tests/ -v`
Expected: 100% PASS (todas as suítes verdes)

- [ ] **Step 2: Execute full frontend test suite**
Run: `npm --prefix frontend test`
Expected: 100% PASS (todos os testes verdes)

- [ ] **Step 3: Write presentation guides and documentation**
Escrever os 4 roteiros individualizados de defesa técnica para Maria Clara, Micael, Carlos e Roger, contendo a explicação conceitual, o código a ser projetado na tela e o checklist para a nota 10 do Prof. Maykol.

- [ ] **Step 4: Verify complete system execution**
Executar validação ponta a ponta com chamada real de API e renderização dos dados na SPA.

- [ ] **Step 5: Commit**
```bash
git add docs/ README.md
git commit -m "docs: generate individual presentation defense scripts and consolidated architecture guide"
```
