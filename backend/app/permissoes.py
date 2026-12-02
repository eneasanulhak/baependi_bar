"""Permissões por papel, conferidas no servidor (FR-034, FR-035).

Adaptado de rhua_bar/backend/app/permissions.py. O papel é lido do usuário carregado do banco
a cada requisição (`current_user`), não do claim do token: rebaixar um dono vale na hora.
"""

from collections.abc import Callable
from functools import wraps
from typing import Any

from flask_jwt_extended import current_user, jwt_required

from .erros import SEM_PERMISSAO, ErroNegocio
from .models.usuario import PAPEIS

TODOS = PAPEIS
SO_DONO = ("dono",)


def requer_papel(*papeis: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Exige token de access válido e um dos papéis; senão 403 SEM_PERMISSAO.

    Guarda os papéis em `view.papeis` para o teste que confere se toda rota declara papel.
    """
    desconhecidos = set(papeis) - set(PAPEIS)
    if not papeis or desconhecidos:
        raise ValueError(f"Papéis inválidos: {papeis!r}")

    def decorador(fn: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(fn)
        @jwt_required()
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if current_user.papel not in papeis:
                raise ErroNegocio(SEM_PERMISSAO, "Você não tem permissão para esta ação.")
            return fn(*args, **kwargs)

        wrapper.papeis = papeis  # type: ignore[attr-defined]
        return wrapper

    return decorador


def publica(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Marca uma rota como pública de propósito (login, health)."""
    fn.papeis = ("publico",)  # type: ignore[attr-defined]
    return fn
