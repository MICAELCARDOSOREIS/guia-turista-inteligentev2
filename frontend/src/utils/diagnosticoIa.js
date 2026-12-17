/**
 * Rótulos amigáveis para a origem das respostas do guia.
 *
 * A resposta local é claramente identificada como sugestão automática do guia:
 * nunca é apresentada como se tivesse vindo do Gemini.
 */

const MOTIVOS_LOCAIS = {
  chave_nao_configurada: 'IA externa indisponível',
  falha_de_rede_ou_resposta: 'IA externa temporariamente fora do ar',
  resposta_vazia: 'IA externa sem resposta útil',
};

export function rotuloOrigemResposta(diagnostico) {
  if (diagnostico?.provedor === 'gemini') {
    if (diagnostico.status !== 'online') return 'Gemini · resposta parcial';
    return diagnostico.modelo ? `Gemini · ${diagnostico.modelo}` : 'Gemini';
  }

  if (diagnostico?.provedor === 'local') {
    const detalhe = MOTIVOS_LOCAIS[diagnostico.motivo] || 'IA externa indisponível';
    return `Sugestão local do guia · ${detalhe}`;
  }

  return 'Origem da resposta não confirmada';
}
