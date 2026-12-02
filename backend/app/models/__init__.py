"""Importa todos os modelos, para o Alembic e para o db.create_all() dos testes."""

from .cliente import Cliente
from .comanda import Comanda, EventoItem, ItemComanda
from .produto import Produto
from .usuario import TokenRevogado, Usuario

__all__ = ["Cliente", "Comanda", "EventoItem", "ItemComanda", "Produto", "TokenRevogado", "Usuario"]
