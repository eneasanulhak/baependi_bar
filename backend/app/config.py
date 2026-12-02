"""Configuração lida do .env. Adaptado de rhua_bar/backend/app/config.py.

Diferenças em relação ao rhua_bar: não há valores padrão para segredo nem para o banco
(create_app recusa subir sem eles), o access token dura 30 min e há refresh de 30 dias.
"""

import os
from datetime import time, timedelta

from dotenv import load_dotenv

load_dotenv()


def ler_horario(valor: str) -> time:
    """Converte "HH:MM" em time; usado para a virada do dia operacional."""
    try:
        horas, minutos = valor.strip().split(":")
        return time(int(horas), int(minutos))
    except (ValueError, AttributeError) as erro:
        raise RuntimeError(f"Horário inválido: {valor!r} (use HH:MM).") from erro


class Config:
    TESTING = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)

    DIA_OPERACIONAL_VIRA_AS = ler_horario(os.getenv("DIA_OPERACIONAL_VIRA_AS", "06:00"))

    # Um único processo gunicorn com threads: o contador em memória é compartilhado (research.md R6).
    RATELIMIT_STORAGE_URI = "memory://"
    RATELIMIT_HEADERS_ENABLED = True


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    JWT_SECRET_KEY = "segredo-de-teste-com-pelo-menos-32-bytes!"
    DIA_OPERACIONAL_VIRA_AS = time(6, 0)
