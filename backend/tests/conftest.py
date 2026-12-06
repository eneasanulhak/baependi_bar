from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import pytest
from argon2 import PasswordHasher
from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app import create_app, tempo
from app.config import TestConfig
from app.extensions import db, limiter
from app.models import Usuario
from app.models import usuario as modelo_usuario
from app.services.auth import claims

SENHA_PADRAO_TESTE = "senha-de-teste-123"


@pytest.fixture(autouse=True)
def _hasher_rapido(monkeypatch: pytest.MonkeyPatch) -> None:
    """argon2 com custo mínimo: os testes não precisam de hash lento."""
    monkeypatch.setattr(modelo_usuario, "_hasher", PasswordHasher(time_cost=1, memory_cost=8, parallelism=1))
    monkeypatch.setattr(modelo_usuario, "_hash_falso", None)


@pytest.fixture
def app() -> Iterator[Flask]:
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        limiter.reset()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def criar_usuario(app: Flask) -> Callable[..., Usuario]:
    contador = {"n": 0}

    def _criar(
        papel: str = "atendente",
        usuario: str | None = None,
        senha: str = SENHA_PADRAO_TESTE,
        ativo: bool = True,
        nome: str | None = None,
    ) -> Usuario:
        contador["n"] += 1
        login = usuario or f"{papel}{contador['n']}"
        novo = Usuario(nome=nome or login.title(), usuario=login, papel=papel, ativo=ativo, token_version=0)
        novo.definir_senha(senha)
        db.session.add(novo)
        db.session.commit()
        return novo

    return _criar


def headers_de(usuario: Usuario) -> dict[str, str]:
    token = create_access_token(identity=usuario, additional_claims=claims(usuario))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def login(criar_usuario: Callable[..., Usuario]) -> Callable[[str], dict[str, str]]:
    """login("dono") → headers com Bearer de um usuário novo daquele papel."""

    def _login(papel: str = "atendente") -> dict[str, str]:
        return headers_de(criar_usuario(papel))

    return _login


class Relogio:
    """Relógio controlável: troca `app.tempo.agora_utc` durante o teste."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.agora = datetime(2026, 12, 1, 15, 0, tzinfo=UTC)
        monkeypatch.setattr(tempo, "agora_utc", lambda: self.agora)

    def definir(self, instante: datetime) -> None:
        self.agora = tempo.como_utc(instante)

    def definir_local(self, ano: int, mes: int, dia: int, hora: int, minuto: int = 0) -> None:
        """Define o relógio pelo horário de Brasília."""
        local = datetime(ano, mes, dia, hora, minuto, tzinfo=tempo.FUSO_BRASILIA)
        self.agora = local.astimezone(UTC)

    def avancar(self, delta: timedelta) -> None:
        self.agora += delta


@pytest.fixture
def relogio(monkeypatch: pytest.MonkeyPatch) -> Relogio:
    return Relogio(monkeypatch)


# --- fábricas da US1 (cliente, produto, comanda) ---


@pytest.fixture
def autor(criar_usuario: Callable[..., Usuario]) -> Usuario:
    """Usuário dono usado como autor de registros criados direto no banco."""
    return criar_usuario("dono", usuario="autor")


@pytest.fixture
def criar_cliente(app: Flask, autor: Usuario) -> Callable[..., object]:
    from app.models import Cliente
    from app.texto import normalizar_nome

    def _criar(nome: str = "José", telefone: str | None = None, ativo: bool = True) -> Cliente:
        cliente = Cliente(
            nome=nome,
            nome_busca=normalizar_nome(nome),
            telefone=telefone,
            ativo=ativo,
            criado_por_id=autor.id,
        )
        db.session.add(cliente)
        db.session.commit()
        return cliente

    return _criar


@pytest.fixture
def criar_produto(app: Flask) -> Callable[..., object]:
    from decimal import Decimal

    from app.models import Produto
    from app.texto import normalizar_nome

    def _criar(
        nome: str = "Brahma 600", preco: str = "12.00", categoria: str = "Cerveja", ativo: bool = True
    ) -> Produto:
        produto = Produto(
            nome=nome,
            nome_busca=normalizar_nome(nome),
            preco=Decimal(preco),
            categoria=categoria,
            ativo=ativo,
        )
        db.session.add(produto)
        db.session.commit()
        return produto

    return _criar


# --- fábricas da US2 (formas de pagamento) ---


@pytest.fixture
def formas(app: Flask) -> dict[str, object]:
    """Carga inicial das formas; chave = nome em minúsculas sem acento ("dinheiro", "cartao de debito")."""
    from app.financeiro import formas_pagamento

    formas_pagamento.garantir_formas_iniciais()
    return {forma.nome_busca: forma for forma in formas_pagamento.listar()}
