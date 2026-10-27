# Roteiro de Apresentação — Aluno 3: Maria Clara (AI Prompt Engineer)

- **Papel na Matriz:** AI Prompt Engineer (Google Gemini no n8n)
- **Tempo Sugerido:** 5 a 7 minutos
- **Critérios da Rubrica Focados:** 
  - *Critério 4:* Enriquecimento com IA Generativa (Prompt contextualizado e recomendações climáticas) — **1,5 pontos**
  - *Critério 5:* Segurança e Ajuste Fino de Hiperparâmetros — **1,0 ponto**

---

## 🎯 Objetivo da Fala de Maria Clara
Apresentar os dois nós de Inteligência Artificial Generativa com o modelo Google Gemini no n8n, a formulação dos prompts contextuais, a regra estrita de formatação em 3 linhas exigida pelo professor e a calibração de hiperparâmetros (temperatura) para cada cenário.

---

## 🗣️ Discurso Passo a Passo (O que falar)

### 1. Contextualização e Papel da IA no Fluxo (1.5 min)
> *"Obrigada, Carlos. Enquanto o Micael cuidou da infraestrutura do n8n e o Carlos da integração do FastAPI, o meu papel como AI Prompt Engineer foi desenhar o comportamento inteligente e humano do pipeline.*
>
> *Não adianta apenas saber se está calor ou chovendo: o turista precisa de orientação prática, rápida e acolhedora no momento exato em que um atrativo é adicionado ao seu roteiro.*
>
> *Para isso, integramos o modelo **Google Gemini 1.5 Flash** diretamente no n8n através de dois nós especializados conectados após a bifurcação do nó IF."*

### 2. A Engenharia dos Dois Prompts Especializados (3 min)
*(Mostrar no n8n a configuração interna dos nós 6a e 6b)*

> *"Desenvolvemos dois prompts distintos que recebem dinamicamente as variáveis de contexto dos nós anteriores:*
>
> #### 1º Cenário: Alerta de Clima Desafiador (Nó 6a - True)
> *Quando a temperatura é $\ge 32^\circ\text{C}$ ou há registro de chuva, o fluxo aciona o nó de Alerta Climático. O prompt instrui:*
> - *'Você é o assistente oficial do Guia do Turista Inteligente. O ponto turístico {{ nome }} em {{ cidade }}-{{ uf }} está sob clima adverso (Temperatura: {{ temp }}°C, Precipitação: {{ chuva }}mm)...'*
> - *Restrição obrigatória:* ***EXATAMENTE 3 LINHAS***.
> - *Foco:* *Recomendações didáticas e acolhedoras de hidratação contínua, proteção solar com filtro UV e abrigo contra chuva.*
> - *Hiperparâmetro:* *Definimos a **temperatura em 0.4**. Uma temperatura mais baixa torna a IA mais determinística e confiável, evitando que invente dados em situações que envolvem segurança e saúde do turista.*
>
> #### 2º Cenário: Roteiro ao Ar Livre (Nó 6b - False)
> *Quando o tempo está ameno e sem chuva:*
> - *O prompt instrui a IA a comemorar as boas condições e gerar um mini-roteiro de exploração.*
> - *Restrição:* *Também limitado estritamente a 3 linhas.*
> - *Foco:* *Melhores horários para caminhada, contemplação paisagística e oportunidades de fotografia.*
> - *Hiperparâmetro:* *Calibramos a **temperatura em 0.6**, dando um toque a mais de expressividade e inspiração turística sem perder a concisão."*

### 3. Exemplo Real Gerado pelo Gemini (1.5 min)
> *"Durante os nossos testes com a cidade de Teresina a 36°C, a IA gerou exatamente a resposta esperada:*
>
> 1. *'Devido à alta temperatura de 36°C, beba bastante água e priorize visitar o Parque Encontro dos Rios no início da manhã ou fim de tarde.'*
> 2. *'Use protetor solar, roupas leves e óculos de sol para se proteger da forte radiação solar piauiense.'*
> 3. *'Aproveite a sombra dos quiosques locais para degustar a culinária regional e descansar com segurança.'*
>
> *Três linhas diretas, sem enrolação e perfeitamente adequadas ao contexto.*
>
> *Agora eu passo a palavra para o **Roger**, que demonstrará como realizamos os testes rigorosos nas rotas de teste e de produção."*

---

## 💡 Possíveis Perguntas do Professor Maykol & Respostas Prontas

**Pergunta do Professor:** *"Como você garantiu que o Gemini respondesse em exatamente 3 linhas e não em um texto longo?"*  
**Sua Resposta:** *"Através de engenharia de prompt com restrição explícita de formato e penalização semântica, professor. No system prompt instruímos: 'Instrução estrita: Escreva EXATAMENTE 3 LINHAS'. Além disso, definimos a temperatura em 0.4 no nó de alerta para controlar o sampling do modelo e diminuir o `maxOutputTokens`, garantindo que a resposta seja concisa e visualmente amigável para notificações móveis."*

**Pergunta do Professor:** *"Por que escolher o modelo `gemini-1.5-flash` em vez do `gemini-1.5-pro` no n8n?"*  
**Sua Resposta:** *"O Gemini 1.5 Flash possui latência de inferência até 3 vezes menor que o Pro e consome muito menos cota de tokens por requisição. Como o nosso caso de uso é gerar recomendações curtas em tempo real para automação web, o Flash atende com excelência o SLA de resposta rápida do pipeline."*
