import { useRef, useEffect } from 'react';
import { ChevronDown, Compass, Globe2, Moon, Sun, UserRound, Luggage } from 'lucide-react';
import { GOOGLE_CLIENT_ID } from '../config';
import { useSessionTimer } from '../hooks/useSessionTimer';

export default function Header({
  usuario,
  googleSalvo,
  theme,
  onToggleTheme,
  onLoginGoogle,
  onMudarVisitante,
  onRestaurarGoogle,
  onLogout,
  idioma,
  idiomas = [],
  onIdioma,
  pagina,
  navegar,
}) {
  const { formatado } = useSessionTimer(usuario);
  const botao = useRef(null);
  const conta = useRef(null);
  useEffect(() => {
    if (!GOOGLE_CLIENT_ID || !botao.current || !onLoginGoogle) return;
    const script = document.querySelector('script[src="https://accounts.google.com/gsi/client"]');
    function iniciar() {
      const id = window.google?.accounts?.id;
      if (!id || !botao.current) return;
      id.initialize({ client_id: GOOGLE_CLIENT_ID, callback: onLoginGoogle });
      id.renderButton(botao.current, { type: 'standard', size: 'large', width: 238 });
    }
    iniciar();
    script?.addEventListener('load', iniciar);
    return () => script?.removeEventListener('load', iniciar);
  }, [onLoginGoogle]);
  useEffect(() => {
    function fora(e) {
      if (!conta.current?.contains(e.target)) conta.current.open = false;
    }
    document.addEventListener('pointerdown', fora);
    document.addEventListener('focusin', fora);
    return () => {
      document.removeEventListener('pointerdown', fora);
      document.removeEventListener('focusin', fora);
    };
  }, []);
  return (
    <header className="top">
      <div className="wrap bar">
        <a href="#planejar" className="brand" onClick={() => navegar('planejar')}>
          <img src="/favicon.svg" alt="" width="42" height="42" />
          Guia do Turista
        </a>
        <nav aria-label="Navegação principal">
          {['planejar', 'viagens'].map((id, i) => (
            <a
              key={id}
              href={'#' + id}
              aria-current={pagina === id ? 'page' : undefined}
              onClick={() => navegar(id)}
            >
              {i ? <Luggage /> : <Compass />}
              {i ? 'Minhas viagens' : 'Planejar'}
            </a>
          ))}
        </nav>
        <div className="tools">
          <label className="lang" title="Idioma do roteiro">
            <Globe2 />
            <span>{idioma}</span>
            <ChevronDown size={15} />
            <select
              aria-label="Idioma do roteiro"
              value={idioma}
              onChange={(e) => onIdioma(e.target.value)}
            >
              {idiomas.map((i) => (
                <option key={i.codigo} value={i.codigo}>
                  {i.label}
                </option>
              ))}
            </select>
          </label>
          <button
            className="icon"
            onClick={onToggleTheme}
            aria-label="Alternar Tema Claro/Escuro"
            title="Alternar tema"
            aria-pressed={theme === 'dark'}
          >
            {theme === 'dark' ? <Sun /> : <Moon />}
          </button>
          <details
            ref={conta}
            className="account"
            onKeyDown={(e) => {
              if (e.key === 'Escape') {
                conta.current.open = false;
                conta.current.querySelector('summary').focus();
              }
            }}
          >
            <summary aria-label="Minha conta">
              <span className="avatar">
                <UserRound />
              </span>
              <span>{usuario?.is_visitante ? 'Visitante' : usuario?.nome?.split(' ')[0]}</span>
              <ChevronDown size={16} />
            </summary>
            <div className="account-panel">
              <strong>{usuario?.nome}</strong>
              {usuario?.is_visitante ? (
                <>
                  <p>Sessão temporária · {formatado}</p>
                  {googleSalvo && (
                    <button className="btn-outline" onClick={onRestaurarGoogle}>
                      Voltar para {googleSalvo.nome}
                    </button>
                  )}
                  {GOOGLE_CLIENT_ID && (
                    <>
                      <p>Entre antes de planejar para acessar as viagens em outra sessão.</p>
                      <div ref={botao} />
                    </>
                  )}
                  {!GOOGLE_CLIENT_ID && (
                    <p>Login Google indisponível: configure o Client ID nos ambientes do frontend e da API.</p>
                  )}
                </>
              ) : (
                <>
                  <button className="btn-outline" onClick={onMudarVisitante}>
                    Usar como visitante
                  </button>
                  <button className="btn-outline" onClick={onLogout}>
                    Sair
                  </button>
                </>
              )}
            </div>
          </details>
        </div>
      </div>
    </header>
  );
}
