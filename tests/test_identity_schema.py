from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest
from fastapi import FastAPI
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from aegir_hotel.modules.identity.domain import (
    SENHA_MAX_LENGTH,
    SENHA_MIN_LENGTH,
    Sessao,
    Usuario,
    UsuarioComCredenciais,
)
from aegir_hotel.modules.identity.models import UsuarioEntity
from aegir_hotel.modules.identity.schema import AutenticacaoUsuario, CadastroUsuario


@pytest.mark.parametrize("senha", ["", "a" * 7, "a" * 129])
def test_cadastro_rejects_senha_out_of_bounds(senha):
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    (error,) = exc.value.errors()
    assert error["loc"] == ("senha",)
    assert error["type"] in {"too_short", "too_long"}


@pytest.mark.parametrize(
    "senha,missing",
    [
        ("abcdef1!", ("uppercase",)),
        ("ABCDEF1!", ("lowercase",)),
        ("Abcdefg!", ("digit",)),
        ("Abcdefg1", ("symbol",)),
        ("abcdefgh", ("uppercase", "digit", "symbol")),
        ("Ábcdefg 1", ("symbol",)),
    ],
)
def test_cadastro_rejects_senha_fraca(senha, missing):
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    (error,) = exc.value.errors()
    assert error["loc"] == ("senha",)
    assert error["type"] == "senha_fraca"
    assert error["ctx"]["missing"] == missing


@pytest.mark.parametrize(
    "senha,message",
    [
        ("abcdef1!", "A senha deve conter ao menos uma letra maiúscula."),
        (
            "abcdefgh",
            "A senha deve conter ao menos uma letra maiúscula, um número e um símbolo.",
        ),
    ],
)
def test_senha_fraca_message_is_portuguese(senha, message):
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    assert exc.value.errors()[0]["msg"] == message


@pytest.mark.parametrize("senha", ["Abcdef1!", "Ab1!" * 32, "Ána🙂 ç1x", "ÁÉÍóú٣🙂x"])
def test_cadastro_accepts_senha_forte(senha):
    usuario = CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    assert usuario.senha.get_secret_value() == senha
    assert senha not in repr(usuario)


@pytest.mark.parametrize("nome", ["", "  ", "ab", "a" * 126])
def test_cadastro_rejects_invalid_nome(nome):
    with pytest.raises(ValidationError):
        CadastroUsuario(nome=nome, email="ana@example.com", senha="Abcdef1!")


def test_cadastro_requires_nome():
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(email="ana@example.com", senha="Abcdef1!")
    assert exc.value.errors()[0]["type"] == "missing"


@pytest.mark.parametrize("nome", ["Ana", "a" * 125, "Ána  D'Ávila-Sá"])
def test_cadastro_strips_only_nome_edges(nome):
    usuario = CadastroUsuario(
        nome=f" \t{nome}\n", email="ana@example.com", senha="Abcdef1!"
    )
    assert usuario.nome == nome


@pytest.mark.parametrize("senha", ["", "oi", "a" * 129])
def test_autenticacao_does_not_apply_cadastro_policy(senha):
    login = AutenticacaoUsuario(email="ana@example.com", senha=senha)
    assert login.senha.get_secret_value() == senha


def test_domain_objects_are_immutable_and_hide_senha_hash():
    now = datetime.now(UTC)
    usuario = Usuario(
        id=uuid7(),
        nome="Ana",
        email="ana@example.com",
        criado_em=now,
        atualizado_em=now,
    )
    credenciais = UsuarioComCredenciais(usuario=usuario, senha_hash="secret-hash")
    sessao = Sessao(
        usuario=usuario, emitida_em=now, expira_em=now + timedelta(minutes=5)
    )
    assert "secret-hash" not in repr(credenciais)
    for obj, field, value in (
        (credenciais, "senha_hash", "outro"),
        (usuario, "nome", "Maria"),
        (sessao, "usuario", usuario),
    ):
        with pytest.raises(ValidationError):
            setattr(obj, field, value)


def test_usuario_does_not_apply_cadastro_policy():
    now = datetime.now(UTC)
    usuario = Usuario(
        id=uuid7(),
        nome=" Al ",
        email="al@example.com",
        criado_em=now,
        atualizado_em=now,
    )
    assert usuario.nome == " Al "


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
    for requirement in ("maiúscula", "minúscula", "número", "símbolo"):
        assert requirement in senha["description"]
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
