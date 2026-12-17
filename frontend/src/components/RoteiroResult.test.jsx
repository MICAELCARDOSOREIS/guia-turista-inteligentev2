import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import RoteiroResult from './RoteiroResult';

vi.mock('./MapaRota', () => ({ default: () => <div>Mapa do trajeto</div> }));
const roteiro = {
  destino: 'Fortaleza - CE',
  atrativos_sugeridos: ['Praia de Iracema'],
  gastronomia_sugerida: ['Baião de dois'],
  clima: { temperatura: 27.5, condicao: 'Sol' },
  guia: 'Conheça Fortaleza.\n**Dia 1**\nManhã: Praia\nTarde: Museu\n\n**Dia 2**\nNoite: Forró',
};
afterEach(() => vi.unstubAllGlobals());
const aba = (name) => screen.getByRole('tab', { name });
it('mostra só o dia escolhido e conserva a seleção ao trocar de aba', () => {
  render(<RoteiroResult roteiro={roteiro} />);
  expect(screen.getByText('Praia')).toBeVisible();
  expect(screen.queryByText('Forró')).toBeNull();
  expect(screen.queryByText(/\*\*/)).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Dia 2' }));
  expect(screen.getByText('Forró')).toBeVisible();
  expect(screen.queryByText('Praia')).toBeNull();
  fireEvent.keyDown(aba('Roteiro'), { key: 'ArrowRight' });
  expect(aba('Lugares')).toHaveFocus();
  expect(screen.getByText('Baião de dois')).toBeVisible();
  expect(screen.getByText('Forró')).not.toBeVisible();
  fireEvent.click(aba('Roteiro'));
  expect(screen.getByText('Forró')).toBeVisible();
});
it('em tela estreita alterna mapa e chat e preserva o rascunho', () => {
  vi.stubGlobal('matchMedia', () => ({
    matches: true,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  render(<RoteiroResult roteiro={roteiro} />);
  expect(aba('Mapa')).toHaveAttribute('aria-selected', 'true');
  fireEvent.click(aba('Chat'));
  expect(screen.getByText('Mapa do trajeto')).not.toBeVisible();
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Onde almoçar?' } });
  fireEvent.click(aba('Mapa'));
  expect(screen.getByText('Mapa do trajeto')).toBeVisible();
  fireEvent.click(aba('Chat'));
  expect(screen.getByRole('textbox')).toHaveValue('Onde almoçar?');
});
it('preserva um guia sem divisões de dia e omite a aba sem atrações', () => {
  render(<RoteiroResult roteiro={{ guia: 'Uma dica local' }} />);
  expect(screen.getByText('Uma dica local')).toBeVisible();
  expect(screen.queryByRole('tab', { name: 'Lugares' })).toBeNull();
});
