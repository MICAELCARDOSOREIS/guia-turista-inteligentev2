import React, { useEffect, useState } from 'react';
import Header from './components/Header';
import RoteiroForm from './components/RoteiroForm';
import MapaRota from './components/MapaRota';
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
  } = useAuth();

  useEffect(() => {
    setIdiomaApi(idioma);
  }, [idioma]);

  const {
    roteiroAtual,
    setRoteiroAtual,
    viagensSalvas,
    carregando,
    streamingGuia,
    textoGuiaStream,
    despachando,
    planejarViagem,
    excluirViagem,
    alternarVisitaAtrativo,
    despacharRoteiro,
  } = useViagem(usuario?.user_id, addToast, idioma);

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
        userId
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
        userId
      );
    };

    window.addEventListener('error', handleWindowError);
    window.addEventListener('unhandledrejection', handleUnhandledRejection);
    return () => {
      window.removeEventListener('error', handleWindowError);
      window.removeEventListener('unhandledrejection', handleUnhandledRejection);
    };
  }, [usuario?.user_id, idioma, addToast]);

  // Listener para evento customizado de simulação de Google Login
  useEffect(() => {
    const handleGoogleMock = (e) => {
      loginGoogleSucesso(e.detail);
      addToast(`Bem-vindo(a), ${e.detail.nome}!`, 'success');
    };
    window.addEventListener('login_google_mock', handleGoogleMock);
    return () => window.removeEventListener('login_google_mock', handleGoogleMock);
  }, [loginGoogleSucesso, addToast]);

  return (
    <ErrorBoundary>
      <div className="app-layout">
        <a href="#conteudo-principal" className="skip-link">
          Pular para o conteúdo principal
        </a>

        <Header
          usuario={usuario}
          googleSalvo={googleSalvo}
          theme={theme}
          onToggleTheme={toggleTheme}
          onMudarVisitante={() => {
            mudarParaModoVisitante();
            addToast('Sessão alterada para Visitante Temporário (TTL 2h).', 'info');
          }}
          onRestaurarGoogle={() => {
            restaurarUsuarioGoogle();
            addToast('Conta Google restaurada com sucesso!', 'success');
          }}
          onLogout={() => {
            logoutCompleto();
            addToast('Sessão encerrada.', 'info');
          }}
        />

        {/* Barra de Idioma no Layout/Header */}
        <div
          role="region"
          aria-label="Preferência de idioma"
          style={{
            background: 'var(--bg-secondary)',
            borderBottom: '1px solid var(--border-color)',
            padding: '8px 24px',
            display: 'flex',
            justifyContent: 'flex-end',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <label htmlFor="seletorIdioma" style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
            🌐 Idioma:
          </label>
          <select
            id="seletorIdioma"
            aria-label="Seletor de idioma"
            className="form-select"
            style={{ width: 'auto', padding: '4px 12px', fontSize: '0.85rem' }}
            value={idioma}
            onChange={(e) => {
              const novoIdioma = e.target.value;
              setIdioma(novoIdioma);
              setIdiomaApi(novoIdioma);
            }}
          >
            {IDIOMAS_SUPORTADOS.map((lang) => (
              <option key={lang.codigo} value={lang.codigo}>
                {lang.label}
              </option>
            ))}
          </select>
          <span className="sr-only" role="status" aria-live="polite">
            Idioma ativo: {idioma}
          </span>
        </div>

        {!isOnline && (
          <div
            role="status"
            aria-live="polite"
            style={{
              background: 'var(--accent-danger)',
              color: '#ffffff',
              textAlign: 'center',
              padding: '8px 16px',
              fontSize: '0.875rem',
              fontWeight: 600,
            }}
          >
            ⚠️ Conexão offline detectada. O sistema operará em modo de contingência local.
          </div>
        )}

        <main id="conteudo-principal" tabIndex={-1} className="container app-main">
          {/* Coluna Esquerda: Formulário de Parâmetros e Histórico */}
          <aside style={{ display: 'flex', flexDirection: 'column' }}>
            <RoteiroForm onSubmit={planejarViagem} carregando={carregando} />
            <HistoricoViagens
              viagens={viagensSalvas}
              roteiroAtual={roteiroAtual}
              onSelecionar={(v) => {
                setRoteiroAtual(v);
                addToast(`Roteiro carregado: ${v.destino}`, 'info');
              }}
              onExcluir={excluirViagem}
            />
          </aside>

          {/* Coluna Direita: Mapa Leaflet e Resultados */}
          <section style={{ display: 'flex', flexDirection: 'column' }}>
            <MapaRota
              roteiro={roteiroAtual}
              userId={usuario?.user_id}
              idioma={idioma}
              textoGuiaStream={textoGuiaStream}
              onDespachar={despacharRoteiro}
              despachando={despachando}
            />
            <RoteiroResult
              roteiro={roteiroAtual}
              textoGuiaStream={textoGuiaStream}
              streamingGuia={streamingGuia}
              onAlternarVisita={alternarVisitaAtrativo}
              idioma={idioma}
              userId={usuario?.user_id}
            />
          </section>
        </main>

        <Footer />
        <Toast toasts={toasts} onRemove={removeToast} />
      </div>
    </ErrorBoundary>
  );
}
