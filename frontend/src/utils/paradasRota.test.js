import { describe, expect, it } from 'vitest';
import { avisoAnp, resumoParadas } from './paradasRota';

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
    expect(avisoAnp(base)).toMatch(/Entre Teresina - PI e Parnaíba - PI/);
    expect(avisoAnp(base)).toMatch(/não encontrou postos oficiais/);
    expect(avisoAnp(base)).toMatch(/cobre o percurso sem paradas/);
    expect(avisoAnp(base)).toMatch(/não inclui avaliações/);
  });

  it('nomeia o posto e o município quando a consulta encontra revendedores', () => {
    const aviso = avisoAnp({
      ...base,
      postosAnp: [{ nome: 'POSTO DELTA LTDA', municipio: 'Parnaíba', uf: 'PI' }],
    });
    expect(aviso).toMatch(/1 posto oficial/);
    expect(aviso).toMatch(/em Parnaíba\/PI/);
    expect(aviso).toMatch(/POSTO DELTA LTDA/);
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
