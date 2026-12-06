from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, SmallInteger, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db
from .base import CriadoEmMixin, Dinheiro, TimestampMixin, UTCDateTime, _agora
from .cliente import Cliente
from .produto import Produto
from .usuario import Usuario

if TYPE_CHECKING:
    from .financeiro import PagamentoComanda

STATUS_COMANDA = ("aberta", "fechada")


class Comanda(TimestampMixin, db.Model):
    __tablename__ = "comanda"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("cliente.id"), index=True)
    status: Mapped[str] = mapped_column(Enum(*STATUS_COMANDA, name="status_comanda"), default="aberta")
    # = cliente_id enquanto aberta, NULL quando fechada. O UNIQUE garante uma aberta por cliente (R2).
    cliente_aberta_id: Mapped[int | None] = mapped_column(ForeignKey("cliente.id"), unique=True)
    aberta_por_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"))
    aberta_em: Mapped[datetime] = mapped_column(UTCDateTime, default=_agora, index=True)
    fechada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    fechada_em: Mapped[datetime | None] = mapped_column(UTCDateTime)
    # Dia operacional do último fechamento (research.md R7).
    dia_operacional: Mapped[date | None] = mapped_column(Date, index=True)
    reaberta_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    reaberta_em: Mapped[datetime | None] = mapped_column(UTCDateTime)

    cliente: Mapped[Cliente] = relationship(foreign_keys=[cliente_id])
    aberta_por: Mapped[Usuario] = relationship(foreign_keys=[aberta_por_id])
    fechada_por: Mapped[Usuario | None] = relationship(foreign_keys=[fechada_por_id])
    reaberta_por: Mapped[Usuario | None] = relationship(foreign_keys=[reaberta_por_id])
    itens: Mapped[list["ItemComanda"]] = relationship(
        back_populates="comanda", order_by="ItemComanda.id", passive_deletes=True
    )
    # Todos os pagamentos, inclusive estornados; a API mostra só os ativos.
    pagamentos: Mapped[list["PagamentoComanda"]] = relationship(
        back_populates="comanda", order_by="PagamentoComanda.id"
    )

    @property
    def total(self) -> Decimal:
        return sum((item.subtotal for item in self.itens), Decimal("0.00"))

    @property
    def pagamentos_ativos(self) -> list["PagamentoComanda"]:
        return [p for p in self.pagamentos if p.estornado_em is None]


class ItemComanda(TimestampMixin, db.Model):
    __tablename__ = "item_comanda"
    __table_args__ = (UniqueConstraint("comanda_id", "produto_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    comanda_id: Mapped[int] = mapped_column(ForeignKey("comanda.id"))
    produto_id: Mapped[int] = mapped_column(ForeignKey("produto.id"), index=True)
    # ≥ 1; a linha é apagada ao chegar a 0 (FR-005).
    quantidade: Mapped[int]
    # Copiado do produto no INSERT; mudar o preço do produto não altera itens lançados (FR-006).
    preco_unitario: Mapped[Decimal] = mapped_column(Dinheiro)

    comanda: Mapped[Comanda] = relationship(back_populates="itens")
    produto: Mapped[Produto] = relationship()

    @property
    def subtotal(self) -> Decimal:
        return self.preco_unitario * self.quantidade


class EventoItem(CriadoEmMixin, db.Model):
    """Cada +1 e –1, com quem tocou (FR-008). Só inserção."""

    __tablename__ = "evento_item"

    id: Mapped[int] = mapped_column(primary_key=True)
    comanda_id: Mapped[int] = mapped_column(ForeignKey("comanda.id"), index=True)
    produto_id: Mapped[int] = mapped_column(ForeignKey("produto.id"))
    delta: Mapped[int] = mapped_column(SmallInteger)
    # True quando o –1 veio do botão "Desfazer" (FR-009).
    desfazer: Mapped[bool] = mapped_column(default=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"))
