"""Campos e helpers comuns dos schemas (research.md D2, D4, D5)."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from marshmallow import Schema, ValidationError, fields

from ..erros import DADOS_INVALIDOS, VALOR_INVALIDO, ErroNegocio
from ..tempo import como_utc
from ..texto import limpar_nome

CENTAVO = Decimal("0.01")


def dinheiro_str(valor: Decimal | None) -> str | None:
    """Decimal → "12.50". Nunca passa por float."""
    if valor is None:
        return None
    return str(Decimal(valor).quantize(CENTAVO))


class Dinheiro(fields.Field):
    """Dinheiro como string decimal com duas casas ("12.50").

    Na entrada, recusa com VALOR_INVALIDO: mais de duas casas, negativo, zero (salvo
    `permite_zero=True`), número não finito e booleanos. Nunca arredonda em silêncio.
    """

    def __init__(self, *, permite_zero: bool = False, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.permite_zero = permite_zero

    def _serialize(self, value: Any, attr: str | None, obj: Any, **kwargs: Any) -> str | None:
        return dinheiro_str(value)

    def _deserialize(self, value: Any, attr: str | None, data: Any, **kwargs: Any) -> Decimal:
        campo = self.data_key or self.name or "valor"
        if isinstance(value, bool) or not isinstance(value, str | int | float):
            raise self._invalido(campo, 'Informe um valor em reais, como "12.50".')
        try:
            valor = Decimal(str(value).strip())
        except InvalidOperation:
            raise self._invalido(campo, 'Informe um valor em reais, como "12.50".') from None
        if not valor.is_finite():
            raise self._invalido(campo, 'Informe um valor em reais, como "12.50".')
        if valor != valor.quantize(CENTAVO):
            raise self._invalido(campo, "Use no máximo duas casas decimais.")
        if valor < 0:
            raise self._invalido(campo, "O valor não pode ser negativo.")
        if valor == 0 and not self.permite_zero:
            raise self._invalido(campo, "O valor precisa ser maior que zero.")
        return valor.quantize(CENTAVO)

    @staticmethod
    def _invalido(campo: str, mensagem: str) -> ErroNegocio:
        return ErroNegocio(
            VALOR_INVALIDO, f'Valor inválido em "{campo}": {mensagem}', campos={campo: [mensagem]}
        )


class TextoLimpo(fields.String):
    """Texto sem espaços nas pontas e com espaços simples ("  Zé  Pequeno " → "Zé Pequeno")."""

    def _deserialize(self, value: Any, attr: str | None, data: Any, **kwargs: Any) -> str:
        return limpar_nome(super()._deserialize(value, attr, data, **kwargs))


class InstanteUTC(fields.Field):
    """Instante em ISO 8601 UTC com "Z" (2026-12-01T23:10:00Z). Só saída."""

    def _serialize(self, value: Any, attr: str | None, obj: Any, **kwargs: Any) -> str | None:
        if value is None:
            return None
        assert isinstance(value, datetime)
        return como_utc(value).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class NomeUsuario(fields.Function):
    """Serializa um relacionamento com Usuario como o login dele (ex.: "ana")."""

    def __init__(self, atributo: str, **kwargs: Any) -> None:
        super().__init__(
            serialize=lambda obj: getattr(getattr(obj, atributo), "usuario", None), dump_only=True, **kwargs
        )


def carregar(schema: Schema, dados: Any) -> dict[str, Any]:
    """Valida a entrada; erros de schema viram 422 DADOS_INVALIDOS com `campos`."""
    if dados is None:
        dados = {}
    if not isinstance(dados, dict):
        raise ErroNegocio(DADOS_INVALIDOS, "O corpo da requisição precisa ser um objeto JSON.")
    try:
        return schema.load(dados)
    except ValidationError as erro:
        raise ErroNegocio(
            DADOS_INVALIDOS, "Dados inválidos. Confira os campos.", campos=erro.messages
        ) from None
