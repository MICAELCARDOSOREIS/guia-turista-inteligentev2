"""Base declarativa SQLAlchemy 2.0 com mapped_as_dataclass."""

from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass, registry

table_registry = registry()


class Base(MappedAsDataclass, DeclarativeBase):
    """Classe base para todos os models ORM da aplicação."""

    registry = table_registry
