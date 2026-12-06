"""Atalhos para montar comandas pela API nos testes da US2."""

from flask.testing import FlaskClient


def comanda_com_itens(
    client: FlaskClient, headers: dict[str, str], cliente_id: int, *produtos: tuple[int, int]
) -> dict:
    """Abre comanda para o cliente e lança (produto_id, quantidade) de cada par."""
    resposta = client.post("/api/comandas", json={"cliente_id": cliente_id}, headers=headers)
    assert resposta.status_code == 201, resposta.get_json()
    comanda = resposta.get_json()
    for produto_id, quantidade in produtos:
        for _ in range(quantidade):
            resposta = client.post(
                f"/api/comandas/{comanda['id']}/itens", json={"produto_id": produto_id}, headers=headers
            )
            assert resposta.status_code == 200, resposta.get_json()
            comanda = resposta.get_json()
    return comanda


def fechar(client: FlaskClient, headers: dict[str, str], comanda_id: int, *pagamentos: dict):
    return client.post(
        f"/api/comandas/{comanda_id}/fechar", json={"pagamentos": list(pagamentos)}, headers=headers
    )


def pg(forma, valor: str, entregue: str | None = None) -> dict:
    corpo = {"forma_pagamento_id": forma.id, "valor": valor}
    if entregue is not None:
        corpo["valor_entregue"] = entregue
    return corpo
