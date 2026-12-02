from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db
from .base import TimestampMixin

# No MySQL, o nome também compara sem acento e sem maiúsculas (research.md R3).
# A busca usa `nome_busca`, que funciona igual no SQLite dos testes.
NomeCliente = String(120).with_variant(mysql.VARCHAR(120, collation="utf8mb4_0900_ai_ci"), "mysql")


class Cliente(TimestampMixin, db.Model):
    __tablename__ = "cliente"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(NomeCliente)
    # Minúsculas e sem acento, derivado de `nome` pelo service (texto.normalizar_nome).
    nome_busca: Mapped[str] = mapped_column(String(120), index=True)
    # Só dígitos (10 ou 11); único quando informado (FR-023).
    telefone: Mapped[str | None] = mapped_column(String(15), unique=True)
    ativo: Mapped[bool] = mapped_column(default=True)
    criado_por_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"))
