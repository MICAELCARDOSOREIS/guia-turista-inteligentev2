# Correções de confiabilidade

Pedido de corrigir mapas, GPX, IA/SSE, n8n, monitoramento, qualidade e configuração de publicação.

Base do cofre: Kit de Skills e Ferramentas, Regras de Engenharia e revisão funcional do commit 44a7f7f. A consulta MCP está limitada por escopo anônimo; contexto operacional complementado pelas notas locais.

## Aceitação

- Geocodificação não substitui cidades desconhecidas por Teresina.
- Rotas e GPX representam coordenadas reais, com erro explícito quando indisponíveis.
- Estimativas e ausência de medições são identificadas.
- Guia exibido e compartilhado são consistentes e streaming termina corretamente.
- Despacho não confunde aceite com entrega e registra falhas.
- Telemetria não anuncia provedores ativos sem evidência.
- Readiness consulta banco e verificações de qualidade executam análise real.
- Testes, build e configuração remota são verificados antes de publicação.

Dados locais de viagens devem ser preservados. Mensagens reais a destinatários externos exigem autorização específica.
