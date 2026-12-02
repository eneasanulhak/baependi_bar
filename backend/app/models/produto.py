from decimal import Decimal

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db
from .base import Dinheiro, TimestampMixin


class Produto(TimestampMixin, db.Model):
    __tablename__ = "produto"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80))
    # Único: o nome não se repete sem diferenciar maiúsculas e acentos.
    nome_busca: Mapped[str] = mapped_column(String(80), unique=True)
    preco: Mapped[Decimal] = mapped_column(Dinheiro)
    categoria: Mapped[str] = mapped_column(String(40))
    # Inativo não aparece para adicionar, mas continua nas comandas antigas (FR-026).
    ativo: Mapped[bool] = mapped_column(default=True)
