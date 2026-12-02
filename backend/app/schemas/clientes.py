from marshmallow import Schema, fields, validate

from .comum import InstanteUTC, TextoLimpo


class ClienteSchema(Schema):
    """`Cliente` de contracts/api.md."""

    id = fields.Integer(dump_only=True)
    nome = fields.String(dump_only=True)
    telefone = fields.String(dump_only=True, allow_none=True)
    ativo = fields.Boolean(dump_only=True)
    criado_em = InstanteUTC(dump_only=True)
    atualizado_em = InstanteUTC(dump_only=True)


class ClienteBuscaSchema(Schema):
    """`ClienteBusca` de contracts/api.md."""

    id = fields.Integer()
    nome = fields.String()
    telefone = fields.String(allow_none=True)
    comanda_aberta_id = fields.Integer(allow_none=True)


class NovoClienteSchema(Schema):
    nome = TextoLimpo(required=True, validate=validate.Length(min=1, max=120))
    telefone = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=30))
