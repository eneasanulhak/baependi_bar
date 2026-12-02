"""Normalização de nomes e telefones (research.md R3)."""

import re
import unicodedata

from .erros import DADOS_INVALIDOS, ErroNegocio


def limpar_nome(nome: str) -> str:
    """Tira espaços das pontas e junta espaços repetidos; mantém acentos e maiúsculas."""
    return " ".join(nome.split())


def normalizar_nome(nome: str) -> str:
    """Forma de busca: minúsculas, sem acentos e com espaços simples ("  José " → "jose")."""
    decomposto = unicodedata.normalize("NFKD", nome)
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())


def normalizar_telefone(telefone: str | None, campo: str = "telefone") -> str | None:
    """Guarda só os dígitos (10 ou 11, com DDD). Vazio vira None."""
    if telefone is None:
        return None
    digitos = re.sub(r"\D", "", telefone)
    if not digitos:
        return None
    if len(digitos) not in (10, 11):
        raise ErroNegocio(
            DADOS_INVALIDOS,
            "Telefone inválido: informe DDD e número (10 ou 11 dígitos).",
            campos={campo: ["Informe DDD e número (10 ou 11 dígitos)."]},
        )
    return digitos
