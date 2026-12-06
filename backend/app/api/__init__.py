from flask import Flask


def register_blueprints(app: Flask) -> None:
    from . import auth, clientes, comandas, formas_pagamento, produtos

    for modulo in (auth, clientes, produtos, comandas, formas_pagamento):
        app.register_blueprint(modulo.bp)
