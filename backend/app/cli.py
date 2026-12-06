"""Comandos administrativos. Adaptado de rhua_bar/backend/app/cli.py (create-user → criar-dono)."""

import click
from flask import Flask

from .erros import ErroNegocio
from .schemas.comum import carregar
from .schemas.usuarios import NovoUsuarioSchema


def register_cli(app: Flask) -> None:
    @app.cli.command("criar-dono")
    @click.option("--nome", prompt="Nome do dono")
    @click.option("--usuario", prompt="Usuário (login)")
    def criar_dono(nome: str, usuario: str) -> None:
        """Cria um usuário com papel dono. A senha é sempre digitada; não existe senha padrão (FR-033)."""
        from .services import usuarios

        senha = click.prompt(
            "Senha (mínimo 8 caracteres)", hide_input=True, confirmation_prompt="Repita a senha"
        )
        try:
            dados = carregar(
                NovoUsuarioSchema(),
                {
                    "nome": nome,
                    "usuario": usuarios.normalizar_login(usuario),
                    "senha": senha,
                    "papel": "dono",
                },
            )
            novo = usuarios.criar(**dados)
        except ErroNegocio as erro:
            raise click.ClickException(_explicar(erro)) from None
        click.echo(f'Dono "{novo.usuario}" criado.')

    @app.cli.command("seed")
    @click.option("--atendente/--sem-atendente", default=True, help="Cria também um atendente de exemplo.")
    @click.option("--usuario-atendente", default="atendente", show_default=True)
    def seed(atendente: bool, usuario_atendente: str) -> None:
        """Formas iniciais, produtos de exemplo e um atendente de exemplo. Pode rodar mais de uma vez."""
        from .financeiro import formas_pagamento
        from .services import usuarios

        formas = formas_pagamento.garantir_formas_iniciais()
        click.echo(f"{formas} forma(s) de pagamento inicial(is) criada(s).")
        criados = _criar_produtos_exemplo()
        click.echo(f"{criados} produto(s) de exemplo criado(s).")
        if not atendente:
            return
        login = usuarios.normalizar_login(usuario_atendente)
        if usuarios.existe(login):
            click.echo(f'Usuário "{login}" já existe; nada a fazer.')
            return
        senha = click.prompt(
            f'Senha do atendente "{login}" (mínimo 8 caracteres)',
            hide_input=True,
            confirmation_prompt="Repita a senha",
        )
        try:
            dados = carregar(
                NovoUsuarioSchema(),
                {"nome": "Atendente", "usuario": login, "senha": senha, "papel": "atendente"},
            )
            usuarios.criar(**dados)
        except ErroNegocio as erro:
            raise click.ClickException(_explicar(erro)) from None
        click.echo(f'Atendente "{login}" criado.')


PRODUTOS_EXEMPLO: dict[str, list[tuple[str, str]]] = {
    "Cerveja": [
        ("Brahma 600", "12.00"),
        ("Skol 600", "11.00"),
        ("Original 600", "14.00"),
        ("Heineken long neck", "10.00"),
    ],
    "Destilado": [("Dose de cachaça", "5.00"), ("Caipirinha", "15.00")],
    "Sem álcool": [("Refrigerante lata", "6.00"), ("Água", "4.00")],
    "Porção": [("Porção de fritas", "30.00"), ("Torresmo", "25.00")],
}


def _criar_produtos_exemplo() -> int:
    from decimal import Decimal

    from sqlalchemy import select

    from .extensions import db
    from .models import Produto
    from .texto import normalizar_nome

    criados = 0
    for categoria, itens in PRODUTOS_EXEMPLO.items():
        for nome, preco in itens:
            chave = normalizar_nome(nome)
            if db.session.scalar(select(Produto.id).where(Produto.nome_busca == chave)) is not None:
                continue
            db.session.add(
                Produto(nome=nome, nome_busca=chave, preco=Decimal(preco), categoria=categoria, ativo=True)
            )
            criados += 1
    db.session.commit()
    return criados


def _explicar(erro: ErroNegocio) -> str:
    campos = erro.extras.get("campos") or {}
    detalhes = "; ".join(f"{campo}: {' '.join(map(str, msgs))}" for campo, msgs in campos.items())
    return f"{erro.mensagem} {detalhes}".strip()
