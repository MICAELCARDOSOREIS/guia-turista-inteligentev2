/**
 * Cliente HTTP assíncrono para consumo da API REST e leitor de fluxos SSE via Fetch API.
 */

import { sessaoAtual } from './visitanteStorage';
import { API_BASE_URL } from '../config';

let idiomaAtual = 'pt-BR';

export function setIdiomaApi(idioma) {
  if (idioma) {
    idiomaAtual = idioma;
  }
}

export function getIdiomaApi() {
  return idiomaAtual;
}

/**
 * Dispara requisição REST propagando Accept-Language e identificação do usuário.
 */
async function request(endpoint, options = {}, userId = 'guest_anonimo', idioma = idiomaAtual) {
  const url = `${API_BASE_URL}${endpoint}`;
  const token = sessaoAtual()?.token;
  const headers = {
    'Content-Type': 'application/json',
    ...(token && { Authorization: 'Bearer ' + token }),
    'Accept-Language': idioma || idiomaAtual,
    ...(options.headers || {}),
  };

  const inicio = performance.now();
  const response = await fetch(url, { ...options, headers });
  const duracaoFrontMs = Math.round(performance.now() - inicio);

  if (response.status === 401 && token && token === sessaoAtual()?.token) {
    window.dispatchEvent(new Event('guia:sessao-invalida'));
  }
  if (!response.ok) {
    let erroDetalhe = 'Erro ao processar requisição';
    try {
      const errJson = await response.json();
      erroDetalhe = errJson.detail || erroDetalhe;
    } catch (_) {
      erroDetalhe = response.statusText || erroDetalhe;
    }
    const error = new Error(erroDetalhe);
    error.status = response.status;
    error.duracaoFrontMs = duracaoFrontMs;
    throw error;
  }

  const data = await response.json();
  return {
    data,
    meta: {
      duracaoFrontMs,
      status: response.status,
    },
  };
}

export async function planejarViagemApi(payload, userId, idioma = idiomaAtual) {
  const idiomaReq = idioma || payload?.idioma || idiomaAtual;
  return request('/roteiros/planejar', {
    method: 'POST',
    body: JSON.stringify({ ...payload, idioma: idiomaReq }),
  }, userId, idiomaReq);
}

export async function obterMapaRotaApi(payload, userId, idioma = idiomaAtual) {
  return request('/roteiros/mapa-rota', {
    method: 'POST',
    body: JSON.stringify(payload),
  }, userId, idioma);
}

export async function calcularCustosApi(payload, userId, idioma = idiomaAtual) {
  return request('/roteiros/custos', {
    method: 'POST',
    body: JSON.stringify(payload),
  }, userId, idioma);
}

export async function obterMinhasViagensApi(userId, idioma = idiomaAtual) {
  return request('/roteiros/minhas-viagens', { method: 'GET' }, userId, idioma);
}

export async function excluirViagemApi(roteiroId, userId, idioma = idiomaAtual) {
  return request(`/roteiros/${roteiroId}`, { method: 'DELETE' }, userId, idioma);
}

export async function marcarVisitaApi(roteiroId, atrativo, visitado, userId, idioma = idiomaAtual) {
  return request(`/roteiros/${roteiroId}/visitas`, {
    method: 'PATCH',
    body: JSON.stringify({ atrativo, visitado }),
  }, userId, idioma);
}

export async function enviarMensagemChatApi(payload, userId = 'guest_anonimo', idioma = idiomaAtual) {
  const idiomaReq = idioma || payload?.idioma || idiomaAtual;
  const gastronomiaArr = Array.isArray(payload?.gastronomia)
    ? payload.gastronomia
    : payload?.gastronomia
      ? [payload.gastronomia]
      : [];
  return request('/roteiros/chat', {
    method: 'POST',
    body: JSON.stringify({ ...payload, gastronomia: gastronomiaArr, idioma: idiomaReq }),
  }, userId, idiomaReq);
}

export async function despacharRoteiroApi(payload, userId = 'guest_anonimo', idioma = idiomaAtual) {
  const idiomaReq = idioma || payload?.idioma || idiomaAtual;
  return request('/roteiros/despachar', {
    method: 'POST',
    body: JSON.stringify({ ...payload, idioma: idiomaReq }),
  }, userId, idiomaReq);
}

export async function reportarErroDlqApi(payload, userId = 'guest_anonimo') {
  try {
    const url = `${API_BASE_URL}/suporte/dlq`;
    const resumo =
      payload?.payload_resumo && typeof payload.payload_resumo === 'object' && !Array.isArray(payload.payload_resumo)
        ? payload.payload_resumo
        : payload?.payload_resumo
          ? { resumo: String(payload.payload_resumo) }
          : {};
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept-Language': idiomaAtual,
      },
      body: JSON.stringify({
        origem: payload?.origem || 'frontend_spa',
        endpoint: payload?.endpoint || '/',
        erro: String(payload?.erro || 'Erro desconhecido'),
        stack_trace: payload?.stack_trace || '',
        payload_resumo: resumo,
        idioma: payload?.idioma || idiomaAtual,
      }),
    });
    if (!res.ok) return null;
    return await res.json();
  } catch (_) {
    return null;
  }
}

/**
 * Consome fluxo em tempo real de Server-Sent Events (SSE) via ReadableStream.
 */
export async function consumirStreamGuiaSSE(payload, onChunk, onDone, onError, idioma = idiomaAtual) {
  const url = `${API_BASE_URL}/roteiros/stream-guia`;
  const idiomaReq = idioma || payload?.idioma || idiomaAtual;
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + sessaoAtual()?.token,
        'Accept-Language': idiomaReq,
      },
      body: JSON.stringify({ ...payload, idioma: idiomaReq }),
    });

    if (!response.ok) {
      throw new Error(`Falha no streaming SSE: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const linhas = buffer.split('\n\n');
      buffer = linhas.pop() || '';

      for (const linha of linhas) {
        if (linha.startsWith('data: ')) {
          {
            const parsed = JSON.parse(linha.substring(6));
            if (parsed.error) throw new Error(parsed.error);
            if (parsed.chunk) {
              onChunk(parsed.chunk);
            }
            if (parsed.done) {
              await reader.cancel();
              onDone(parsed.diagnostico_ia);
              return;
            }
          }
        }
      }
    }
    throw new Error("Conexão interrompida antes de concluir o guia.");
  } catch (err) {
    if (onError) onError(err);
  }
}
