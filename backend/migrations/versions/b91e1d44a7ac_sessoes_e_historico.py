"""Sessões revogáveis e conteúdo completo dos roteiros."""

import sqlalchemy as sa
from alembic import op

revision = "b91e1d44a7ac"
down_revision = "941b4ca4ed48"


def upgrade():
    op.add_column("usuarios", sa.Column("sessao_id", sa.String(32)))
    op.add_column("roteiros", sa.Column("dados", sa.JSON()))
    op.create_index("ix_roteiros_usuario_id", "roteiros", ["usuario_id"])


def downgrade():
    op.drop_index("ix_roteiros_usuario_id", table_name="roteiros")
    op.drop_column("roteiros", "dados")
    op.drop_column("usuarios", "sessao_id")
