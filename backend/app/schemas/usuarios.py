from marshmallow import Schema, fields, validate

from ..models.usuario import PAPEIS

SENHA_MINIMA = 8
REGEX_LOGIN = r"^[a-z0-9._-]+$"


class UsuarioSchema(Schema):
    """`Usuario` de contracts/api.md. A senha nunca é serializada."""

    id = fields.Integer(dump_only=True)
    nome = fields.String(dump_only=True)
    usuario = fields.String(dump_only=True)
    papel = fields.String(dump_only=True)
    ativo = fields.Boolean(dump_only=True)


class LoginSchema(Schema):
    usuario = fields.String(required=True, validate=validate.Length(min=1, max=40))
    senha = fields.String(required=True, validate=validate.Length(min=1, max=200))


class NovoUsuarioSchema(Schema):
    nome = fields.String(required=True, validate=validate.Length(min=1, max=80))
    usuario = fields.String(
        required=True,
        validate=[
            validate.Length(min=3, max=40),
            validate.Regexp(REGEX_LOGIN, error="Use só letras minúsculas, números, ponto, hífen ou _."),
        ],
    )
    senha = fields.String(
        required=True,
        validate=validate.Length(min=SENHA_MINIMA, max=200, error=f"Mínimo de {SENHA_MINIMA} caracteres."),
    )
    papel = fields.String(required=True, validate=validate.OneOf(PAPEIS))
