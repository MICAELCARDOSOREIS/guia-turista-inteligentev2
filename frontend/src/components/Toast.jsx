import React from 'react';

export default function Toast({ toasts, onRemove }) {
  if (!toasts.length) return null;

  return (
    <div className="toast-container" role="region" aria-label="Notificações" aria-live="polite">
      {toasts.map((t) => {
        const bgCor =
          t.tipo === 'success'
            ? 'var(--accent-secondary)'
            : t.tipo === 'error'
            ? 'var(--accent-danger)'
            : t.tipo === 'warning'
            ? 'var(--accent-warning)'
            : 'var(--accent-primary)';

        return (
          <div
            key={t.id}
            className="toast"
            role="status"
            aria-live="polite"
            style={{ borderLeft: `4px solid ${bgCor}` }}
          >
            <span style={{ flex: 1, fontSize: '0.9rem' }}>{t.mensagem}</span>
            <button
              type="button"
              onClick={() => onRemove(t.id)}
              style={{
                background: 'transparent',
                color: 'var(--text-secondary)',
                fontSize: '1.25rem',
                minWidth: '44px',
                minHeight: '44px',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
              aria-label={`Fechar notificação: ${t.mensagem}`}
            >
              ×
            </button>
          </div>
        );
      })}
    </div>
  );
}
