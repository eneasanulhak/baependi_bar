"""Formas de pagamento e pagamentos de comanda (FR-011 a FR-014, FR-044 a FR-046; research.md R8, R10)."""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db
from .base import Dinheiro, TimestampMixin, UTCDateTime
from .usuario import Usuario

if TYPE_CHECKING:
    from .comanda import Comanda

TIPOS_FORMA = ("dinheiro", "fiado", "outro")
# Formas com comportamento próprio: não podem ser desativadas e existe só uma de cada.
TIPOS_ESPECIAIS = ("dinheiro", "fiado")


class FormaPagamento(TimestampMixin, db.Model):
    __tablename__ = "forma_pagamento"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(40))
    # Único: o nome não se repete sem diferenciar maiúsculas e acentos.
    nome_busca: Mapped[str] = mapped_column(String(40), unique=True)
    # O comportamento (troco, caixa, saldo devedor) vem do tipo, nunca do nome (R10).
    tipo: Mapped[str] = mapped_column(Enum(*TIPOS_FORMA, name="tipo_forma_pagamento"), default="outro")
    # = tipo para dinheiro e fiado, NULL para as demais; o UNIQUE garante uma de cada.
    tipo_especial: Mapped[str | None] = mapped_column(String(10), unique=True)
    ordem: Mapped[int] = mapped_column(default=0)
    # Inativa não aparece para novos pagamentos, mas continua nos antigos (FR-046).
    ativo: Mapped[bool] = mapped_column(default=True)

    @property
    def especial(self) -> bool:
        return self.tipo in TIPOS_ESPECIAIS


class PagamentoComanda(TimestampMixin, db.Model):
    """Parte do fechamento de uma comanda. Nunca é apagado: a reabertura estorna (R8)."""

    __tablename__ = "pagamento_comanda"

    id: Mapped[int] = mapped_column(primary_key=True)
    comanda_id: Mapped[int] = mapped_column(ForeignKey("comanda.id"), index=True)
    forma_pagamento_id: Mapped[int] = mapped_column(ForeignKey("forma_pagamento.id"), index=True)
    # Valor aplicado à comanda (> 0).
    valor: Mapped[Decimal] = mapped_column(Dinheiro)
    # Só dinheiro: quanto o cliente entregou. Troco = valor_entregue − valor.
    valor_entregue: Mapped[Decimal | None] = mapped_column(Dinheiro)
    dia_operacional: Mapped[date] = mapped_column(Date, index=True)
    registrado_por_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"))
    estornado_em: Mapped[datetime | None] = mapped_column(UTCDateTime)
    estornado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))

    comanda: Mapped["Comanda"] = relationship(back_populates="pagamentos")
    forma_pagamento: Mapped[FormaPagamento] = relationship()
    registrado_por: Mapped[Usuario] = relationship(foreign_keys=[registrado_por_id])
    estornado_por: Mapped[Usuario | None] = relationship(foreign_keys=[estornado_por_id])

    @property
    def troco(self) -> Decimal:
        if self.valor_entregue is None:
            return Decimal("0.00")
        return self.valor_entregue - self.valor
