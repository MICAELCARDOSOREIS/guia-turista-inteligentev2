# Guia Consolidado de Apresentação — Unidade III (Workflow n8n)

**Atividade 2: Guia do Turista Inteligente (Workflow n8n)**  
**Disciplina:** Automação Web e Python — Prof. Maykol Sampaio  
**Duração da Apresentação:** 20 a 30 minutos (aprox. 5 a 6 minutos por integrante)  
**Equipe:** Micael, Carlos, Maria Clara e Roger  

---

## 👥 Matriz de Papéis e Ordem da Apresentação

| Ordem | Integrante | Papel na Matriz da Atividade | Foco na Apresentação | Tempo |
| :---: | :--- | :--- | :--- | :---: |
| **1º** | **Micael** | **Workflow Engineer (n8n)** | Estrutura visual do fluxo, Webhook imediato (HTTP 200), cofre de credenciais e publicação ativa na nuvem. | 6 min |
| **2º** | **Carlos** | **Backend Integration Dev** | Endpoint `POST /turismo/pontos`, schemas Pydantic v2 estritos, connection pool assíncrono com `httpx` e resiliência a falhas. | 6 min |
| **3º** | **Maria Clara** | **AI Prompt Engineer** | Integração do Google Gemini 1.5 Flash, engenharia de prompts com restrição em 3 linhas e calibração de temperatura (0.4 vs 0.6). | 6 min |
| **4º** | **Roger** | **QA & Test Specialist** | Consumo Open-Meteo, roteamento condicional no nó IF, homologação nas rotas `/webhook-test/` vs `/webhook/` e testes no Pytest. | 6 min |
| **Geral** | **Todos** | **Encerramento & Banca** | Perguntas do professor Maykol e considerações finais. | 4 min |

---

## 📑 Roteiro Slide a Slide Sugerido

```
[Slide 1] Capa: Guia do Turista Inteligente v2 - Orquestração Orientada a Eventos com n8n
[Slide 2] Arquitetura Geral: FastAPI (Microsserviço) ➔ Webhook n8n ➔ Open-Meteo ➔ IF ➔ Gemini AI
[Slide 3] Micael: O Workflow no n8n (Nós, Conexões e Webhook Fire-and-Forget)
[Slide 4] Carlos: Backend Integration (FastAPI, Schemas Pydantic e httpx.AsyncClient)
[Slide 5] Maria Clara: Inteligência Artificial (Google Gemini, Alerta Climático vs Roteiro ao Ar Livre)
[Slide 6] Roger: Garantia da Qualidade (Open-Meteo Weather API, Nó IF e Testes Automatizados)
[Slide 7] Demonstração Prática ao Vivo: Disparo no Swagger e Execução no n8n Cloud
[Slide 8] Conclusão e Tabela de Conformidade com a Rubrica (10/10 Pontos)
```

---

## 🎯 Mapeamento Direto com a Rubrica do Professor (Nota 10,0)

| Critério Avaliativo | Peso | Pontuação | Como Atendemos na Apresentação | Quem Defende |
| :--- | :---: | :---: | :--- | :---: |
| **1. Estruturação do Workflow no n8n** | 30% | **3,0 pts** | Workflow com 6 nós conectados de forma limpa, comentários descritivos, layout organizado e chave **Active** ligada em produção. | Micael |
| **2. Integração com Webhook e FastAPI** | 25% | **2,5 pts** | Endpoint `POST /turismo/pontos` despachando payload padronizado com `httpx.AsyncClient` e recebendo retorno 200 imediato. | Carlos |
| **3. Consumo de API Externa e Roteamento Condicional** | 20% | **2,0 pts** | Nó HTTP Request dinâmico consultando Open-Meteo (`temperature_2m`, `precipitation`) e nó IF bifurcando com precisão lógica OR. | Roger |
| **4. Enriquecimento com IA Generativa** | 15% | **1,5 pts** | Nós Google Gemini gerando recomendações contextualizadas em **exatamente 3 linhas** (segurança climática vs turismo ao ar livre). | Maria Clara |
| **5. Tratamento de Exceções e Segurança** | 10% | **1,0 pt** | Credenciais salvas no cofre seguro do n8n; tratamento de coordenadas com `parseFloat` e `isNaN`; resiliência a timeout no FastAPI. | Toda a Equipe |
| **Total** | **100%** | **10,0 pts** | **Atendimento integral com testes automatizados no Pytest.** | — |

