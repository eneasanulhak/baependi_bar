"""Fechar comanda com uma ou mais formas de pagamento (US2; FR-011 a FR-013)."""

from datetime import date

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models import Comanda, PagamentoComanda
from tests.conftest import headers_de

from .helpers_comanda import comanda_com_itens, fechar, pg


@pytest.fixture
def cenario(client, criar_usuario, criar_cliente, criar_produto, formas):
    """Comanda de R$ 48,00 (4 × Brahma 600) aberta pela atendente "ana"."""
    headers = headers_de(criar_usuario("atendente", usuario="ana"))
    jose = criar_cliente("José")
    brahma = criar_produto("Brahma 600", "12.00")
    comanda = comanda_com_itens(client, headers, jose.id, (brahma.id, 4))
    return {"headers": headers, "comanda": comanda, "cliente": jose, "produto": brahma, "formas": formas}


def test_fechar_com_uma_forma(client, cenario) -> None:
    pix = cenario["formas"]["pix"]
    resposta = fechar(client, cenario["headers"], cenario["comanda"]["id"], pg(pix, "48.00"))
    assert resposta.status_code == 200, resposta.get_json()
    corpo = resposta.get_json()
    assert corpo["status"] == "fechada"
    assert corpo["troco"] == "0.00"
    assert corpo["pagamentos"] == [
        {
            "forma_pagamento_id": pix.id,
            "forma": "Pix",
            "tipo": "outro",
            "valor": "48.00",
            "valor_entregue": None,
        }
    ]
    assert corpo["fechada_por"] == "ana" and corpo["fechada_em"].endswith("Z")


def test_fechar_dividido_em_varias_formas(client, cenario) -> None:
    f = cenario["formas"]
    resposta = fechar(
        client,
        cenario["headers"],
        cenario["comanda"]["id"],
        pg(f["pix"], "20.00"),
        pg(f["cartao de debito"], "18.00"),
        pg(f["dinheiro"], "10.00"),
    )
    assert resposta.status_code == 200, resposta.get_json()
    assert [p["valor"] for p in resposta.get_json()["pagamentos"]] == ["20.00", "18.00", "10.00"]


@pytest.mark.parametrize(
    ("valores", "extra"),
    [
        (["40.00"], {"soma": "40.00", "falta": "8.00"}),
        (["30.00", "20.00"], {"soma": "50.00", "sobra": "2.00"}),
    ],
)
def test_pagamento_diferente_do_total(client, cenario, valores, extra) -> None:
    pix = cenario["formas"]["pix"]
    resposta = fechar(client, cenario["headers"], cenario["comanda"]["id"], *(pg(pix, v) for v in valores))
    assert resposta.status_code == 422
    corpo = resposta.get_json()
    assert corpo["codigo"] == "PAGAMENTO_DIFERENTE_DO_TOTAL"
    assert corpo["total"] == "48.00"
    for chave, valor in extra.items():
        assert corpo[chave] == valor
    assert ("falta" in corpo) != ("sobra" in corpo)
    assert db.session.get(Comanda, cenario["comanda"]["id"]).status == "aberta"
    assert db.session.scalar(select(PagamentoComanda)) is None


def test_comanda_vazia(client, login, criar_cliente, formas) -> None:
    headers = login()
    comanda = comanda_com_itens(client, headers, criar_cliente("Maria").id)
    resposta = fechar(client, headers, comanda["id"], pg(formas["pix"], "1.00"))
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "COMANDA_VAZIA"


def test_troco_em_dinheiro(client, cenario) -> None:
    f = cenario["formas"]
    resposta = fechar(
        client,
        cenario["headers"],
        cenario["comanda"]["id"],
        pg(f["pix"], "8.00"),
        pg(f["dinheiro"], "40.00", "50.00"),
    )
    assert resposta.status_code == 200, resposta.get_json()
    corpo = resposta.get_json()
    assert corpo["troco"] == "10.00"
    dinheiro = next(p for p in corpo["pagamentos"] if p["tipo"] == "dinheiro")
    assert dinheiro["valor"] == "40.00" and dinheiro["valor_entregue"] == "50.00"


def test_troco_fora_do_dinheiro_e_recusado(client, cenario) -> None:
    pix = cenario["formas"]["pix"]
    resposta = fechar(client, cenario["headers"], cenario["comanda"]["id"], pg(pix, "48.00", "50.00"))
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "FORMA_INVALIDA"


def test_entregue_menor_que_o_valor(client, cenario) -> None:
    dinheiro = cenario["formas"]["dinheiro"]
    resposta = fechar(client, cenario["headers"], cenario["comanda"]["id"], pg(dinheiro, "48.00", "40.00"))
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "VALOR_INVALIDO"


