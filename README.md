# Guia do Turista Inteligente v2 🚀
### Microsserviço FastAPI ASGI & SPA React 19 + Vite

Projeto prático desenvolvido para a disciplina de **Automação Web em Python (Unidade II)** do **Prof. Maykol Sampaio**.

---

## 👥 Equipe e Divisão de Papéis

| Integrante | Papel | Módulos Principais |
|---|---|---|
| **Maria Clara** | Aluno 1 — Frontend Developer | SPA React 19, Leaflet, Geolocation Haversine (>400 km), Sessão Híbrida e Design System M3 |
| **Micael** | Aluno 2 — Backend Core Engineer | `main.py`, router `/planejar`, concorrência dupla com `asyncio.gather()`, Lifespan Pool e Circuit Breakers |
| **Carlos** | Aluno 3 — Data & Altimetry Engineer | Contratos Pydantic v2 com `@field_validator`, Open-Elevation, penalização de consumo e custos/rateio |
| **Roger** | Aluno 4 — DevOps, QA & Streaming Lead | Streaming SSE com Gemini AI, XML GPX 1.1, lock HTTP 409, métricas Prometheus e suítes de testes |

Guias detalhados com o que cada aluno deve apresentar e defender estão na pasta [`docs/apresentacao/`](docs/apresentacao/).

---

## ⚡ Como Executar a Aplicação Completa

Abra dois terminais na raiz do projeto:

### Terminal 1 — Backend FastAPI (`:8001`)
```bash
cd backend
# Ativar o ambiente virtual:
source .venv/bin/activate

# Iniciar o servidor com recarregamento automático na porta 8001:
uvicorn app.main:app --reload --port 8001
```
- **API REST Online:** [http://localhost:8001](http://localhost:8001)
- **Documentação Swagger UI:** [http://localhost:8001/docs](http://localhost:8001/docs)
- **Documentação ReDoc:** [http://localhost:8001/redoc](http://localhost:8001/redoc)
- **Probes de Saúde:** [http://localhost:8001/healthz](http://localhost:8001/healthz) e [http://localhost:8001/readyz](http://localhost:8001/readyz)
- **Métricas Prometheus:** [http://localhost:8001/metrics](http://localhost:8001/metrics)

---

### Terminal 2 — Frontend SPA React 19 (`:5173`)
```bash
cd frontend
# Iniciar o servidor de desenvolvimento Vite:
npm run dev
```
- **Aplicação Web:** [http://localhost:5173](http://localhost:5173)

---

## 🧪 Como Executar a Suíte de Testes Automatizados

Ambas as suítes contam com 100% de aprovação:

```bash
# 1. Testes do Backend (21 testes):
cd backend
PYTHONPATH=. .venv/bin/pytest tests/ -v

# 2. Testes do Frontend (6 testes):
cd ../frontend
npm test
```

---

## 🏛️ Funcionalidades Principais

1. **Orquestração Concorrente ASGI:** Duplo `asyncio.gather()` para geocodificação e consulta de clima/rota em paralelo, reduzindo o tempo de resposta para menos de 800 ms.
2. **Streaming em Tempo Real (SSE):** O endpoint `/stream-guia` transmite parágrafos de inteligência artificial progressivamente sem reter a renderização do navegador.
3. **Mapa Interativo Leaflet:** Traçado dinâmico da rodovia com marcadores de postos de combustível e eletropostos calculados por autonomia com margem de segurança de ~18%.
4. **Altimetria e Topografia:** Consulta à Open-Elevation para calcular desnível líquido e penalização altimétrica percentual no consumo.
5. **Calculadora e Rateio entre Passageiros:** Divisão de despesas de combustível/energia e pedágios regionais para até 8 passageiros.
6. **Sessão Híbrida Não-Destrutiva:** Alternância livre entre conta Google conectada e modo visitante temporário com TTL de 2 horas.
7. **Exportação GPX 1.1:** Download de arquivo XML padronizado internacionalmente para navegadores GPS físicos.
