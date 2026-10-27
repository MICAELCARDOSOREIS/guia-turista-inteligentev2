# Roteiro de Apresentação — Aluno 1: Micael (Workflow Engineer n8n)

- **Papel na Matriz:** Workflow Engineer (n8n Cloud)
- **Tempo Sugerido:** 5 a 7 minutos
- **Critérios da Rubrica Focados:** 
  - *Critério 1:* Estruturação do Workflow no n8n (Nós conectados, legibilidade e publicação ativa) — **3,0 pontos**
  - *Critério 5:* Tratamento de Exceções e Segurança de Credenciais — **1,0 ponto**

---

## 🎯 Objetivo da Fala de Micael
Apresentar a visão arquitetural do pipeline orientado a eventos, a montagem dos nós no n8n, a configuração do nó Webhook imediato (HTTP 200), o isolamento de credenciais na nuvem e o status de publicação ativa do workflow.

---

## 🗣️ Discurso Passo a Passo (O que falar)

### 1. Abertura e Visão Geral da Arquitetura (1 min)
> *"Boa noite, professor Maykol e colegas. Na Unidade II, nós construímos uma API de alta performance em FastAPI. Agora, na Unidade III, o nosso desafio foi dar vida e automação a essa arquitetura, integrando o cadastro de novos pontos turísticos a um pipeline reativo de eventos no n8n Cloud.*
>
> *Como Workflow Engineer, minha responsabilidade foi estruturar o workflow visual, organizar as conexões entre os nós, isolar credenciais de IA e manter o pipeline publicado e ativo para receber eventos em tempo real."*

### 2. Demonstração dos Nós no n8n (3 min)
*(Abrir a tela do n8n em `https://n8n-363358277608.us-west1.run.app/` e dar zoom no fluxo)*

> *"Aqui na tela nós temos o nosso fluxo composto por 6 nós conectados em linha de montagem:*
>
> 1. ***Nó 1: Webhook Node (`/turismo-novo-ponto`):*** *Configurado com método `POST`. Seguindo à risca a especificação da atividade, definimos `Respond: Immediately` com código HTTP 200. Isso garante que a nossa API FastAPI não fique travada esperando o processamento da IA; o n8n responde 'recebido' em milissegundos e processa o pipeline de forma assíncrona.*
> 2. ***Nó 2: Code Node (Normalização e Coordenadas):*** *Esse nó recebe o payload JSON e executa um script JavaScript para sanitizar os dados e fazer o `parseFloat` da latitude e longitude, tratando exceções caso venha uma coordenada corrompida.*
> 3. ***Nó 3: HTTP Request Node (Open-Meteo API):*** *Faz a consulta meteorológica dinâmica usando expressões do n8n para injetar `latitude` e `longitude` capturadas do ponto cadastrado.*
> 4. ***Nó 4: IF Node (Bifurcação Climática):*** *Avalia se a temperatura atual é $\ge 32^\circ\text{C}$ OU se há precipitação $> 0\text{ mm}$.*
> 5. ***Nós 5a e 5b (Google Gemini AI):*** *Dois nós de inteligência artificial especializados para gerar recomendações estritas em 3 linhas conforme o tempo esteja adverso ou favorável.*

### 3. Publicação Ativa e Gestão de Credenciais (2 min)
> *"Um ponto crítico avaliado na rubrica é a segurança de credenciais e a disponibilidade:*
>
> - *As chaves de API do Google Gemini não ficam expostas no código nem nos nós; elas ficam armazenadas no cofre seguro de credenciais do n8n Cloud (`Google Gemini(PaLM) API`).*
> - *O fluxo está com o botão **Active** ligado, operando em produção no endpoint `/webhook/turismo-novo-ponto`.*
>
> *Agora eu passo a palavra para o **Carlos**, que mostrará como o backend FastAPI despacha esses eventos de forma assíncrona."*

---

## 💡 Possíveis Perguntas do Professor Maykol & Respostas Prontas

**Pergunta do Professor:** *"Por que configurar o Webhook para responder 'Immediately' com 200 em vez de responder após o nó de IA?"*  
**Sua Resposta:** *"Excelente pergunta, professor. Se configurássemos o Webhook para responder apenas após o Gemini, a API FastAPI ficaria com uma conexão aberta aguardando de 2 a 5 segundos de latência do modelo generativo. Com o 'Respond Immediately (200)', adotamos o padrão de mensageria assíncrona Fire-and-Forget: a API recebe o ACK imediato que o evento foi enfileirado e o usuário tem resposta instantânea na interface, enquanto o n8n cuida do processamento pesado em segundo plano."*

**Pergunta do Professor:** *"Como você tratou exceções caso venham dados corrompidos no payload?"*  
**Sua Resposta:** *"Tratamos no Nó de Código (Code Node). Se a latitude ou longitude não puderem ser convertidas para número float através do `isNaN()`, o nó dispara um erro controlado que interrompe a execução e registra o log na auditoria de execuções do n8n, impedindo requisições inválidas à API da Open-Meteo."*
