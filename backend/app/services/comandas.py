"""Comandas e itens (FR-001 a FR-014; research.md R1, R2).

Toda operação que muda uma comanda começa travando a linha dela (`SELECT ... FOR UPDATE`),
o que serializa toques simultâneos na mesma comanda e fecha a corrida entre lançar e fechar.
O padrão UPDATE → INSERT → retry nos itens continua como segunda barreira.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from .. import tempo
from ..erros import (
    CLIENTE_INATIVO,
    COMANDA_ABERTA,
    COMANDA_FECHADA,
    COMANDA_JA_ABERTA,
    COMANDA_VAZIA,
    FORMA_INVALIDA,
    PAGAMENTO_DIFERENTE_DO_TOTAL,
    PRODUTO_INATIVO,
    VALOR_INVALIDO,
    ErroNegocio,
    nao_encontrado,
)
from ..extensions import db
from ..financeiro import formas_pagamento
from ..models import Cliente, Comanda, EventoItem, ItemComanda, PagamentoComanda, Produto, Usuario
from ..schemas.comum import dinheiro_str
from . import clientes

_DETALHE = (
    selectinload(Comanda.cliente),
    selectinload(Comanda.itens).selectinload(ItemComanda.produto),
    selectinload(Comanda.aberta_por),
    selectinload(Comanda.fechada_por),
    selectinload(Comanda.reaberta_por),
    selectinload(Comanda.pagamentos).selectinload(PagamentoComanda.forma_pagamento),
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


# --- fechar e reabrir (US2) ---


@dataclass(frozen=True)
class Pagamento:
    """Uma parte do fechamento, como chega da API."""

    forma_pagamento_id: int
    valor: Decimal
    valor_entregue: Decimal | None = None


def fechar(comanda_id: int, pagamentos: list[Pagamento], autor: Usuario) -> Comanda:
    """Fecha com uma ou mais formas; a soma tem de bater com o total (FR-011 a FR-013).

    O troco sai só da parte em dinheiro (`valor_entregue − valor`) e volta no atributo
    transitório `comanda.troco`.
    """
    comanda = travar(comanda_id)
    exigir_aberta(comanda)
    itens = db.session.scalars(select(ItemComanda).where(ItemComanda.comanda_id == comanda.id)).all()
    if not itens:
        raise ErroNegocio(COMANDA_VAZIA, "A comanda não tem itens para fechar.")
    total = sum((item.subtotal for item in itens), Decimal("0.00"))

    troco = Decimal("0.00")
    com_troco = 0
    for pagamento in pagamentos:
        forma = formas_pagamento.obter(pagamento.forma_pagamento_id)
        formas_pagamento.exigir_ativa(forma)
        if pagamento.valor_entregue is None:
            continue
        if forma.tipo != "dinheiro":
            raise ErroNegocio(
                FORMA_INVALIDA,
                f'Só pagamento em dinheiro tem valor entregue e troco ("{forma.nome}" não é dinheiro).',
                forma_pagamento_id=forma.id,
            )
        if pagamento.valor_entregue < pagamento.valor:
            raise ErroNegocio(
                VALOR_INVALIDO,
                "O valor entregue não pode ser menor que o valor pago em dinheiro.",
                campos={"valor_entregue": ["Menor que o valor pago."]},
            )
        if pagamento.valor_entregue > pagamento.valor:
            com_troco += 1
            troco += pagamento.valor_entregue - pagamento.valor
    if com_troco > 1:
        raise ErroNegocio(VALOR_INVALIDO, "Só uma parte em dinheiro pode ter troco.")

    pago = sum((p.valor for p in pagamentos), Decimal("0.00"))
    if pago != total:
        diferenca = (
            {"falta": dinheiro_str(total - pago)} if pago < total else {"sobra": dinheiro_str(pago - total)}
        )
        texto = (
            f"faltam R$ {diferenca['falta']}" if "falta" in diferenca else f"sobram R$ {diferenca['sobra']}"
        )
        raise ErroNegocio(
            PAGAMENTO_DIFERENTE_DO_TOTAL,
            f"A soma dos pagamentos não bate com o total da comanda: {texto}.",
            total=dinheiro_str(total),
            soma=dinheiro_str(pago),
            **diferenca,
        )

    agora = tempo.agora_utc()
    dia = tempo.dia_operacional_de(agora)
    for pagamento in pagamentos:
        db.session.add(
            PagamentoComanda(
                comanda_id=comanda.id,
                forma_pagamento_id=pagamento.forma_pagamento_id,
                valor=pagamento.valor,
                valor_entregue=pagamento.valor_entregue,
                dia_operacional=dia,
                registrado_por_id=autor.id,
            )
        )
    comanda.status = "fechada"
    comanda.cliente_aberta_id = None
    comanda.fechada_por_id = autor.id
    comanda.fechada_em = agora
    comanda.dia_operacional = dia
    db.session.commit()

    fechada = detalhar(comanda.id)
    fechada.troco = troco  # type: ignore[attr-defined]
    return fechada


def reabrir(comanda_id: int, autor: Usuario) -> Comanda:
    """Só o dono (a rota confere). Estorna os pagamentos em vez de apagá-los (FR-014, R8).

    A checagem FIADO_JA_PAGO entra na US4.
    """
    comanda = travar(comanda_id)
    if comanda.status == "aberta":
        raise ErroNegocio(COMANDA_ABERTA, "Esta comanda já está aberta.", comanda_id=comanda.id)
    existente = _comanda_aberta_de(comanda.cliente_id)
    if existente is not None:
        raise _ja_aberta(existente)

    agora = tempo.agora_utc()
    for pagamento in comanda.pagamentos_ativos:
        pagamento.estornado_em = agora
        pagamento.estornado_por_id = autor.id
    comanda.status = "aberta"
    comanda.cliente_aberta_id = comanda.cliente_id
    comanda.reaberta_por_id = autor.id
    comanda.reaberta_em = agora
    try:
        db.session.commit()
    except IntegrityError:
        # O cliente abriu outra comanda no mesmo instante: o UNIQUE barrou (R2).
        db.session.rollback()
        existente = _comanda_aberta_de(comanda.cliente_id)
        if existente is None:
            raise
        raise _ja_aberta(existente) from None
    return detalhar(comanda.id)
