import { Route, Clock3, Fuel, MapPin, Mountain, Wallet, ChevronDown } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { calcularCustosApi } from '../services/api';
import BotoesControleViagem from './BotoesControleViagem';
import { avisoAnp, resumoParadas } from '../utils/paradasRota';
import { chavePosto, escolherPostoRecomendado, localidadePosto } from '../utils/postoRecomendado';

function escapeHtml(valor) {
  return String(valor ?? '').replace(/[&<>"']/g, (caractere) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  })[caractere]);
}

export default function MapaRota({
  roteiro,
  userId,
  idioma = 'pt-BR',
  textoGuiaStream = '',
  onDespachar,
  despachando = false,
  viajantes = 1,
  visivel = true,
}) {
  const mapRef = useRef(null);
  const leafletInstance = useRef(null);
  const polylineLayer = useRef(null);
  const markersLayer = useRef(null);

  const [passageiros, setPassageiros] = useState(viajantes);
  const [custosAtuais, setCustosAtuais] = useState(null);

  const recomendacao = useMemo(
    () =>
      escolherPostoRecomendado({
        postosAnp: roteiro?.postos_anp,
        paradasRecarga: roteiro?.paradas_recarga,
        distanciaTotalKm: roteiro?.rota?.distancia_km,
        veiculoEletrico: roteiro?.custos?.tipo_propulsao === 'ev',
      }),
    [roteiro],
  );

  useEffect(() => {
    if (!roteiro?.custos) return;
    setCustosAtuais(roteiro.custos);
  }, [roteiro]);

  // Recalcula custos quando muda número de passageiros
  useEffect(() => {
    if (!roteiro) return;
    let atual = true;
    const atualizarCustos = async () => {
      try {
        const payload = {
          distancia_km: roteiro.rota.distancia_km,
          tipo_propulsao: roteiro.custos.tipo_propulsao,
          consumo_medio: roteiro.custos.consumo_nominal,
          preco_unidade: roteiro.custos.preco_unidade,
          uf_origem: roteiro.origem.split('-')[1]?.trim() || 'PI',
          uf_destino: roteiro.destino.split('-')[1]?.trim() || 'PI',
          num_passageiros: passageiros,
        };
        const res = await calcularCustosApi(payload, userId);
        if (atual) setCustosAtuais(res.data);
      } catch {
        if (atual) setCustosAtuais(roteiro.custos);
      }
    };
    atualizarCustos();
    return () => {
      atual = false;
    };
  }, [passageiros, roteiro, userId]);

  const temRoteiro = visivel && Boolean(roteiro);

  // Inicializa e limpa instância Leaflet quando o container do mapa monta/desmonta
  useEffect(() => {
    if (!temRoteiro || !mapRef.current) return;

    const animar = !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const map = L.map(mapRef.current, {
      zoomAnimation: animar,
      fadeAnimation: animar,
      scrollWheelZoom: false,
    }).setView([-4.0, -42.0], 7);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);

    polylineLayer.current = L.layerGroup().addTo(map);
    markersLayer.current = L.layerGroup().addTo(map);
    leafletInstance.current = map;

    const rafId = requestAnimationFrame(() => {
      map.invalidateSize?.();
    });

    return () => {
      cancelAnimationFrame(rafId);
      map.remove?.();
      leafletInstance.current = null;
      polylineLayer.current = null;
      markersLayer.current = null;
    };
  }, [temRoteiro]);

  // Atualiza traçado e marcadores no mapa Leaflet
  useEffect(() => {
    const map = leafletInstance.current;
    if (!map || !polylineLayer.current || !markersLayer.current) return;

    polylineLayer.current.clearLayers();
    markersLayer.current.clearLayers();

    if (!roteiro?.rota?.coordinates?.length) return;

    const coords = roteiro.rota.coordinates.map((c) => [c[1], c[0]]);

    // Desenha traçado da rodovia
    const polyline = L.polyline(coords, {
      color: '#006d5e',
      weight: 5,
      opacity: 0.85,
    }).addTo(polylineLayer.current);

    map.invalidateSize?.();
    map.fitBounds(polyline.getBounds(), { animate: false, padding: [30, 30] });

    // Marcadores de origem e destino usam divIcon para não depender dos PNGs padrão do Leaflet.
    const extremos = [
      {
        coordenadas: coords[0],
        letra: 'O',
        tipo: 'origem',
        rotulo: `Origem: ${roteiro.origem}`,
        popup: `<b>Partida:</b> ${escapeHtml(roteiro.origem)}`,
      },
      {
        coordenadas: coords[coords.length - 1],
        letra: 'D',
        tipo: 'destino',
        rotulo: `Destino: ${roteiro.destino}`,
        popup: `<b>Destino:</b> ${escapeHtml(roteiro.destino)}`,
      },
    ];
    extremos.forEach(({ coordenadas, letra, tipo, rotulo, popup }) => {
      const icone = L.divIcon({
        className: 'route-endpoint-icon',
        html: `<span class="route-endpoint-marker route-endpoint-marker--${tipo}" aria-hidden="true">${letra}</span><span class="sr-only">${escapeHtml(rotulo)}</span>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15],
      });
      L.marker(coordenadas, { icon: icone, title: rotulo })
        .bindPopup(popup)
        .addTo(markersLayer.current);
    });

    // Marcadores de postos ANP (pop-up ativado exclusivamente por clique via bindPopup, sem hover tooltip)
    const vistos = new Set();
    const chaveRecomendado = recomendacao?.posto ? chavePosto(recomendacao.posto) : null;
    const todosPostos = [...(roteiro.paradas_recarga || []), ...(roteiro.postos_anp || [])];
    const postosAnp = recomendacao?.posto
      ? [recomendacao.posto, ...todosPostos.filter((p) => chavePosto(p) !== chaveRecomendado)]
      : todosPostos;
    postosAnp.forEach((p) => {
      if (p.lat == null || p.lon == null || !Number.isFinite(Number(p.lat)) || !Number.isFinite(Number(p.lon))) return;
      const chave = p.cnpj || `${p.lat},${p.lon},${p.fonte}`;
      if (vistos.has(chave)) return;
      vistos.add(chave);
      const destaque = Boolean(chaveRecomendado) && chavePosto(p) === chaveRecomendado;
      const estabelecimentoAnp = p.fonte === 'ANP';
      const iconeHtml = destaque ? '★' : p.tipo?.includes('recarga') ? '⚡' : '⛽';
      const customIcon = L.divIcon({
        className: `custom-map-icon${destaque ? ' posto-recomendado-icon' : ''}`,
        html: `<div style="background:${destaque ? 'var(--accent-primary)' : 'var(--bg-secondary)'}; border:2px solid ${destaque ? '#fff' : 'var(--accent-warning)'}; border-radius:50%; width:${destaque ? 34 : 28}px; height:${destaque ? 34 : 28}px; display:flex; align-items:center; justify-content:center; font-size:${destaque ? 17 : 14}px; color:${destaque ? '#fff' : 'inherit'}; box-shadow:var(--shadow-md);">${iconeHtml}</div>`,
        iconSize: [destaque ? 34 : 28, destaque ? 34 : 28],
      });

      const combustiveisTexto =
        Array.isArray(p.combustiveis) && p.combustiveis.length > 0
          ? p.combustiveis.join(', ')
          : (typeof p.combustiveis === 'string' && p.combustiveis) || 'Não informado';

      const popupHtml = `
        <div class="posto-anp-popup" style="min-width:210px; line-height:1.45;">
          ${destaque ? '<div class="posto-recomendado-popup"><b>★ Sugestão do guia</b><br/><small>Escolhido por estar perto do meio do trajeto.</small></div>' : ''}
          <strong>${escapeHtml(p.nome || p.razao_social || 'Parada de viagem')}</strong><br/>
          ${estabelecimentoAnp
            ? `<span><b>Cadastro:</b> API oficial da ANP</span><br/>
               ${p.cnpj ? `<span><b>CNPJ:</b> ${escapeHtml(p.cnpj)}</span><br/>` : ''}
               ${p.endereco ? `<span><b>Endereço:</b> ${escapeHtml(p.endereco)}</span><br/>` : ''}
               <span><b>Município:</b> ${escapeHtml(p.municipio || '')}${p.uf ? `/${escapeHtml(p.uf)}` : ''}</span><br/>
               <span><b>Produtos:</b> ${escapeHtml(combustiveisTexto)}</span>
               ${p.distribuidora ? `<br/><span><b>Distribuidora:</b> ${escapeHtml(p.distribuidora)}</span>` : ''}
               ${p.data_publicacao ? `<br/><small>Publicação ANP: ${escapeHtml(p.data_publicacao)}</small>` : ''}`
            : '<span>Local estimado para planejar a parada; não representa um estabelecimento confirmado.</span>'}
          <br/><small>${escapeHtml(p.tipo || '')}${p.tempo_estimado_min != null ? ` • ${escapeHtml(p.tempo_estimado_min)} min estimados` : ''}${p.reserva_restante_pct != null ? ` • Reserva ${escapeHtml(p.reserva_restante_pct)}%` : ''}</small>
        </div>
      `;

      L.marker([p.lat, p.lon], {
        icon: customIcon,
        title: destaque ? `Posto recomendado: ${p.nome || p.razao_social || 'parada sugerida'}` : undefined,
        zIndexOffset: destaque ? 1000 : 0,
      })
        .bindPopup(popupHtml)
        .addTo(markersLayer.current);
    });
  }, [roteiro, temRoteiro, recomendacao]);

  if (!roteiro) {
    return (
      <div
        className="card"
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          minHeight: 380,
          textAlign: 'center',
        }}
      >
        <p style={{ color: 'var(--text-muted)', fontSize: '1.1rem' }}>
          🗺️ Preencha os parâmetros e clique em <b>Planejar Roteiro</b> para renderizar o mapa
          interativo, altimetria e postos estratégicos.
        </p>
      </div>
    );
  }

  const { rota, altimetria, custos } = roteiro;
  const custosExibicao = custosAtuais || custos || { custo_total: 0 };

  const moeda = (valor) =>
    valor?.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }) ?? '—';
  const paradas = roteiro.paradas_recarga?.length || 0;
  const listaPostosAnp = roteiro.postos_anp || [];
  const postosAnp = listaPostosAnp.length;
  const desnivel = altimetria?.desnivel_liquido_m;
  const diagnosticoAnp = roteiro.diagnostico_anp;
  const veiculoEletrico = custos?.tipo_propulsao === 'ev';
  const resumo = resumoParadas(paradas, roteiro.destino);
  const posto = recomendacao?.posto;
  const oficial = recomendacao?.tipo === 'oficial';
  const recolherAviso = oficial && postosAnp > 0 && diagnosticoAnp?.status === 'consultado' && !veiculoEletrico;
  const combustiveis = Array.isArray(posto?.combustiveis) ? posto.combustiveis : [];
  const aviso = avisoAnp({
    destino: roteiro.destino,
    origem: roteiro.origem,
    status: diagnosticoAnp?.status,
    postosAnp: listaPostosAnp,
    paradas,
    veiculoEletrico,
    recomendacao: recolherAviso ? null : recomendacao,
  });
  return (
    <div className="card route-box">
      <div className="metrics">
        <span>
          <Route size={17} />
          {rota.distancia_km.toLocaleString('pt-BR')} km
        </span>
        <span>
          <Clock3 size={17} />
          {rota.duracao_formatada}
        </span>
        <span title={resumo.titulo}>
          <Fuel size={17} />
          {resumo.rotulo}
        </span>
        {diagnosticoAnp?.status === 'consultado' && !veiculoEletrico && (
          <span title={`Postos oficiais da ANP no trajeto até ${roteiro.destino}.`}>
            <MapPin size={17} />
            {postosAnp} {postosAnp === 1 ? 'posto ANP no mapa' : 'postos ANP no mapa'}
          </span>
        )}
        {desnivel != null && (
          <span title="Desnível">
            <Mountain size={17} />
            {desnivel > 0 ? '+' : ''}
            {desnivel.toLocaleString('pt-BR')} m
          </span>
        )}
      </div>
      <div ref={mapRef} className="map-container" role="region" aria-label="Mapa do trajeto" />
      {posto && (
        <div className="posto-recomendado" role="status">
          <strong>
            <span className="posto-recomendado-icone" aria-hidden="true">★</span>
            {oficial ? 'Posto recomendado no mapa' : 'Parada estimada'}
          </strong>
          <p>{posto.nome || posto.razao_social || 'Parada sugerida'}</p>
          <small>
            {localidadePosto(posto)}
            {posto.km_parada != null && Number.isFinite(Number(posto.km_parada))
              ? ` · km ${Number(posto.km_parada).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} da rota`
              : ''}
          </small>
          {posto.endereco && <small>{posto.endereco}</small>}
          {oficial ? (
            <small>Perto do meio do trajeto. Confirme o horário antes de sair.</small>
          ) : (
            <small>Estimativa de autonomia. Confirme a disponibilidade no local.</small>
          )}
          {combustiveis.length > 0 && (
            <details>
              <summary>Combustíveis ({combustiveis.length})</summary>
              <ul>
                {combustiveis.map((item, i) => <li key={i}>{item}</li>)}
              </ul>
            </details>
          )}
        </div>
      )}
      {diagnosticoAnp && (recolherAviso ? (
        <details className="route-info">
          <summary>Sobre os dados da ANP</summary>
          <small>{aviso}</small>
        </details>
      ) : <small role="status">{aviso}</small>)}
      <BotoesControleViagem
        roteiro={roteiro}
        userId={userId}
        idioma={idioma}
        textoGuiaStream={textoGuiaStream}
        onDespachar={onDespachar}
        despachando={despachando}
      />
      <details className="route-info" name="detalhes-rota">
        <summary>
          <Wallet size={18} />
          Custos e divisão <strong>{moeda(custosExibicao.custo_total)}</strong>
          <ChevronDown size={17} />
        </summary>
        <div className="costs">
          <span>Energia ou combustível</span>
          <b>{moeda(custosExibicao.custo_combustivel_ou_energia)}</b>
          <span>Pedágios previstos</span>
          <b>{moeda(custosExibicao.custo_pedagios)}</b>
          <label htmlFor="passageirosInput">Dividir entre</label>
          <select
            id="passageirosInput"
            className="form-select"
            value={passageiros}
            onChange={(e) => setPassageiros(Number(e.target.value))}
          >
            {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
              <option key={n} value={n}>
                {n} {n === 1 ? 'viajante' : 'viajantes'}
              </option>
            ))}
          </select>
          <b>Por pessoa</b>
          <strong aria-live="polite">{moeda(custosExibicao.custo_total / passageiros)}</strong>
        </div>
      </details>
      {(altimetria || rota.rotas_alternativas?.length > 1) && (
        <details name="detalhes-rota" className="route-info">
          <summary>
            <Mountain size={18} />
            Detalhes da rota
            <ChevronDown size={17} />
          </summary>
          {rota.rotas_alternativas?.length > 1 && (
            <div className="route-options">
              {rota.rotas_alternativas.map((alt) => (
                <p key={alt.id}>
                  {alt.nome} · {alt.distancia_km.toLocaleString('pt-BR')} km · {alt.duracao_min} min
                </p>
              ))}
              <small>O mapa e os custos correspondem ao trajeto principal.</small>
            </div>
          )}
          {altimetria && (
            <div style={{ padding: '1rem', background: 'var(--bg-card)' }}>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))',
                  gap: '0.75rem',
                  marginBottom: '1rem',
                }}
              >
                <div>
                  <small style={{ color: 'var(--text-secondary)' }}>Ganho de Subida:</small>
                  <div style={{ fontWeight: 700, color: 'var(--accent-danger)' }}>
                    +{altimetria?.ganho_elevacao_m} m
                  </div>
                </div>
                <div>
                  <small style={{ color: 'var(--text-secondary)' }}>Perda de Descida:</small>
                  <div style={{ fontWeight: 700, color: 'var(--accent-secondary)' }}>
                    -{altimetria?.perda_elevacao_m} m
                  </div>
                </div>
                <div>
                  <small style={{ color: 'var(--text-secondary)' }}>Altitude Máxima:</small>
                  <div style={{ fontWeight: 700 }}>{altimetria?.altitude_maxima_m} m</div>
                </div>
                <div>
                  <small style={{ color: 'var(--text-secondary)' }}>Penalização Consumo:</small>
                  <div style={{ fontWeight: 700, color: 'var(--accent-warning)' }}>
                    +{altimetria?.penalizacao_consumo_pct}%
                  </div>
                </div>
              </div>

              {/* Mini gráfico visual de altimetria */}
              <div
                style={{
                  display: 'flex',
                  alignItems: 'flex-end',
                  height: 70,
                  gap: 4,
                  background: 'var(--bg-secondary)',
                  padding: '6px',
                  borderRadius: 6,
                }}
              >
                {altimetria?.perfil?.map((p, idx) => {
                  const max = altimetria.altitude_maxima_m || 300;
                  const alturaBarra = Math.max((p.elevacao / max) * 100, 15);
                  return (
                    <div
                      key={idx}
                      title={`Km ${p.km}: ${p.elevacao}m`}
                      style={{
                        flex: 1,
                        height: `${alturaBarra}%`,
                        background: 'var(--accent-primary)',
                        opacity: 0.8,
                        borderRadius: '2px 2px 0 0',
                      }}
                    />
                  );
                })}
              </div>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  fontSize: '0.7rem',
                  color: 'var(--text-muted)',
                  marginTop: 4,
                }}
              >
                <span>Partida (0 km)</span>
                <span>Metade do Trajeto</span>
                <span>Chegada ({rota.distancia_km} km)</span>
              </div>
            </div>
          )}
        </details>
      )}
    </div>
  );
}
