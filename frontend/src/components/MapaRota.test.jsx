import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import React from 'react';

const { bindPopupMock, bindTooltipMock, markerMock, layerGroupMock, mapMock } = vi.hoisted(() => {
  const bindPopup = vi.fn();
  const bindTooltip = vi.fn();
  const markerInstance = {
    bindPopup: vi.fn((html) => {
      bindPopup(html);
      return markerInstance;
    }),
    bindTooltip: vi.fn((html) => {
      bindTooltip(html);
      return markerInstance;
    }),
    addTo: vi.fn(() => markerInstance),
  };
  const layerGroup = {
    addTo: vi.fn(() => layerGroup),
    clearLayers: vi.fn(),
  };
  const map = {
    setView: vi.fn(() => map),
    fitBounds: vi.fn(),
  };
  return {
    bindPopupMock: bindPopup,
    bindTooltipMock: bindTooltip,
    markerMock: vi.fn(() => markerInstance),
    layerGroupMock: vi.fn(() => layerGroup),
    mapMock: vi.fn(() => map),
  };
});

vi.mock('leaflet', () => ({
  default: {
    map: mapMock,
    tileLayer: vi.fn(() => ({ addTo: vi.fn() })),
    layerGroup: layerGroupMock,
    polyline: vi.fn(() => ({
      addTo: vi.fn(() => ({
        getBounds: vi.fn(() => [
          [0, 0],
          [1, 1],
        ]),
      })),
      getBounds: vi.fn(() => [
        [0, 0],
        [1, 1],
      ]),
    })),
    marker: markerMock,
    divIcon: vi.fn((opts) => opts),
  },
}));

vi.mock('../services/api', () => ({
  calcularCustosApi: vi.fn().mockResolvedValue({
    data: {
      custo_combustivel_ou_energia: 150.0,
      custo_pedagios: 12.0,
      custo_total: 162.0,
      custo_por_passageiro: 162.0,
    },
  }),
  despacharRoteiroApi: vi.fn().mockResolvedValue({ data: { status: 'agendado' } }),
  reportarErroDlqApi: vi.fn().mockResolvedValue({ data: { status: 'accepted' } }),
}));

import MapaRota from './MapaRota';

const ROTEIRO_MOCK = {
  id: 'rot_teste_anp',
  origem: 'Teresina - PI',
  destino: 'Parnaíba - PI',
  rota: {
    distancia_km: 330.5,
    duracao_formatada: '4h 30m',
    coordinates: [
      [-42.8016, -5.0892],
      [-41.7769, -4.2736],
      [-41.7582, -2.9195],
    ],
  },
  altimetria: {
    desnivel_liquido_m: -45,
    ganho_elevacao_m: 120,
    perda_elevacao_m: 165,
    altitude_maxima_m: 210,
    penalizacao_consumo_pct: 1.5,
    perfil: [
      { km: 0, elevacao: 72 },
      { km: 165, elevacao: 160 },
      { km: 330, elevacao: 12 },
    ],
  },
  custos: {
    tipo_propulsao: 'combustao',
    consumo_nominal: 12.0,
    preco_unidade: 5.89,
    custo_combustivel_ou_energia: 162.2,
    custo_pedagios: 0,
    custo_total: 162.2,
    custo_por_passageiro: 162.2,
  },
  paradas_recarga: [
    {
      km_parada: 160.0,
      nome: 'Posto Petrobras (Vibra) Piripiri Petecas BR-343 / BR-222',
      tipo: 'Posto de Combustível Rodoviário',
      lat: -4.25411,
      lon: -41.75785,
      tempo_estimado_min: 15,
      reserva_restante_pct: 18,
      cnpj: '06.596.928/0001-67',
      razao_social: 'PEDRO NERES DE BRITO',
      avaliacao: 4.9,
      tempo_autorizacao_anp: 24,
      autorizacao_anp: 'PR/PI0022355',
      combustiveis: ['Gasolina Comum', 'Gasolina Aditivada', 'Etanol', 'Diesel S10'],
      rodovia: 'BR-343',
      municipio: 'Piripiri',
      rank_regulatorio: 1,
    },
  ],
  postos_anp: [],
};

describe('Componente MapaRota', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('exibe estado vazio orientativo quando nenhum roteiro foi planejado', () => {
    render(<MapaRota roteiro={null} />);
    expect(screen.getByText(/Planejar Roteiro/i)).toBeDefined();
  });

  it('renderiza pop-up ANP completo por clique (bindPopup) e sem hover tooltip (higienização da UI)', async () => {
    render(<MapaRota roteiro={ROTEIRO_MOCK} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    // Deve usar bindPopup (clique) e nunca bindTooltip (hover)
    expect(bindTooltipMock).not.toHaveBeenCalled();

    const popupsHtml = bindPopupMock.mock.calls.map((call) => call[0]);
    const popupAnp = popupsHtml.find((html) => html.includes('posto-anp-popup'));
    expect(popupAnp).toBeDefined();
    expect(popupAnp).toContain('06.596.928/0001-67');
    expect(popupAnp).toContain('PEDRO NERES DE BRITO');
    expect(popupAnp).toContain('4.9');
    expect(popupAnp).toContain('24 anos');
    expect(popupAnp).toContain('PR/PI0022355');
    expect(popupAnp).toContain('Gasolina Comum, Gasolina Aditivada, Etanol, Diesel S10');
  });

  it('utiliza postos_anp quando paradas_recarga estiver vazio e exibe badges higienizados da UI', async () => {
    const roteiroComFallbackAnp = {
      ...ROTEIRO_MOCK,
      paradas_recarga: [],
      postos_anp: [
        {
          ...ROTEIRO_MOCK.paradas_recarga[0],
          nome: 'Posto Ipiranga Piripiri Av. Aderson Ferreira (BR-343)',
          cnpj: '08.610.759/0001-06',
          razao_social: 'S. P. PETROLEO E DERIVADOS LTDA',
        },
      ],
    };

    render(<MapaRota roteiro={roteiroComFallbackAnp} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    const popupsHtml = bindPopupMock.mock.calls.map((call) => call[0]);
    const popupAnp = popupsHtml.find((html) => html.includes('08.610.759/0001-06'));
    expect(popupAnp).toBeDefined();
    expect(popupAnp).toContain('S. P. PETROLEO E DERIVADOS LTDA');

    // Verifica badges limpos e controles de viagem sem poluição visual
    expect(screen.getByText(/330,5 km/i)).toBeDefined();
    expect(screen.getByText(/4h 30m/i)).toBeDefined();
    expect(screen.getByText(/0 Paradas Sugeridas/i)).toBeDefined();
    expect(screen.getByText(/Custos e divisão/i)).toBeDefined();
  });
});
