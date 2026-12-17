import { describe, expect, it } from 'vitest';
import {
  escolherPostoRecomendado,
  formatarMunicipio,
  localidadePosto,
} from './postoRecomendado';

const basePosto = (overrides = {}) => ({
  lat: -4.27,
  lon: -41.77,
  cnpj: '12345678000199',
  nome: 'POSTO BASE',
  municipio: 'PIRIPIRI',
  uf: 'PI',
  combustiveis: ['GASOLINA C COMUM'],
  data_obtencao: '18/11/2019',
  distancia_rota_km: 0.2,
  ...overrides,
});

describe('formatarMunicipio', () => {
  it('converte municipality em title-case sem mexer em nomes já formatados', () => {
    expect(formatarMunicipio('CAMPO MAIOR')).toBe('Campo Maior');
    expect(formatarMunicipio('SÃO JOÃO DO PIAUÍ')).toBe('São João do Piauí');
    expect(formatarMunicipio('Parnaíba')).toBe('Parnaíba');
  });

  it('monta a localidade com UF', () => {
    expect(localidadePosto({ municipio: 'ALTOS', uf: 'pi' })).toBe('Altos/PI');
  });
});

describe('escolherPostoRecomendado', () => {
  it('prefere o posto oficial próximo ao meio do trajeto, não o primeiro da lista', () => {
    const inicio = basePosto({
      nome: 'POSTO NO INÍCIO',
      cnpj: '1',
      km_parada: 1.1,
      municipio: 'TERESINA',
      lat: -5.09,
      lon: -42.8,
    });
    const meio = basePosto({
      nome: 'POSTO DO MEIO',
      cnpj: '2',
      km_parada: 165,
      municipio: 'CAMPO MAIOR',
      lat: -4.27,
      lon: -41.77,
    });

    const recomendacao = escolherPostoRecomendado({
      postosAnp: [inicio, meio],
      distanciaTotalKm: 330.5,
    });

    expect(recomendacao.tipo).toBe('oficial');
    expect(recomendacao.posto.nome).toBe('POSTO DO MEIO');
  });

  it('deduplica o mesmo posto presente nas duas listas', () => {
    const posto = basePosto({ km_parada: 160 });
    const recomendacao = escolherPostoRecomendado({
      postosAnp: [posto],
      paradasRecarga: [posto],
      distanciaTotalKm: 320,
    });

    expect(recomendacao.tipo).toBe('oficial');
    expect(recomendacao.posto.nome).toBe('POSTO BASE');
  });

  it('usa ponto estimado para veículo elétrico e sinaliza a ressalva', () => {
    const oficial = basePosto({ km_parada: 150 });
    const estimado = basePosto({
      nome: 'PONTO ESTIMADO',
      cnpj: undefined,
      km_parada: 160,
      fonte: 'estimativa',
      lat: -4.3,
      lon: -41.8,
    });

    const recomendacao = escolherPostoRecomendado({
      postosAnp: [oficial],
      paradasRecarga: [estimado],
      distanciaTotalKm: 320,
      veiculoEletrico: true,
    });

    expect(recomendacao.tipo).toBe('estimado');
    expect(recomendacao.posto.nome).toBe('PONTO ESTIMADO');
  });

  it('retorna null quando não há ponto com coordenadas válidas', () => {
    expect(
      escolherPostoRecomendado({
        postosAnp: [{ nome: 'SEM COORDENADA' }],
        distanciaTotalKm: 320,
      }),
    ).toBeNull();
  });
});
