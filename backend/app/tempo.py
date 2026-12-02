"""Relógio e dia operacional (research.md R7).

Datas são gravadas em UTC. O dia operacional é o dia em Brasília, mas tudo o que acontece
antes do horário de virada (padrão 06:00) pertence ao dia anterior.

Sempre chame `tempo.agora_utc()` pelo módulo (e não `from app.tempo import agora_utc`),
para que os testes possam trocar o relógio.
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from flask import current_app

FUSO_BRASILIA = ZoneInfo("America/Sao_Paulo")


def agora_utc() -> datetime:
    return datetime.now(UTC)


def como_utc(instante: datetime) -> datetime:
    """Datas sem fuso vindas do banco estão em UTC."""
    if instante.tzinfo is None:
        return instante.replace(tzinfo=UTC)
    return instante.astimezone(UTC)


def dia_operacional(instante_utc: datetime, vira_as: time) -> date:
    local = como_utc(instante_utc).astimezone(FUSO_BRASILIA)
    dia = local.date()
    if local.time() < vira_as:
        dia -= timedelta(days=1)
    return dia


def dia_operacional_de(instante_utc: datetime) -> date:
    """Dia operacional de um instante, com a virada configurada no app."""
    return dia_operacional(instante_utc, current_app.config["DIA_OPERACIONAL_VIRA_AS"])


def dia_operacional_atual() -> date:
    return dia_operacional_de(agora_utc())
