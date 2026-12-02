"""Abrir comanda e lançar consumo (US1; FR-001 a FR-010)."""

from decimal import Decimal

import pytest
from flask.testing import FlaskClient
from sqlalchemy import select

from app.extensions import db
from app.models import Cliente, Comanda, EventoItem, ItemComanda


def _abrir(client: FlaskClient, headers: dict[str, str], **corpo) -> dict:
    resposta = client.post("/api/comandas", json=corpo, headers=headers)
    assert resposta.status_code == 201, resposta.get_json()
    return resposta.get_json()


def _mais(client: FlaskClient, headers: dict[str, str], comanda_id: int, produto_id: int):
    return client.post(f"/api/comandas/{comanda_id}/itens", json={"produto_id": produto_id}, headers=headers)


def _delta(client, headers, comanda_id: int, produto_id: int, delta: int, **extra):
    return client.patch(
        f"/api/comandas/{comanda_id}/itens/{produto_id}", json={"delta": delta, **extra}, headers=headers
    )


# --- abrir ---


def test_abrir_por_cliente_id(client, login, criar_cliente) -> None:
    jose = criar_cliente("José", telefone="35999990000")
    comanda = _abrir(client, login(), cliente_id=jose.id)
    assert comanda["status"] == "aberta"
    assert comanda["cliente"] == {"id": jose.id, "nome": "José", "telefone": "35999990000"}
    assert comanda["itens"] == [] and comanda["total"] == "0.00"
    assert comanda["pagamentos"] == [] and comanda["troco"] is None
    assert comanda["aberta_em"].endswith("Z")
    for campo in ("fechada_por", "fechada_em", "reaberta_por", "reaberta_em", "dia_operacional"):
        assert comanda[campo] is None


def test_abrir_registra_quem_abriu(client, criar_usuario) -> None:
    from tests.conftest import headers_de

    ana = criar_usuario("atendente", usuario="ana")
    comanda = _abrir(client, headers_de(ana), cliente_nome="José")
    assert comanda["aberta_por"] == "ana"


def test_abrir_cadastrando_cliente_na_hora(client, login) -> None:
    comanda = _abrir(client, login(), cliente_nome=" Zé  Pequeno ", cliente_telefone="(35) 9 8888-0000")
    assert comanda["cliente"]["nome"] == "Zé Pequeno"
    assert comanda["cliente"]["telefone"] == "35988880000"
    cliente = db.session.get(Cliente, comanda["cliente"]["id"])
    assert cliente.nome_busca == "ze pequeno" and cliente.ativo


def test_abrir_com_telefone_de_outro_cliente(client, login, criar_cliente) -> None:
    criar_cliente("José", telefone="35999990000")
    resposta = client.post(
        "/api/comandas", json={"cliente_nome": "Outro", "cliente_telefone": "35999990000"}, headers=login()
    )
    assert resposta.status_code == 409
    assert resposta.get_json()["codigo"] == "TELEFONE_DUPLICADO"
    assert db.session.scalar(select(Comanda)) is None


def test_segunda_comanda_do_mesmo_cliente(client, login, criar_cliente) -> None:
    jose = criar_cliente("José")
    headers = login()
    primeira = _abrir(client, headers, cliente_id=jose.id)
    resposta = client.post("/api/comandas", json={"cliente_id": jose.id}, headers=headers)
    assert resposta.status_code == 409
    corpo = resposta.get_json()
    assert corpo["codigo"] == "COMANDA_JA_ABERTA"
    assert corpo["comanda_id"] == primeira["id"]


@pytest.mark.parametrize(
    "corpo",
    [{}, {"cliente_id": 1, "cliente_nome": "José"}, {"cliente_nome": ""}, {"cliente_id": "x"}],
)
def test_abrir_com_corpo_invalido(client, login, corpo: dict) -> None:
    resposta = client.post("/api/comandas", json=corpo, headers=login())
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "DADOS_INVALIDOS"


def test_abrir_para_cliente_inexistente(client, login) -> None:
    resposta = client.post("/api/comandas", json={"cliente_id": 999}, headers=login())
    assert resposta.status_code == 404
    assert resposta.get_json()["codigo"] == "NAO_ENCONTRADO"


def test_abrir_para_cliente_inativo(client, login, criar_cliente) -> None:
    inativo = criar_cliente("José", ativo=False)
    resposta = client.post("/api/comandas", json={"cliente_id": inativo.id}, headers=login())
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "CLIENTE_INATIVO"


