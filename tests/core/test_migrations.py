import subprocess
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, delete, insert, make_url, select, text, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from aegir_hotel.core.tables import (
    Acomodacoes,
    Cobrancas,
    EventosAuditoria,
    EventosAuditoriaReserva,
    PagamentosPix,
    Reservas,
    TiposAcomodacao,
    Usuarios,
)

TABLES = Path("src/aegir_hotel/core/tables.py")


def alembic(*args):
    return subprocess.run(
        ["uv", "run", "--locked", "alembic", *args],
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.fixture(scope="module")
def migrations_database(database_url):
    # Its own database: `downgrade base` must not affect the other tests.
    engine = create_engine(database_url, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            connection.execute(text("CREATE DATABASE migrations"))
    finally:
        engine.dispose()
    url = make_url(database_url).set(database="migrations")
    return url.render_as_string(hide_password=False)


@pytest.fixture
def migration_heads(migrations_database, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", migrations_database)
    engine = create_engine(migrations_database)

    def read():
        with engine.connect() as connection:
            return set(MigrationContext.configure(connection).get_current_heads())

    try:
        yield read
    finally:
        engine.dispose()


def test_migrations_upgrade_downgrade_and_upgrade_again(migration_heads):
    heads = set(ScriptDirectory.from_config(Config("alembic.ini")).get_heads())

    alembic("upgrade", "head")
    assert migration_heads() == heads
    alembic("downgrade", "base")
    assert migration_heads() == set()
    alembic("upgrade", "head")
    assert migration_heads() == heads


def test_catalogo_milos_replaces_and_restores_catalogo_inicial(
    migration_heads, migrations_database
):
    def count_catalogo():
        engine = create_engine(migrations_database)
        try:
            with engine.connect() as connection:
                return connection.execute(
                    text(
                        "SELECT"
                        " (SELECT count(*) FROM tipos_acomodacao),"
                        " (SELECT count(*) FROM amenidades_tipo),"
                        " (SELECT count(*) FROM acomodacoes)"
                    )
                ).one()
        finally:
            engine.dispose()

    alembic("upgrade", "head")
    assert count_catalogo() == (6, 45, 60)
    alembic("downgrade", "0005_quantidade_hospedes_reserva")
    assert count_catalogo() == (3, 18, 10)
    alembic("downgrade", "0003_foto_tipo_acomodacao")
    assert count_catalogo() == (0, 0, 0)
    alembic("upgrade", "head")
    assert count_catalogo() == (6, 45, 60)


def test_catalogo_milos_fails_with_reserva_on_old_acomodacao(
    migration_heads, migrations_database
):
    # From any revision to the one before the catalogo de Milos.
    alembic("upgrade", "head")
    alembic("downgrade", "0005_quantidade_hospedes_reserva")
    engine = create_engine(migrations_database)
    try:
        with engine.begin() as connection:
            cliente_id = create_usuario(connection)
            set_audit_context(connection, cliente_id)
            acomodacao_id = connection.scalars(
                select(Acomodacoes.id).where(Acomodacoes.numero == "101")
            ).one()
            reserva_id = create_reserva(connection, cliente_id, acomodacao_id)
        try:
            with pytest.raises(subprocess.CalledProcessError) as error:
                alembic("upgrade", "head")

            assert "fk_reservas_acomodacao" in error.value.stderr
            assert migration_heads() == {"0005_quantidade_hospedes_reserva"}
            with engine.connect() as connection:
                assert connection.scalars(select(Reservas.id)).all() == [reserva_id]
        finally:
            # In this order: the eventos block the reserva, which blocks the usuario.
            with engine.begin() as connection:
                connection.execute(delete(EventosAuditoriaReserva))
                connection.execute(delete(EventosAuditoria))
                connection.execute(delete(Reservas))
                connection.execute(delete(Usuarios))
    finally:
        engine.dispose()


def test_offline_mode_renders_migration_sql(migrations_database, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", migrations_database)
    sql = alembic("upgrade", "head", "--sql").stdout
    assert "CREATE TABLE usuarios" in sql
    assert "uq_usuarios_email_normalizado" in sql


def test_generated_tables_match_migrated_schema(migration_heads, tmp_path):
    alembic("upgrade", "head")
    output = tmp_path / "tables.py"
    subprocess.run(
        [
            "uv",
            "run",
            "--locked",
            "python",
            "scripts/generate_tables.py",
            "--output",
            str(output),
        ],
        check=True,
    )
    assert output.read_bytes() == TABLES.read_bytes()


@pytest.fixture
def connection(migrated_database):
    # Rolled back at the end: these tests leave no rows for the others.
    engine = create_engine(migrated_database)
    try:
        with engine.connect() as connection:
            yield connection
            connection.rollback()
    finally:
        engine.dispose()


def set_audit_context(connection, ator):
    connection.execute(
        select(text("set_config('app.ator', :ator, true)")),
        {"ator": str(ator)},
    )


def create_usuario(connection, email="cliente@example.com"):
    return connection.scalars(
        insert(Usuarios)
        .values(nome="Cliente", email=email, senha_hash="hash")
        .returning(Usuarios.id)
    ).one()


def create_acomodacao(connection):
    tipo_id = connection.scalars(
        insert(TiposAcomodacao)
        .values(
            codigo="teste",
            nome="Tipo de teste",
            descricao="Suíte de casal.",
            capacidade=2,
            diaria_catalogo=Decimal("300.00"),
            foto_url="/photos/suite.webp",
        )
        .returning(TiposAcomodacao.id)
    ).one()
    return connection.scalars(
        insert(Acomodacoes)
        .values(numero="T-101", tipo_acomodacao_id=tipo_id)
        .returning(Acomodacoes.id)
    ).one()


def create_reserva(
    connection,
    cliente_id: UUID,
    acomodacao_id: UUID,
    check_in=date(2027, 1, 10),
    check_out=date(2027, 1, 12),
):
    return connection.scalars(
        insert(Reservas)
        .values(
            cliente_id=cliente_id,
            acomodacao_id=acomodacao_id,
            data_check_in=check_in,
            data_check_out=check_out,
            diaria_contratada=Decimal("300.00"),
            quantidade_hospedes=2,
        )
        .returning(Reservas.id)
    ).one()


def reserva_eventos(connection, reserva_id):
    return connection.execute(
        select(
            EventosAuditoriaReserva.acao,
            EventosAuditoria.ator_usuario_id,
        )
        .join(
            EventosAuditoriaReserva,
            EventosAuditoriaReserva.evento_auditoria_id == EventosAuditoria.id,
        )
        .where(EventosAuditoriaReserva.reserva_id == reserva_id)
        .order_by(EventosAuditoria.id)
    ).all()


@pytest.fixture
def cliente_and_acomodacao(connection):
    cliente_id = create_usuario(connection)
    acomodacao_id = create_acomodacao(connection)
    set_audit_context(connection, cliente_id)
    return cliente_id, acomodacao_id


def test_usuario_without_perfil_defaults_to_cliente(connection):
    usuario_id = create_usuario(connection)

    perfil = connection.scalars(
        select(Usuarios.perfil).where(Usuarios.id == usuario_id)
    ).one()

    assert perfil == "CLIENTE"


def insert_tipo_acomodacao(connection, *, codigo, nome):
    connection.execute(
        insert(TiposAcomodacao).values(
            codigo=codigo,
            nome=nome,
            descricao="Tipo de teste.",
            capacidade=2,
            diaria_catalogo=Decimal("300.00"),
            foto_url="/photos/tipo.webp",
        )
    )


def test_duplicate_codigo_tipo_acomodacao_is_rejected(connection):
    insert_tipo_acomodacao(connection, codigo="teste", nome="Tipo de teste")

    with pytest.raises(IntegrityError, match="uq_tipos_acomodacao_codigo"):
        insert_tipo_acomodacao(connection, codigo="teste", nome="Outra suíte")


@pytest.mark.parametrize(
    "codigo",
    ["Suíte Duna", "Duna", "suite duna", "suíte", "-duna", "duna-", "duna--mar", ""],
)
def test_invalid_codigo_tipo_acomodacao_is_rejected(connection, codigo):
    with pytest.raises(IntegrityError, match="ck_tipos_acomodacao_codigo"):
        insert_tipo_acomodacao(connection, codigo=codigo, nome="Tipo de teste")


def test_valid_codigo_tipo_acomodacao_is_accepted(connection):
    insert_tipo_acomodacao(connection, codigo="suite-duna-2", nome="Tipo de teste")


def test_tipo_acomodacao_without_foto_url_is_rejected(connection):
    with pytest.raises(IntegrityError, match="foto_url"):
        connection.execute(
            insert(TiposAcomodacao).values(
                codigo="teste",
                nome="Tipo de teste",
                descricao="Tipo de teste.",
                capacidade=2,
                diaria_catalogo=Decimal("300.00"),
            )
        )


def test_generated_class_writes_status_enum(connection, cliente_and_acomodacao):
    reserva_id = create_reserva(connection, *cliente_and_acomodacao)

    connection.execute(
        update(Reservas).where(Reservas.id == reserva_id).values(status="CONFIRMADA")
    )

    status = connection.scalars(
        select(Reservas.status).where(Reservas.id == reserva_id)
    ).one()
    assert status == "CONFIRMADA"


def test_overlapping_reserva_is_rejected(connection, cliente_and_acomodacao):
    create_reserva(connection, *cliente_and_acomodacao)

    with pytest.raises(IntegrityError, match="ex_reservas_periodo_acomodacao"):
        create_reserva(
            connection,
            *cliente_and_acomodacao,
            check_in=date(2027, 1, 11),
            check_out=date(2027, 1, 13),
        )


def test_same_day_check_out_and_check_in_are_accepted(
    connection, cliente_and_acomodacao
):
    create_reserva(connection, *cliente_and_acomodacao)

    assert create_reserva(
        connection,
        *cliente_and_acomodacao,
        check_in=date(2027, 1, 12),
        check_out=date(2027, 1, 14),
    )


def test_cancelled_reserva_frees_the_period(connection, cliente_and_acomodacao):
    reserva_id = create_reserva(connection, *cliente_and_acomodacao)
    connection.execute(
        update(Reservas).where(Reservas.id == reserva_id).values(status="CANCELADA")
    )

    assert create_reserva(connection, *cliente_and_acomodacao)


def test_second_pending_pagamento_is_rejected(connection, cliente_and_acomodacao):
    reserva_id = create_reserva(connection, *cliente_and_acomodacao)
    cobranca_id = connection.scalars(
        insert(Cobrancas)
        .values(reserva_id=reserva_id, valor=Decimal("600.00"))
        .returning(Cobrancas.id)
    ).one()
    pagamento = {
        "cobranca_id": cobranca_id,
        "codigo": "pix",
        "expira_em": datetime(2027, 1, 1, tzinfo=UTC),
    }
    connection.execute(insert(PagamentosPix).values(txid="txid-1", **pagamento))

    with pytest.raises(IntegrityError, match="uq_pagamentos_pix_pendente_por_cobranca"):
        connection.execute(insert(PagamentosPix).values(txid="txid-2", **pagamento))


def test_reserva_creation_and_status_change_record_eventos(
    connection, cliente_and_acomodacao
):
    cliente_id, acomodacao_id = cliente_and_acomodacao
    reserva_id = create_reserva(connection, cliente_id, acomodacao_id)

    connection.execute(
        update(Reservas).where(Reservas.id == reserva_id).values(status="CONFIRMADA")
    )

    assert [tuple(evento) for evento in reserva_eventos(connection, reserva_id)] == [
        ("CRIADA", cliente_id),
        ("CONFIRMADA", cliente_id),
    ]


def test_sistema_ator_is_stored_as_null(connection, cliente_and_acomodacao):
    set_audit_context(connection, "sistema")

    reserva_id = create_reserva(connection, *cliente_and_acomodacao)

    [(acao, ator_usuario_id)] = reserva_eventos(connection, reserva_id)
    assert (acao, ator_usuario_id) == ("CRIADA", None)


def test_update_without_status_change_records_no_evento(
    connection, cliente_and_acomodacao
):
    reserva_id = create_reserva(connection, *cliente_and_acomodacao)

    connection.execute(
        update(Reservas)
        .where(Reservas.id == reserva_id)
        .values(status="PENDENTE", diaria_contratada=Decimal("350.00"))
    )

    assert len(reserva_eventos(connection, reserva_id)) == 1


def test_reserva_write_without_context_is_rejected(connection):
    cliente_id = create_usuario(connection)
    acomodacao_id = create_acomodacao(connection)

    with pytest.raises(DBAPIError, match="requires app.ator"):
        create_reserva(connection, cliente_id, acomodacao_id)


def test_context_does_not_cross_transactions_on_a_connection(connection):
    cliente_id = create_usuario(connection)
    acomodacao_id = create_acomodacao(connection)
    connection.commit()
    try:
        set_audit_context(connection, cliente_id)
        connection.commit()

        with pytest.raises(DBAPIError, match="requires app.ator"):
            create_reserva(connection, cliente_id, acomodacao_id)
    finally:
        connection.rollback()
        connection.execute(text("DELETE FROM acomodacoes"))
        connection.execute(text("DELETE FROM tipos_acomodacao"))
        connection.execute(text("DELETE FROM usuarios"))
        connection.commit()


def test_every_status_after_creation_has_an_acao():
    status = set(Reservas.status.type.enums) - {"PENDENTE"}
    acoes = set(EventosAuditoriaReserva.acao.type.enums) - {"CRIADA"}

    assert status == acoes


def test_returning_reserva_to_pendente_is_rejected(connection, cliente_and_acomodacao):
    reserva_id = create_reserva(connection, *cliente_and_acomodacao)
    connection.execute(
        update(Reservas).where(Reservas.id == reserva_id).values(status="CONFIRMADA")
    )

    with pytest.raises(DBAPIError, match="acao_evento_reserva"):
        connection.execute(
            update(Reservas).where(Reservas.id == reserva_id).values(status="PENDENTE")
        )
