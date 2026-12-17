/**
 * Escolha e formatação do posto que o guia destaca no mapa.
 *
 * O posto recomendado é sempre um registro real da ANP quando existe algum;
 * só cai para um ponto estimado quando não há cadastro oficial no trajeto.
 */

const PALAVRAS_MINUSculas = new Set(['de', 'da', 'do', 'das', 'dos', 'e']);

export function formatarMunicipio(valor) {
  const texto = String(valor || '').trim();
  if (!texto) return '';
  if (texto !== texto.toUpperCase()) return texto;
  return texto
    .toLowerCase()
    .split(/\s+/)
    .map((palavra, indice, partes) => {
      if (PALAVRAS_MINUSculas.has(palavra) && indice > 0 && indice < partes.length - 1) {
        return palavra;
      }
      return palavra.charAt(0).toUpperCase() + palavra.slice(1);
    })
    .join(' ');
}

export function localidadePosto(posto) {
  const municipio = formatarMunicipio(posto?.municipio);
  const uf = String(posto?.uf || '').trim().toUpperCase();
  if (!municipio) return uf || 'Local não informado';
  return uf ? `${municipio}/${uf}` : municipio;
}

export function chavePosto(posto) {
  if (posto?.cnpj) return posto.cnpj;
  return `${posto?.lat},${posto?.lon}`;
}

function recencia(data) {
  const partes = /(\d{2})\/(\d{2})\/(\d{4})/.exec(String(data || ''));
  if (!partes) return 0;
  return Math.min(Math.max((Number(partes[3]) - 2000) / 26, 0), 1);
}

function pontuar(posto, meioKm, distanciaTotalKm) {
  const km = Number(posto?.km_parada);
  const desvio = Number.isFinite(km) ? Math.abs(km - meioKm) / Math.max(distanciaTotalKm, 1) : 1;
  const foraDaRota = Math.min(Math.max(Number(posto?.distancia_rota_km ?? 0), 0), 6) / 6;
  const combustiveis = Array.isArray(posto?.combustiveis) ? posto.combustiveis.length : 0;
  const variedade = Math.min(combustiveis, 6) / 6;
  return desvio * 0.6 + foraDaRota * 0.25 - variedade * 0.1 - recencia(posto?.data_obtencao || posto?.data_publicacao) * 0.05;
}

function melhor(candidatos, meioKm, distanciaTotalKm) {
  return candidatos.reduce((atual, candidato) => {
    if (!atual) return candidato;
    return pontuar(candidato, meioKm, distanciaTotalKm) < pontuar(atual, meioKm, distanciaTotalKm)
      ? candidato
      : atual;
  }, null);
}

export function escolherPostoRecomendado({
  postosAnp = [],
  paradasRecarga = [],
  distanciaTotalKm = 0,
  veiculoEletrico = false,
}) {
  const meioKm = distanciaTotalKm / 2;
  const oficiais = new Map();
  for (const posto of [
    ...(Array.isArray(postosAnp) ? postosAnp : []),
    ...(Array.isArray(paradasRecarga) ? paradasRecarga : []).filter((p) => p?.fonte === 'ANP'),
  ]) {
    if (!Number.isFinite(Number(posto?.lat)) || !Number.isFinite(Number(posto?.lon))) continue;
    const chave = chavePosto(posto);
    if (!oficiais.has(chave)) oficiais.set(chave, posto);
  }

  if (!veiculoEletrico && oficiais.size > 0) {
    return { posto: melhor([...oficiais.values()], meioKm, distanciaTotalKm), tipo: 'oficial' };
  }

  const estimados = (Array.isArray(paradasRecarga) ? paradasRecarga : []).filter(
    (p) => p?.fonte !== 'ANP' && Number.isFinite(Number(p?.lat)) && Number.isFinite(Number(p?.lon)),
  );
  if (estimados.length > 0) {
    return { posto: melhor(estimados, meioKm, distanciaTotalKm), tipo: 'estimado' };
  }

  return null;
}