def test_so_um_troco_por_fechamento(client, cenario) -> None:
    dinheiro = cenario["formas"]["dinheiro"]
    resposta = fechar(
        client,
        cenario["headers"],
        cenario["comanda"]["id"],
        pg(dinheiro, "24.00", "30.00"),
        pg(dinheiro, "24.00", "30.00"),
    )
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "VALOR_INVALIDO"


def test_forma_inativa(client, cenario, login) -> None:
    dono = login("dono")
    credito = cenario["formas"]["cartao de credito"]
    assert (
        client.patch(f"/api/formas-pagamento/{credito.id}", json={"ativo": False}, headers=dono).status_code
        == 200
    )
    resposta = fechar(client, cenario["headers"], cenario["comanda"]["id"], pg(credito, "48.00"))
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "FORMA_INATIVA"


def test_forma_inexistente(client, cenario) -> None:
    resposta = client.post(
        f"/api/comandas/{cenario['comanda']['id']}/fechar",
        json={"pagamentos": [{"forma_pagamento_id": 9999, "valor": "48.00"}]},
        headers=cenario["headers"],
    )
    assert resposta.status_code == 404


@pytest.mark.parametrize(
    "corpo",
    [{}, {"pagamentos": []}, {"pagamentos": [{"valor": "48.00"}]}],
)
def test_corpo_invalido(client, cenario, corpo) -> None:
    resposta = client.post(
        f"/api/comandas/{cenario['comanda']['id']}/fechar", json=corpo, headers=cenario["headers"]
    )
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "DADOS_INVALIDOS"


def test_valor_com_tres_casas(client, cenario) -> None:
    pix = cenario["formas"]["pix"]
    resposta = fechar(client, cenario["headers"], cenario["comanda"]["id"], pg(pix, "48.001"))
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] in ("VALOR_INVALIDO", "DADOS_INVALIDOS")


def test_item_apos_fechar(client, cenario) -> None:
    comanda_id = cenario["comanda"]["id"]
    assert (
        fechar(client, cenario["headers"], comanda_id, pg(cenario["formas"]["pix"], "48.00")).status_code
        == 200
    )
    resposta = client.post(
        f"/api/comandas/{comanda_id}/itens",
        json={"produto_id": cenario["produto"].id},
        headers=cenario["headers"],
    )
    assert resposta.status_code == 409
    assert resposta.get_json()["codigo"] == "COMANDA_FECHADA"
    resposta = client.patch(
        f"/api/comandas/{comanda_id}/itens/{cenario['produto'].id}",
        json={"delta": -1},
        headers=cenario["headers"],
    )
    assert resposta.get_json()["codigo"] == "COMANDA_FECHADA"


def test_fechar_duas_vezes(client, cenario) -> None:
    pix = cenario["formas"]["pix"]
    comanda_id = cenario["comanda"]["id"]
    assert fechar(client, cenario["headers"], comanda_id, pg(pix, "48.00")).status_code == 200
    resposta = fechar(client, cenario["headers"], comanda_id, pg(pix, "48.00"))
    assert resposta.status_code == 409
    assert resposta.get_json()["codigo"] == "COMANDA_FECHADA"
    assert len(db.session.scalars(select(PagamentoComanda)).all()) == 1


def test_cliente_pode_abrir_outra_depois_de_fechar(client, cenario) -> None:
    assert (
        fechar(
            client, cenario["headers"], cenario["comanda"]["id"], pg(cenario["formas"]["pix"], "48.00")
        ).status_code
        == 200
    )
    resposta = client.post(
        "/api/comandas", json={"cliente_id": cenario["cliente"].id}, headers=cenario["headers"]
    )
    assert resposta.status_code == 201


def test_dia_operacional_gravado(client, relogio, cenario) -> None:
    # 02:30 de 02/12 em Brasília ainda é o dia operacional 01/12 (virada às 06:00).
    relogio.definir_local(2026, 12, 2, 2, 30)
    resposta = fechar(
        client, cenario["headers"], cenario["comanda"]["id"], pg(cenario["formas"]["pix"], "48.00")
    )
    assert resposta.status_code == 200
    assert resposta.get_json()["dia_operacional"] == "2026-12-01"
    pagamento = db.session.scalar(select(PagamentoComanda))
    assert pagamento.dia_operacional == date(2026, 12, 1)
    assert pagamento.registrado_por.usuario == "ana"


def test_fechada_some_das_abertas(client, cenario) -> None:
    assert (
        fechar(
            client, cenario["headers"], cenario["comanda"]["id"], pg(cenario["formas"]["pix"], "48.00")
        ).status_code
        == 200
    )
    assert client.get("/api/comandas", headers=cenario["headers"]).get_json() == []
