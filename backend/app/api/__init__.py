from flask import Flask


def register_blueprints(app: Flask) -> None:
    from . import auth, clientes, comandas, produtos

    for modulo in (auth, clientes, produtos, comandas):
        app.register_blueprint(modulo.bp)
