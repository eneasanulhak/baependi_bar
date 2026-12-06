"""Reabrir comanda fechada (US2; FR-014, research.md R8)."""

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models import PagamentoComanda
from tests.conftest import headers_de

from .helpers_comanda import comanda_com_itens, fechar, pg


@pytest.fixture
def fechada(client, login, criar_cliente, criar_produto, formas):
    headers = login()
    jose = criar_cliente("José")
    brahma = criar_produto("Brahma 600", "12.00")
    comanda = comanda_com_itens(client, headers, jose.id, (brahma.id, 2))
    resposta = fechar(
        client, headers, comanda["id"], pg(formas["pix"], "10.00"), pg(formas["dinheiro"], "14.00", "20.00")
    )
    assert resposta.status_code == 200, resposta.get_json()
    return {"id": comanda["id"], "cliente": jose, "headers": headers, "produto": brahma, "formas": formas}


def test_dono_reabre(client, criar_usuario, relogio, fechada) -> None:
    dono = criar_usuario("dono", usuario="seu_ze")
    resposta = client.post(f"/api/comandas/{fechada['id']}/reabrir", headers=headers_de(dono))
    assert resposta.status_code == 200, resposta.get_json()
    corpo = resposta.get_json()
    assert corpo["status"] == "aberta"
    assert corpo["pagamentos"] == [] and corpo["troco"] is None
    assert corpo["reaberta_por"] == "seu_ze"
    assert corpo["reaberta_em"] == "2026-12-01T15:00:00Z"

    # Estornados, não apagados.
    pagamentos = db.session.scalars(select(PagamentoComanda)).all()
    assert len(pagamentos) == 2
    assert all(p.estornado_em is not None and p.estornado_por_id == dono.id for p in pagamentos)


def test_reaberta_aceita_itens_e_fecha_de_novo(client, login, fechada) -> None:
    dono = login("dono")
    assert client.post(f"/api/comandas/{fechada['id']}/reabrir", headers=dono).status_code == 200
    resposta = client.post(
        f"/api/comandas/{fechada['id']}/itens",
        json={"produto_id": fechada["produto"].id},
        headers=fechada["headers"],
    )
    assert resposta.status_code == 200
    assert resposta.get_json()["total"] == "36.00"
    resposta = fechar(client, fechada["headers"], fechada["id"], pg(fechada["formas"]["pix"], "36.00"))
    assert resposta.status_code == 200
    assert [p["valor"] for p in resposta.get_json()["pagamentos"]] == ["36.00"]
    assert len(db.session.scalars(select(PagamentoComanda)).all()) == 3


def test_atendente_nao_reabre(client, fechada) -> None:
    resposta = client.post(f"/api/comandas/{fechada['id']}/reabrir", headers=fechada["headers"])
    assert resposta.status_code == 403
    assert resposta.get_json()["codigo"] == "SEM_PERMISSAO"


def test_reabrir_comanda_aberta(client, login, criar_cliente) -> None:
    headers = login("dono")
    comanda = comanda_com_itens(client, headers, criar_cliente("Maria").id)
    resposta = client.post(f"/api/comandas/{comanda['id']}/reabrir", headers=headers)
    assert resposta.status_code == 409
    assert resposta.get_json()["codigo"] == "COMANDA_ABERTA"


def test_cliente_ja_tem_outra_aberta(client, login, fechada) -> None:
    nova = client.post(
        "/api/comandas", json={"cliente_id": fechada["cliente"].id}, headers=fechada["headers"]
    )
    assert nova.status_code == 201
    resposta = client.post(f"/api/comandas/{fechada['id']}/reabrir", headers=login("dono"))
    assert resposta.status_code == 409
    corpo = resposta.get_json()
    assert corpo["codigo"] == "COMANDA_JA_ABERTA"
    assert corpo["comanda_id"] == nova.get_json()["id"]


def test_reabrir_inexistente(client, login) -> None:
    assert client.post("/api/comandas/999/reabrir", headers=login("dono")).status_code == 404
