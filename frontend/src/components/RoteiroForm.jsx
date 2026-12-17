import { useState, useRef } from 'react';
import {
  ArrowLeftRight,
  ArrowUpRight,
  CalendarDays,
  CarFront,
  ChevronDown,
  CircleDot,
  Compass,
  LocateFixed,
  MapPin,
  UsersRound,
  Sparkles,
  SlidersHorizontal,
  LoaderCircle,
  Check,
} from 'lucide-react';
import { obterLocalizacaoAtual, filtrarDestinosPorRaio } from '../services/geolocation';

const destinos = [
  { cidade: 'Jericoacoara', uf: 'CE', lat: -2.7958, lon: -40.5142, foto: 0 },
  { cidade: 'Parnaíba', uf: 'PI', lat: -2.9038, lon: -41.7766, foto: 1 },
  { cidade: 'Fortaleza', uf: 'CE', lat: -3.7172, lon: -38.5433, foto: 2 },
  { cidade: 'Pedro II', uf: 'PI', lat: -4.4258, lon: -41.4586, foto: 3 },
  { cidade: 'Luís Correia', uf: 'PI', lat: -2.8794, lon: -41.6669 },
  { cidade: 'Sete Cidades', uf: 'PI', lat: -4.0988, lon: -41.7069 },
];
const estados =
  'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split(' ');
const tipos = ['Cultural', 'Gastronômico', 'Ecoturismo', 'Família', 'Romântico'];

function Cidade({ nome, local, mudar }) {
  const Icone = nome === 'Origem' ? CircleDot : MapPin;
  return (
    <div className="city">
      <Icone aria-hidden="true" />
      <div>
        <label htmlFor={nome}>{nome}</label>
        <input
          id={nome}
          aria-label={'Município de ' + nome}
          required
          minLength={2}
          maxLength={100}
          autoComplete="off"
          placeholder="Cidade"
          value={local.cidade}
          onChange={(e) => mudar({ ...local, cidade: e.target.value })}
        />
      </div>
      <select
        aria-label={'UF de ' + nome}
        value={local.uf}
        onChange={(e) => mudar({ ...local, uf: e.target.value })}
      >
        {estados.map((uf) => (
          <option key={uf}>{uf}</option>
        ))}
      </select>
    </div>
  );
}

