import shutil
from contextlib import asynccontextmanager
from typing import ClassVar

import pytest
from alembic.autogenerate import (
    compare_metadata,
    produce_migrations,
    render_python_code,
)
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from fastapi import Request
from sqlalchemy.orm import registry
from sqlmodel import CheckConstraint, Field, MetaData, select

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import Base, create_engine, get_session


@pytest.fixture
def probe_model():
    # Dedicated registry and metadata: the probe model never reaches the real Alembic.
    test_registry = registry(
        metadata=MetaData(naming_convention=Base.metadata.naming_convention)
    )

    class TestBase(Base, registry=test_registry):
        pass

    class Probe(TestBase, table=True):
        __tablename__: ClassVar[str] = "sqlmodel_probe"
        __table_args__ = (CheckConstraint("value >= 0", name="value_nonnegative"),)

        id: int | None = Field(default=None, primary_key=True)
        name: str = Field(unique=True)
        value: int = Field(index=True)
        parent_id: int | None = Field(default=None, foreign_key="sqlmodel_probe.id")

    try:
        yield Probe
    finally:
        test_registry.dispose()


def test_sqlmodel_mapping_preserves_naming_conventions(probe_model):
    probe = probe_model.model_validate({"name": "test", "value": 7})
    assert probe.model_dump() == {
        "id": None,
        "name": "test",
        "value": 7,
        "parent_id": None,
    }
    table = probe_model.metadata.tables["sqlmodel_probe"]
    assert {constraint.name for constraint in table.constraints} == {
        "pk_sqlmodel_probe",
        "uq_sqlmodel_probe_name",
        "ck_sqlmodel_probe_value_nonnegative",
        "fk_sqlmodel_probe_parent_id_sqlmodel_probe",
    }
    assert {index.name for index in table.indexes} == {"ix_sqlmodel_probe_value"}
    assert "sqlmodel_probe" not in Base.metadata.tables


@pytest.mark.integration
@pytest.mark.parametrize("commit", [True, False])
async def test_async_session_persists_only_with_explicit_commit(
    database_url, probe_model, commit
):
    settings = Settings(database_url=database_url, _env_file=None)
    engine = create_engine(settings)
    app = create_app(settings)
    session_context = asynccontextmanager(get_session)
    request = Request({"type": "http", "app": app})
    try:
        async with engine.begin() as connection:
            await connection.run_sync(probe_model.metadata.create_all)
        async with app.router.lifespan_context(app):
            async with session_context(request) as session:
                probe = probe_model(name="test", value=7)
                session.add(probe)
                await session.flush()
                if commit:
                    await session.commit()
                    assert probe.value == 7
                result = await session.exec(select(probe_model))
                assert result.one().name == "test"

            async with session_context(request) as session:
                result = await session.exec(select(probe_model))
                assert [row.name for row in result.all()] == (
                    ["test"] if commit else []
                )
    finally:
        async with engine.begin() as connection:
            await connection.run_sync(probe_model.metadata.drop_all)
        await engine.dispose()


@pytest.mark.integration
async def test_alembic_generates_executable_sqlmodel_migration(
    database_url, probe_model, tmp_path
):
    engine = create_engine(Settings(database_url=database_url, _env_file=None))
    metadata = probe_model.metadata

    def migration_context(connection):
        return MigrationContext.configure(
            connection,
            opts={
                "include_name": lambda name, type_, parent_names: (
                    type_ != "table" or name == "sqlmodel_probe"
                )
            },
        )

    def compare(connection):
        return compare_metadata(migration_context(connection), metadata)

    def migrate(connection):
        context = migration_context(connection)
        migration = produce_migrations(context, metadata)
        assert migration.upgrade_ops is not None
        assert migration.downgrade_ops is not None
        shutil.copy("migrations/script.py.mako", tmp_path / "script.py.mako")
        (tmp_path / "versions").mkdir()
        scripts = ScriptDirectory(str(tmp_path))
        script = scripts.generate_revision(
            "probe",
            "isolated SQLModel validation",
            upgrades=render_python_code(migration.upgrade_ops),
            downgrades=render_python_code(migration.downgrade_ops),
        )
        assert script is not None
        with Operations.context(context):
            script.module.upgrade()
            assert compare(connection) == []
            script.module.downgrade()
        assert [(change[0], change[1].name) for change in compare(connection)] == [
            ("add_table", "sqlmodel_probe"),
            ("add_index", "ix_sqlmodel_probe_value"),
        ]

    try:
        async with engine.begin() as connection:
            changes = await connection.run_sync(compare)
            assert [(change[0], change[1].name) for change in changes] == [
                ("add_table", "sqlmodel_probe"),
                ("add_index", "ix_sqlmodel_probe_value"),
            ]
            await connection.run_sync(migrate)
    finally:
        async with engine.begin() as connection:
            await connection.run_sync(metadata.drop_all)
        await engine.dispose()
