from datetime import datetime

from sqlalchemy import DateTime, Numeric
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from .. import tempo

# Dinheiro: sempre Numeric(10, 2) / Decimal (research.md D5).
Dinheiro = Numeric(10, 2, asdecimal=True)


class UTCDateTime(TypeDecorator[datetime]):
    """Instante gravado em UTC sem fuso (MySQL DATETIME) e lido de volta com fuso UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return tempo.como_utc(value).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return tempo.como_utc(value)


def _agora() -> datetime:
    return tempo.agora_utc()


class CriadoEmMixin:
    criado_em: Mapped[datetime] = mapped_column(UTCDateTime, default=_agora)


class TimestampMixin(CriadoEmMixin):
    atualizado_em: Mapped[datetime] = mapped_column(UTCDateTime, default=_agora, onupdate=_agora)
