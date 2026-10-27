# Roteiro de Apresentação — Aluno 4: Roger (QA & Test Specialist)

- **Papel na Matriz:** QA & Test Specialist (Validação e Homologação de Rotas)
- **Tempo Sugerido:** 5 a 7 minutos
- **Critérios da Rubrica Focados:** 
  - *Critério 3:* Consumo de API Externa e Roteamento Condicional (HTTP Request e nó IF) — **2,0 pontos**
  - *Critério 1 e 2:* Verificação de Ponta a Ponta nas Rotas de Teste e Produção — **1,0 ponto**

---

## 🎯 Objetivo da Fala de Roger
Apresentar a estratégia de testes do pipeline, demonstrar a execução ao vivo nas duas rotas do n8n (`/webhook-test/` para inspeção visual e `/webhook/` para produção), auditar a consulta na API da Open-Meteo e comprovar o funcionamento exato do roteamento condicional no nó IF.

---

## 🗣️ Discurso Passo a Passo (O que falar)

### 1. Introdução e Plano de Testes (1.5 min)
> *"Obrigado, Maria Clara. Como QA & Test Specialist, meu papel foi garantir que a solução não funcionasse apenas 'no papel', mas que passasse por validações empíricas com dados reais e cenários de borda.*
>
> *O n8n opera com dois ciclos de vida distintos de Webhook que foram auditados no nosso plano de testes:*
> 1. ***Rota de Depuração (`/webhook-test/`):*** *Usada durante o desenvolvimento. O n8n escuta uma única chamada e pinta visualmente o caminho percorrido pelos nós com os dados de entrada e saída (inputs/outputs).*
> 2. ***Rota de Produção (`/webhook/`):*** *Usada quando o fluxo está ativo (Active). O n8n processa em segundo plano e grava a trilha no histórico de Execuções (`Executions`)."*

### 2. Validação da Open-Meteo e do Nó IF (2.5 min)
*(Abrir no n8n a visualização de dados do nó HTTP Request e do nó IF)*

> *"Vamos analisar o nó 3 e o nó 4:*
>
> - ***Nó HTTP Request (Open-Meteo):*** *Construímos a URL dinâmica:*  
>   `https://api.open-meteo.com/v1/forecast?latitude={{ $json.latitude }}&longitude={{ $json.longitude }}&current=temperature_2m,precipitation`  
>   *Vejam a resposta real retornada pela API:*  
>   `current: { temperature_2m: 35.8, precipitation: 0.0 }`.
>
> - ***Nó IF (Roteamento Condicional):***  
>   *Configuramos com combinador lógico **OR** e duas regras numéricas:*  
>   1. `{{ $json.current.temperature_2m }}` maior ou igual a `32`  
>   *OU*  
>   2. `{{ $json.current.precipitation }}` maior que `0`  
>   *Quando testamos com Teresina (35.8°C), a condição 1 foi atendida, encaminhando com sucesso para a saída **True** (Alerta de Clima).*
>   *Quando testamos com a praia de Luís Correia com temperatura de 28°C e 0mm de chuva, ambas as condições foram falsas, desviando com precisão para a saída **False** (Roteiro ao Ar Livre)."*

### 3. Testes Automatizados no Backend (1.5 min)
*(Mostrar no terminal a suíte de testes com 25 testes aprovados)*

> *"Além dos testes visuais no n8n, desenvolvemos testes automatizados no Pytest para o backend (`tests/test_turismo_n8n.py`), cobrindo:*
>
> 1. *Despacho de payload válido com retorno 201 e mock de resposta 200 do n8n.*
> 2. *Validação estrita de UF com erro HTTP 422 caso alguém informe estado inexistente.*
> 3. *Teste de resiliência: simulamos queda de rede/timeout do n8n e comprovamos que a API salva o ponto turístico e não trava a aplicação.*
> 4. *Listagem e auditoria dos pontos cadastrados.*
>
> *Totalizamos **25 testes automatizados aprovados com 100% de sucesso**.*
>
> *Com isso, cobrimos todos os requisitos obrigatórios e critérios da rubrica de 10 pontos. Estamos prontos para as considerações finais e perguntas da banca!"*

---

## 💡 Possíveis Perguntas do Professor Maykol & Respostas Prontas

**Pergunta do Professor:** *"Qual a diferença prática entre chamar `/webhook-test/` e `/webhook/`?"*  
**Sua Resposta:** *"A rota `/webhook-test/` só funciona quando o desenvolvedor clica no botão 'Test step' ou 'Listen for test event' no n8n. Ela serve para inspecionar os dados nó a nó na interface visual. Já a rota `/webhook/` é o endpoint definitivo de produção: ela requer que o workflow esteja com a chave 'Active' ligada e fica permanentemente disponível na nuvem para receber eventos externos sem precisar de intervenção manual no navegador."*

**Pergunta do Professor:** *"Como você garantiu que a Open-Meteo não recebesse coordenadas invertidas ou strings?"*  
**Sua Resposta:** *"Através do Nó de Código (Code Node) intermediário, professor. Mesmo que o cliente envie `latitude: '-5.0489'` como string, o nó executa `parseFloat()` e valida se o valor é numérico antes de injetar na query string do nó HTTP Request da Open-Meteo."*
