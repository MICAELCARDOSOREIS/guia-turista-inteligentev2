import { useRef, useState } from 'react';
import { Luggage, Trash2, ArrowRight } from 'lucide-react';

export default function HistoricoViagens({
  viagens,
  onSelecionar,
  onExcluir,
  erro,
  tentar,
  carregando,
  planejar,
}) {
  const dialog = useRef(null);
  const [alvo, setAlvo] = useState(null);
  return (
    <section className="wrap trips">
      <div className="section-title">
        <h1>Minhas viagens</h1>
        <button onClick={planejar}>
          Planejar viagem <ArrowRight />
        </button>
      </div>
      {carregando ? (
        <p role="status">Buscando viagens…</p>
      ) : erro ? (
        <div role="alert">
          Não foi possível carregar suas viagens.{' '}
          <button className="btn-outline" onClick={tentar}>
            Tentar novamente
          </button>
        </div>
      ) : !viagens.length ? (
        <div className="empty">
          <Luggage size={48} />
          <h2>Seu primeiro roteiro começa aqui</h2>
          <p>As viagens que você planejar ficam salvas nesta conta ou sessão de visitante.</p>
          <button className="go" onClick={planejar}>
            Criar roteiro <ArrowRight />
          </button>
        </div>
      ) : (
        <ul>
          {viagens.map((v) => (
            <li key={v.id}>
              <button className="open-trip" onClick={() => onSelecionar(v)}>
                <strong>
                  {v.origem} → {v.destino}
                </strong>
                <span>
                  {v.rota?.distancia_km} km ·{' '}
                  {v.custos?.custo_total?.toLocaleString('pt-BR', {
                    style: 'currency',
                    currency: 'BRL',
                  })}
                </span>
              </button>
              <button
                className="icon"
                aria-label={'Excluir viagem para ' + v.destino}
                onClick={() => {
                  setAlvo(v);
                  dialog.current.showModal();
                }}
              >
                <Trash2 />
              </button>
            </li>
          ))}
        </ul>
      )}
      <dialog ref={dialog} aria-labelledby="excluir">
        <h2 id="excluir">Excluir viagem?</h2>
        <p>
          O roteiro de {alvo?.origem} para {alvo?.destino} será removido permanentemente.
        </p>
        <form method="dialog">
          <button className="btn-outline">Cancelar</button>
          <button className="btn-primary" onClick={() => onExcluir(alvo.id)}>
            Excluir viagem
          </button>
        </form>
      </dialog>
    </section>
  );
}
