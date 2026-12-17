import React, { useEffect, useState } from 'react';
import Header from './components/Header';
import RoteiroForm from './components/RoteiroForm';
import { ArrowLeft } from 'lucide-react';
import RoteiroResult from './components/RoteiroResult';
import HistoricoViagens from './components/HistoricoViagens';
import ErrorBoundary from './components/ErrorBoundary';
import Toast from './components/Toast';
import Footer from './components/Footer';

import { useAuth } from './hooks/useAuth';
import { useTheme } from './hooks/useTheme';
import { useToasts } from './hooks/useToasts';
import { useViagem } from './hooks/useViagem';
import { useNetworkStatus } from './hooks/useNetworkStatus';
import { setIdiomaApi, reportarErroDlqApi } from './services/api';

const IDIOMAS_SUPORTADOS = [
  { codigo: 'pt-BR', label: '🇧🇷 Português (BR)' },
  { codigo: 'en-US', label: '🇺🇸 English' },
  { codigo: 'zh-CN', label: '🇨🇳 中文 (Mandarim)' },
  { codigo: 'hi-IN', label: '🇮🇳 हिन्दी (Hindi)' },
  { codigo: 'es-ES', label: '🇪🇸 Español' },
  { codigo: 'fr-FR', label: '🇫🇷 Français' },
  { codigo: 'ar-SA', label: '🇸🇦 العربية (Árabe)' },
  { codigo: 'bn-BD', label: '🇧🇩 বাংলা (Bengali)' },
  { codigo: 'ru-RU', label: '🇷🇺 Русский (Russo)' },
  { codigo: 'ur-PK', label: '🇵🇰 اردو (Urdu)' },
  { codigo: 'id-ID', label: '🇮🇩 Bahasa Indonesia' },
];

export default function App() {
  const auth = useAuth();
  if (!auth.usuario)
    return auth.erro ? (
      <main role="alert">
        {auth.erro} <button onClick={auth.mudarParaModoVisitante}>Tentar novamente</button>
      </main>
    ) : (
      <main role="status">Iniciando sessão…</main>
    );
  return <Aplicacao key={auth.usuario.user_id} auth={auth} />;
}

