from datetime import UTC, date, datetime, time

import pytest

from app.tempo import FUSO_BRASILIA, dia_operacional

VIRA_6 = time(6, 0)


def local(dia: int, hora: int, minuto: int = 0, mes: int = 12) -> datetime:
    return datetime(2026, mes, dia, hora, minuto, tzinfo=FUSO_BRASILIA)


@pytest.mark.parametrize(
    ("instante", "esperado"),
    [
        (local(1, 22), date(2026, 12, 1)),  # 22h do dia 1º
        (local(2, 1), date(2026, 12, 1)),  # 01h do dia 2: mesmo expediente
        (local(2, 5, 59), date(2026, 12, 1)),
        (local(2, 6, 0), date(2026, 12, 2)),  # na virada já é o dia novo
        (local(1, 0, 0), date(2026, 11, 30)),  # meia-noite exata pertence ao dia anterior
    ],
)
def test_expediente_que_atravessa_a_meia_noite(instante: datetime, esperado: date) -> None:
    assert dia_operacional(instante, VIRA_6) == esperado


def test_virada_configurada_para_cinco_horas() -> None:
    vira_5 = time(5, 0)
    assert dia_operacional(local(2, 5, 30), vira_5) == date(2026, 12, 2)  # spec US5 cenário 3
    assert dia_operacional(local(2, 4, 59), vira_5) == date(2026, 12, 1)


def test_instante_em_utc_e_convertido_para_brasilia() -> None:
    # 04:00 UTC = 01:00 em Brasília (UTC-3) → ainda é o dia 1º.
    assert dia_operacional(datetime(2026, 12, 2, 4, 0, tzinfo=UTC), VIRA_6) == date(2026, 12, 1)
    # 09:00 UTC = 06:00 em Brasília → dia 2.
    assert dia_operacional(datetime(2026, 12, 2, 9, 0, tzinfo=UTC), VIRA_6) == date(2026, 12, 2)


def test_instante_sem_fuso_e_tratado_como_utc() -> None:
    assert dia_operacional(datetime(2026, 12, 2, 4, 0), VIRA_6) == date(2026, 12, 1)
