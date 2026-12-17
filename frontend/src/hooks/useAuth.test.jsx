import { afterEach, expect, it, vi } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useAuth } from './useAuth';
import { obterMinhasViagensApi } from '../services/api';

const resposta = (dados) => ({ ok: true, json: async () => dados });
const login = (token, is_visitante) => resposta({
  token, usuario: { user_id: token + '_id', is_visitante, expira_em_segundos: 7200 },
});

afterEach(() => {
  vi.unstubAllGlobals();
  sessionStorage.clear();
});

it('inicia visitante, autentica Google, troca a sessão e revoga ao sair', async () => {
  const fetch = vi.fn()
    .mockResolvedValueOnce(login('visitante', true))
    .mockResolvedValueOnce(login('google', false))
    .mockResolvedValueOnce(resposta([]))
    .mockResolvedValueOnce(login('temporario', true))
    .mockResolvedValueOnce(resposta({}))
    .mockResolvedValueOnce(login('novo', true));
  vi.stubGlobal('fetch', fetch);
  const { result } = renderHook(useAuth);
  await waitFor(() => expect(result.current.usuario?.is_visitante).toBe(true));
  await act(() => result.current.loginGoogleSucesso({ credential: 'google-id-token' }));
  expect(fetch.mock.calls[1][1].body).toBe('{"credential":"google-id-token"}');
  await obterMinhasViagensApi('outro');
  expect(fetch.mock.calls[2][1].headers.Authorization).toBe('Bearer google');
  expect(fetch.mock.calls[2][1].headers).not.toHaveProperty('X-User-Id');
  await act(() => result.current.mudarParaModoVisitante());
  expect(result.current.usuario.user_id).toBe('temporario_id');
  act(() => result.current.restaurarUsuarioGoogle());
  expect(result.current.usuario.user_id).toBe('google_id');
  await act(() => result.current.logoutCompleto());
  expect(fetch.mock.calls[4][0]).toMatch(/auth\/logout$/);
  expect(fetch.mock.calls[4][1].headers.Authorization).toBe('Bearer google');
  await waitFor(() => expect(result.current.usuario?.user_id).toBe('novo_id'));
});
