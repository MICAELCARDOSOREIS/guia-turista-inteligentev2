# Guia do Turista Inteligente - Workflow n8n (Unidade III)

Este diretório contém o pipeline completo de automação orientada a eventos para a **Atividade 2 da Unidade III (Orquestração com n8n)** da disciplina de Automação Web e Python (Prof. Maykol Sampaio).

---

## 🎯 Arquitetura do Workflow

```
[ FastAPI Backend ]
  POST /turismo/pontos
          │
          ▼ (JSON Payload assíncrono via httpx)
[ 1. Webhook Node ] ──▶ Path: /webhook/turismo-novo-ponto (Respond: Immediately 200)
          │
          ▼
[ 2. Code Node ] ────▶ Normalização e validação das coordenadas (latitude, longitude)
          │
          ▼
[ 3. HTTP Request ] ──▶ Open-Meteo Weather API (temperature_2m, precipitation)
          │
          ▼
[ 4. IF Node ] ───────▶ Avaliação: Temperatura >= 32°C OU Precipitação > 0
          ├─── TRUE  ──▶ [ 5a. Gemini AI ] ──▶ Alerta de Segurança Climática (3 linhas)
          └─── FALSE ──▶ [ 5b. Gemini AI ] ──▶ Roteiro ao Ar Livre & Dicas (3 linhas)
```

---

## 🚀 Como Importar na Instância do n8n

1. Acesse a instância da nuvem: **[https://n8n-363358277608.us-west1.run.app/](https://n8n-363358277608.us-west1.run.app/)**.
2. No menu lateral esquerdo, clique em **Workflows** e depois em **+ Add Workflow** (ou crie um novo fluxo vazio).
3. Pressione `Ctrl + A` e delete qualquer nó padrão.
4. Abra o arquivo [`workflow_turismo_inteligente.json`](file:///home/usermicael/Projetos/guia-turista-inteligente-v2/n8n/workflow_turismo_inteligente.json), copie todo o seu conteúdo JSON e dê `Ctrl + V` na tela do n8n (ou clique nos três pontinhos `...` no canto superior direito e selecione **Import from File**).
5. Todos os 6 nós e conexões aparecerão posicionados e configurados!

## Credenciais e comprovação de entrega

- As credenciais dos nós Gemini do n8n são independentes de `GEMINI_API_KEY` no backend FastAPI.
- Configure a credencial Gmail/SMTP no nó de e-mail e as credenciais exigidas pelos workflows Telegram na própria instância do n8n.
- O ramo WhatsApp exige `WHATSAPP_API_URL` apontando para um provedor contratado. Sem a variável, o workflow interrompe a execução com erro explícito; não existe endpoint de fallback.
- O webhook de despacho responde `202` ao aceitar a execução. Isso não comprova que e-mail ou mensagem chegaram ao destinatário. Confirme a execução do nó e a entrega no provedor/canal antes de registrar evidência.
- Workflows importados podem estar inativos e sem credenciais. A presença do JSON no repositório não comprova ativação, configuração nem entrega real.

---

## 🔑 Configuração da Credencial do Gemini

1. Dê um duplo clique no nó **Gemini AI - Alerta de Clima** (e depois no **Roteiro ao Ar Livre**).
2. No campo **Credential to connect with**, selecione **Google Gemini(PaLM) API** (ou adicione uma nova credencial com a chave gerada no Google AI Studio: `https://aistudio.google.com/`).
3. O modelo padrão configurado é `gemini-1.5-flash` com temperatura ajustada (0.4 para alertas precisos e 0.6 para criatividade no roteiro).

---

## 🧪 Como Testar as Duas Rotas (/webhook-test/ e /webhook/)

### 1. Testando no Modo de Depuração do n8n (`/webhook-test/`)
1. No n8n, clique no botão **Test step** (ou **Listen for test event**) no nó Webhook.
2. No seu terminal, envie uma requisição apontando para a URL de teste:

```bash
# Caso 1: Testando ALERTA DE CLIMA (Teresina - Alta Temperatura)
curl -X POST "https://n8n-363358277608.us-west1.run.app/webhook-test/turismo-novo-ponto" \
  -H "Content-Type: application/json" \
  -d '{
    "id": "pt-01",
    "nome": "Parque Ambiental Encontro dos Rios",
    "cidade": "Teresina",
    "uf": "PI",
    "latitude": -5.0489,
    "longitude": -42.8278,
    "categoria": "Ecoturismo",
    "descricao": "Ponto turístico no encontro dos rios Parnaíba e Poti"
  }'
```

O n8n executará imediatamente:
- Normalizará as coordenadas.
- Buscará o clima atual na Open-Meteo.
- Se $\ge 32^\circ\text{C}$, o nó IF direcionará para a saída superior **Gemini AI - Alerta de Clima**.

---

### 2. Testando ROTEIRO AO AR LIVRE (Tempo Bom)

```bash
# Caso 2: Parnaíba / Praia de Atalaia (Brisa costeira)
curl -X POST "https://n8n-363358277608.us-west1.run.app/webhook-test/turismo-novo-ponto" \
  -H "Content-Type: application/json" \
  -d '{
    "id": "pt-02",
    "nome": "Orla de Atalaia",
    "cidade": "Luís Correia",
    "uf": "PI",
    "latitude": -2.8753,
    "longitude": -41.6708,
    "categoria": "Praia",
    "descricao": "Orla marítima com restaurantes e brisa constante"
  }'
```

---

### 3. Disparo Direto pelo Backend FastAPI

O backend FastAPI possui o endpoint integrado `POST /turismo/pontos`:

```bash
# Disparo em modo produção:
curl -X POST "http://localhost:8001/turismo/pontos" \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "Delta do Parnaíba",
    "cidade": "Parnaíba",
    "uf": "PI",
    "latitude": -2.9056,
    "longitude": -41.7767,
    "categoria": "Ecoturismo"
  }'

# Disparo em modo de teste (adicionando ?test_mode=true):
curl -X POST "http://localhost:8001/turismo/pontos?test_mode=true" \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "Cânion do Rio Poty",
    "cidade": "Buriti dos Montes",
    "uf": "PI",
    "latitude": -5.3114,
    "longitude": -41.6917,
    "categoria": "Ecoturismo"
  }'
```

---

## 🛡️ Publicação Ativa em Produção

Após validar no teste:
1. Clique no botão de chaveamento **Active** (no topo à direita da tela do n8n) para ligar o workflow em produção.
2. A URL de produção passará a ser:
   `https://n8n-363358277608.us-west1.run.app/webhook/turismo-novo-ponto`
3. A partir deste momento, qualquer cadastro feito no FastAPI ou via webhook acionará automaticamente o pipeline em segundo plano sem travar a aplicação cliente!
