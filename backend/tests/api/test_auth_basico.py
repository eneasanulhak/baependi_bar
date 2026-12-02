from datetime import timedelta

import pytest
from click.testing import Result
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import select

from app.extensions import db
from app.models import Usuario
from tests.conftest import SENHA_PADRAO_TESTE, headers_de


def test_health_sem_token(client: FlaskClient) -> None:
    resposta = client.get("/api/health")
    assert resposta.status_code == 200
    assert resposta.get_json() == {"status": "ok"}


def test_login_devolve_tokens_e_usuario(client: FlaskClient, criar_usuario) -> None:
    criar_usuario("atendente", usuario="ana")
    resposta = client.post("/api/auth/login", json={"usuario": "ana", "senha": SENHA_PADRAO_TESTE})
    assert resposta.status_code == 200
    corpo = resposta.get_json()
    assert corpo["access_token"] and corpo["refresh_token"]
    assert corpo["usuario"] == {
        "id": corpo["usuario"]["id"],
        "nome": "Ana",
        "usuario": "ana",
        "papel": "atendente",
        "ativo": True,
    }
    assert "senha" not in str(corpo["usuario"]) and "senha_hash" not in corpo["usuario"]


def test_login_ignora_maiusculas_e_espacos_no_usuario(client: FlaskClient, criar_usuario) -> None:
    criar_usuario("dono", usuario="eneas")
    resposta = client.post("/api/auth/login", json={"usuario": "  Eneas ", "senha": SENHA_PADRAO_TESTE})
    assert resposta.status_code == 200


@pytest.mark.parametrize("usuario", ["ana", "fantasma"])
def test_login_errado_tem_a_mesma_resposta(client: FlaskClient, criar_usuario, usuario: str) -> None:
    criar_usuario("atendente", usuario="ana")
    resposta = client.post("/api/auth/login", json={"usuario": usuario, "senha": "senha-errada"})
    assert resposta.status_code == 401
    assert resposta.get_json() == {"erro": "Usuário ou senha incorretos.", "codigo": "CREDENCIAIS_INVALIDAS"}


def test_login_de_usuario_inativo(client: FlaskClient, criar_usuario) -> None:
    criar_usuario("atendente", usuario="ana", ativo=False)
    resposta = client.post("/api/auth/login", json={"usuario": "ana", "senha": SENHA_PADRAO_TESTE})
    assert resposta.status_code == 401
    assert resposta.get_json()["codigo"] == "USUARIO_INATIVO"


def test_login_sem_campos(client: FlaskClient) -> None:
    resposta = client.post("/api/auth/login", json={})
    assert resposta.status_code == 422
    corpo = resposta.get_json()
    assert corpo["codigo"] == "DADOS_INVALIDOS"
    assert set(corpo["campos"]) == {"usuario", "senha"}


def test_login_com_corpo_que_nao_e_json(client: FlaskClient) -> None:
    resposta = client.post("/api/auth/login", data="isso não é json", content_type="text/plain")
    assert resposta.status_code == 422
    assert resposta.get_json()["codigo"] == "DADOS_INVALIDOS"


def test_me_devolve_o_usuario_logado(client: FlaskClient, criar_usuario) -> None:
    dono = criar_usuario("dono", usuario="eneas")
    resposta = client.get("/api/auth/me", headers=headers_de(dono))
    assert resposta.status_code == 200
    assert resposta.get_json()["usuario"] == "eneas"
    assert resposta.get_json()["papel"] == "dono"


def test_rota_protegida_sem_token(client: FlaskClient) -> None:
    resposta = client.get("/api/auth/me")
    assert resposta.status_code == 401
    assert resposta.get_json() == {
        "erro": "É preciso entrar com usuário e senha.",
        "codigo": "NAO_AUTENTICADO",
    }


def test_rota_protegida_com_token_invalido(client: FlaskClient) -> None:
    resposta = client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"})
    assert resposta.status_code == 401
    assert resposta.get_json()["codigo"] == "NAO_AUTENTICADO"


def test_token_de_versao_antiga_e_recusado(client: FlaskClient, criar_usuario) -> None:
    usuario = criar_usuario("atendente")
    headers = headers_de(usuario)
    usuario.token_version += 1
    db.session.commit()
    resposta = client.get("/api/auth/me", headers=headers)
    assert resposta.status_code == 401
    assert resposta.get_json()["codigo"] == "USUARIO_INATIVO"


def test_access_expirado(client: FlaskClient, criar_usuario, app: Flask) -> None:
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(seconds=-1)
    resposta = client.get("/api/auth/me", headers=headers_de(criar_usuario()))
    assert resposta.status_code == 401
    assert resposta.get_json()["codigo"] == "TOKEN_EXPIRADO"


def test_rota_inexistente_no_formato_de_erro(client: FlaskClient) -> None:
    resposta = client.get("/api/nao-existe")
    assert resposta.status_code == 404
    assert resposta.get_json() == {"erro": "Recurso não encontrado.", "codigo": "NAO_ENCONTRADO"}


def test_metodo_nao_permitido_no_formato_de_erro(client: FlaskClient) -> None:
    resposta = client.delete("/api/health")
    assert resposta.status_code == 405
    assert resposta.get_json()["codigo"] == "METODO_NAO_PERMITIDO"


def test_mensagens_em_portugues_sem_escape(client: FlaskClient) -> None:
    resposta = client.get("/api/auth/me")
    assert "É preciso".encode() in resposta.data


# --- flask criar-dono (FR-033) ---


def _criar_dono(app: Flask, entrada: str) -> Result:
    return app.test_cli_runner().invoke(
        args=["criar-dono", "--nome", "Enéas", "--usuario", "Eneas"], input=entrada
    )


def test_criar_dono_pela_cli(app: Flask) -> None:
    resultado = _criar_dono(app, "senha-forte-1\nsenha-forte-1\n")
    assert resultado.exit_code == 0, resultado.output
    dono = db.session.scalar(select(Usuario).where(Usuario.usuario == "eneas"))
    assert dono is not None and dono.papel == "dono" and dono.nome == "Enéas"
    assert dono.senha_hash != "senha-forte-1" and dono.conferir_senha("senha-forte-1")


def test_criar_dono_recusa_senha_curta(app: Flask) -> None:
    resultado = _criar_dono(app, "curta\ncurta\n")
    assert resultado.exit_code != 0
    assert "Mínimo de 8" in resultado.output
    assert db.session.scalar(select(Usuario)) is None


def test_criar_dono_recusa_usuario_repetido(app: Flask) -> None:
    assert _criar_dono(app, "senha-forte-1\nsenha-forte-1\n").exit_code == 0
    resultado = _criar_dono(app, "senha-forte-2\nsenha-forte-2\n")
    assert resultado.exit_code != 0
    assert "Já existe" in resultado.output


def test_app_nao_sobe_sem_segredo() -> None:
    from app import create_app
    from app.config import TestConfig

    class SemSegredo(TestConfig):
        JWT_SECRET_KEY = ""

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_app(SemSegredo)
