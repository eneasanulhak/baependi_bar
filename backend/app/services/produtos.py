"""Produtos para a tela de adicionar (FR-025 a FR-027)."""

from datetime import timedelta

from sqlalchemy import func, select

from .. import tempo
from ..extensions import db
from ..models import Comanda, ItemComanda, Produto
from ..texto import normalizar_nome
from .clientes import escapar_like

JANELA_MAIS_VENDIDOS = timedelta(days=30)
LIMITE_MAIS_VENDIDOS = 12


def listar(q: str | None = None, so_ativos: bool = True) -> list[Produto]:
    consulta = select(Produto)
    if so_ativos:
        consulta = consulta.where(Produto.ativo.is_(True))
    termo = normalizar_nome(q or "")
    if termo:
        consulta = consulta.where(Produto.nome_busca.like(f"%{escapar_like(termo)}%", escape="\\"))
    return list(db.session.scalars(consulta.order_by(Produto.categoria, Produto.nome_busca)))


def mais_vendidos(limite: int = LIMITE_MAIS_VENDIDOS) -> list[Produto]:
    """Produtos ativos por quantidade lançada em comandas abertas nos últimos 30 dias."""
    desde = tempo.agora_utc() - JANELA_MAIS_VENDIDOS
    vendido = func.sum(ItemComanda.quantidade)
    consulta = (
        select(Produto)
        .join(ItemComanda, ItemComanda.produto_id == Produto.id)
        .join(Comanda, Comanda.id == ItemComanda.comanda_id)
        .where(Produto.ativo.is_(True), Comanda.aberta_em >= desde)
        .group_by(Produto.id)
        .order_by(vendido.desc(), Produto.nome_busca)
        .limit(limite)
    )
    return list(db.session.scalars(consulta))
