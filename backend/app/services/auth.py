"""Autenticação e emissão de tokens (research.md R5)."""

from flask_jwt_extended import create_access_token, create_refresh_token
from sqlalchemy import select

from ..erros import CREDENCIAIS_INVALIDAS, USUARIO_INATIVO, ErroNegocio
from ..extensions import db
from ..models import Usuario
from ..models.usuario import conferir_senha_falsa
from .usuarios import normalizar_login


def autenticar(login: str, senha: str) -> Usuario:
    """Mesma resposta para usuário inexistente e senha errada (sem revelar qual dos dois)."""
    usuario = db.session.scalar(select(Usuario).where(Usuario.usuario == normalizar_login(login)))
    if usuario is None:
        conferir_senha_falsa(senha)
        raise ErroNegocio(CREDENCIAIS_INVALIDAS, "Usuário ou senha incorretos.")
    if not usuario.conferir_senha(senha):
        raise ErroNegocio(CREDENCIAIS_INVALIDAS, "Usuário ou senha incorretos.")
    if not usuario.ativo:
        raise ErroNegocio(USUARIO_INATIVO, "Este usuário está desativado. Fale com o dono do bar.")
    db.session.commit()  # grava o rehash da senha, se houve
    return usuario


def claims(usuario: Usuario) -> dict[str, object]:
    return {"papel": usuario.papel, "ver": usuario.token_version}


def emitir_tokens(usuario: Usuario) -> dict[str, str]:
    return {
        "access_token": create_access_token(identity=usuario, additional_claims=claims(usuario)),
        "refresh_token": create_refresh_token(identity=usuario, additional_claims=claims(usuario)),
    }
