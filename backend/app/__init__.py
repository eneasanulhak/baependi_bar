"""App factory. Callbacks de JWT e tratamento de erros adaptados de rhua_bar/backend/app/__init__.py,
com respostas no formato {"erro", "codigo"} (research.md D4, R5)."""

import logging

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from . import erros, sqlite
from .config import Config
from .erros import ErroNegocio
from .extensions import db, jwt, limiter, migrate

log = logging.getLogger(__name__)


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    _conferir_config(app)

    app.json.ensure_ascii = False  # type: ignore[attr-defined]
    app.json.sort_keys = False  # type: ignore[attr-defined]
    # Atrás do Nginx: IP real (limite de login) e esquema https.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)  # type: ignore[method-assign]

    db.init_app(app)
    with app.app_context():
        sqlite.ajustar(db.engine)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)

    from . import models  # noqa: F401  (registra os modelos para o Alembic)
    from .api import register_blueprints
    from .cli import register_cli
    from .permissoes import publica

    register_blueprints(app)
    register_cli(app)
    _registrar_callbacks_jwt()
    _registrar_handlers_de_erro(app)

    @app.get("/api/health")
    @publica
    def health():
        return {"status": "ok"}

    return app


def _conferir_config(app: Flask) -> None:
    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("DATABASE_URL não definido. Copie .env.example para .env e preencha.")
    segredo = app.config["JWT_SECRET_KEY"]
    if not segredo or len(segredo) < 32:
        raise RuntimeError("JWT_SECRET_KEY ausente ou curto (mínimo 32 caracteres). Veja .env.example.")


def _erro(codigo: str, mensagem: str):
    return jsonify(erro=mensagem, codigo=codigo), erros.HTTP_POR_CODIGO[codigo]


def _registrar_callbacks_jwt() -> None:
    from sqlalchemy import select

    from .models import TokenRevogado, Usuario

    @jwt.user_identity_loader
    def identidade(usuario: Usuario) -> str:
        return str(usuario.id)

    @jwt.user_lookup_loader
    def carregar_usuario(_header, payload):
        usuario = db.session.get(Usuario, int(payload["sub"]))
        if usuario is None or not usuario.ativo or payload.get("ver") != usuario.token_version:
            return None
        return usuario

    @jwt.user_lookup_error_loader
    def usuario_invalido(_header, _payload):
        return _erro(erros.USUARIO_INATIVO, "Sua sessão foi encerrada. Entre novamente.")

    @jwt.token_in_blocklist_loader
    def token_revogado(_header, payload) -> bool:
        return (
            db.session.scalar(select(TokenRevogado.id).where(TokenRevogado.jti == payload["jti"])) is not None
        )

    @jwt.revoked_token_loader
    def revogado(_header, _payload):
        return _erro(erros.NAO_AUTENTICADO, "Sessão encerrada. Entre novamente.")

    @jwt.expired_token_loader
    def expirado(_header, _payload):
        return _erro(erros.TOKEN_EXPIRADO, "Sessão expirada.")

    @jwt.unauthorized_loader
    def sem_token(_motivo):
        return _erro(erros.NAO_AUTENTICADO, "É preciso entrar com usuário e senha.")

    @jwt.invalid_token_loader
    def token_invalido(_motivo):
        return _erro(erros.NAO_AUTENTICADO, "Sessão inválida. Entre novamente.")

    @jwt.needs_fresh_token_loader
    def precisa_fresco(_header, _payload):
        return _erro(erros.NAO_AUTENTICADO, "Entre novamente para continuar.")


def _registrar_handlers_de_erro(app: Flask) -> None:
    @app.errorhandler(ErroNegocio)
    def erro_negocio(erro: ErroNegocio):
        if erro.http >= 500:
            db.session.rollback()
        return jsonify(erro.corpo()), erro.http

    @app.errorhandler(HTTPException)
    def erro_http(erro: HTTPException):
        codigo = erro.code or 500
        if codigo == 404:
            return _erro(erros.NAO_ENCONTRADO, "Recurso não encontrado.")
        if codigo == 405:
            return _erro(erros.METODO_NAO_PERMITIDO, "Operação não permitida neste endereço.")
        if codigo == 429:
            return _erro(erros.MUITAS_TENTATIVAS, "Muitas tentativas. Aguarde um minuto e tente de novo.")
        if codigo == 400:
            return jsonify(erro="Requisição inválida.", codigo=erros.DADOS_INVALIDOS), 400
        return jsonify(erro=erro.description or "Erro na requisição.", codigo=f"HTTP_{codigo}"), codigo

    @app.errorhandler(Exception)
    def erro_inesperado(erro: Exception):
        log.exception("Erro inesperado")
        db.session.rollback()
        return _erro(erros.ERRO_INTERNO, "Erro inesperado no servidor. Tente de novo.")
