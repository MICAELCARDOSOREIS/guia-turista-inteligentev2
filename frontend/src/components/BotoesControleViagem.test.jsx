import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import React from 'react';

const { despacharRoteiroApi, reportarErroDlqApi } = vi.hoisted(() => ({
  despacharRoteiroApi: vi.fn(),
  reportarErroDlqApi: vi.fn(),
}));

vi.mock('../services/api', () => ({ despacharRoteiroApi, reportarErroDlqApi }));

import BotoesControleViagem from './BotoesControleViagem';

describe('BotoesControleViagem', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('informa que o aceite do despacho não confirma a entrega', async () => {
    despacharRoteiroApi.mockResolvedValue({
      data: { status: 'solicitado', entrega_confirmada: false },
    });

    render(
      <BotoesControleViagem
        roteiro={{ id: 'roteiro-1', origem: 'Teresina', destino: 'Parnaíba', guia: 'Roteiro' }}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Enviar por WhatsApp' }));
    fireEvent.change(screen.getByLabelText('WhatsApp de destino'), {
      target: { value: '+5586999990000' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));

    expect(await screen.findByRole('status')).toHaveTextContent(/entrega não confirmada/i);
  });
});
