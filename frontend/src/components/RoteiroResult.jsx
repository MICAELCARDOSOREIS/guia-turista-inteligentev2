import { useEffect, useState } from 'react';
import {
  CloudSun,
  BookOpen,
  MapPin,
  Check,
  Utensils,
  MessagesSquare,
  Map,
  Sunrise,
  Sun,
  Moon,
} from 'lucide-react';
import ChatRoteiro from './ChatRoteiro';
import MapaRota from './MapaRota';

const consulta = '(max-width: 930px)';
const abas = [
  ['mapa', 'Mapa', Map],
  ['guia', 'Roteiro', BookOpen],
  ['locais', 'Lugares', MapPin],
  ['chat', 'Chat', MessagesSquare],
];
const turnos = { manhã: Sunrise, tarde: Sun, noite: Moon };

function separarDias(texto) {
  const dias = [];
  const abertura = [];
  for (const linha of texto.split(/\r?\n/)) {
    const limpa = linha
      .trim()
      .replace(/^#+\s*/, '')
      .replace(/\*\*/g, '');
    if (!limpa) continue;
    const dia = limpa.match(/^((?:dia|día|day|jour|tag|hari)\s+\d+)\b[\s:–—.-]*(.*)$/iu);
    if (dia) dias.push({ nome: dia[1], linhas: dia[2] ? [dia[2]] : [] });
    else (dias.at(-1)?.linhas ?? abertura).push(limpa);
  }
  return { dias, abertura };
}

function Diario({ texto, idioma, streaming, diagnostico }) {
  const [indice, selecionar] = useState(0);
  const { dias, abertura } = separarDias(texto);
  const atual = dias[indice] ? indice : 0;
  const linhas = dias[atual]?.linhas || [];
  return (
    <div className="daily" lang={idioma}>
      {dias.length > 0 && (
        <div className="days" role="group" aria-label="Dia do roteiro">
          {dias.map(({ nome }, i) => (
            <button key={i} aria-pressed={i === atual} onClick={() => selecionar(i)}>
              {nome}
            </button>
          ))}
        </div>
      )}
      {streaming && <small role="status">Preparando as dicas…</small>}
      {!streaming && (
        <small role="status">
          {diagnostico?.provedor === 'gemini'
            ? diagnostico.status === 'online'
              ? `Resposta gerada pelo Gemini (${diagnostico.modelo}).`
              : 'Resposta parcial do Gemini; a conexão foi interrompida.'
            : diagnostico?.provedor === 'local'
              ? `Resposta local de contingência (${diagnostico.motivo || 'motivo não informado'}).`
              : 'Origem desta resposta não confirmada.'}
        </small>
      )}
      <article key={atual} aria-label={dias[atual]?.nome || 'Guia de viagem'}>
        {atual === 0 && abertura.map((p, i) => <p key={i}>{p}</p>)}
        {linhas.map((p, i) => {
          const turno = p.match(/^(Manhã|Tarde|Noite)\s*[:–—-]\s*(.*)$/i);
          if (!turno) return <p key={i}>{p}</p>;
          const Icone = turnos[turno[1].toLowerCase()];
          return (
            <div className="period" key={i}>
              <Icone size={18} />
              <div>
                <strong>{turno[1]}</strong>
                <p>{turno[2]}</p>
              </div>
            </div>
          );
        })}
      </article>
    </div>
  );
}

export default function RoteiroResult(props) {
  const {
    roteiro,
    textoGuiaStream,
    streamingGuia,
    diagnosticoGuiaStream,
    onAlternarVisita,
    idioma = 'pt-BR',
    userId,
  } = props;
  const [compacto, setCompacto] = useState(() => !!window.matchMedia?.(consulta).matches);
  const [aba, selecionar] = useState(() => (compacto ? 'mapa' : 'guia'));
  useEffect(() => {
    const media = window.matchMedia?.(consulta);
    function mudar(e) {
      setCompacto(e.matches);
      if (!e.matches) selecionar((prev) => (prev === 'mapa' ? 'guia' : prev));
    }
    media?.addEventListener('change', mudar);
    return () => media?.removeEventListener('change', mudar);
  }, []);
  if (!roteiro) return null;
  const { clima, atrativos_sugeridos, gastronomia_sugerida, guia } = roteiro;
  const visitas = new Set(roteiro.atrativos_visitados);
  const locais = !!(atrativos_sugeridos?.length || gastronomia_sugerida?.length);
  const opcoes = abas.filter(([id]) => (id !== 'mapa' || compacto) && (id !== 'locais' || locais));
  function teclado(e, i) {
    const n = opcoes.length;
    const alvo = { ArrowRight: (i + 1) % n, ArrowLeft: (i + n - 1) % n, Home: 0, End: n - 1 }[
      e.key
    ];
    if (alvo === undefined) return;
    e.preventDefault();
    selecionar(opcoes[alvo][0]);
    e.currentTarget.parentElement.children[alvo].focus();
  }
  return (
    <div className="trip-workspace">
      <div className="trip-tabs" role="tablist" aria-label="Informações da viagem">
        {opcoes.map(([id, nome, Icone], i) => (
          <button
            key={id}
            role="tab"
            id={'tab-' + id}
            aria-selected={aba === id}
            aria-controls={'painel-' + id}
            tabIndex={aba === id ? 0 : -1}
            onKeyDown={(e) => teclado(e, i)}
            onClick={() => selecionar(id)}
          >
            <Icone size={17} />
            {nome}
          </button>
        ))}
      </div>
      <div
        className="map-panel"
        id="painel-mapa"
        role={compacto ? 'tabpanel' : 'region'}
        aria-labelledby={compacto ? 'tab-mapa' : undefined}
        aria-label={compacto ? undefined : 'Trajeto e custos'}
        hidden={compacto && aba !== 'mapa'}
      >
        <MapaRota {...props} visivel={!compacto || aba === 'mapa'} />
      </div>
      <div className="info-panel" hidden={aba === 'mapa'}>
        <section
          role="tabpanel"
          id="painel-guia"
          aria-labelledby="tab-guia"
          hidden={aba !== 'guia'}
          tabIndex={0}
        >
          {clima && (
            <div className="weather">
              <CloudSun size={28} />
              <div>
                <strong>
                  {clima.temperatura?.toLocaleString('pt-BR')} °C · {clima.condicao}
                </strong>
                <small>
                  {[
                    clima.sensacao_termica != null &&
                      'Sensação de ' + clima.sensacao_termica.toLocaleString('pt-BR') + ' °C',
                    clima.umidade != null && 'Umidade ' + clima.umidade + '%',
                    clima.velocidade_vento != null &&
                      'Vento ' + clima.velocidade_vento.toLocaleString('pt-BR') + ' km/h',
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </small>
              </div>
            </div>
          )}
          <Diario
            texto={textoGuiaStream || guia || ''}
            idioma={roteiro.idioma || idioma}
            streaming={streamingGuia}
            diagnostico={diagnosticoGuiaStream || roteiro.diagnostico_ia}
          />
        </section>
        {locais && (
          <div
            role="tabpanel"
            id="painel-locais"
            aria-labelledby="tab-locais"
            hidden={aba !== 'locais'}
          >
            {!!atrativos_sugeridos?.length && (
              <section className="stops">
                <h3>
                  <MapPin />
                  Lugares para visitar
                </h3>
                <small role="status">
                  {visitas.size} de {atrativos_sugeridos.length} visitados
                </small>
                {atrativos_sugeridos.map((a) => (
                  <button
                    key={a}
                    className="btn-outline"
                    aria-pressed={visitas.has(a)}
                    aria-label={'Marcar visita a ' + a}
                    onClick={() => onAlternarVisita(a, !visitas.has(a))}
                  >
                    {a}
                    <span>
                      {visitas.has(a) ? (
                        <>
                          <Check size={16} />
                          Visitado
                        </>
                      ) : (
                        'Marcar'
                      )}
                    </span>
                  </button>
                ))}
              </section>
            )}
            {!!gastronomia_sugerida?.length && (
              <section className="stops">
                <h3>
                  <Utensils />
                  Sabores locais
                </h3>
                <p>{gastronomia_sugerida.join(' · ')}</p>
              </section>
            )}
          </div>
        )}
        <div role="tabpanel" id="painel-chat" aria-labelledby="tab-chat" hidden={aba !== 'chat'}>
          <ChatRoteiro roteiro={roteiro} idioma={idioma} userId={userId} />
        </div>
      </div>
    </div>
  );
}
