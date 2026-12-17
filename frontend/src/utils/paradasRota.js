/**
 * Copy contextual das paradas e da consulta à ANP.
 *
 * A mensagem varia conforme o destino e o resultado da consulta oficial:
 * nunca transforma parada estimada em estabelecimento confirmado.
 */

import { localidadePosto } from './postoRecomendado.js';

function listarLocalidades(postos) {
  const vistos = new Set();
  const localidades = [];
  for (const posto of postos) {
    const localidade = localidadePosto(posto);
    const chave = localidade.toLowerCase();
    if (!localidade || localidade === 'Local não informado' || vistos.has(chave)) continue;
    vistos.add(chave);
    localidades.push(localidade);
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

export function avisoAnp({
  destino,
  origem,
  status,
  postosAnp = [],
  paradas = 0,
  veiculoEletrico = false,
  recomendacao,
}) {
  const trecho = `Entre ${origem || 'sua origem'} e ${destino || 'seu destino'}`;
  const secoes = [];
  const recomendar = Boolean(recomendacao?.posto);

  if (veiculoEletrico || status === 'eletropostos_indisponiveis') {
    secoes.push(`${trecho}, os pontos de recarga são estimados: a ANP não mantém cadastro de eletropostos.`);
  } else if (status === 'indisponivel') {
    secoes.push(
      `${trecho}, a consulta à ANP falhou. As paradas exibidas são estimativas de autonomia, não estabelecimentos confirmados.`,
    );
  } else if (status !== 'consultado') {
    secoes.push(
      `${trecho}, a consulta oficial à ANP depende das UFs de origem e destino; não foi possível validar postos no trajeto.`,
    );
  } else if (postosAnp.length === 0) {
    const paradasTexto = paradas
      ? `As ${paradas} ${paradas === 1 ? 'parada sugerida é' : 'paradas sugeridas são'} estimativas de autonomia, não estabelecimentos confirmados.`
      : 'A autonomia calculada cobre o percurso sem paradas.';
    secoes.push(
      `${trecho}, a consulta à ANP não encontrou postos oficiais no trajeto. ${paradasTexto}`,
    );
  } else {
    const quantidade = postosAnp.length;
    const localidades = listarLocalidades(postosAnp);
    const onde = localidades.length ? ` em ${localidades.join(', ')}` : ' próximos ao trajeto';
    secoes.push(
      `${trecho}, a ANP aponta ${quantidade} ${
        quantidade === 1 ? 'posto oficial' : 'postos oficiais'
      } no trajeto${onde}. A base oficial não inclui avaliações nem horários — confirme no local.`,
    );
  }

  if (recomendar) {
    const posto = recomendacao.posto;
    const km = Number(posto.km_parada);
    const trechoKm = Number.isFinite(km)
      ? `, no km ${km.toLocaleString('pt-BR', { maximumFractionDigits: 1 })} da rota`
      : '';
    if (recomendacao.tipo === 'oficial') {
      secoes.push(
        `Sugestão do guia: ${posto.nome || posto.razao_social || 'posto da ANP'} em ${localidadePosto(posto)}${trechoKm}, escolhido por estar perto do meio do trajeto e constar no cadastro oficial.`,
      );
    } else {
      secoes.push(
        `Sugestão do guia: ${posto.nome || 'ponto de recarga'} em ${localidadePosto(posto)}${trechoKm}. Este ponto é estimado pela autonomia do veículo, não confirmado pela ANP — confirme no local.`,
      );
    }
  }

  return secoes.join(' ');
}
