from datetime import UTC, datetime
from decimal import Decimal

import pytest
from marshmallow import Schema, fields

from app.erros import DADOS_INVALIDOS, VALOR_INVALIDO, ErroNegocio
from app.schemas.comum import Dinheiro, InstanteUTC, carregar
from app.texto import limpar_nome, normalizar_nome, normalizar_telefone

# --- nomes ---


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("José", "jose"),
        ("  JOÃO   da  Silva ", "joao da silva"),
        ("Conceição", "conceicao"),
        ("Zé", "ze"),
        ("Müller", "muller"),
    ],
)
def test_normalizar_nome(entrada: str, esperado: str) -> None:
    assert normalizar_nome(entrada) == esperado


def test_limpar_nome_mantem_acentos() -> None:
    assert limpar_nome("  José   Maria ") == "José Maria"


# --- telefones ---


@pytest.mark.parametrize("entrada", ["(35) 99999-0000", "35999990000", "35 9 9999 0000", "35.99999.0000"])
def test_telefone_guarda_so_digitos(entrada: str) -> None:
    assert normalizar_telefone(entrada) == "35999990000"


def test_telefone_fixo_com_10_digitos() -> None:
    assert normalizar_telefone("(35) 3341-1234") == "3533411234"


@pytest.mark.parametrize("entrada", [None, "", "   ", "-"])
def test_telefone_vazio_vira_none(entrada: str | None) -> None:
    assert normalizar_telefone(entrada) is None


@pytest.mark.parametrize("entrada", ["9999-0000", "553599999000012"])
def test_telefone_com_digitos_de_menos_ou_de_mais(entrada: str) -> None:
    with pytest.raises(ErroNegocio) as erro:
        normalizar_telefone(entrada)
    assert erro.value.codigo == DADOS_INVALIDOS
    assert "telefone" in erro.value.extras["campos"]


# --- dinheiro ---


class Pagamento(Schema):
    valor = Dinheiro(required=True)
    troco_inicial = Dinheiro(permite_zero=True, load_default=None)


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("12.50", Decimal("12.50")),
        ("12.5", Decimal("12.50")),
        ("7", Decimal("7.00")),
        (12, Decimal("12.00")),
        ("1.230", Decimal("1.23")),
    ],
)
def test_dinheiro_aceita(entrada: object, esperado: Decimal) -> None:
    assert carregar(Pagamento(), {"valor": entrada})["valor"] == esperado


@pytest.mark.parametrize(
    "entrada", ["1.234", "-1.00", "0", "0.00", "abc", "NaN", "Infinity", True, None, [1]]
)
def test_dinheiro_recusa(entrada: object) -> None:
    with pytest.raises(ErroNegocio) as erro:
        carregar(Pagamento(), {"valor": entrada})
    assert erro.value.codigo in {VALOR_INVALIDO, DADOS_INVALIDOS}
    if entrada is not None:
        assert erro.value.codigo == VALOR_INVALIDO
        assert "valor" in erro.value.extras["campos"]


def test_dinheiro_zero_permitido_quando_declarado() -> None:
    dados = carregar(Pagamento(), {"valor": "1.00", "troco_inicial": "0"})
    assert dados["troco_inicial"] == Decimal("0.00")


def test_dinheiro_serializa_com_duas_casas() -> None:
    class Saida(Schema):
        total = Dinheiro()
        vazio = Dinheiro()

    assert Saida().dump({"total": Decimal("48"), "vazio": None}) == {"total": "48.00", "vazio": None}


def test_instante_utc_sai_com_z() -> None:
    class Saida(Schema):
        quando = InstanteUTC()

    assert Saida().dump({"quando": datetime(2026, 12, 1, 23, 10, 5, 123, tzinfo=UTC)}) == {
        "quando": "2026-12-01T23:10:05Z"
    }


def test_carregar_converte_erro_de_schema() -> None:
    class Nome(Schema):
        nome = fields.String(required=True)

    with pytest.raises(ErroNegocio) as erro:
        carregar(Nome(), {})
    assert erro.value.codigo == DADOS_INVALIDOS
    assert erro.value.http == 422
    assert "nome" in erro.value.extras["campos"]


def test_carregar_recusa_corpo_que_nao_e_objeto() -> None:
    with pytest.raises(ErroNegocio):
        carregar(Pagamento(), ["valor"])
