"""Comandas e itens (FR-001 a FR-014; research.md R1, R2).

Toda operação que muda uma comanda começa travando a linha dela (`SELECT ... FOR UPDATE`),
o que serializa toques simultâneos na mesma comanda e fecha a corrida entre lançar e fechar.
O padrão UPDATE → INSERT → retry nos itens continua como segunda barreira.
"""

from datetime import date

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from .. import tempo
from ..erros import (
    CLIENTE_INATIVO,
    COMANDA_FECHADA,
    COMANDA_JA_ABERTA,
    PRODUTO_INATIVO,
    ErroNegocio,
    nao_encontrado,
)
from ..extensions import db
from ..models import Cliente, Comanda, EventoItem, ItemComanda, Produto, Usuario
from . import clientes

_DETALHE = (
    selectinload(Comanda.cliente),
    selectinload(Comanda.itens).selectinload(ItemComanda.produto),
    selectinload(Comanda.aberta_por),
    selectinload(Comanda.fechada_por),
    selectinload(Comanda.reaberta_por),
)


# --- leitura ---


def detalhar(comanda_id: int) -> Comanda:
    comanda = db.session.scalar(
        select(Comanda)
        .where(Comanda.id == comanda_id)
        .options(*_DETALHE)
        .execution_options(populate_existing=True)
    )
    if comanda is None:
        raise nao_encontrado("Comanda")
    return comanda


def listar_abertas() -> list[Comanda]:
    consulta = (
        select(Comanda)
        .where(Comanda.status == "aberta")
        .options(selectinload(Comanda.cliente), selectinload(Comanda.itens))
        .order_by(Comanda.aberta_em, Comanda.id)
    )
    return list(db.session.scalars(consulta))


def listar_fechadas(dia: date) -> list[Comanda]:
    consulta = (
        select(Comanda)
        .where(Comanda.status == "fechada", Comanda.dia_operacional == dia)
        .options(selectinload(Comanda.cliente), selectinload(Comanda.itens))
        .order_by(Comanda.fechada_em, Comanda.id)
    )
    return list(db.session.scalars(consulta))


# --- abrir ---


def _comanda_aberta_de(cliente_id: int) -> int | None:
    return db.session.scalar(select(Comanda.id).where(Comanda.cliente_aberta_id == cliente_id))


def _ja_aberta(comanda_id: int) -> ErroNegocio:
    return ErroNegocio(COMANDA_JA_ABERTA, "Este cliente já tem uma comanda aberta.", comanda_id=comanda_id)


def abrir(
    autor: Usuario,
    cliente_id: int | None = None,
    cliente_nome: str | None = None,
    cliente_telefone: str | None = None,
) -> Comanda:
    """Abre comanda para um cliente existente ou cadastrado na hora (FR-001, FR-002)."""
    if cliente_id is not None:
        cliente = db.session.get(Cliente, cliente_id)
        if cliente is None:
            raise nao_encontrado("Cliente")
        if not cliente.ativo:
            raise ErroNegocio(CLIENTE_INATIVO, "Este cliente está desativado.")
        existente = _comanda_aberta_de(cliente.id)
        if existente is not None:
            raise _ja_aberta(existente)
    else:
        assert cliente_nome is not None
        cliente = clientes.novo(cliente_nome, cliente_telefone, autor)

    comanda = Comanda(
        cliente_id=cliente.id,
        cliente_aberta_id=cliente.id,
        status="aberta",
        aberta_por_id=autor.id,
        aberta_em=tempo.agora_utc(),
    )
    db.session.add(comanda)
    try:
        db.session.commit()
    except IntegrityError:
        # Outro aparelho abriu a comanda deste cliente ao mesmo tempo: o UNIQUE barrou (R2).
        db.session.rollback()
        if cliente_id is None:
            raise
        existente = db.session.scalar(select(Comanda.id).where(Comanda.cliente_aberta_id == cliente_id))
        if existente is None:
            raise
        raise _ja_aberta(existente) from None
    return detalhar(comanda.id)


# --- itens ---


def travar(comanda_id: int) -> Comanda:
    """Carrega a comanda com `SELECT ... FOR UPDATE` (o SQLite ignora; lá a escrita já é serial)."""
    comanda = db.session.scalar(
        select(Comanda)
        .where(Comanda.id == comanda_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if comanda is None:
        raise nao_encontrado("Comanda")
    return comanda


def exigir_aberta(comanda: Comanda) -> None:
    if comanda.status != "aberta":
        raise ErroNegocio(
            COMANDA_FECHADA, "Esta comanda já foi fechada. A tela foi atualizada.", comanda_id=comanda.id
        )


def _produto(produto_id: int) -> Produto:
    produto = db.session.get(Produto, produto_id)
    if produto is None:
        raise nao_encontrado("Produto")
    return produto


def _mudar_quantidade(comanda_id: int, produto_id: int, delta: int) -> int:
    """UPDATE atômico da quantidade; devolve quantas linhas mudaram (0 ou 1)."""
    consulta = update(ItemComanda).where(
        ItemComanda.comanda_id == comanda_id, ItemComanda.produto_id == produto_id
    )
    if delta < 0:
        consulta = consulta.where(ItemComanda.quantidade > 0)
    consulta = consulta.values(quantidade=ItemComanda.quantidade + delta).execution_options(
        synchronize_session=False
    )
    return db.session.execute(consulta).rowcount


def _registrar(comanda_id: int, produto_id: int, delta: int, desfazer: bool, autor: Usuario) -> None:
    db.session.add(
        EventoItem(
            comanda_id=comanda_id, produto_id=produto_id, delta=delta, desfazer=desfazer, usuario_id=autor.id
        )
    )


def incrementar(comanda_id: int, produto_id: int, autor: Usuario) -> Comanda:
    """+1 unidade (FR-003, FR-004): UPDATE; sem linha, INSERT; se o INSERT colidir, UPDATE de novo."""
    comanda = travar(comanda_id)
    exigir_aberta(comanda)
    produto = _produto(produto_id)

    if _mudar_quantidade(comanda.id, produto.id, 1) == 0:
        if not produto.ativo:
            raise ErroNegocio(PRODUTO_INATIVO, f'"{produto.nome}" está desativado.')
        try:
            with db.session.begin_nested():
                db.session.execute(
                    insert(ItemComanda).values(
                        comanda_id=comanda.id,
                        produto_id=produto.id,
                        quantidade=1,
                        preco_unitario=produto.preco,  # preço fixado no item (FR-006)
                    )
                )
        except IntegrityError:
            if _mudar_quantidade(comanda.id, produto.id, 1) == 0:
                raise

    _registrar(comanda.id, produto.id, 1, False, autor)
    db.session.commit()
    return detalhar(comanda_id)


def decrementar(comanda_id: int, produto_id: int, autor: Usuario, desfazer: bool = False) -> Comanda:
    """–1 unidade; a linha some ao chegar a 0 (FR-005). Item ausente não é erro (edge case do duplo –)."""
    comanda = travar(comanda_id)
    exigir_aberta(comanda)
    produto = _produto(produto_id)

    if _mudar_quantidade(comanda.id, produto.id, -1) == 0:
        db.session.rollback()
        return detalhar(comanda_id)
    db.session.execute(
        delete(ItemComanda)
        .where(
            ItemComanda.comanda_id == comanda.id,
            ItemComanda.produto_id == produto.id,
            ItemComanda.quantidade <= 0,
        )
        .execution_options(synchronize_session=False)
    )
    _registrar(comanda.id, produto.id, -1, desfazer, autor)
    db.session.commit()
    return detalhar(comanda_id)
