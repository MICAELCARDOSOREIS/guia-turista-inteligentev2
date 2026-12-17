import { describe, expect, it } from 'vitest';
import { avisoAnp, resumoParadas } from './paradasRota';
import { escolherPostoRecomendado } from './postoRecomendado';

describe('resumoParadas', () => {
  it('destaca a ausência de paradas como diferencial quando a autonomia cobre o trajeto', () => {
    expect(resumoParadas(0, 'Parnaíba - PI')).toEqual({
      rotulo: 'Sem paradas',
      titulo: 'A autonomia calculada cobre o trajeto até Parnaíba - PI sem paradas de recarga.',
    });
  });

  it('pluraliza corretamente quando há paradas', () => {
    expect(resumoParadas(1, 'Piripiri - PI').rotulo).toBe('1 parada sugerida');
    expect(resumoParadas(3, 'Piripiri - PI').rotulo).toBe('3 paradas sugeridas');
  });
});

describe('avisoAnp', () => {
  const base = {
    destino: 'Parnaíba - PI',
    origem: 'Teresina - PI',
    status: 'consultado',
    postosAnp: [],
    paradas: 0,
  };

  it('cita origem e destino mesmo quando nenhum posto oficial é encontrado', () => {
    const aviso = avisoAnp(base);
    expect(aviso).toMatch(/Entre Teresina - PI e Parnaíba - PI/);
    expect(aviso).toMatch(/não encontrou postos oficiais/);
    expect(aviso).toMatch(/cobre o percurso sem paradas/);
  });

  it('nomeia o posto recomendado, sua localidade e o km da rota', () => {
    const postosAnp = [
      {
        nome: 'POSTO NO INÍCIO',
        municipio: 'TERESINA',
        uf: 'PI',
        km_parada: 1.1,
        cnpj: '1',
        lat: -5.09,
        lon: -42.8,
      },
      {
        nome: 'POSTO DO MEIO',
        municipio: 'CAMPO MAIOR',
        uf: 'PI',
        km_parada: 165,
        cnpj: '2',
        lat: -4.27,
        lon: -41.77,
      },
    ];
    const recomendacao = escolherPostoRecomendado({
      postosAnp,
      distanciaTotalKm: 330.5,
    });
    const aviso = avisoAnp({ ...base, postosAnp, recomendacao });

    expect(aviso).toMatch(/2 postos oficiais/);
    expect(aviso).toMatch(/em Teresina\/PI, Campo Maior\/PI/);
    expect(aviso).toMatch(/Sugestão do guia: POSTO DO MEIO em Campo Maior\/PI, no km 165 da rota/);
    expect(aviso).toMatch(/perto do meio do trajeto/);
    expect(aviso).not.toMatch(/POSTO NO INÍCIO/);
    expect(aviso).not.toMatch(/primeiro da lista/i);
    expect(aviso).toMatch(/não inclui avaliações nem horários/);
  });

  it('mantém a ressalva de estimativa quando a recomendação não é oficial', () => {
    const paradas = [
      {
        nome: 'PONTO ESTIMADO',
        municipio: 'ALTOS',
        uf: 'PI',
        lat: -5.0,
        lon: -42.0,
        km_parada: 160,
        fonte: 'estimativa',
      },
    ];
    const recomendacao = escolherPostoRecomendado({
      paradasRecarga: paradas,
      distanciaTotalKm: 320,
    });
    const aviso = avisoAnp({ ...base, recomendacao });

    expect(aviso).toMatch(/Sugestão do guia: PONTO ESTIMADO em Altos\/PI/);
    expect(aviso).toMatch(/não confirmado pela ANP/);
  });

  it('não apresenta paradas estimadas como estabelecimentos confirmados quando a ANP falha', () => {
    expect(avisoAnp({ ...base, status: 'indisponivel', paradas: 2 })).toMatch(
      /estimativas de autonomia, não estabelecimentos confirmados/,
    );
  });

  it('explica a ausência de cadastro de eletropostos para veículos elétricos', () => {
    expect(avisoAnp({ ...base, veiculoEletrico: true })).toMatch(
      /ANP não mantém cadastro de eletropostos/,
    );
  });
});