export default function RoteiroForm({
  onSubmit,
  carregando,
  mostrarDestinos = true,
  erroApi,
  online = true,
}) {
  const [origem, setOrigem] = useState({ cidade: 'Teresina', uf: 'PI' });
  const [destino, setDestino] = useState(destinos[1]);
  const [dias, setDias] = useState('3');
  const [estilo, setEstilo] = useState(tipos[0]);
  const [viajantes, setViajantes] = useState('1');
  const [motor, setMotor] = useState('combustao');
  const [veiculos, setVeiculos] = useState({ combustao: [12, 50, 5.89], ev: [6.5, 60, 0.95] });
  const [aberto, setAberto] = useState(false);
  const [erro, setErro] = useState('');
  const [perto, setPerto] = useState([]);
  const [gps, setGps] = useState(false);
  const [erroGps, setErroGps] = useState('');
  const form = useRef(null);
  const eletrico = motor === 'ev';
  const valores = veiculos[motor];
  const proximo = perto.length > 0;
  async function localizar() {
    if (proximo) {
      setPerto([]);
      return;
    }
    setGps(true);
    setErroGps('');
    try {
      const { lat, lon, fallback } = await obterLocalizacaoAtual();
      if (fallback) throw new Error('GPS indisponível');
      setPerto(filtrarDestinosPorRaio(lat, lon, destinos, 4));
    } catch {
      setErroGps(
        'Não foi possível obter sua localização. Confira a permissão de localização ou escolha uma cidade abaixo.',
      );
    } finally {
      setGps(false);
    }
  }
  function escolher(d) {
    setDestino(d);
    setErro('');
    form.current.querySelector('#Destino').focus();
  }
  function enviar(e) {
    e.preventDefault();
    if (carregando || !online) return;
    const a = origem.cidade.trim(),
      b = destino.cidade.trim();
    if (
      a.length < 2 ||
      b.length < 2 ||
      (a.localeCompare(b, 'pt', { sensitivity: 'base' }) === 0 && origem.uf === destino.uf)
    ) {
      setErro(
        a.length < 2 || b.length < 2
          ? 'Informe cidades com pelo menos duas letras.'
          : 'Escolha um destino diferente da origem.',
      );
      form.current.querySelector(a.length < 2 ? '#Origem' : '#Destino').focus();
      return;
    }
    if (!form.current.checkValidity()) {
      setAberto(true);
      requestAnimationFrame(() => form.current?.reportValidity());
      return;
    }
    setErro('');
    onSubmit(
      {
        origem_cidade: a,
        origem_uf: origem.uf,
        destino_cidade: b,
        destino_uf: destino.uf,
        tipo_propulsao: motor,
        consumo_medio: Number(valores[0]),
        capacidade_tanque_bateria: Number(valores[1]),
        preco_unidade_energia: Number(valores[2]),
        dias_estadia: Number(dias),
        estilo_viagem: estilo,
        preferencia_rota: 'tempo',
      },
      Number(viajantes),
    );
  }
  return (
    <>
      <div className="hero">
        <div className="wrap intro">
          <h1>
            Para onde <em>vamos?</em>
          </h1>
          <p>
            Planeje sua viagem de carro com rotas, custos
            <br className="desktop" /> e dicas personalizadas pelo Brasil.
          </p>
        </div>
      </div>
      <form
        className="wrap planner"
        ref={form}
        onSubmit={enviar}
        noValidate
        aria-busy={carregando}
        onChange={() => setErro('')}
      >
        <fieldset disabled={carregando}>
          <div className="search-row">
            <div className="pair">
              <Cidade nome="Origem" local={origem} mudar={setOrigem} />
              <button
                type="button"
                className="swap"
                aria-label="Inverter origem e destino"
                title="Inverter origem e destino"
                onClick={() => {
                  setOrigem(destino);
                  setDestino(origem);
                  setErro('');
                }}
              >
                <ArrowLeftRight />
              </button>
              <Cidade nome="Destino" local={destino} mudar={setDestino} />
            </div>
            <label className="duration">
              <CalendarDays />
              <span>Duração</span>
              <select value={dias} onChange={(e) => setDias(e.target.value)}>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option value={n} key={n}>
                    {n} {n === 1 ? 'dia' : 'dias'}
                  </option>
                ))}
              </select>
              <ChevronDown size={18} />
            </label>
            <button type="submit" className="go" disabled={carregando || !online}>
              {carregando ? (
                <>
                  <LoaderCircle className="spin" />
                  Processando...
                </>
              ) : (
                <>
                  <Sparkles />
                  Criar roteiro
                </>
              )}
            </button>
          </div>
          <div className="choices">
            <button
              type="button"
              aria-expanded={aberto}
              aria-controls="carro"
              onClick={() => setAberto(!aberto)}
            >
              <CarFront />
              {eletrico ? 'Carro elétrico' : 'Carro a combustão'}
              <ChevronDown size={16} />
            </button>
            <label>
              <Compass />
              <select
                aria-label="Estilo da viagem"
                value={estilo}
                onChange={(e) => setEstilo(e.target.value)}
              >
                {tipos.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
              <ChevronDown size={16} />
            </label>
            <label>
              <UsersRound />
              <select
                aria-label="Viajantes para dividir os custos"
                value={viajantes}
                onChange={(e) => setViajantes(e.target.value)}
              >
                {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
                  <option key={n} value={n}>
                    {n} {n === 1 ? 'viajante' : 'viajantes'}
                  </option>
                ))}
              </select>
              <ChevronDown size={16} />
            </label>
            <button
              className="adjust"
              type="button"
              aria-expanded={aberto}
              aria-controls="carro"
              onClick={() => setAberto(!aberto)}
            >
              <SlidersHorizontal />
              {aberto ? 'Fechar ajustes' : 'Ajustar veículo'}
            </button>
          </div>
          <div className="vehicle" hidden={!aberto} id="carro">
            <div role="group" aria-label="Tipo de motor">
              {['combustao', 'ev'].map((id, i) => (
                <button
                  key={id}
                  type="button"
                  aria-pressed={motor === id}
                  onClick={() => setMotor(id)}
                >
                  {motor === id && <Check size={16} />}
                  {i ? '100% Elétrico' : 'Combustão'}
                </button>
              ))}
            </div>
            {(eletrico
              ? ['Eficiência (km/kWh)', 'Bateria (kWh)', 'Preço (R$/kWh)']
              : ['Consumo (km/l)', 'Tanque (litros)', 'Preço (R$/litro)']
            ).map((nome, i) => (
              <label key={nome}>
                {nome}
                <input
                  type="number"
                  required
                  step="any"
                  min="0.01"
                  max={[50, 200, undefined][i]}
                  value={valores[i]}
                  onChange={(e) =>
                    setVeiculos({
                      ...veiculos,
                      [motor]: valores.map((x, j) => (i === j ? e.target.value : x)),
                    })
                  }
                />
              </label>
            ))}
          </div>
        </fieldset>
        {(erro || erroApi) && <p role="alert">{erro || erroApi}</p>}
        {carregando && <p role="status">Calculando a rota e os custos da viagem…</p>}
      </form>
      {mostrarDestinos && (
        <section className="wrap suggestions">
          <div className="section-title">
            <h2>{proximo ? 'Destinos próximos' : 'Explore o Nordeste'}</h2>
            <button type="button" disabled={gps} onClick={localizar}>
              <LocateFixed />
              {gps ? 'Localizando…' : proximo ? 'Ver sugestões' : 'Perto de mim'}
            </button>
          </div>
          {erroGps && <p role="alert">{erroGps}</p>}
          <div className="destinations">
            {(proximo ? perto : destinos.slice(0, 4)).map((d) => (
              <button
                key={d.cidade}
                disabled={carregando}
                aria-label={'Selecionar destino ' + d.cidade + ' em ' + d.uf}
                onClick={() => escolher(d)}
              >
                <img
                  src={d.foto == null ? '/estrada.webp' : '/destino-' + d.foto + '.webp'}
                  alt=""
                />
                <span>
                  <strong>{d.cidade}</strong>
                  <small>
                    <MapPin size={15} />
                    {d.uf === 'PI' ? 'Piauí' : 'Ceará'}
                    {proximo ? ' · ' + Math.round(d.distancia_km) + ' km' : ''}
                  </small>
                </span>
                <ArrowUpRight />
              </button>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
