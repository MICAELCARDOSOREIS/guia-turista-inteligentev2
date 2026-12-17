import { useCallback, useEffect, useState } from 'react';
import { ativar, contaSalva, limparSessao, sessaoAtual } from '../services/visitanteStorage';
import { API_BASE_URL } from '../config';

async function autenticar(tipo, credential) {
  const resposta = await fetch(`${API_BASE_URL}/auth/${tipo}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: credential ? JSON.stringify({ credential }) : undefined,
  });
  if (!resposta.ok) throw new Error('Falha ao iniciar sessão.');
  const sessao = await resposta.json();
  sessao.usuario.expiraEm = Date.now() + sessao.usuario.expira_em_segundos * 1000;
  return sessao;
}

export function useAuth() {
  const [usuario, setUsuario] = useState(() => sessaoAtual()?.usuario);
  const [erro, setErro] = useState('');
  const entrar = useCallback(async (tipo, credential) => {
    try {
      const sessao = await autenticar(tipo, credential);
      ativar(sessao);
      setErro('');
      setUsuario(sessao.usuario);
    } catch {
      setErro('Não foi possível iniciar a sessão. Verifique a conexão com a API.');
    }
  }, []);

  useEffect(() => {
    if (!usuario) {
      // Adia para evitar criar duas contas na montagem de desenvolvimento do React.
      const inicio = setTimeout(() => entrar('visitante'), 0);
      return () => clearTimeout(inicio);
    }
    function expirar() {
      limparSessao();
      setUsuario(null);
    }
    const prazo = setTimeout(expirar, Math.max(0, usuario.expiraEm - Date.now()));
    window.addEventListener('guia:sessao-invalida', expirar);
    return () => {
      clearTimeout(prazo);
      window.removeEventListener('guia:sessao-invalida', expirar);
    };
  }, [usuario, entrar]);

  const loginGoogleSucesso = useCallback(({ credential }) => entrar('google', credential), [entrar]);

  function restaurarUsuarioGoogle() {
    const anterior = contaSalva();
    if (!anterior) return setErro('Sessão expirada. Entre novamente com o Google.');
    ativar(anterior);
    setUsuario(anterior.usuario);
    setErro('');
  }

  async function logoutCompleto() {
    const token = sessaoAtual()?.token;
    try {
      const resposta = await fetch(`${API_BASE_URL}/auth/logout`, {
        method: 'POST', headers: { Authorization: 'Bearer ' + token },
      });
      if (!resposta.ok && resposta.status !== 401) throw new Error();
      limparSessao();
      setUsuario(null);
    } catch {
      setErro('Falha ao encerrar a sessão. Tente novamente.');
    }
  }

  return {
    usuario, erro, googleSalvo: contaSalva()?.usuario, loginGoogleSucesso,
    mudarParaModoVisitante: () => entrar('visitante'), restaurarUsuarioGoogle, logoutCompleto,
  };
}