---

## 🖥️ Roteiro da Demonstração Prática ao Vivo (Passo a Passo)

Para garantir que a apresentação seja dinâmica e sem erros:

1. **Aba 1 do Navegador:** Deixar aberta a interface do n8n Cloud (`https://n8n-363358277608.us-west1.run.app/`) com o fluxo **Guia do Turista Inteligente - Workflow n8n**.
2. **Aba 2 do Navegador:** Deixar aberto o Swagger do FastAPI (`http://localhost:8001/docs`).
3. **Passo 1 (Cenário de Calor em Teresina):**
   - No Swagger, abrir `POST /turismo/pontos`.
   - Clicar em **Try it out** e enviar:
     ```json
     {
       "nome": "Parque Ambiental Encontro dos Rios",
       "cidade": "Teresina",
       "uf": "PI",
       "latitude": -5.0489,
       "longitude": -42.8278,
       "categoria": "Ecoturismo"
     }
     ```
   - Mostrar o retorno imediato `201 Created` e `webhook_despachado: true`.
4. **Passo 2 (Execução no n8n):**
   - Ir na aba do n8n e clicar em **Executions** (Execuções).
   - Abrir a execução mais recente:
     - Mostrar as coordenadas normalizadas no nó Code.
     - Mostrar os dados meteorológicos reais da Open-Meteo.
     - Mostrar o nó IF ativando o caminho verde superior (TRUE).
     - Mostrar o nó **Gemini AI - Alerta de Clima** gerando a resposta em 3 linhas com recomendações de hidratação e proteção solar.
5. **Passo 3 (Cenário de Clima Ameno):**
   - Enviar um ponto turístico em cidade com clima fresco ou no litoral (ex: Luís Correia ou Gramado).
   - Mostrar no n8n o nó IF encaminhando para a saída inferior (FALSE), gerando o Roteiro ao Ar Livre.
6. **Passo 4 (Testes Automatizados):**
   - No terminal, rodar:
     ```bash
     cd /home/usermicael/Projetos/guia-turista-inteligente-v2/backend
     PYTHONPATH=. .venv/bin/pytest tests/test_turismo_n8n.py -v
     ```
   - Mostrar os 4 testes verdes cobrindo sucesso, validação de UF e resiliência a timeout.

---

## 📁 Arquivos de Referência do Projeto
- **Workflow n8n Exportado:** [`n8n/workflow_turismo_inteligente.json`](file:///home/usermicael/Projetos/guia-turista-inteligente-v2/n8n/workflow_turismo_inteligente.json)
- **Manual do n8n & Testes:** [`n8n/README.md`](file:///home/usermicael/Projetos/guia-turista-inteligente-v2/n8n/README.md)
- **Roteiro do Micael (Workflow):** [`01_aluno_micael_workflow_engineer.md`](file:///home/usermicael/Projetos/guia-turista-inteligente-v2/docs/apresentacao/unidade3/01_aluno_micael_workflow_engineer.md)
- **Roteiro do Carlos (Backend):** [`02_aluno_carlos_backend_integration.md`](file:///home/usermicael/Projetos/guia-turista-inteligente-v2/docs/apresentacao/unidade3/02_aluno_carlos_backend_integration.md)
- **Roteiro da Maria Clara (IA):** [`03_aluno_maria_clara_ai_prompt_engineer.md`](file:///home/usermicael/Projetos/guia-turista-inteligente-v2/docs/apresentacao/unidade3/03_aluno_maria_clara_ai_prompt_engineer.md)
- **Roteiro do Roger (QA):** [`04_aluno_roger_qa_test_specialist.md`](file:///home/usermicael/Projetos/guia-turista-inteligente-v2/docs/apresentacao/unidade3/04_aluno_roger_qa_test_specialist.md)
