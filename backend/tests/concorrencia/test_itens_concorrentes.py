"""Toques e aberturas simultâneas (FR-002, FR-004, SC-003; research.md R1, R2, R4).

Por padrão roda em SQLite **em arquivo** com várias threads (cada uma com sua conexão).
Com `pytest -m mysql` roda os mesmos testes contra o MySQL de `TEST_DATABASE_URL`.
"""

import os
import threading
from collections.abc import Callable, Iterator
from decimal import Decimal

import pytest
from flask import Flask
from sqlalchemy import func, select

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Cliente, Comanda, EventoItem, ItemComanda, Produto, Usuario
from app.services import comandas as servico_comandas
from tests.conftest import headers_de

BANCOS = ["sqlite", pytest.param("mysql", marks=pytest.mark.mysql)]
THREADS = 20


@pytest.fixture(params=BANCOS)
def app_real(request: pytest.FixtureRequest, tmp_path) -> Iterator[Flask]:
    if request.param == "sqlite":
        url = f"sqlite:///{tmp_path / 'concorrencia.db'}"
        opcoes: dict = {"connect_args": {"timeout": 30}}
    else:
        url = os.getenv("TEST_DATABASE_URL", "")
        if not url:
            pytest.skip("TEST_DATABASE_URL não definido")
        opcoes = {"pool_pre_ping": True, "pool_size": THREADS + 5}

    class Config(TestConfig):
        SQLALCHEMY_DATABASE_URI = url
        SQLALCHEMY_ENGINE_OPTIONS = opcoes

    app = create_app(Config)
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def cenario(app_real: Flask) -> dict:
    usuario = Usuario(nome="Ana", usuario="ana", papel="atendente", ativo=True, token_version=0)
    usuario.definir_senha("senha-de-teste-123")
    db.session.add(usuario)
    db.session.flush()
    cliente = Cliente(nome="José", nome_busca="jose", ativo=True, criado_por_id=usuario.id)
    produto = Produto(
        nome="Brahma", nome_busca="brahma", preco=Decimal("12.00"), categoria="Cerveja", ativo=True
    )
    db.session.add_all([cliente, produto])
    db.session.commit()
    dados = {"headers": headers_de(usuario), "cliente_id": cliente.id, "produto_id": produto.id}
    db.session.remove()  # nenhuma transação aberta na thread principal durante o teste
    return dados


