from flask import Blueprint, request
from flask_jwt_extended import current_user

from .. import tempo
from ..erros import SEM_PERMISSAO, ErroNegocio
from ..permissoes import SO_DONO, TODOS, requer_papel
from ..schemas.comandas import (
    AbrirComandaSchema,
    AdicionarItemSchema,
    ComandaResumoSchema,
    ComandaSchema,
    DeltaItemSchema,
    ListarComandasSchema,
)
from ..schemas.comum import carregar
from ..schemas.financeiro import FecharComandaSchema
from ..services import comandas

bp = Blueprint("comandas", __name__, url_prefix="/api/comandas")


@bp.get("")
@requer_papel(*TODOS)
def listar():
    filtro = carregar(ListarComandasSchema(), request.args.to_dict())
    if filtro["status"] == "aberta":
        lista = comandas.listar_abertas()
    else:
        if not current_user.eh_dono:
            raise ErroNegocio(SEM_PERMISSAO, "Só o dono vê as comandas fechadas.")
        lista = comandas.listar_fechadas(filtro["dia"] or tempo.dia_operacional_atual())
    return ComandaResumoSchema(many=True).dump(lista)


@bp.post("")
@requer_papel(*TODOS)
def abrir():
    dados = carregar(AbrirComandaSchema(), request.get_json(silent=True))
    comanda = comandas.abrir(current_user, **dados)
    return ComandaSchema().dump(comanda), 201


@bp.get("/<int:comanda_id>")
@requer_papel(*TODOS)
def detalhar(comanda_id: int):
    return ComandaSchema().dump(comandas.detalhar(comanda_id))


@bp.post("/<int:comanda_id>/itens")
@requer_papel(*TODOS)
def adicionar_item(comanda_id: int):
    dados = carregar(AdicionarItemSchema(), request.get_json(silent=True))
    return ComandaSchema().dump(comandas.incrementar(comanda_id, dados["produto_id"], current_user))


@bp.patch("/<int:comanda_id>/itens/<int:produto_id>")
@requer_papel(*TODOS)
def mudar_item(comanda_id: int, produto_id: int):
    dados = carregar(DeltaItemSchema(), request.get_json(silent=True))
    if dados["delta"] > 0:
        comanda = comandas.incrementar(comanda_id, produto_id, current_user)
    else:
        comanda = comandas.decrementar(comanda_id, produto_id, current_user, desfazer=dados["desfazer"])
    return ComandaSchema().dump(comanda)


@bp.post("/<int:comanda_id>/fechar")
@requer_papel(*TODOS)
def fechar(comanda_id: int):
    dados = carregar(FecharComandaSchema(), request.get_json(silent=True))
    pagamentos = [comandas.Pagamento(**p) for p in dados["pagamentos"]]
    return ComandaSchema().dump(comandas.fechar(comanda_id, pagamentos, current_user))


@bp.post("/<int:comanda_id>/reabrir")
@requer_papel(*SO_DONO)
def reabrir(comanda_id: int):
    return ComandaSchema().dump(comandas.reabrir(comanda_id, current_user))