function Aplicacao({ auth }) {
  const [pagina, setPagina] = useState(() =>
    location.hash === '#viagens' ? 'viagens' : 'planejar',
  );
  const [exibir, setExibir] = useState(false);
  const [viajantes, setViajantes] = useState(1);
  const resultado = React.useRef(null);
  function navegar(id) {
    setPagina(id);
    setExibir(false);
    if (location.hash !== '#' + id) history.pushState(null, '', '#' + id);
    window.scrollTo?.(0, 0);
  }
  useEffect(() => {
    const voltar = () => {
      setPagina(location.hash === '#viagens' ? 'viagens' : 'planejar');
      setExibir(false);
    };
    window.addEventListener('popstate', voltar);
    return () => window.removeEventListener('popstate', voltar);
  }, []);
  const { theme, toggleTheme } = useTheme();
  const { toasts, addToast, removeToast } = useToasts();
  const isOnline = useNetworkStatus();
  const [idioma, setIdioma] = useState('pt-BR');

  const {
    usuario,
    googleSalvo,
    loginGoogleSucesso,
    mudarParaModoVisitante,
    restaurarUsuarioGoogle,
    logoutCompleto,
  } = auth;

  useEffect(() => {
    setIdiomaApi(idioma);
  }, [idioma]);

  const {
    erroApi,
    erroHistorico,
    recarregarViagens,
    lendoHistorico,
    roteiroAtual,
    setRoteiroAtual,
    viagensSalvas,
    carregando,
    streamingGuia,
    textoGuiaStream,
    diagnosticoGuiaStream,
    despachando,
    planejarViagem,
    excluirViagem,
    alternarVisitaAtrativo,
    despacharRoteiro,
  } = useViagem(usuario?.user_id, addToast, idioma);

  useEffect(() => {
    if (exibir && roteiroAtual && pagina === 'planejar') {
      resultado.current?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }, [exibir, roteiroAtual?.id, pagina]);

  // Degradação graciosa: captura falhas globais não tratadas e reporta ao DLQ
  useEffect(() => {
    const userId = usuario?.user_id || 'guest_anonimo';
    const handleWindowError = (event) => {
      reportarErroDlqApi(
        {
          origem: 'frontend:window.onerror',
          endpoint: window.location.pathname,
          erro: event?.message || 'Erro de runtime no frontend',
          stack_trace: event?.error?.stack || '',
          payload_resumo: { idioma },
          idioma,
        },
        userId,
      );
      addToast('Ocorreu uma instabilidade inesperada. O suporte foi notificado.', 'warning');
    };

    const handleUnhandledRejection = (event) => {
      const reason = event?.reason;
      reportarErroDlqApi(
        {
          origem: 'frontend:unhandledrejection',
          endpoint: window.location.pathname,
          erro: reason?.message || String(reason || 'Promise rejeitada'),
          stack_trace: reason?.stack || '',
          payload_resumo: { idioma },
          idioma,
        },
        userId,
      );
    };

    window.addEventListener('error', handleWindowError);
    window.addEventListener('unhandledrejection', handleUnhandledRejection);
    return () => {
      window.removeEventListener('error', handleWindowError);
      window.removeEventListener('unhandledrejection', handleUnhandledRejection);
    };
  }, [usuario?.user_id, idioma, addToast]);

  return (
    <ErrorBoundary>
      <div className="app-layout">
        <a href="#conteudo-principal" className="skip-link">
          Pular para o conteúdo principal
        </a>

        <Header
          usuario={usuario}
          idioma={idioma}
          idiomas={IDIOMAS_SUPORTADOS}
          onIdioma={setIdioma}
          navegar={navegar}
          pagina={pagina}
          googleSalvo={googleSalvo}
          theme={theme}
          onToggleTheme={toggleTheme}
          onLoginGoogle={loginGoogleSucesso}
          onMudarVisitante={mudarParaModoVisitante}
          onRestaurarGoogle={restaurarUsuarioGoogle}
          onLogout={logoutCompleto}
        />
        {auth.erro && <p role="alert">{auth.erro}</p>}

        {!isOnline && (
          <p className="notice" role="alert">
            Você está sem conexão. Reconecte-se para criar ou salvar viagens.
          </p>
        )}
        <main id="conteudo-principal" tabIndex={-1}>
          <div hidden={pagina !== 'planejar' || (exibir && !!roteiroAtual)}>
            <RoteiroForm
              onSubmit={async (dados, quantidade) => {
                setViajantes(quantidade);
                setExibir(false);
                await planejarViagem(dados, () => setExibir(true));
              }}
              online={isOnline}
              carregando={carregando}
              erroApi={erroApi}
              mostrarDestinos={!exibir}
            />
          </div>
          {pagina === 'viagens' ? (
            <HistoricoViagens
              viagens={viagensSalvas}
              erro={erroHistorico}
              carregando={lendoHistorico}
              tentar={recarregarViagens}
              planejar={() => navegar('planejar')}
              onSelecionar={(v) => {
                navegar('planejar');
                setViajantes(1);
                setRoteiroAtual(v);
                setExibir(true);
              }}
              onExcluir={excluirViagem}
            />
          ) : (
            exibir &&
            roteiroAtual && (
              <section className="wrap results" key={roteiroAtual.id}>
                <div className="trip-heading">
                  <h1 tabIndex={-1} ref={resultado}>
                    {roteiroAtual.origem} → {roteiroAtual.destino}
                  </h1>
                  <button
                    className="btn-outline"
                    onClick={() => {
                      navegar('planejar');
                      requestAnimationFrame(() =>
                        document.getElementById('Origem')?.focus({ preventScroll: true }),
                      );
                    }}
                  >
                    <ArrowLeft size={17} />
                    Voltar ao planejamento
                  </button>
                </div>
                <RoteiroResult
                  viajantes={viajantes}
                  roteiro={roteiroAtual}
                  userId={usuario.user_id}
                  idioma={idioma}
                  textoGuiaStream={textoGuiaStream}
                  streamingGuia={streamingGuia}
                  diagnosticoGuiaStream={diagnosticoGuiaStream}
                  onAlternarVisita={alternarVisitaAtrativo}
                  onDespachar={despacharRoteiro}
                  despachando={despachando}
                />
              </section>
            )
          )}
        </main>
        <Footer />
        <Toast toasts={toasts} onRemove={removeToast} />
      </div>
    </ErrorBoundary>
  );
}
