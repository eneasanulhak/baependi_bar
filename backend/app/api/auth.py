from flask import Blueprint, request
from flask_jwt_extended import current_user

from ..permissoes import TODOS, publica, requer_papel
from ..schemas.comum import carregar
from ..schemas.usuarios import LoginSchema, UsuarioSchema
from ..services import auth

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/login")
@publica
def login():
    dados = carregar(LoginSchema(), request.get_json(silent=True))
    usuario = auth.autenticar(dados["usuario"], dados["senha"])
    return {**auth.emitir_tokens(usuario), "usuario": UsuarioSchema().dump(usuario)}


@bp.get("/me")
@requer_papel(*TODOS)
def me():
    return UsuarioSchema().dump(current_user)
