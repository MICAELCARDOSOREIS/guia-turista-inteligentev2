import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import React from 'react';

vi.mock('leaflet', () => {
  const layerGroup = {
    addTo: vi.fn(() => layerGroup),
    clearLayers: vi.fn(),
  };
  const map = {
    setView: vi.fn(() => map),
    fitBounds: vi.fn(),
  };
  return {
    default: {
      map: vi.fn(() => map),
      tileLayer: vi.fn(() => ({ addTo: vi.fn() })),
      layerGroup: vi.fn(() => layerGroup),
      polyline: vi.fn(() => ({
        addTo: vi.fn(() => ({ getBounds: vi.fn(() => [[0, 0], [1, 1]]) })),
        getBounds: vi.fn(() => [[0, 0], [1, 1]]),
      })),
      marker: vi.fn(() => ({
        bindPopup: vi.fn().mockReturnThis(),
        addTo: vi.fn().mockReturnThis(),
      })),
      divIcon: vi.fn((opts) => opts),
    },
  };
});

vi.mock('../services/api', () => ({
  setIdiomaApi: vi.fn(),
  reportarErroDlqApi: vi.fn().mockResolvedValue({ data: { status: 'accepted' } }),
  obterMinhasViagensApi: vi.fn().mockResolvedValue({ data: [] }),
  calcularCustosApi: vi.fn().mockResolvedValue({ data: {} }),
  despacharRoteiroApi: vi.fn().mockResolvedValue({ data: { status: 'agendado' } }),
}));

import { ativar } from '../services/visitanteStorage';
import App from '../App';
import Header from './Header';
import Toast from './Toast';
import RoteiroForm from './RoteiroForm';

describe('Acessibilidade Fluent 2 Web & WCAG 2.2 AA', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('App.jsx possui skip-link para #conteudo-principal e landmark main com id="conteudo-principal"', async () => {
    ativar({ token: 'tok_test', usuario: {
      user_id: 'guest_test', is_visitante: true, expiraEm: Date.now() + 7200000,
    } });
    render(<App />);

    const skipLink = await screen.findByRole('link', { name: /Pular para o conteúdo principal/i });
    expect(skipLink).toBeDefined();
    expect(skipLink.getAttribute('href')).toBe('#conteudo-principal');
    expect(skipLink.className).toContain('skip-link');

    const mainLandmark = screen.getByRole('main');
    expect(mainLandmark).toBeDefined();
    expect(mainLandmark.getAttribute('id')).toBe('conteudo-principal');
  });

  it('Header.jsx possui botão de tema com aria-pressed e SVG decorativo com aria-hidden="true"', () => {
    const usuarioMock = { user_id: 'usr_1', nome: 'Roger QA', is_visitante: false };

    const { container, rerender } = render(
      <Header
        usuario={usuarioMock}
        googleSalvo={null}
        theme="light"
        onToggleTheme={vi.fn()}
        onMudarVisitante={vi.fn()}
        onRestaurarGoogle={vi.fn()}
        onLogout={vi.fn()}
      />
    );

    const svgLogo = container.querySelector('header svg');
    expect(svgLogo).not.toBeNull();
    expect(svgLogo.getAttribute('aria-hidden')).toBe('true');

    const btnTemaLight = screen.getByRole('button', { name: /Alternar Tema Claro\/Escuro/i });
    expect(btnTemaLight.getAttribute('aria-pressed')).toBe('false');

    rerender(
      <Header
        usuario={usuarioMock}
        googleSalvo={null}
        theme="dark"
        onToggleTheme={vi.fn()}
        onMudarVisitante={vi.fn()}
        onRestaurarGoogle={vi.fn()}
        onLogout={vi.fn()}
      />
    );

    const btnTemaDark = screen.getByRole('button', { name: /Alternar Tema Claro\/Escuro/i });
    expect(btnTemaDark.getAttribute('aria-pressed')).toBe('true');
  });

  it('Toast.jsx usa role="status", aria-live="polite" e botão fechar com aria-label', () => {
    const onRemoveMock = vi.fn();
    const toastsMock = [
      { id: 't_1', tipo: 'success', mensagem: 'Roteiro planejado com sucesso!' },
    ];

    render(<Toast toasts={toastsMock} onRemove={onRemoveMock} />);

    const statusToast = screen.getByRole('status');
    expect(statusToast).toBeDefined();
    expect(statusToast.getAttribute('aria-live')).toBe('polite');
    expect(statusToast.textContent).toContain('Roteiro planejado com sucesso!');

    const btnFechar = screen.getByRole('button', {
      name: /Fechar notificação: Roteiro planejado com sucesso!/i,
    });
    expect(btnFechar).toBeDefined();
    fireEvent.click(btnFechar);
    expect(onRemoveMock).toHaveBeenCalledWith('t_1');
  });

  it('RoteiroForm.jsx possui labels associados (getByLabelText) e aria-busy quando carregando=true', () => {
    const { container, rerender } = render(
      <RoteiroForm onSubmit={vi.fn()} carregando={false} />
    );

    expect(screen.getByLabelText(/Município de Origem/i)).toBeDefined();
    expect(screen.getByLabelText(/UF de Origem/i)).toBeDefined();
    expect(screen.getByLabelText(/Município de Destino/i)).toBeDefined();
    expect(screen.getByLabelText(/UF de Destino/i)).toBeDefined();

    const formIdle = container.querySelector('form');
    expect(formIdle).not.toBeNull();
    expect(formIdle.getAttribute('aria-busy')).toBe('false');

    rerender(<RoteiroForm onSubmit={vi.fn()} carregando={true} />);
    const formBusy = container.querySelector('form');
    expect(formBusy.getAttribute('aria-busy')).toBe('true');
  });
});
