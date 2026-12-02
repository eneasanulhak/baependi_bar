"""Ajustes do SQLite (testes): transações `BEGIN IMMEDIATE` e SAVEPOINT funcionando.

O driver sqlite3 do Python abre transações por conta própria e atrapalha o SAVEPOINT usado no
retry do INSERT (research.md R1). Com `BEGIN IMMEDIATE`, cada transação pega a trava de escrita
logo no início: threads concorrentes esperam a vez (até o `timeout` da conexão) em vez de
falhar com "database is locked" ao tentar escrever depois de ler. Receita da documentação do
SQLAlchemy ("Serializable isolation / Savepoints / Transactional DDL").
"""

from sqlalchemy import event
from sqlalchemy.engine import Engine


def ajustar(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def _sem_transacao_automatica(dbapi_connection, _registro) -> None:
        dbapi_connection.isolation_level = None

    @event.listens_for(engine, "begin")
    def _begin_immediate(conexao) -> None:
        conexao.exec_driver_sql("BEGIN IMMEDIATE")
