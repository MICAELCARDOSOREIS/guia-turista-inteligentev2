# Roteiro de Apresentação — Aluno 1: Micael (Workflow Engineer n8n)

- **Papel na Matriz:** Workflow Engineer (n8n Cloud)
- **Tempo Sugerido:** 5 a 7 minutos
- **Critérios da Rubrica Focados:** 
  - *Critério 1:* Estruturação do Workflow no n8n (Nós conectados, legibilidade e publicação ativa) — **3,0 pontos**
  - *Critério 5:* Tratamento de Exceções e Segurança de Credenciais — **1,0 ponto**

---

## 🎯 Objetivo da Fala de Micael
Apresentar a visão do pipeline orientado a eventos e os workflows versionados. Separar o aceite do webhook da execução e da entrega; ativação e credenciais na nuvem ainda precisam de verificação.

---

## 🗣️ Discurso Passo a Passo (O que falar)

### 1. Abertura e Visão Geral da Arquitetura (1 min)
> *"Boa noite, professor Maykol e colegas. Na Unidade II, nós construímos uma API de alta performance em FastAPI. Agora, na Unidade III, o nosso desafio foi dar vida e automação a essa arquitetura, integrando o cadastro de novos pontos turísticos a um pipeline reativo de eventos no n8n Cloud.*
>
> *Como Workflow Engineer, minha responsabilidade foi estruturar o workflow e organizar as conexões entre os nós. As credenciais e a ativação na instância n8n são configurações externas que ainda precisam ser confirmadas."*

### 2. Demonstração dos Nós no n8n (3 min)
*(Abrir a tela do n8n em `https://n8n-363358277608.us-west1.run.app/` e dar zoom no fluxo)*

> *"Aqui na tela nós temos o nosso fluxo composto por 6 nós conectados em linha de montagem:*
>
> 1. ***Nó 1: Webhook Node (`/turismo-novo-ponto`):*** *Configurado com método `POST`. Seguindo à risca a especificação da atividade, definimos `Respond: Immediately` com código HTTP 200. Isso garante que a nossa API FastAPI não fique travada esperando o processamento da IA; o n8n responde 'recebido' em milissegundos e processa o pipeline de forma assíncrona.*
> 2. ***Nó 2: Code Node (Normalização e Coordenadas):*** *Esse nó recebe o payload JSON e executa um script JavaScript para sanitizar os dados e fazer o `parseFloat` da latitude e longitude, tratando exceções caso venha uma coordenada corrompida.*
> 3. ***Nó 3: HTTP Request Node (Open-Meteo API):*** *Faz a consulta meteorológica dinâmica usando expressões do n8n para injetar `latitude` e `longitude` capturadas do ponto cadastrado.*
> 4. ***Nó 4: IF Node (Bifurcação Climática):*** *Avalia se a temperatura atual é $\ge 32^\circ\text{C}$ OU se há precipitação $> 0\text{ mm}$.*
> 5. ***Nós 5a e 5b (Google Gemini AI):*** *Dois nós de inteligência artificial especializados para gerar recomendações estritas em 3 linhas conforme o tempo esteja adverso ou favorável.*

### 3. Publicação e Gestão de Credenciais (estado a validar)
> *"Um ponto crítico é separar o workflow versionado da configuração da instância:*
>
> - *O JSON do workflow não contém a chave Gemini; a credencial precisa ser criada e selecionada no cofre da instância n8n.*
> - *A ativação do workflow e sua execução no endpoint de produção ainda não foram verificadas. Um `200` do webhook confirma apenas o aceite configurado, não o processamento ou a entrega.*
>
> *Se a instância e as credenciais forem validadas, mostro a execução. Caso contrário, apresento o arquivo do workflow e identifico a validação como pendente."*

---

## 💡 Possíveis Perguntas do Professor Maykol & Respostas Prontas

**Pergunta do Professor:** *"Por que configurar o Webhook para responder 'Immediately' com 200 em vez de responder após o nó de IA?"*  
**Sua Resposta:** *"Excelente pergunta, professor. Se configurássemos o Webhook para responder apenas após o Gemini, a API FastAPI ficaria com uma conexão aberta aguardando de 2 a 5 segundos de latência do modelo generativo. Com o 'Respond Immediately (200)', adotamos o padrão de mensageria assíncrona Fire-and-Forget: a API recebe o ACK imediato que o evento foi enfileirado e o usuário tem resposta instantânea na interface, enquanto o n8n cuida do processamento pesado em segundo plano."*

**Pergunta do Professor:** *"Como você tratou exceções caso venham dados corrompidos no payload?"*  
**Sua Resposta:** *"Tratamos no Nó de Código (Code Node). Se a latitude ou longitude não puderem ser convertidas para número float através do `isNaN()`, o nó dispara um erro controlado que interrompe a execução e registra o log na auditoria de execuções do n8n, impedindo requisições inválidas à API da Open-Meteo."*
