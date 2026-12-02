"""Leitura de produtos para a tela de adicionar (US1; FR-026, FR-027)."""

from datetime import timedelta

from flask.testing import FlaskClient

from app.extensions import db


def _lancar(client: FlaskClient, headers: dict[str, str], cliente: str, produto_id: int, vezes: int) -> int:
    resposta = client.post("/api/comandas", json={"cliente_nome": cliente}, headers=headers)
    assert resposta.status_code == 201, resposta.get_json()
    comanda_id = resposta.get_json()["id"]
    for _ in range(vezes):
        r = client.post(f"/api/comandas/{comanda_id}/itens", json={"produto_id": produto_id}, headers=headers)
        assert r.status_code == 200, r.get_json()
    return comanda_id


def test_lista_so_ativos_por_categoria_e_nome(client, login, criar_produto) -> None:
    criar_produto("Skol", "8.00", "Cerveja")
    criar_produto("Amstel", "9.00", "Cerveja")
    criar_produto("Coxinha", "6.50", "Porção")
    criar_produto("Velho", "1.00", "Cerveja", ativo=False)

    resposta = client.get("/api/produtos", headers=login())
    assert resposta.status_code == 200
    corpo = resposta.get_json()
    assert [p["nome"] for p in corpo] == ["Amstel", "Skol", "Coxinha"]
    assert corpo[0] == {
        "id": corpo[0]["id"],
        "nome": "Amstel",
        "preco": "9.00",
        "categoria": "Cerveja",
        "ativo": True,
    }


def test_busca_por_nome_sem_acento(client, login, criar_produto) -> None:
    criar_produto("Pão de queijo", "5.00", "Porção")
    criar_produto("Brahma 600", "12.00", "Cerveja")
    resposta = client.get("/api/produtos", query_string={"q": "PAO"}, headers=login())
    assert [p["nome"] for p in resposta.get_json()] == ["Pão de queijo"]
    resposta = client.get("/api/produtos", query_string={"q": "600"}, headers=login())
    assert [p["nome"] for p in resposta.get_json()] == ["Brahma 600"]


def test_inativos_so_para_o_dono(client, login, criar_produto) -> None:
    criar_produto("Skol")
    criar_produto("Velho", ativo=False)

    resposta = client.get("/api/produtos", query_string={"ativos": "0"}, headers=login("atendente"))
    assert resposta.status_code == 403
    assert resposta.get_json()["codigo"] == "SEM_PERMISSAO"

    resposta = client.get("/api/produtos", query_string={"ativos": "0"}, headers=login("dono"))
    assert resposta.status_code == 200
    assert {p["nome"]: p["ativo"] for p in resposta.get_json()} == {"Skol": True, "Velho": False}


def test_mais_vendidos_ultimos_30_dias_e_so_ativos(client, login, criar_produto, relogio) -> None:
    headers = login()
    antigo = criar_produto("Antigo", "5.00")
    pouco = criar_produto("Pouco", "5.00")
    muito = criar_produto("Muito", "5.00")
    inativo = criar_produto("Saiu de linha", "5.00")
    criar_produto("Nunca vendido", "5.00")

    relogio.avancar(timedelta(days=-31))
    _lancar(client, headers, "Velho cliente", antigo.id, 10)
    relogio.avancar(timedelta(days=31))
    _lancar(client, headers, "Ana", pouco.id, 2)
    _lancar(client, headers, "Bia", muito.id, 3)
    _lancar(client, headers, "Caio", inativo.id, 5)
    inativo.ativo = False
    db.session.commit()

    resposta = client.get("/api/produtos/mais-vendidos", headers=headers)
    assert resposta.status_code == 200
    assert [p["nome"] for p in resposta.get_json()] == ["Muito", "Pouco"]


def test_mais_vendidos_respeita_o_limite(client, login, criar_produto) -> None:
    headers = login()
    for i in range(4):
        produto = criar_produto(f"P{i}", "1.00")
        _lancar(client, headers, f"Cliente {i}", produto.id, i + 1)
    resposta = client.get("/api/produtos/mais-vendidos", query_string={"limite": 2}, headers=headers)
    assert [p["nome"] for p in resposta.get_json()] == ["P3", "P2"]


def test_mais_vendidos_padrao_e_12(client, login, criar_produto) -> None:
    headers = login()
    comanda_id = _lancar(client, headers, "Ana", criar_produto("P00", "1.00").id, 1)
    for i in range(1, 15):
        produto = criar_produto(f"P{i:02d}", "1.00")
        client.post(f"/api/comandas/{comanda_id}/itens", json={"produto_id": produto.id}, headers=headers)
    assert len(client.get("/api/produtos/mais-vendidos", headers=headers).get_json()) == 12


def test_limite_invalido(client, login) -> None:
    resposta = client.get("/api/produtos/mais-vendidos", query_string={"limite": "abc"}, headers=login())
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "DADOS_INVALIDOS"
