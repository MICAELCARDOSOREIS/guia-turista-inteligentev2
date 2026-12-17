export const API_BASE_URL = globalThis.GUIA_CONFIG?.api || import.meta.env.VITE_API_URL ||
  (import.meta.env.PROD ? '/api/v1' : 'http://localhost:8001/api/v1');

export const GOOGLE_CLIENT_ID =
  globalThis.GUIA_CONFIG?.google ||
  import.meta.env.VITE_GOOGLE_CLIENT_ID ||
  '';

export const APP_CONFIG = {
  TITULO: 'Guia do Turista Inteligente',
  VERSAO: '2.0.0',
  PORTA_API: 8001,
  PORTA_FRONT: 5173,
};
