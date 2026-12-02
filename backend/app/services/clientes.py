"""Clientes: busca rápida e cadastro na hora (FR-019 a FR-024; research.md R3)."""

from datetime import timedelta

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased

from .. import tempo
from ..erros import TELEFONE_DUPLICADO, ErroNegocio
from ..extensions import db
from ..models import Cliente, Comanda, Usuario
from ..texto import limpar_nome, normalizar_nome, normalizar_telefone

MINIMO_BUSCA = 2
LIMITE_BUSCA = 15
JANELA_FREQUENCIA = timedelta(days=30)


def escapar_like(termo: str) -> str:
    """Trata %, _ e \\ do termo como texto, não como curinga."""
    return termo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def buscar(termo: str | None) -> list[dict]:
    """Até 15 clientes ativos cujo nome contém o termo, sem diferenciar acentos e maiúsculas.

    Ordem: quem começa com o termo; depois mais comandas nos últimos 30 dias; depois nome.
    Cada resultado traz `comanda_aberta_id` (FR-021).
    """
    normalizado = normalizar_nome(termo or "")
    if len(normalizado) < MINIMO_BUSCA:
        return []
    padrao = escapar_like(normalizado)

    desde = tempo.agora_utc() - JANELA_FREQUENCIA
    frequencia = (
        select(Comanda.cliente_id, func.count(Comanda.id).label("n"))
        .where(Comanda.aberta_em >= desde)
        .group_by(Comanda.cliente_id)
        .subquery()
    )
    aberta = aliased(Comanda)
    consulta = (
        select(Cliente, aberta.id)
        .outerjoin(frequencia, frequencia.c.cliente_id == Cliente.id)
        .outerjoin(aberta, aberta.cliente_aberta_id == Cliente.id)
        .where(Cliente.ativo.is_(True), Cliente.nome_busca.like(f"%{padrao}%", escape="\\"))
        .order_by(
            case((Cliente.nome_busca.like(f"{padrao}%", escape="\\"), 0), else_=1),
            func.coalesce(frequencia.c.n, 0).desc(),
            Cliente.nome_busca,
            Cliente.id,
        )
        .limit(LIMITE_BUSCA)
    )
    return [
        {"id": c.id, "nome": c.nome, "telefone": c.telefone, "comanda_aberta_id": comanda_id}
        for c, comanda_id in db.session.execute(consulta)
    ]


def conferir_telefone_livre(telefone: str | None, exceto_id: int | None = None) -> None:
    if telefone is None:
        return
    consulta = select(Cliente.id).where(Cliente.telefone == telefone)
    if exceto_id is not None:
        consulta = consulta.where(Cliente.id != exceto_id)
    if db.session.scalar(consulta) is not None:
        raise telefone_duplicado()


def telefone_duplicado() -> ErroNegocio:
    return ErroNegocio(
        TELEFONE_DUPLICADO,
        "Já existe um cliente com este telefone.",
        campos={"telefone": ["Já usado por outro cliente."]},
    )


def novo(nome: str, telefone: str | None, autor: Usuario) -> Cliente:
    """Adiciona um cliente à sessão, sem commit (usado também ao abrir comanda)."""
    nome = limpar_nome(nome)
    telefone = normalizar_telefone(telefone)
    conferir_telefone_livre(telefone)
    cliente = Cliente(
        nome=nome, nome_busca=normalizar_nome(nome), telefone=telefone, ativo=True, criado_por_id=autor.id
    )
    db.session.add(cliente)
    try:
        with db.session.begin_nested():
            db.session.flush()
    except IntegrityError:
        # Outro aparelho gravou o mesmo telefone entre a checagem e o INSERT.
        raise telefone_duplicado() from None
    return cliente


def criar(nome: str, telefone: str | None, autor: Usuario) -> Cliente:
    cliente = novo(nome, telefone, autor)
    db.session.commit()
    return cliente
