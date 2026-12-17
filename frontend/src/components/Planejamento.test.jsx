import { it, expect, vi, afterEach } from 'vitest';
import { render, screen, fireEvent, act, renderHook } from '@testing-library/react';
import RoteiroForm from './RoteiroForm';
import { useViagem } from '../hooks/useViagem';
import { consumirStreamGuiaSSE } from '../services/api';

vi.mock('../services/geolocation', () => ({
  obterLocalizacaoAtual: vi.fn().mockResolvedValue({ fallback: true, lat: -5, lon: -42 }),
  filtrarDestinosPorRaio: vi.fn(),
}));
vi.mock('../services/api', () => ({
  planejarViagemApi: vi.fn().mockResolvedValue({ data: { id: 'nova', destino: 'Parnaíba' } }),
  obterMinhasViagensApi: vi.fn().mockResolvedValue({ data: [] }),
  consumirStreamGuiaSSE: vi.fn(),
}));

afterEach(() => vi.clearAllMocks());
const botao = (name) => screen.getByRole('button', { name });
const mudar = (el, value) => fireEvent.change(el, { target: { value } });

it('inverte a rota, escolhe uma sugestão e envia os ajustes de viagem', () => {
  const enviar = vi.fn();
  render(<RoteiroForm onSubmit={enviar} />);
  fireEvent.click(botao(/Inverter origem/));
  expect(screen.getByLabelText('Município de Origem')).toHaveValue('Parnaíba');
  fireEvent.click(botao(/Selecionar destino Fortaleza/));
  expect(screen.getByLabelText('Município de Destino')).toHaveFocus();
  expect(screen.getByLabelText('UF de Destino')).toHaveValue('CE');
  fireEvent.click(botao('Ajustar veículo'));
  fireEvent.click(botao('100% Elétrico'));
  mudar(screen.getByLabelText('Preço (R$/kWh)'), '1.25');
  mudar(screen.getByLabelText(/Viajantes para/), '4');
  fireEvent.click(botao('Combustão'));
  fireEvent.click(botao('100% Elétrico'));
  fireEvent.click(botao('Criar roteiro'));
  expect(enviar).toHaveBeenCalledWith(
    expect.objectContaining({
      destino_cidade: 'Fortaleza',
      tipo_propulsao: 'ev',
      preco_unidade_energia: 1.25,
    }),
    4,
  );
});

it('bloqueia origem e destino iguais e direciona o foco', () => {
  const enviar = vi.fn();
  render(<RoteiroForm onSubmit={enviar} />);
  const destino = screen.getByLabelText('Município de Destino');
  mudar(destino, ' teresina ');
  fireEvent.click(botao('Criar roteiro'));
  expect(screen.getByRole('alert')).toHaveTextContent('diferente');
  expect(destino).toHaveFocus();
  expect(enviar).not.toHaveBeenCalled();
});

it('mantém o planejamento manual quando o GPS é recusado', async () => {
  render(<RoteiroForm />);
  fireEvent.click(botao('Perto de mim'));
  expect(await screen.findByRole('alert')).toHaveTextContent('permissão');
  expect(botao('Criar roteiro')).toBeEnabled();
});

it('ignora texto atrasado ao abrir outra viagem', async () => {
  const { result } = renderHook(() => useViagem('usuario', vi.fn()));
  await act(async () => {
    await result.current.planejarViagem({});
  });
  const escrever = consumirStreamGuiaSSE.mock.calls[0][1];
  act(() => escrever('início'));
  expect(result.current.textoGuiaStream).toBe('início');
  act(() => result.current.setRoteiroAtual({ id: 'anterior' }));
  act(() => escrever('trecho atrasado'));
  expect(result.current.textoGuiaStream).toBe('');
  expect(result.current.roteiroAtual.id).toBe('anterior');
});
