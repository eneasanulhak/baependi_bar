"""Cadastro de formas de pagamento (US2; FR-044 a FR-046, research.md R10)."""

from app.financeiro import formas_pagamento

from .helpers_comanda import comanda_com_itens, fechar, pg


def test_carga_inicial(client, login, formas) -> None:
    resposta = client.get("/api/formas-pagamento", headers=login())
    assert resposta.status_code == 200
    assert [(f["nome"], f["tipo"]) for f in resposta.get_json()] == [
        ("Dinheiro", "dinheiro"),
        ("Pix", "outro"),
        ("Cartão de débito", "outro"),
        ("Cartão de crédito", "outro"),
        ("Fiado", "fiado"),
    ]
    assert all(f["ativo"] for f in resposta.get_json())


def test_carga_inicial_e_idempotente(app, formas) -> None:
    assert formas_pagamento.garantir_formas_iniciais() == 0


def test_carga_nao_recria_especial_renomeada(client, login, formas) -> None:
    dono = login("dono")
    client.patch(f"/api/formas-pagamento/{formas['dinheiro'].id}", json={"nome": "Espécie"}, headers=dono)
    assert formas_pagamento.garantir_formas_iniciais() == 0


def test_criar_voucher(client, login, formas) -> None:
    resposta = client.post("/api/formas-pagamento", json={"nome": "  Voucher "}, headers=login("dono"))
    assert resposta.status_code == 201
    corpo = resposta.get_json()
    assert corpo["nome"] == "Voucher" and corpo["tipo"] == "outro" and corpo["ativo"]
    assert corpo["ordem"] == 6


def test_criar_nunca_cria_especial(client, login, formas) -> None:
    resposta = client.post(
        "/api/formas-pagamento", json={"nome": "Sicoob", "tipo": "dinheiro"}, headers=login("dono")
    )
    # Campo desconhecido é recusado pelo schema; tipo não é escolhido pelo dono.
    assert resposta.status_code == 422


def test_renomear_dinheiro(client, login, formas) -> None:
    resposta = client.patch(
        f"/api/formas-pagamento/{formas['dinheiro'].id}", json={"nome": "Espécie"}, headers=login("dono")
    )
    assert resposta.status_code == 200
    assert resposta.get_json()["nome"] == "Espécie"
    assert resposta.get_json()["tipo"] == "dinheiro"


def test_desativar_especial(client, login, formas) -> None:
    dono = login("dono")
    for chave in ("dinheiro", "fiado"):
        resposta = client.patch(
            f"/api/formas-pagamento/{formas[chave].id}", json={"ativo": False}, headers=dono
        )
        assert resposta.status_code == 409
        assert resposta.get_json()["codigo"] == "FORMA_ESPECIAL"


def test_nome_duplicado_sem_diferenciar_acentos(client, login, formas) -> None:
    dono = login("dono")
    resposta = client.post("/api/formas-pagamento", json={"nome": "cartao de DEBITO"}, headers=dono)
    assert resposta.status_code == 409
    assert resposta.get_json()["codigo"] == "NOME_DUPLICADO"
    resposta = client.patch(f"/api/formas-pagamento/{formas['pix'].id}", json={"nome": "Fiádo"}, headers=dono)
    assert resposta.status_code == 409
    assert resposta.get_json()["codigo"] == "NOME_DUPLICADO"


def test_renomear_para_o_proprio_nome(client, login, formas) -> None:
    resposta = client.patch(
        f"/api/formas-pagamento/{formas['pix'].id}", json={"nome": "PIX"}, headers=login("dono")
    )
    assert resposta.status_code == 200
    assert resposta.get_json()["nome"] == "PIX"


def test_inativa_some_das_ativas_e_fica_no_pagamento_antigo(
    client, login, criar_cliente, criar_produto, formas
) -> None:
    dono = login("dono")
    credito = formas["cartao de credito"]
    produto = criar_produto("Água", "4.00")
    comanda = comanda_com_itens(client, dono, criar_cliente("José").id, (produto.id, 1))
    assert fechar(client, dono, comanda["id"], pg(credito, "4.00")).status_code == 200

    assert (
        client.patch(f"/api/formas-pagamento/{credito.id}", json={"ativo": False}, headers=dono).status_code
        == 200
    )

    ativas = client.get("/api/formas-pagamento?ativas=1", headers=dono).get_json()
    assert credito.id not in [f["id"] for f in ativas]
    todas = client.get("/api/formas-pagamento", headers=dono).get_json()
    assert next(f for f in todas if f["id"] == credito.id)["ativo"] is False

    antiga = client.get(f"/api/comandas/{comanda['id']}", headers=dono).get_json()
    assert antiga["pagamentos"][0]["forma"] == "Cartão de crédito"


def test_reativar(client, login, formas) -> None:
    dono = login("dono")
    pix = formas["pix"].id
    client.patch(f"/api/formas-pagamento/{pix}", json={"ativo": False}, headers=dono)
    resposta = client.patch(f"/api/formas-pagamento/{pix}", json={"ativo": True, "ordem": 9}, headers=dono)
    assert resposta.status_code == 200
    assert resposta.get_json()["ativo"] is True and resposta.get_json()["ordem"] == 9


def test_atendente_nao_altera(client, login, formas) -> None:
    atendente = login()
    resposta = client.post("/api/formas-pagamento", json={"nome": "Voucher"}, headers=atendente)
    assert resposta.status_code == 403 and resposta.get_json()["codigo"] == "SEM_PERMISSAO"
    resposta = client.patch(
        f"/api/formas-pagamento/{formas['pix'].id}", json={"nome": "X"}, headers=atendente
    )
    assert resposta.status_code == 403 and resposta.get_json()["codigo"] == "SEM_PERMISSAO"
    assert client.get("/api/formas-pagamento?ativas=1", headers=atendente).status_code == 200


def test_alterar_inexistente(client, login, formas) -> None:
    assert (
        client.patch("/api/formas-pagamento/999", json={"nome": "X"}, headers=login("dono")).status_code
        == 404
    )
