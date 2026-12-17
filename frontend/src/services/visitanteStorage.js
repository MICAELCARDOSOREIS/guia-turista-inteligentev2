const ativa = 'guia.sessao';
const anterior = 'guia.google';

function ler(chave) {
  const sessao = JSON.parse(sessionStorage.getItem(chave) || 'null');
  if (sessao?.usuario.expiraEm > Date.now()) return sessao;
  sessionStorage.removeItem(chave);
  return null;
}

export const sessaoAtual = () => ler(ativa);
export const contaSalva = () => ler(anterior);
export const limparSessao = () => sessionStorage.removeItem(ativa);

export function ativar(sessao) {
  const atual = sessaoAtual();
  if (sessao.usuario.is_visitante && atual && !atual.usuario.is_visitante) {
    sessionStorage.setItem(anterior, JSON.stringify(atual));
  }
  if (!sessao.usuario.is_visitante) sessionStorage.removeItem(anterior);
  sessionStorage.setItem(ativa, JSON.stringify(sessao));
}
