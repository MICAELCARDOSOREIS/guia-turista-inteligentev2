import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';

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
      codigo_simp: 'teste',
      nome: 'POSTO DE TESTE LTDA',
      tipo: 'Posto de combustível (cadastro ANP)',
      lat: -4.2736,
      lon: -41.7769,
      fonte: 'ANP',
      tempo_estimado_min: 15,
      reserva_restante_pct: 18,
      cnpj: '12345678000199',
      razao_social: 'POSTO DE TESTE LTDA',
      endereco: 'RODOVIA BR-343',
      data_publicacao: '01/01/2025',
      combustiveis: ['GASOLINA C COMUM'],
      municipio: 'Piripiri',
      uf: 'PI',
    },
  ],
  diagnostico_anp: { status: 'consultado', fonte: 'API oficial da ANP' },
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

  it('renderiza ícones acessíveis sem depender das imagens padrão do Leaflet', async () => {
    render(<MapaRota roteiro={ROTEIRO_MOCK} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    const extremos = markerMock.mock.calls.slice(0, 2);
    expect(extremos).toHaveLength(2);
    expect(extremos[0][1].icon.className).toBe('route-endpoint-icon');
    expect(extremos[0][1].icon.html).toContain('Origem: Teresina - PI');
    expect(extremos[1][1].icon.html).toContain('Destino: Parnaíba - PI');
    expect(extremos.every(([, options]) => options.title)).toBe(true);
    expect(extremos.some(([, options]) => options.icon.html.includes('<img'))).toBe(false);
  });

  it('renderiza dados oficiais ANP no pop-up por clique sem inventar avaliação ou tempo de autorização', async () => {
    render(<MapaRota roteiro={ROTEIRO_MOCK} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    // Deve usar bindPopup (clique) e nunca bindTooltip (hover)
    expect(bindTooltipMock).not.toHaveBeenCalled();

    const popupsHtml = bindPopupMock.mock.calls.map((call) => call[0]);
    const popupAnp = popupsHtml.find((html) => html.includes('posto-anp-popup'));
    expect(popupAnp).toBeDefined();
    expect(popupAnp).toContain('12345678000199');
    expect(popupAnp).toContain('Cadastro:</b> API oficial da ANP');
    expect(popupAnp).toContain('RODOVIA BR-343');
    expect(popupAnp).toContain('GASOLINA C COMUM');
    expect(popupAnp).not.toContain('Avaliação');
    expect(popupAnp).not.toContain('Tempo de autorização');
    const status = screen.getAllByRole('status').map((el) => el.textContent).join(' ');
    expect(status).toMatch(/Entre Teresina - PI e Parnaíba - PI/i);
    expect(status).toMatch(/não encontrou postos oficiais/i);
    expect(status).toMatch(/Sugestão do guia: POSTO DE TESTE LTDA/);
    expect(status).not.toMatch(/primeiro da lista/i);
    expect(status).not.toMatch(/eletropostos|recarga elétrica/i);
    expect(screen.getByText(/0 postos ANP no mapa/i)).toBeDefined();
    expect(screen.getByText(/Posto recomendado no mapa/i)).toBeDefined();
  });

  it('destaca postos oficiais e o destino quando a consulta encontra revendedores', async () => {
    const roteiroComPosto = {
      ...ROTEIRO_MOCK,
      postos_anp: [
        {
          ...ROTEIRO_MOCK.paradas_recarga[0],
          nome: 'POSTO DELTA LTDA',
          combustiveis: ['Gasolina comum', 'Etanol'],
          municipio: 'Parnaíba',
          uf: 'PI',
        },
      ],
    };

    render(<MapaRota roteiro={roteiroComPosto} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    const dados = screen.getByText('Sobre os dados da ANP').closest('details');
    expect(dados.open).toBe(false);
    expect(dados.textContent).toMatch(/1 posto oficial/i);
    expect(dados.textContent).toMatch(/não inclui avaliações/i);
    expect(dados.textContent).not.toContain('POSTO DELTA LTDA');
    expect(screen.getByText(/perto do meio do trajeto/i)).toBeDefined();
    const lista = screen.getByText('Combustíveis (2)');
    expect(lista.closest('details').open).toBe(false);
    lista.click();
    expect(lista.closest('details').open).toBe(true);
    expect(screen.getByText('Gasolina comum')).toBeDefined();

    const recomendado = markerMock.mock.calls.find(
      ([, options]) => options.title?.startsWith('Posto recomendado:'),
    );
    expect(recomendado).toBeDefined();
    expect(recomendado[1].icon.className).toContain('posto-recomendado-icon');
    expect(recomendado[1].zIndexOffset).toBe(1000);
    const popupRecomendado = bindPopupMock.mock.calls
      .map((call) => call[0])
      .find((html) => html.includes('Sugestão do guia'));
    expect(popupRecomendado).toContain('POSTO DELTA LTDA');
  });

  it('menciona eletropostos apenas para veículos elétricos', async () => {
    const roteiroEletrico = {
      ...ROTEIRO_MOCK,
      custos: { ...ROTEIRO_MOCK.custos, tipo_propulsao: 'ev' },
      diagnostico_anp: { status: 'eletropostos_indisponiveis', fonte: 'API oficial da ANP' },
      paradas_recarga: [
        {
          ...ROTEIRO_MOCK.paradas_recarga[0],
          nome: 'PONTO DE RECARGA ESTIMADO',
          cnpj: undefined,
          fonte: 'estimativa',
          km_parada: 150,
        },
      ],
    };

    render(<MapaRota roteiro={roteiroEletrico} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    const status = screen.getAllByRole('status').map((el) => el.textContent).join(' ');
    expect(status).toMatch(/pontos de recarga são estimados/i);
    expect(status).toMatch(/não mantém cadastro de eletropostos/i);
    expect(status).toMatch(/não confirmado pela ANP/i);
  });

  it('exibe cadastro ANP com campos reais quando não há parada planejada', async () => {
    const roteiroComFallbackAnp = {
      ...ROTEIRO_MOCK,
      paradas_recarga: [],
      postos_anp: [
        {
          ...ROTEIRO_MOCK.paradas_recarga[0],
          nome: 'POSTO DE TESTE VIZINHO LTDA',
          cnpj: '98765432000199',
          razao_social: 'POSTO DE TESTE VIZINHO LTDA',
        },
      ],
    };

    render(<MapaRota roteiro={roteiroComFallbackAnp} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    const popupsHtml = bindPopupMock.mock.calls.map((call) => call[0]);
    const popupAnp = popupsHtml.find((html) => html.includes('98765432000199'));
    expect(popupAnp).toBeDefined();
    expect(popupAnp).toContain('POSTO DE TESTE VIZINHO LTDA');
    expect(screen.getByText(/1 posto ANP no mapa/i)).toBeDefined();

    // Verifica badges limpos e controles de viagem sem poluição visual
    expect(screen.getByText(/330,5 km/i)).toBeDefined();
    expect(screen.getByText(/4h 30m/i)).toBeDefined();
    expect(screen.getByText(/Sem paradas/i)).toBeDefined();
    expect(screen.getByText(/Custos e divisão/i)).toBeDefined();
  });

  it('escapa conteúdo externo da ANP antes de interpolar no popup HTML', async () => {
    const roteiroComTextoExterno = {
      ...ROTEIRO_MOCK,
      paradas_recarga: [{
        ...ROTEIRO_MOCK.paradas_recarga[0],
        nome: '<img src=x onerror=alert(1)>',
        razao_social: '<script>alert(1)</script>',
        endereco: '<script>alert(1)</script>',
      }],
    };

    render(<MapaRota roteiro={roteiroComTextoExterno} userId="usr_teste" />);
    await waitFor(() => expect(bindPopupMock).toHaveBeenCalled());

    const popup = bindPopupMock.mock.calls.map((call) => call[0]).find((html) => html.includes('posto-anp-popup'));
    expect(popup).toContain('&lt;img');
    expect(popup).toContain('&lt;script&gt;');
    expect(popup).not.toContain('<script>');
  });
});
