import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';

const { enviarMensagemChatApi, reportarErroDlqApi } = vi.hoisted(() => ({
  enviarMensagemChatApi: vi.fn(),
  reportarErroDlqApi: vi.fn(),
}));

vi.mock('../services/api', () => ({ enviarMensagemChatApi, reportarErroDlqApi }));

import ChatRoteiro from './ChatRoteiro';

describe('ChatRoteiro', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('identifica claramente quando a resposta veio do gerador local', async () => {
    enviarMensagemChatApi.mockResolvedValue({
      data: {
        resposta: 'Sugestão local',
        diagnostico_ia: {
          provedor: 'local',
          status: 'contingencia',
          motivo: 'chave_nao_configurada',
        },
      },
    });

    render(<ChatRoteiro roteiro={{ id: 'roteiro-1', destino: 'Piripiri' }} />);
    fireEvent.change(screen.getByLabelText('Mensagem para o assistente de roteiro'), {
      target: { value: 'O que visitar?' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));

    expect(await screen.findByText('Sugestão local')).toBeDefined();
    expect(screen.getByText(/Sugestão local do guia · IA externa indisponível/)).toBeDefined();
    expect(screen.queryByText(/chave_nao_configurada/)).toBeNull();
  });

  it('não inventa uma resposta quando a API retorna conteúdo vazio', async () => {
    enviarMensagemChatApi.mockResolvedValue({ data: { resposta: '' } });

    render(<ChatRoteiro roteiro={{ id: 'roteiro-1', destino: 'Piripiri' }} />);
    fireEvent.change(screen.getByLabelText('Mensagem para o assistente de roteiro'), {
      target: { value: 'O que visitar?' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));

    await waitFor(() => expect(screen.getByRole('alert')).toBeDefined());
    expect(screen.queryByText('Roteiro ajustado conforme suas preferências.')).toBeNull();
    expect(reportarErroDlqApi).toHaveBeenCalled();
  });
});
