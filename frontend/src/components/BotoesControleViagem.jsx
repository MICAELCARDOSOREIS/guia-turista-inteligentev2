import React, { useState } from 'react';
import { despacharRoteiroApi, reportarErroDlqApi } from '../services/api';

export default function BotoesControleViagem({
  roteiro,
  userId = 'guest_anonimo',
  idioma = 'pt-BR',
  textoGuiaStream = '',
  onDespachar,
  despachando = false,
}) {
  const [canalAtivo, setCanalAtivo] = useState(null);
  const [destinatario, setDestinatario] = useState('');
  const [enviandoLocal, setEnviandoLocal] = useState(false);
  const [statusEnvio, setStatusEnvio] = useState(null);

  if (!roteiro) return null;

  const emEnvio = despachando || enviandoLocal;

  const handleAbrirGoogleMaps = () => {
    const origemEnc = encodeURIComponent(roteiro.origem);
    const destinoEnc = encodeURIComponent(roteiro.destino);
    const url = `https://www.google.com/maps/dir/?api=1&origin=${origemEnc}&destination=${destinoEnc}&travelmode=driving`;
    window.open(url, '_blank', 'noopener,noreferrer');
  };

  const handleSelecionarCanal = (canal) => {
    setStatusEnvio(null);
    setCanalAtivo((prev) => (prev === canal ? null : canal));
  };

  const handleEnviarMulticanal = async (e) => {
    e.preventDefault();
    if (!canalAtivo || emEnvio) return;

    const dest = destinatario.trim();
    if (!dest || dest.length < 3) {
      setStatusEnvio({
        tipo: 'error',
        mensagem:
          canalAtivo === 'email'
            ? 'Informe um endereço de e-mail válido.'
            : 'Informe um número de WhatsApp válido com DDD.',
      });
      return;
    }

    const payload = {
      roteiro_id: String(roteiro.id || `${roteiro.origem}-${roteiro.destino}`),
      canal: canalAtivo,
      destinatario: destinatario.trim(),
      destino: roteiro.destino,
      guia_texto: (textoGuiaStream || roteiro.guia || '').trim() || `Roteiro de viagem: ${roteiro.origem} para ${roteiro.destino}`,
      idioma,
    };

    setEnviandoLocal(true);
    setStatusEnvio(null);
    try {
      if (onDespachar) {
        await onDespachar(payload);
      } else {
        await despacharRoteiroApi(payload, userId, idioma);
      }
      setStatusEnvio({
        tipo: 'success',
        mensagem: `Roteiro despachado via ${canalAtivo === 'email' ? 'E-mail' : 'WhatsApp'} para ${destinatario.trim()}.`,
      });
      setDestinatario('');
      setCanalAtivo(null);
    } catch (err) {
      if (!onDespachar) {
        reportarErroDlqApi(
          {
            origem: 'frontend:BotoesControleViagem',
            endpoint: '/roteiros/despachar',
            erro: err?.message || 'Erro ao despachar roteiro',
            stack_trace: err?.stack || '',
            payload_resumo: { canal: canalAtivo, destino: roteiro.destino },
            idioma,
          },
          userId
        );
      }
      setStatusEnvio({
        tipo: 'error',
        mensagem: 'Falha ao despachar roteiro. O incidente foi reportado.',
      });
    } finally {
      setEnviandoLocal(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '0.5rem' }}>
        <button
          type="button"
          onClick={handleAbrirGoogleMaps}
          className="btn-outline"
          style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.4rem', fontSize: '0.8rem' }}
        >
          🗺️ Abrir no Maps
        </button>

        <button
          type="button"
          onClick={() => handleSelecionarCanal('email')}
          className="btn-outline"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '0.4rem',
            fontSize: '0.8rem',
            color: 'var(--accent-primary)',
            borderColor: canalAtivo === 'email' ? 'var(--accent-primary)' : 'var(--border-color)',
            background: canalAtivo === 'email' ? 'rgba(56, 189, 248, 0.12)' : 'transparent',
          }}
        >
          📧 Enviar por E-mail
        </button>

        <button
          type="button"
          onClick={() => handleSelecionarCanal('whatsapp')}
          className="btn-outline"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '0.4rem',
            fontSize: '0.8rem',
            color: '#22c55e',
            borderColor: canalAtivo === 'whatsapp' ? '#22c55e' : 'var(--border-color)',
            background: canalAtivo === 'whatsapp' ? 'rgba(34, 197, 94, 0.12)' : 'transparent',
          }}
        >
          💬 Enviar por WhatsApp
        </button>
      </div>

      {canalAtivo && (
        <form
          onSubmit={handleEnviarMulticanal}
          aria-busy={emEnvio}
          noValidate
          style={{
            display: 'flex',
            gap: '8px',
            alignItems: 'center',
            background: 'var(--bg-secondary)',
            padding: '8px',
            borderRadius: 'var(--radius-sm)',
            border: '1px solid var(--border-color)',
          }}
        >
          <label htmlFor="destinatarioMulticanal" className="sr-only">
            {canalAtivo === 'email' ? 'E-mail de destino' : 'WhatsApp de destino'}
          </label>
          <input
            id="destinatarioMulticanal"
            type={canalAtivo === 'email' ? 'email' : 'tel'}
            className="form-input"
            placeholder={
              canalAtivo === 'email'
                ? 'Digite o e-mail de destino...'
                : 'Digite o WhatsApp com DDD (ex: 86999990000)...'
            }
            value={destinatario}
            onChange={(e) => setDestinatario(e.target.value)}
            required
            style={{ flex: 1, marginBottom: 0 }}
          />
          <button
            type="submit"
            className="btn-primary"
            disabled={emEnvio}
            aria-busy={emEnvio}
            style={{ width: 'auto', padding: '8px 16px' }}
          >
            {emEnvio ? 'Enviando...' : 'Despachar'}
          </button>
        </form>
      )}

      {statusEnvio && (
        <div
          role={statusEnvio.tipo === 'error' ? 'alert' : 'status'}
          aria-live={statusEnvio.tipo === 'error' ? 'assertive' : 'polite'}
          style={{
            fontSize: '0.85rem',
            padding: '8px 12px',
            borderRadius: 'var(--radius-sm)',
            background: statusEnvio.tipo === 'success' ? 'rgba(16, 124, 16, 0.12)' : 'rgba(197, 15, 31, 0.12)',
            color: statusEnvio.tipo === 'success' ? 'var(--accent-secondary)' : 'var(--accent-danger)',
          }}
        >
          {statusEnvio.mensagem}
        </div>
      )}
    </div>
  );
}