def _em_paralelo(app: Flask, n: int, acao: Callable[..., object]) -> list:
    """Dispara `acao(client)` em n threads ao mesmo tempo e devolve as respostas."""
    # Requisições feitas na thread principal reaproveitam o contexto do app do fixture e deixam
    # a transação aberta; no SQLite (BEGIN IMMEDIATE) isso travaria as outras threads.
    db.session.remove()
    barreira = threading.Barrier(n)
    respostas: list = [None] * n
    erros: list[BaseException] = []

    def rodar(i: int) -> None:
        try:
            client = app.test_client()
            barreira.wait()
            respostas[i] = acao(client)
        except BaseException as erro:  # noqa: BLE001
            erros.append(erro)

    threads = [threading.Thread(target=rodar, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=120)
    assert not erros, erros
    return respostas


def _abrir(app: Flask, cenario: dict) -> int:
    resposta = app.test_client().post(
        "/api/comandas", json={"cliente_id": cenario["cliente_id"]}, headers=cenario["headers"]
    )
    assert resposta.status_code == 201, resposta.get_json()
    return resposta.get_json()["id"]


def test_vinte_toques_simultaneos_somam_vinte(app_real: Flask, cenario: dict) -> None:
    comanda_id = _abrir(app_real, cenario)
    respostas = _em_paralelo(
        app_real,
        THREADS,
        lambda c: c.post(
            f"/api/comandas/{comanda_id}/itens",
            json={"produto_id": cenario["produto_id"]},
            headers=cenario["headers"],
        ),
    )
    assert [r.status_code for r in respostas] == [200] * THREADS, [r.get_json() for r in respostas]

    db.session.remove()
    itens = db.session.scalars(select(ItemComanda).where(ItemComanda.comanda_id == comanda_id)).all()
    assert len(itens) == 1
    assert itens[0].quantidade == THREADS
    assert db.session.scalar(select(func.count()).select_from(EventoItem)) == THREADS


def test_dois_menos_um_em_quantidade_um(app_real: Flask, cenario: dict) -> None:
    comanda_id = _abrir(app_real, cenario)
    url = f"/api/comandas/{comanda_id}/itens/{cenario['produto_id']}"
    assert app_real.test_client().patch(url, json={"delta": 1}, headers=cenario["headers"]).status_code == 200

    respostas = _em_paralelo(
        app_real, 2, lambda c: c.patch(url, json={"delta": -1}, headers=cenario["headers"])
    )
    assert [r.status_code for r in respostas] == [200, 200]

    db.session.remove()
    assert db.session.scalar(select(func.count()).select_from(ItemComanda)) == 0
    deltas = db.session.scalars(select(EventoItem.delta).order_by(EventoItem.id)).all()
    assert deltas == [1, -1]


def test_duas_aberturas_simultaneas_criam_uma_comanda(app_real: Flask, cenario: dict) -> None:
    respostas = _em_paralelo(
        app_real,
        2,
        lambda c: c.post(
            "/api/comandas", json={"cliente_id": cenario["cliente_id"]}, headers=cenario["headers"]
        ),
    )
    assert sorted(r.status_code for r in respostas) == [201, 409]
    criada = next(r for r in respostas if r.status_code == 201).get_json()
    recusada = next(r for r in respostas if r.status_code == 409).get_json()
    assert recusada["codigo"] == "COMANDA_JA_ABERTA"
    assert recusada["comanda_id"] == criada["id"]

    db.session.remove()
    assert db.session.scalar(select(func.count()).select_from(Comanda)) == 1


def test_insert_concorrente_cai_no_retry_do_update(
    app_real: Flask, cenario: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simula a corrida do passo 3 de R1: o UPDATE não acha a linha, mas o INSERT bate no UNIQUE."""
    comanda_id = _abrir(app_real, cenario)
    client = app_real.test_client()
    url = f"/api/comandas/{comanda_id}/itens"
    assert (
        client.post(url, json={"produto_id": cenario["produto_id"]}, headers=cenario["headers"]).status_code
        == 200
    )

    original = servico_comandas._mudar_quantidade
    chamadas = {"n": 0}

    def update_que_perde_a_corrida(*args, **kwargs) -> int:
        chamadas["n"] += 1
        if chamadas["n"] == 1:
            return 0  # como se a linha ainda não existisse quando o UPDATE rodou
        return original(*args, **kwargs)

    monkeypatch.setattr(servico_comandas, "_mudar_quantidade", update_que_perde_a_corrida)
    resposta = client.post(url, json={"produto_id": cenario["produto_id"]}, headers=cenario["headers"])
    assert resposta.status_code == 200, resposta.get_json()
    assert resposta.get_json()["itens"][0]["quantidade"] == 2
    assert chamadas["n"] == 2


def test_abertura_concorrente_cai_no_unique(
    app_real: Flask, cenario: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simula a corrida de R2: a checagem prévia não vê a comanda, mas o UNIQUE de cliente_aberta_id barra."""
    existente = _abrir(app_real, cenario)
    monkeypatch.setattr(servico_comandas, "_comanda_aberta_de", lambda cliente_id: None)
    resposta = app_real.test_client().post(
        "/api/comandas", json={"cliente_id": cenario["cliente_id"]}, headers=cenario["headers"]
    )
    assert resposta.status_code == 409
    assert resposta.get_json() == {
        "erro": resposta.get_json()["erro"],
        "codigo": "COMANDA_JA_ABERTA",
        "comanda_id": existente,
    }
    db.session.remove()
    assert db.session.scalar(select(func.count()).select_from(Comanda)) == 1
