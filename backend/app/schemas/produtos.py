from marshmallow import Schema, fields

from .comum import Dinheiro


class ProdutoSchema(Schema):
    """`Produto` de contracts/api.md."""

    id = fields.Integer(dump_only=True)
    nome = fields.String(dump_only=True)
    preco = Dinheiro(dump_only=True)
    categoria = fields.String(dump_only=True)
    ativo = fields.Boolean(dump_only=True)
