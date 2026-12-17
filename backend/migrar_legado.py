"""Importação única do SQLite e JSON locais para PostgreSQL vazio, após Alembic."""

import json
from hashlib import sha256

from sqlalchemy import MetaData, create_engine, select, text

from app.core.config import BASE_DIR, STATIC_DATA_DIR
from app.core.database import SessionLocal, engine
from app.models import PontoTuristico, Roteiro, Usuario


def cidade_uf(valor):
    cidade, _, uf = valor.rpartition(" - ")
    return (cidade, uf) if cidade and len(uf) == 2 else (valor, "??")


def migrar():
    arquivo = BASE_DIR / "guia_turista.db"
    if engine.dialect.name != "postgresql" or not arquivo.exists():
        raise RuntimeError("Exige destino PostgreSQL e origem guia_turista.db.")
    origem = create_engine(f"sqlite:///file:{arquivo}?mode=ro&uri=true")
    antigo = MetaData()
    antigo.reflect(bind=origem)
    historias = json.loads((STATIC_DATA_DIR / "viagens.json").read_text())
    with origem.connect() as local, SessionLocal.begin() as db:
        for modelo in (Usuario, PontoTuristico, Roteiro):
            tabela = modelo.__table__
            if db.scalar(select(modelo.id).limit(1)) is not None:
                raise RuntimeError("Importação cancelada. Destino precisa estar vazio.")
            linhas = [dict(r) for r in local.execute(select(antigo.tables[tabela.name])).mappings()]
            if linhas:
                db.execute(tabela.insert(), linhas)
                db.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{tabela.name}', 'id'), max(id)) FROM {tabela.name}"
                    )
                )
            print(tabela.name, len(linhas))
        # Os identificadores antigos eram declarados pelo cliente, sem prova de identidade.
        for chave, viagens in historias.items():
            if not viagens:
                continue
            dono = Usuario(
                user_id="legado_" + sha256(chave.encode()).hexdigest(),
                nome="Histórico sem identidade verificada",
                is_visitante=True,
            )
            db.add(dono)
            db.flush()
            for dados in reversed(viagens):
                item = db.scalar(select(Roteiro).where(Roteiro.codigo == dados["id"]))
                if item is None:
                    cidade, uf = cidade_uf(dados["origem"])
                    destino, destino_uf = cidade_uf(dados["destino"])
                    item = Roteiro(
                        codigo=dados["id"],
                        origem_cidade=cidade,
                        origem_uf=uf,
                        destino_cidade=destino,
                        destino_uf=destino_uf,
                        guia_texto=dados.get("guia"),
                    )
                    db.add(item)
                if item.usuario_id is not None or item.dados is not None:
                    raise RuntimeError("Conflito no histórico. Importação cancelada.")
                item.dados = dados
                item.usuario_id = dono.id
                db.flush()
        print("Históricos importados:", sum(map(len, historias.values())))


if __name__ == "__main__":
    migrar()
