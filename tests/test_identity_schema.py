from datetime import UTC, datetime
from uuid import uuid7

import pytest
from fastapi import FastAPI
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from aegir_hotel.modules.identity.domain import (
    SENHA_MAX_LENGTH,
    SENHA_MIN_LENGTH,
    CredenciaisUsuario,
    IdentificacaoUsuario,
    UsuarioAutenticado,
)
from aegir_hotel.modules.identity.models import UsuarioEntity
from aegir_hotel.modules.identity.schema import (
    AutenticacaoUsuario,
    CadastroUsuario,
    UsuarioPublico,
)


@pytest.mark.parametrize("senha", ["", "a" * 7, "a" * 129])
def test_cadastro_rejects_senha_out_of_bounds(senha):
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    assert all(error["loc"] == ("senha",) for error in exc.value.errors())


@pytest.mark.parametrize("senha", ["a" * 8, "a" * 128, " á🙂     "])
def test_cadastro_preserves_senha_without_composition_rules(senha):
    usuario = CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    assert usuario.senha.get_secret_value() == senha
    assert senha not in repr(usuario)


@pytest.mark.parametrize("nome", ["", "  ", "ab", "a" * 126])
def test_cadastro_rejects_invalid_nome(nome):
    with pytest.raises(ValidationError):
        CadastroUsuario(nome=nome, email="ana@example.com", senha="abcdefgh")


def test_cadastro_requires_nome():
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(email="ana@example.com", senha="abcdefgh")
    assert exc.value.errors()[0]["type"] == "missing"


@pytest.mark.parametrize("nome", ["Ana", "a" * 125, "Ána  D'Ávila-Sá"])
def test_cadastro_strips_only_nome_edges(nome):
    usuario = CadastroUsuario(
        nome=f" \t{nome}\n", email="ana@example.com", senha="abcdefgh"
    )
    assert usuario.nome == nome


@pytest.mark.parametrize("senha", ["", "oi", "a" * 129])
def test_autenticacao_does_not_apply_cadastro_policy(senha):
    login = AutenticacaoUsuario(email="ana@example.com", senha=senha)
    assert login.senha.get_secret_value() == senha


def test_internal_objects_are_immutable_and_response_omits_credenciais():
    id = uuid7()
    credenciais = CredenciaisUsuario(
        usuario_id=id,
        nome="Ana",
        email="ana@example.com",
        senha_hash="secret-hash",
    )
    usuario = UsuarioAutenticado(id=id, nome="Ana", email="ana@example.com")
    now = datetime.now(UTC)
    identificacao = IdentificacaoUsuario(
        id=id,
        nome="Ana",
        email="ana@example.com",
        criado_em=now,
        atualizado_em=now,
    )
    assert "secret-hash" not in repr(credenciais)
    for obj, field, value in (
        (credenciais, "senha_hash", "outro"),
        (identificacao, "nome", "Maria"),
        (usuario, "nome", "Maria"),
    ):
        with pytest.raises(ValidationError):
            setattr(obj, field, value)
    public = UsuarioPublico(**identificacao.model_dump())
    assert set(public.model_dump()) == {
        "id",
        "nome",
        "email",
        "criado_em",
        "atualizado_em",
    }
    assert public.criado_em == now
    assert public.atualizado_em == now


def test_openapi_documents_limits_and_secret():
    app = FastAPI()

    @app.post("/cadastro")
    def cadastrar(data: CadastroUsuario):
        return None

    @app.post("/login")
    def autenticar(data: AutenticacaoUsuario):
        return None

    schemas = app.openapi()["components"]["schemas"]
    cadastro = schemas["CadastroUsuario"]["properties"]
    senha = cadastro["senha"]
    login = schemas["AutenticacaoUsuario"]["properties"]["senha"]
    assert senha["minLength"] == SENHA_MIN_LENGTH
    assert senha["maxLength"] == SENHA_MAX_LENGTH
    assert cadastro["nome"]["minLength"] == 3
    assert cadastro["nome"]["maxLength"] == 125
    assert "nome" in schemas["CadastroUsuario"]["required"]
    assert "minLength" not in login
    assert "maxLength" not in login
    for field in (senha, login):
        assert field["format"] == "password"
        assert field["writeOnly"] is True


def test_entity_defines_persistence_constraints():
    table = UsuarioEntity.__table__
    ddl = str(CreateTable(table).compile(dialect=postgresql.dialect()))
    assert "nome VARCHAR(125) NOT NULL" in ddl
    assert "CHECK" not in ddl
    assert not table.c.senha_hash.nullable
    assert not table.c.senha_hash.unique
    assert table.c.criado_em.type.timezone
    assert table.c.atualizado_em.type.timezone
    index = next(iter(table.indexes))
    sql = str(CreateIndex(index).compile(dialect=postgresql.dialect()))
    assert "UNIQUE INDEX" in sql
    assert "lower(email)" in sql
