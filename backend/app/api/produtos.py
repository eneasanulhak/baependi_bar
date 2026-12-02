from flask import Blueprint, request
from flask_jwt_extended import current_user
from marshmallow import Schema, fields, validate

from ..erros import SEM_PERMISSAO, ErroNegocio
from ..permissoes import TODOS, requer_papel
from ..schemas.comum import carregar
from ..schemas.produtos import ProdutoSchema
from ..services import produtos

bp = Blueprint("produtos", __name__, url_prefix="/api/produtos")


class _ListarSchema(Schema):
    q = fields.String(load_default=None)
    ativos = fields.String(load_default="1", validate=validate.OneOf(["0", "1"]))


class _MaisVendidosSchema(Schema):
    limite = fields.Integer(
        load_default=produtos.LIMITE_MAIS_VENDIDOS, validate=validate.Range(min=1, max=50)
    )


@bp.get("")
@requer_papel(*TODOS)
def listar():
    filtro = carregar(_ListarSchema(), request.args.to_dict())
    so_ativos = filtro["ativos"] == "1"
    if not so_ativos and not current_user.eh_dono:
        raise ErroNegocio(SEM_PERMISSAO, "Só o dono vê os produtos desativados.")
    return ProdutoSchema(many=True).dump(produtos.listar(filtro["q"], so_ativos))


@bp.get("/mais-vendidos")
@requer_papel(*TODOS)
def mais_vendidos():
    filtro = carregar(_MaisVendidosSchema(), request.args.to_dict())
    return ProdutoSchema(many=True).dump(produtos.mais_vendidos(filtro["limite"]))
