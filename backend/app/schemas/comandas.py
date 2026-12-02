from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from .comum import Dinheiro, InstanteUTC, NomeUsuario, TextoLimpo, dinheiro_str


class ClienteDaComandaSchema(Schema):
    id = fields.Integer()
    nome = fields.String()
    telefone = fields.String(allow_none=True)


class ClienteResumoSchema(Schema):
    id = fields.Integer()
    nome = fields.String()


class ItemSchema(Schema):
    produto_id = fields.Integer()
    nome = fields.Function(lambda item: item.produto.nome)
    quantidade = fields.Integer()
    preco_unitario = Dinheiro()
    subtotal = Dinheiro()


class PagamentoSchema(Schema):
    forma_pagamento_id = fields.Integer()
    forma = fields.Function(lambda p: p.forma_pagamento.nome)
    tipo = fields.Function(lambda p: p.forma_pagamento.tipo)
    valor = Dinheiro()
    valor_entregue = Dinheiro(allow_none=True)


class ComandaResumoSchema(Schema):
    """`ComandaResumo` de contracts/api.md."""

    id = fields.Integer()
    cliente = fields.Nested(ClienteResumoSchema)
    status = fields.String()
    total = Dinheiro()
    aberta_em = InstanteUTC()


class ComandaSchema(Schema):
    """`Comanda` de contracts/api.md. `pagamentos` traz só os não estornados; `troco` só no fechamento."""

    id = fields.Integer()
    status = fields.String()
    cliente = fields.Nested(ClienteDaComandaSchema)
    itens = fields.List(fields.Nested(ItemSchema))
    total = Dinheiro()
    pagamentos = fields.Method("_pagamentos")
    troco = fields.Method("_troco")
    aberta_por = NomeUsuario("aberta_por")
    aberta_em = InstanteUTC()
    fechada_por = NomeUsuario("fechada_por")
    fechada_em = InstanteUTC()
    reaberta_por = NomeUsuario("reaberta_por")
    reaberta_em = InstanteUTC()
    dia_operacional = fields.Date(allow_none=True)

    def _pagamentos(self, comanda) -> list:
        ativos = getattr(comanda, "pagamentos_ativos", [])
        return PagamentoSchema(many=True).dump(ativos)

    def _troco(self, comanda) -> str | None:
        # Atributo transitório preenchido pelo service no fechamento (não é coluna).
        return dinheiro_str(getattr(comanda, "troco", None))


class AbrirComandaSchema(Schema):
    cliente_id = fields.Integer(strict=True, load_default=None)
    cliente_nome = TextoLimpo(load_default=None, validate=validate.Length(min=1, max=120))
    cliente_telefone = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=30))

    @validates_schema
    def _um_dos_dois(self, dados: dict, **_kwargs) -> None:
        tem_id = dados.get("cliente_id") is not None
        tem_nome = dados.get("cliente_nome") is not None
        if tem_id == tem_nome:
            raise ValidationError("Informe cliente_id ou cliente_nome (só um dos dois).", "_schema")


class AdicionarItemSchema(Schema):
    produto_id = fields.Integer(required=True, strict=True)


class DeltaItemSchema(Schema):
    delta = fields.Integer(required=True, strict=True, validate=validate.OneOf([1, -1]))
    desfazer = fields.Boolean(load_default=False, truthy={True}, falsy={False})


class ListarComandasSchema(Schema):
    status = fields.String(load_default="aberta", validate=validate.OneOf(["aberta", "fechada"]))
    dia = fields.Date(load_default=None)
