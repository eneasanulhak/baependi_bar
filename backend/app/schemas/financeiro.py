"""Formas de pagamento e entrada do fechamento (contracts/api.md)."""

from marshmallow import Schema, fields, validate

from .comum import Dinheiro, TextoLimpo


class FormaSchema(Schema):
    """`Forma` de contracts/api.md."""

    id = fields.Integer(dump_only=True)
    nome = fields.String(dump_only=True)
    tipo = fields.String(dump_only=True)
    ordem = fields.Integer(dump_only=True)
    ativo = fields.Boolean(dump_only=True)


class ListarFormasSchema(Schema):
    ativas = fields.String(load_default="0", validate=validate.OneOf(["0", "1"]))


class NovaFormaSchema(Schema):
    nome = TextoLimpo(required=True, validate=validate.Length(min=1, max=40))
    ordem = fields.Integer(strict=True, load_default=None, validate=validate.Range(min=0, max=999))


class AlterarFormaSchema(Schema):
    nome = TextoLimpo(load_default=None, validate=validate.Length(min=1, max=40))
    ordem = fields.Integer(strict=True, load_default=None, validate=validate.Range(min=0, max=999))
    ativo = fields.Boolean(load_default=None, truthy={True}, falsy={False})


class PagamentoEntradaSchema(Schema):
    forma_pagamento_id = fields.Integer(required=True, strict=True)
    valor = Dinheiro(required=True)
    valor_entregue = Dinheiro(load_default=None, allow_none=True)


class FecharComandaSchema(Schema):
    pagamentos = fields.List(
        fields.Nested(PagamentoEntradaSchema),
        required=True,
        validate=validate.Length(min=1, max=10, error="Informe de 1 a 10 pagamentos."),
    )
