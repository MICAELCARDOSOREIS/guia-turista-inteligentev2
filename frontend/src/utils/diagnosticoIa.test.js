import { describe, expect, it } from 'vitest';
import { rotuloOrigemResposta } from './diagnosticoIa';

describe('rotuloOrigemResposta', () => {
  it('exibe uma sugestão local amigável sem expor o motivo técnico', () => {
    expect(
      rotuloOrigemResposta({
        provedor: 'local',
        status: 'contingencia',
        motivo: 'chave_nao_configurada',
      }),
    ).toBe('Sugestão local do guia · IA externa indisponível');
  });

  it('distingue erro de rede e resposta vazia', () => {
    expect(rotuloOrigemResposta({ provedor: 'local', motivo: 'falha_de_rede_ou_resposta' })).toBe(
      'Sugestão local do guia · IA externa temporariamente fora do ar',
    );
    expect(rotuloOrigemResposta({ provedor: 'local', motivo: 'resposta_vazia' })).toBe(
      'Sugestão local do guia · IA externa sem resposta útil',
    );
  });

  it('continua atribuindo respostas reais somente ao Gemini', () => {
    expect(rotuloOrigemResposta({ provedor: 'gemini', status: 'online', modelo: 'gemini-2.5-flash' })).toBe(
      'Gemini · gemini-2.5-flash',
    );
    expect(rotuloOrigemResposta({ provedor: 'gemini', status: 'parcial' })).toBe(
      'Gemini · resposta parcial',
    );
  });

  it('não inventa origem quando o diagnóstico é ausente', () => {
    expect(rotuloOrigemResposta(null)).toBe('Origem da resposta não confirmada');
  });
});
