"""Cadastro de formas de pagamento (FR-044 a FR-046; research.md D1, R10).

Adaptado de rhua_bar/backend/app/cadastros.py: forma usada nunca é apagada, só desativada.
Dinheiro e fiado são especiais: o comportamento vem do `tipo`, então podem ser renomeadas,
mas não desativadas (FORMA_ESPECIAL). Formas criadas pelo dono são sempre `tipo = outro`.
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..erros import FORMA_ESPECIAL, FORMA_INATIVA, NOME_DUPLICADO, ErroNegocio, nao_encontrado
from ..extensions import db
from ..models import FormaPagamento
from ..texto import limpar_nome, normalizar_nome

# Mesma carga da migration 0b84bed6f029, para testes e bancos criados sem migrations.
FORMAS_INICIAIS: list[tuple[str, str, int]] = [
    ("Dinheiro", "dinheiro", 1),
    ("Pix", "outro", 2),
    ("Cartão de débito", "outro", 3),
    ("Cartão de crédito", "outro", 4),
    ("Fiado", "fiado", 5),
]


def garantir_formas_iniciais() -> int:
    """Cria as formas iniciais que faltarem (pelo nome ou pelo tipo especial). Devolve quantas criou."""
    criadas = 0
    for nome, tipo, ordem in FORMAS_INICIAIS:
        if tipo != "outro" and por_tipo(tipo) is not None:
            continue
        if db.session.scalar(
            select(FormaPagamento.id).where(FormaPagamento.nome_busca == normalizar_nome(nome))
        ):
            continue
        db.session.add(_nova(nome, tipo, ordem))
        criadas += 1
    db.session.commit()
    return criadas


def _nova(nome: str, tipo: str, ordem: int) -> FormaPagamento:
    return FormaPagamento(
        nome=nome,
        nome_busca=normalizar_nome(nome),
        tipo=tipo,
        tipo_especial=tipo if tipo != "outro" else None,
        ordem=ordem,
        ativo=True,
    )


def listar(so_ativas: bool = False) -> list[FormaPagamento]:
    consulta = select(FormaPagamento)
    if so_ativas:
        consulta = consulta.where(FormaPagamento.ativo.is_(True))
    return list(db.session.scalars(consulta.order_by(FormaPagamento.ordem, FormaPagamento.id)))


def obter(forma_id: int) -> FormaPagamento:
    forma = db.session.get(FormaPagamento, forma_id)
    if forma is None:
        raise nao_encontrado("Forma de pagamento")
    return forma


def por_tipo(tipo: str) -> FormaPagamento | None:
    return db.session.scalar(select(FormaPagamento).where(FormaPagamento.tipo_especial == tipo))


def exigir_ativa(forma: FormaPagamento) -> None:
    if not forma.ativo:
        raise ErroNegocio(FORMA_INATIVA, f'"{forma.nome}" está desativada.', forma_pagamento_id=forma.id)


def _duplicado() -> ErroNegocio:
    return ErroNegocio(NOME_DUPLICADO, "Já existe uma forma de pagamento com esse nome.")


def _checar_nome(nome: str, ignorar_id: int | None = None) -> tuple[str, str]:
    nome = limpar_nome(nome)
    busca = normalizar_nome(nome)
    existente = db.session.scalar(select(FormaPagamento.id).where(FormaPagamento.nome_busca == busca))
    if existente is not None and existente != ignorar_id:
        raise _duplicado()
    return nome, busca


def _salvar() -> None:
    try:
        db.session.commit()
    except IntegrityError:
        # Duas criações com o mesmo nome ao mesmo tempo: o UNIQUE de nome_busca barrou.
        db.session.rollback()
        raise _duplicado() from None


def criar(nome: str, ordem: int | None = None) -> FormaPagamento:
    nome, _ = _checar_nome(nome)
    if ordem is None:
        ultima = db.session.scalar(
            select(FormaPagamento.ordem).order_by(FormaPagamento.ordem.desc()).limit(1)
        )
        ordem = (ultima or 0) + 1
    forma = _nova(nome, "outro", ordem)
    db.session.add(forma)
    _salvar()
    return forma


def alterar(
    forma_id: int, nome: str | None = None, ordem: int | None = None, ativo: bool | None = None
) -> FormaPagamento:
    forma = obter(forma_id)
    if ativo is False and forma.especial:
        raise ErroNegocio(
            FORMA_ESPECIAL, f'"{forma.nome}" é uma forma especial do sistema e não pode ser desativada.'
        )
    if nome is not None:
        forma.nome, forma.nome_busca = _checar_nome(nome, ignorar_id=forma.id)
    if ordem is not None:
        forma.ordem = ordem
    if ativo is not None:
        forma.ativo = ativo
    _salvar()
    return forma
