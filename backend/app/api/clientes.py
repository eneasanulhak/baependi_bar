from flask import Blueprint, request
from flask_jwt_extended import current_user

from ..permissoes import TODOS, requer_papel
from ..schemas.clientes import ClienteBuscaSchema, ClienteSchema, NovoClienteSchema
from ..schemas.comum import carregar
from ..services import clientes

bp = Blueprint("clientes", __name__, url_prefix="/api/clientes")


@bp.get("/busca")
@requer_papel(*TODOS)
def buscar():
    return ClienteBuscaSchema(many=True).dump(clientes.buscar(request.args.get("q")))


@bp.post("")
@requer_papel(*TODOS)
def criar():
    dados = carregar(NovoClienteSchema(), request.get_json(silent=True))
    cliente = clientes.criar(dados["nome"], dados["telefone"], current_user)
    return ClienteSchema().dump(cliente), 201
