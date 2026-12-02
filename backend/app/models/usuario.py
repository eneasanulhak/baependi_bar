from datetime import datetime

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db
from .base import CriadoEmMixin, TimestampMixin, UTCDateTime

# Trocado por um hasher barato nos testes (conftest.py).
_hasher = PasswordHasher()

PAPEIS = ("dono", "atendente")


class Usuario(TimestampMixin, db.Model):
    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80))
    usuario: Mapped[str] = mapped_column(String(40), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    papel: Mapped[str] = mapped_column(Enum(*PAPEIS, name="papel_usuario"))
    ativo: Mapped[bool] = mapped_column(default=True)
    # +1 ao desativar, trocar a senha ou mudar o papel: invalida as sessões abertas (FR-031).
    token_version: Mapped[int] = mapped_column(default=0)

    @property
    def eh_dono(self) -> bool:
        return self.papel == "dono"

    def definir_senha(self, senha: str) -> None:
        self.senha_hash = _hasher.hash(senha)

    def conferir_senha(self, senha: str) -> bool:
        """Confere a senha e refaz o hash se os parâmetros do argon2 mudaram (research.md D3)."""
        try:
            _hasher.verify(self.senha_hash, senha)
        except (VerificationError, InvalidHashError):
            return False
        if _hasher.check_needs_rehash(self.senha_hash):
            self.definir_senha(senha)
        return True


def conferir_senha_falsa(senha: str) -> None:
    """Gasta o mesmo tempo de uma conferência real quando o usuário não existe."""
    global _hash_falso
    if _hash_falso is None:
        _hash_falso = _hasher.hash("senha-que-nao-existe")
    try:
        _hasher.verify(_hash_falso, senha)
    except (VerificationError, InvalidHashError):
        pass


_hash_falso: str | None = None


class TokenRevogado(CriadoEmMixin, db.Model):
    """Sessões encerradas por logout ou rotação do refresh (research.md R5)."""

    __tablename__ = "token_revogado"

    id: Mapped[int] = mapped_column(primary_key=True)
    jti: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"))
    tipo: Mapped[str] = mapped_column(Enum("access", "refresh", name="tipo_token"))
    expira_em: Mapped[datetime] = mapped_column(UTCDateTime)
