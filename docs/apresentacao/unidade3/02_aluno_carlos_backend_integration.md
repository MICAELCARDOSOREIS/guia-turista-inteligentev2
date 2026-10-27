# Roteiro de Apresentação — Aluno 2: Carlos (Backend Integration Dev)

- **Papel na Matriz:** Backend Integration Dev (FastAPI + httpx)
- **Tempo Sugerido:** 5 a 7 minutos
- **Critérios da Rubrica Focados:** 
  - *Critério 2:* Integração com Webhook e FastAPI (Recebimento correto do payload e resposta imediata) — **2,5 pontos**
  - *Critério 5:* Tratamento de Exceções e Resiliência no Backend — **1,0 ponto**

---

## 🎯 Objetivo da Fala de Carlos
Apresentar a integração do endpoint `POST /turismo/pontos` no FastAPI, a validação de contrato com Pydantic v2, o despacho assíncrono não-bloqueante usando o pool do `httpx.AsyncClient`, e a estratégia de resiliência com tratamento de timeouts.

---

## 🗣️ Discurso Passo a Passo (O que falar)

### 1. Transição e Contrato de Dados (1.5 min)
> *"Obrigado, Micael. Como Backend Integration Dev, a minha missão foi criar a ponte entre a nossa API REST FastAPI e o orquestrador n8n.*
>
> *No backend, implementamos o endpoint `POST /turismo/pontos`. Para garantir integridade total dos dados antes mesmo de despachar o webhook, nós modelamos o schema `PontoTuristicoCreate` com validações rigorosas no Pydantic v2:*
>
> - *Nome, cidade e categoria obrigatórios com restrições de tamanho.*
> - *Coordenadas com limites geográficos reais: latitude entre -90 e +90, longitude entre -180 e +180.*
> - *Um `@field_validator('uf')` que rejeita siglas inválidas com HTTP 422, garantindo que apenas estados brasileiros válidos sejam aceitos."*

### 2. O Despacho Assíncrono com httpx.AsyncClient (2.5 min)
*(Abrir o arquivo `backend/app/routers/turismo.py` ou o Swagger em `/docs`)*

> *"Para despachar o webhook para o n8n sem penalizar a performance da API, adotamos boas práticas de engenharia de software:*
>
> 1. ***Connection Pool Reutilizável:*** *Em vez de instanciar um novo cliente HTTP a cada requisição, utilizamos o `app.state.http_client` configurado no lifespan do FastAPI com `httpx.AsyncClient`. Isso economiza handshakes TCP/TLS.*
> 2. ***Timeout Controlado:*** *Definimos um timeout estrito de 5 segundos na chamada do webhook para que uma eventual lentidão na nuvem do n8n nunca prenda as threads de trabalho do FastAPI.*
> 3. ***Resiliência e Desacoplamento:*** *Se o n8n estiver temporariamente indisponível ou em timeout, o endpoint captura a exceção, registra em log e ainda assim retorna HTTP 201 com os dados do ponto turístico cadastrado, sinalizando no campo `webhook_despachado: false`. Ou seja, o webhook complementa o sistema, mas não é um ponto único de falha.*
> 4. ***Suporte a Ambientes:*** *Criamos o parâmetro `?test_mode=true`, que permite direcionar o webhook automaticamente para a rota de depuração `/webhook-test/` do n8n durante a homologação, ou para a rota de produção `/webhook/` em operação real."*

### 3. Demonstração Prática no Swagger (2 min)
*(Executar uma requisição no Swagger `http://localhost:8001/docs` no endpoint `POST /turismo/pontos`)*

> *"Vejam aqui no Swagger: enviamos um ponto como 'Cânion do Rio Poty' em Buriti dos Montes - PI. Em apenas alguns milissegundos recebemos o retorno HTTP 201 com o ID gerado, os dados do ponto e a confirmação `webhook_despachado: true` com código 200 do n8n.*
>
> *Agora eu passo para a **Maria Clara**, que detalhará o cérebro da automação: a inteligência artificial do Gemini e a engenharia de prompts."*

---

## 💡 Possíveis Perguntas do Professor Maykol & Respostas Prontas

**Pergunta do Professor:** *"O que acontece com o endpoint do FastAPI se o n8n cair ou ficar sem internet?"*  
**Sua Resposta:** *"O FastAPI não falha com erro 500, professor. Implementamos um bloco `try/except httpx.TimeoutException` e `Exception`. O ponto turístico é salvo com sucesso no banco/catálogo da aplicação e a resposta retorna status 201 Created informando `webhook_despachado: false` e a mensagem de erro amigável. Isso é arquitetura resiliente com degradação suave (graceful degradation)."*

**Pergunta do Professor:** *"Por que usar `httpx.AsyncClient` em vez da biblioteca padrão `requests` do Python?"*  
**Sua Resposta:** *"A biblioteca `requests` é síncrona e bloqueia o Event Loop do ASGI/uvicorn durante o tempo de resposta da rede. Como o FastAPI é um framework assíncrono nativo, o `httpx.AsyncClient` com `await client.post()` permite que o Python processe centenas de outras requisições concorrentes enquanto aguarda o pacote de rede do n8n."*
