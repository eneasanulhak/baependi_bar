from flask import Flask
from sqlalchemy import func, select

from app.extensions import db
from app.models import Produto, Usuario


def test_seed_cria_produtos_e_atendente_e_pode_repetir(app: Flask) -> None:
    runner = app.test_cli_runner()
    resultado = runner.invoke(args=["seed"], input="senha-forte-1\nsenha-forte-1\n")
    assert resultado.exit_code == 0, resultado.output
    total = db.session.scalar(select(func.count()).select_from(Produto))
    assert total >= 8
    categorias = set(db.session.scalars(select(Produto.categoria).distinct()))
    assert {"Cerveja", "Porção"} <= categorias
    atendente = db.session.scalar(select(Usuario).where(Usuario.usuario == "atendente"))
    assert atendente is not None and atendente.papel == "atendente"
    assert atendente.conferir_senha("senha-forte-1")

    resultado = runner.invoke(args=["seed"])
    assert resultado.exit_code == 0, resultado.output
    assert "já existe" in resultado.output
    assert db.session.scalar(select(func.count()).select_from(Produto)) == total


def test_seed_sem_atendente(app: Flask) -> None:
    resultado = app.test_cli_runner().invoke(args=["seed", "--sem-atendente"])
    assert resultado.exit_code == 0, resultado.output
    assert db.session.scalar(select(Usuario)) is None
