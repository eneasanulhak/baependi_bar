"""Busca e cadastro rápido de clientes (US1; FR-019 a FR-023; research.md R3)."""

from datetime import timedelta

import pytest
from flask.testing import FlaskClient

from app import tempo
from app.extensions import db
from app.models import Cliente, Comanda


def _comanda_antiga(cliente: Cliente, autor_id: int, dias_atras: int, aberta: bool = False) -> Comanda:
    """Comanda gravada direto no banco, para medir a frequência do cliente."""
    comanda = Comanda(
        cliente_id=cliente.id,
        status="aberta" if aberta else "fechada",
        cliente_aberta_id=cliente.id if aberta else None,
        aberta_por_id=autor_id,
        aberta_em=tempo.agora_utc() - timedelta(days=dias_atras),
    )
    db.session.add(comanda)
    db.session.commit()
    return comanda


def _buscar(client: FlaskClient, headers: dict[str, str], q: str) -> list[dict]:
    resposta = client.get("/api/clientes/busca", query_string={"q": q}, headers=headers)
    assert resposta.status_code == 200, resposta.get_json()
    return resposta.get_json()


@pytest.mark.parametrize("q", ["", "j", " j ", "  "])
def test_menos_de_dois_caracteres_nao_busca(client, login, criar_cliente, q: str) -> None:
    criar_cliente("José")
    assert _buscar(client, login("atendente"), q) == []


def test_busca_sem_acento_e_sem_maiusculas(client, login, criar_cliente) -> None:
    criar_cliente("José")
    criar_cliente("JOÃO")
    nomes = {c["nome"] for c in _buscar(client, login("atendente"), "jo")}
    assert nomes == {"José", "JOÃO"}
    assert [c["nome"] for c in _buscar(client, login("atendente"), "jose")] == ["José"]
    assert [c["nome"] for c in _buscar(client, login("atendente"), "JOSÉ")] == ["José"]


def test_acha_trecho_no_meio_do_nome(client, login, criar_cliente) -> None:
    criar_cliente("Antônio Carlos")
    assert [c["nome"] for c in _buscar(client, login(), "carl")] == ["Antônio Carlos"]
    assert [c["nome"] for c in _buscar(client, login(), "tonio")] == ["Antônio Carlos"]


def test_caracteres_curinga_sao_literais(client, login, criar_cliente) -> None:
    criar_cliente("Ana")
    assert _buscar(client, login(), "%%") == []
    assert _buscar(client, login(), "a_") == []


def test_inativo_nao_aparece(client, login, criar_cliente) -> None:
    criar_cliente("José Ativo")
    criar_cliente("José Inativo", ativo=False)
    assert [c["nome"] for c in _buscar(client, login(), "jose")] == ["José Ativo"]


def test_limite_de_15_resultados(client, login, criar_cliente) -> None:
    for i in range(20):
        criar_cliente(f"Maria {i:02d}")
    assert len(_buscar(client, login(), "maria")) == 15


def test_ordem_comeca_com_depois_frequencia_depois_nome(client, login, criar_cliente, autor, relogio) -> None:
    # "jo" no meio do nome vem depois de todos que começam com "jo"
    meio = criar_cliente("Antônio José")
    for _ in range(5):
        _comanda_antiga(meio, autor.id, dias_atras=1)

    joana = criar_cliente("Joana")
    joaquim = criar_cliente("Joaquim")
    criar_cliente("Jorge")  # sem comandas
    for _ in range(3):
        _comanda_antiga(joaquim, autor.id, dias_atras=2)
    _comanda_antiga(joana, autor.id, dias_atras=10)
    # comandas com mais de 30 dias não contam
    for _ in range(10):
        _comanda_antiga(joana, autor.id, dias_atras=31)

    nomes = [c["nome"] for c in _buscar(client, login(), "jo")]
    assert nomes == ["Joaquim", "Joana", "Jorge", "Antônio José"]


def test_empate_de_frequencia_ordena_por_nome(client, login, criar_cliente) -> None:
    criar_cliente("Josué")
    criar_cliente("Joana")
    criar_cliente("José")
    assert [c["nome"] for c in _buscar(client, login(), "jo")] == ["Joana", "José", "Josué"]


def test_resultado_traz_telefone_e_comanda_aberta(client, login, criar_cliente, autor) -> None:
    com_comanda = criar_cliente("José", telefone="35999990000")
    criar_cliente("José", telefone="35988880000")
    aberta = _comanda_antiga(com_comanda, autor.id, dias_atras=0, aberta=True)
    _comanda_antiga(com_comanda, autor.id, dias_atras=3)  # fechada: não conta como aberta

    resultado = _buscar(client, login(), "jose")
    por_telefone = {c["telefone"]: c for c in resultado}
    assert set(por_telefone) == {"35999990000", "35988880000"}
    assert por_telefone["35999990000"]["comanda_aberta_id"] == aberta.id
    assert por_telefone["35988880000"]["comanda_aberta_id"] is None
    assert set(resultado[0]) == {"id", "nome", "telefone", "comanda_aberta_id"}


def test_busca_exige_login(client) -> None:
    assert client.get("/api/clientes/busca?q=jo").status_code == 401


# --- cadastro rápido (POST /clientes) ---


def test_criar_cliente_com_telefone_mascarado(client, login) -> None:
    resposta = client.post(
        "/api/clientes", json={"nome": "  José   da Silva ", "telefone": "(35) 99999-0000"}, headers=login()
    )
    assert resposta.status_code == 201, resposta.get_json()
    corpo = resposta.get_json()
    assert corpo["nome"] == "José da Silva"
    assert corpo["telefone"] == "35999990000"
    assert corpo["ativo"] is True
    assert set(corpo) == {"id", "nome", "telefone", "ativo", "criado_em", "atualizado_em"}
    assert corpo["criado_em"].endswith("Z")
    cliente = db.session.get(Cliente, corpo["id"])
    assert cliente.nome_busca == "jose da silva"


def test_criar_cliente_sem_telefone(client, login) -> None:
    resposta = client.post("/api/clientes", json={"nome": "Zé"}, headers=login())
    assert resposta.status_code == 201
    assert resposta.get_json()["telefone"] is None


def test_nomes_podem_repetir(client, login) -> None:
    headers = login()
    assert client.post("/api/clientes", json={"nome": "José"}, headers=headers).status_code == 201
    assert client.post("/api/clientes", json={"nome": "José"}, headers=headers).status_code == 201


def test_telefone_duplicado_com_mascara_diferente(client, login, criar_cliente) -> None:
    criar_cliente("José", telefone="35999990000")
    resposta = client.post(
        "/api/clientes", json={"nome": "Outro", "telefone": "35 9 9999-0000"}, headers=login()
    )
    assert resposta.status_code == 409
    assert resposta.get_json()["codigo"] == "TELEFONE_DUPLICADO"


@pytest.mark.parametrize("corpo", [{}, {"nome": ""}, {"nome": "   "}, {"nome": "x" * 121}, {"nome": 5}])
def test_nome_obrigatorio(client, login, corpo: dict) -> None:
    resposta = client.post("/api/clientes", json=corpo, headers=login())
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "DADOS_INVALIDOS"
    assert "nome" in resposta.get_json()["campos"]


def test_telefone_invalido(client, login) -> None:
    resposta = client.post("/api/clientes", json={"nome": "José", "telefone": "1234"}, headers=login())
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "DADOS_INVALIDOS"
    assert "telefone" in resposta.get_json()["campos"]
