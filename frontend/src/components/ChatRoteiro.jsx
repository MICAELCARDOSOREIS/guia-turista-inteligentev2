import { MessagesSquare } from 'lucide-react';
import React, { useState, useEffect } from 'react';
import { enviarMensagemChatApi, reportarErroDlqApi } from '../services/api';

const RITMOS = ['Calmo', 'Equilibrado', 'Intenso'];
const ACOMPANHANTES = ['Sozinho', 'Casal', 'Família', 'Amigos'];
const GASTRONOMIAS = ['Regional', 'Frutos do Mar', 'Vegetariana', 'Econômica', 'Alta Gastronomia'];

export default function ChatRoteiro({ roteiro, idioma = 'pt-BR', userId = 'guest_anonimo' }) {
  const [ritmoViagem, setRitmoViagem] = useState('Equilibrado');
  const [acompanhantes, setAcompanhantes] = useState('Casal');
  const [gastronomia, setGastronomia] = useState('Regional');
  const [mensagem, setMensagem] = useState('');
  const [historico, setHistorico] = useState([]);
  const [enviando, setEnviando] = useState(false);
  const [erroChat, setErroChat] = useState(null);

  useEffect(() => {
    setHistorico([]);
    setErroChat(null);
  }, [roteiro?.id, roteiro?.destino]);

  const log = React.useRef(null);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [historico]);
  if (!roteiro) return null;

  const handleEnviar = async (e) => {
    e.preventDefault();
    const texto = mensagem.trim();
    if (!texto || enviando) return;

    const novaMensagemUsuario = { role: 'user', content: texto };
    const historicoAtualizado = [...historico, novaMensagemUsuario];

    setHistorico(historicoAtualizado);
    setMensagem('');
    setErroChat(null);
    setEnviando(true);

    try {
      const { data } = await enviarMensagemChatApi(
        {
          destino: roteiro.destino,
          mensagem: texto,
          historico,
          ritmo_viagem: ritmoViagem,
          acompanhantes,
          gastronomia: [gastronomia],
          idioma,
        },
        userId,
        idioma,
      );

      if (typeof data?.resposta !== 'string' || !data.resposta.trim()) {
        throw new Error('O assistente retornou uma resposta vazia.');
      }
      const respostaTexto = data.resposta;
      setHistorico([
        ...historicoAtualizado,
        { role: 'assistant', content: respostaTexto, diagnostico: data?.diagnostico_ia },
      ]);
    } catch (err) {
      setMensagem(texto);
      setHistorico(historico);
      reportarErroDlqApi(
        {
          origem: 'frontend:ChatRoteiro',
          endpoint: '/roteiros/chat',
          erro: err?.message || 'Erro no chat IA',
          stack_trace: err?.stack || '',
          payload_resumo: { destino: roteiro.destino, idioma },
          idioma,
        },
        userId,
      );
      setErroChat('Não foi possível consultar a IA agora. Tente novamente em instantes.');
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div
      className="card trip-chat"
      style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '0.5rem',
        }}
      >
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>
          <MessagesSquare /> Converse com o guia
        </h3>
        <span className="badge badge-info" style={{ fontSize: '0.75rem' }}>
          {idioma}
        </span>
      </div>

      {/* Preferências de Diálogo */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
          gap: '0.6rem',
        }}
      >
        <div>
          <label htmlFor="chatRitmo" className="form-label" style={{ fontSize: '0.78rem' }}>
            Ritmo de Viagem
          </label>
          <select
            id="chatRitmo"
            className="form-select"
            value={ritmoViagem}
            onChange={(e) => setRitmoViagem(e.target.value)}
          >
            {RITMOS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="chatAcompanhantes" className="form-label" style={{ fontSize: '0.78rem' }}>
            Acompanhantes
          </label>
          <select
            id="chatAcompanhantes"
            className="form-select"
            value={acompanhantes}
            onChange={(e) => setAcompanhantes(e.target.value)}
          >
            {ACOMPANHANTES.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="chatGastronomia" className="form-label" style={{ fontSize: '0.78rem' }}>
            Gastronomia
          </label>
          <select
            id="chatGastronomia"
            className="form-select"
            value={gastronomia}
            onChange={(e) => setGastronomia(e.target.value)}
          >
            {GASTRONOMIAS.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Histórico de Mensagens */}
      <div
        ref={log}
        role="log"
        tabIndex={0}
        aria-live="polite"
        aria-label="Histórico da conversa com o assistente"
        style={{
          background: 'var(--bg-secondary)',
          borderRadius: 'var(--radius-sm)',
          padding: '0.75rem',
          minHeight: 80,
          maxHeight: 210,
          overflowY: 'auto',
          display: 'flex',
          flexDirection: 'column',
          gap: '0.6rem',
          border: '1px solid var(--border-color)',
        }}
      >
        {historico.length === 0 ? (
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', margin: 0 }}>
            Converse com a IA para personalizar seu roteiro em <b>{roteiro.destino}</b> considerando
            seu ritmo, acompanhantes e preferências gastronômicas.
          </p>
        ) : (
          historico.map((item, idx) => (
            <div
              key={idx}
              style={{
                alignSelf: item.role === 'user' ? 'flex-end' : 'flex-start',
                maxWidth: '85%',
                padding: '0.55rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: item.role === 'user' ? 'var(--accent-primary)' : 'var(--bg-card)',
                color: item.role === 'user' ? 'var(--accent-primary-text)' : 'var(--text-primary)',
                border: item.role === 'user' ? 'none' : '1px solid var(--border-color)',
                fontSize: '0.88rem',
                lineHeight: 1.5,
                whiteSpace: 'pre-wrap',
              }}
            >
              {item.content}
              {item.role === 'assistant' && (
                <small style={{ display: 'block', marginTop: '0.35rem', opacity: 0.8 }}>
                  {item.diagnostico?.provedor === 'gemini'
                    ? item.diagnostico.status === 'online'
                      ? `Gemini · ${item.diagnostico.modelo}`
                      : 'Gemini · resposta parcial'
                    : item.diagnostico?.provedor === 'local'
                      ? `Resposta local de contingência · ${item.diagnostico.motivo || 'motivo não informado'}`
                      : 'Origem da resposta não confirmada'}
                </small>
              )}
            </div>
          ))
        )}
      </div>

      {erroChat && (
        <div role="alert" style={{ fontSize: '0.8rem', color: 'var(--accent-danger)' }}>
          {erroChat}
        </div>
      )}

      {/* Formulário de Envio */}
      <form
        onSubmit={handleEnviar}
        aria-busy={enviando}
        style={{ display: 'flex', gap: '8px', alignItems: 'center' }}
      >
        <label htmlFor="chatMensagemInput" className="sr-only">
          Mensagem para o assistente de roteiro
        </label>
        <input
          id="chatMensagemInput"
          type="text"
          className="form-input"
          placeholder={`Pergunte ou peça ajustes para ${roteiro.destino}...`}
          value={mensagem}
          onChange={(e) => setMensagem(e.target.value)}
          disabled={enviando}
          style={{ flex: '1 1 180px', marginBottom: 0 }}
        />
        <button
          type="submit"
          className="btn-primary"
          disabled={enviando || !mensagem.trim()}
          aria-busy={enviando}
          style={{ width: 'auto', padding: '8px 16px' }}
        >
          {enviando ? 'Pensando...' : 'Enviar'}
        </button>
      </form>
    </div>
  );
}
