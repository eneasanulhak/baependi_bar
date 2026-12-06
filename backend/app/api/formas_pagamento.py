from flask import Blueprint, request

from ..financeiro import formas_pagamento
from ..permissoes import SO_DONO, TODOS, requer_papel
from ..schemas.comum import carregar
from ..schemas.financeiro import AlterarFormaSchema, FormaSchema, ListarFormasSchema, NovaFormaSchema

bp = Blueprint("formas_pagamento", __name__, url_prefix="/api/formas-pagamento")


@bp.get("")
@requer_papel(*TODOS)
def listar():
    filtro = carregar(ListarFormasSchema(), request.args.to_dict())
    return FormaSchema(many=True).dump(formas_pagamento.listar(so_ativas=filtro["ativas"] == "1"))


@bp.post("")
@requer_papel(*SO_DONO)
def criar():
    dados = carregar(NovaFormaSchema(), request.get_json(silent=True))
    return FormaSchema().dump(formas_pagamento.criar(**dados)), 201


@bp.patch("/<int:forma_id>")
@requer_papel(*SO_DONO)
def alterar(forma_id: int):
    dados = carregar(AlterarFormaSchema(), request.get_json(silent=True))
    return FormaSchema().dump(formas_pagamento.alterar(forma_id, **dados))
