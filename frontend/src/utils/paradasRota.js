/**
 * Copy contextual das paradas e da consulta à ANP.
 *
 * A mensagem varia conforme o destino e o resultado da consulta oficial:
 * nunca transforma parada estimada em estabelecimento confirmado.
 */

function listarLocalidades(postos) {
  const vistos = new Set();
  const localidades = [];
  for (const posto of postos) {
    const municipio = String(posto?.municipio || '').trim();
    if (!municipio || vistos.has(municipio.toLowerCase())) continue;
    vistos.add(municipio.toLowerCase());
    localidades.push(posto.uf ? `${municipio}/${posto.uf}` : municipio);
    if (localidades.length === 3) break;
  }
  return localidades;
}

export function resumoParadas(paradas, destino) {
  if (!paradas) {
    return {
      rotulo: 'Sem paradas',
      titulo: `A autonomia calculada cobre o trajeto até ${destino} sem paradas de recarga.`,
    };
  }
  return {
    rotulo: `${paradas} ${paradas === 1 ? 'parada sugerida' : 'paradas sugeridas'}`,
    titulo: 'Paradas calculadas pela autonomia do veículo; podem não ser postos confirmados.',
  };
}

export function avisoAnp({ destino, origem, status, postosAnp = [], paradas = 0, veiculoEletrico = false }) {
  if (veiculoEletrico || status === 'eletropostos_indisponiveis') {
    return `Para ${destino}, os pontos de recarga são estimados: a ANP não mantém cadastro de eletropostos.`;
  }

  if (status === 'indisponivel') {
    return `A consulta à ANP falhou para o trecho até ${destino}. As paradas exibidas são estimativas de autonomia, não estabelecimentos confirmados.`;
  }

  if (status !== 'consultado') {
    return `A consulta oficial à ANP depende das UFs de origem e destino; não foi possível validar postos até ${destino}.`;
  }

  if (postosAnp.length === 0) {
    const paradasTexto = paradas
      ? `As ${paradas} ${paradas === 1 ? 'parada sugerida é' : 'paradas sugeridas são'} estimativas de autonomia, não estabelecimentos confirmados.`
      : 'A autonomia calculada cobre o percurso sem paradas.';
    return `Entre ${origem} e ${destino}, a consulta à ANP não encontrou postos oficiais no trajeto. ${paradasTexto} A base oficial não inclui avaliações.`;
  }

  const quantidade = postosAnp.length;
  const localidades = listarLocalidades(postosAnp);
  const onde = localidades.length ? ` em ${localidades.join(', ')}` : ' próximos ao trajeto';
  const primeiro = postosAnp[0]?.nome || postosAnp[0]?.razao_social;
  const destaque = primeiro ? ` O primeiro da lista é ${primeiro}.` : '';
  return (
    `Entre ${origem} e ${destino}, a ANP aponta ${quantidade} ${
      quantidade === 1 ? 'posto oficial' : 'postos oficiais'
    } no trajeto${onde}.${destaque} A base oficial não inclui avaliações nem horários — confirme no local.`
  );
}
