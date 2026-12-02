"""Regras de usuários. A gestão completa (alterar, desativar, ULTIMO_DONO) entra na US3 (T068)."""

from sqlalchemy import select

from ..erros import NOME_DUPLICADO, ErroNegocio
from ..extensions import db
from ..models import Usuario
from ..texto import limpar_nome


def normalizar_login(login: str) -> str:
    return login.strip().lower()


def existe(login: str) -> bool:
    return db.session.scalar(select(Usuario.id).where(Usuario.usuario == normalizar_login(login))) is not None


def criar(nome: str, usuario: str, senha: str, papel: str) -> Usuario:
    """Cria um usuário. Os dados já vêm validados por NovoUsuarioSchema."""
    login = normalizar_login(usuario)
    if db.session.scalar(select(Usuario.id).where(Usuario.usuario == login)) is not None:
        raise ErroNegocio(
            NOME_DUPLICADO, f'Já existe o usuário "{login}".', campos={"usuario": ["Já existe."]}
        )
    novo = Usuario(nome=limpar_nome(nome), usuario=login, papel=papel, ativo=True, token_version=0)
    novo.definir_senha(senha)
    db.session.add(novo)
    db.session.commit()
    return novo