# --- lançar ---


def test_tres_toques_viram_uma_linha_com_quantidade_3(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto("Brahma 600", "12.00")
    comanda = _abrir(client, headers, cliente_nome="José")
    for _ in range(3):
        resposta = _mais(client, headers, comanda["id"], brahma.id)
        assert resposta.status_code == 200
    corpo = resposta.get_json()
    assert corpo["itens"] == [
        {
            "produto_id": brahma.id,
            "nome": "Brahma 600",
            "quantidade": 3,
            "preco_unitario": "12.00",
            "subtotal": "36.00",
        }
    ]
    assert corpo["total"] == "36.00"
    assert db.session.scalar(select(db.func.count()).select_from(ItemComanda)) == 1


def test_total_soma_varios_produtos_ao_centavo(client, login, criar_produto) -> None:
    headers = login()
    a = criar_produto("Coxinha", "6.10")
    b = criar_produto("Água", "3.35")
    comanda = _abrir(client, headers, cliente_nome="José")
    for _ in range(3):
        _mais(client, headers, comanda["id"], a.id)
    corpo = _mais(client, headers, comanda["id"], b.id).get_json()
    assert [i["subtotal"] for i in corpo["itens"]] == ["18.30", "3.35"]
    assert corpo["total"] == "21.65"


def test_preco_fica_gravado_no_item(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto("Brahma 600", "12.00")
    comanda = _abrir(client, headers, cliente_nome="José")
    _mais(client, headers, comanda["id"], brahma.id)
    brahma.preco = Decimal("15.00")
    db.session.commit()

    corpo = _mais(client, headers, comanda["id"], brahma.id).get_json()
    assert corpo["itens"][0]["preco_unitario"] == "12.00"
    assert corpo["total"] == "24.00"

    outra = _abrir(client, headers, cliente_nome="Maria")
    assert _mais(client, headers, outra["id"], brahma.id).get_json()["itens"][0]["preco_unitario"] == "15.00"


def test_patch_mais_um_e_menos_um_ate_remover(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    assert _delta(client, headers, comanda["id"], brahma.id, 1).get_json()["itens"][0]["quantidade"] == 1
    assert _delta(client, headers, comanda["id"], brahma.id, 1).get_json()["itens"][0]["quantidade"] == 2
    assert _delta(client, headers, comanda["id"], brahma.id, -1).get_json()["itens"][0]["quantidade"] == 1
    corpo = _delta(client, headers, comanda["id"], brahma.id, -1).get_json()
    assert corpo["itens"] == [] and corpo["total"] == "0.00"
    assert db.session.scalar(select(ItemComanda)) is None


def test_menos_um_em_item_ausente_nao_e_erro(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    resposta = _delta(client, headers, comanda["id"], brahma.id, -1)
    assert resposta.status_code == 200
    assert resposta.get_json()["itens"] == []
    assert db.session.scalar(select(EventoItem)) is None


@pytest.mark.parametrize(
    "corpo", [{}, {"delta": 2}, {"delta": 0}, {"delta": "1"}, {"delta": -1, "desfazer": "s"}]
)
def test_delta_invalido(client, login, criar_produto, corpo: dict) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    resposta = client.patch(f"/api/comandas/{comanda['id']}/itens/{brahma.id}", json=corpo, headers=headers)
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "DADOS_INVALIDOS"


def test_produto_inativo_ausente_e_recusado(client, login, criar_produto) -> None:
    headers = login()
    velho = criar_produto("Velho", ativo=False)
    comanda = _abrir(client, headers, cliente_nome="José")
    for resposta in (
        _mais(client, headers, comanda["id"], velho.id),
        _delta(client, headers, comanda["id"], velho.id, 1),
    ):
        assert resposta.status_code == 422
        assert resposta.get_json()["codigo"] == "PRODUTO_INATIVO"


def test_produto_inativo_ja_presente_pode_mudar(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    _mais(client, headers, comanda["id"], brahma.id)
    brahma.ativo = False
    db.session.commit()
    assert _mais(client, headers, comanda["id"], brahma.id).get_json()["itens"][0]["quantidade"] == 2
    assert _delta(client, headers, comanda["id"], brahma.id, 1).get_json()["itens"][0]["quantidade"] == 3
    assert _delta(client, headers, comanda["id"], brahma.id, -1).get_json()["itens"][0]["quantidade"] == 2


def test_produto_ou_comanda_inexistente(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    assert _mais(client, headers, comanda["id"], 999).status_code == 404
    assert _mais(client, headers, 999, brahma.id).status_code == 404
    assert client.get("/api/comandas/999", headers=headers).status_code == 404


def test_cliente_desativado_com_comanda_aberta_continua_operavel(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    cliente = db.session.get(Cliente, comanda["cliente"]["id"])
    cliente.ativo = False
    db.session.commit()
    assert _mais(client, headers, comanda["id"], brahma.id).status_code == 200


def test_comanda_fechada_nao_aceita_itens(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    _mais(client, headers, comanda["id"], brahma.id)
    registro = db.session.get(Comanda, comanda["id"])
    registro.status = "fechada"
    registro.cliente_aberta_id = None
    db.session.commit()

    for resposta in (
        _mais(client, headers, comanda["id"], brahma.id),
        _delta(client, headers, comanda["id"], brahma.id, -1),
    ):
        assert resposta.status_code == 409
        assert resposta.get_json()["codigo"] == "COMANDA_FECHADA"
    assert db.session.scalar(select(ItemComanda.quantidade)) == 1


# --- auditoria (FR-008, FR-009) ---


def test_eventos_registram_usuario_delta_e_desfazer(client, criar_usuario, criar_produto) -> None:
    from tests.conftest import headers_de

    ana = criar_usuario("atendente", usuario="ana")
    dono = criar_usuario("dono", usuario="eneas")
    brahma = criar_produto()
    comanda = _abrir(client, headers_de(ana), cliente_nome="José")
    _mais(client, headers_de(ana), comanda["id"], brahma.id)
    _mais(client, headers_de(dono), comanda["id"], brahma.id)
    _delta(client, headers_de(ana), comanda["id"], brahma.id, -1, desfazer=True)
    _delta(client, headers_de(dono), comanda["id"], brahma.id, -1)

    eventos = db.session.scalars(select(EventoItem).order_by(EventoItem.id)).all()
    assert [(e.usuario_id, e.delta, e.desfazer) for e in eventos] == [
        (ana.id, 1, False),
        (dono.id, 1, False),
        (ana.id, -1, True),
        (dono.id, -1, False),
    ]
    assert all(e.comanda_id == comanda["id"] and e.produto_id == brahma.id for e in eventos)
    assert all(e.criado_em is not None for e in eventos)


# --- leitura ---


def test_detalhar_comanda(client, login, criar_produto) -> None:
    headers = login()
    brahma = criar_produto()
    comanda = _abrir(client, headers, cliente_nome="José")
    _mais(client, headers, comanda["id"], brahma.id)
    resposta = client.get(f"/api/comandas/{comanda['id']}", headers=headers)
    assert resposta.status_code == 200
    assert resposta.get_json()["total"] == "12.00"


def test_lista_de_abertas_com_total_por_ordem_de_abertura(client, login, criar_produto, relogio) -> None:
    from datetime import timedelta

    headers = login()
    brahma = criar_produto("Brahma", "12.00")
    jose = _abrir(client, headers, cliente_nome="José")
    relogio.avancar(timedelta(minutes=5))
    maria = _abrir(client, headers, cliente_nome="Maria")
    _mais(client, headers, maria["id"], brahma.id)
    _mais(client, headers, maria["id"], brahma.id)
    fechada = _abrir(client, headers, cliente_nome="Pedro")
    registro = db.session.get(Comanda, fechada["id"])
    registro.status, registro.cliente_aberta_id = "fechada", None
    db.session.commit()

    for url in ("/api/comandas?status=aberta", "/api/comandas"):
        resposta = client.get(url, headers=headers)
        assert resposta.status_code == 200
        corpo = resposta.get_json()
        assert [c["id"] for c in corpo] == [jose["id"], maria["id"]]
        assert corpo[1] == {
            "id": maria["id"],
            "cliente": {"id": maria["cliente"]["id"], "nome": "Maria"},
            "status": "aberta",
            "total": "24.00",
            "aberta_em": maria["aberta_em"],
        }


def test_status_desconhecido(client, login) -> None:
    resposta = client.get("/api/comandas?status=xyz", headers=login())
    assert resposta.status_code == 422


def test_comandas_exigem_login(client) -> None:
    assert client.get("/api/comandas").status_code == 401
    assert client.post("/api/comandas", json={"cliente_nome": "José"}).status_code == 401
