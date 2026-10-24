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
)
from aegir_hotel.modules.identity.models import UsuarioEntity
from aegir_hotel.modules.identity.schema import (
    AutenticacaoUsuario,
    CadastroUsuario,
    UsuarioPublico,
)


@pytest.mark.parametrize("senha", ["", "a" * 7, "a" * 129])
def test_registro_rejeita_senha_fora_dos_limites(senha):
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    assert all(erro["loc"] == ("senha",) for erro in exc.value.errors())


@pytest.mark.parametrize("senha", ["a" * 8, "a" * 128, " á🙂     "])
def test_registro_preserva_senha_sem_exigir_composicao(senha):
    usuario = CadastroUsuario(nome="Ana", email="ana@example.com", senha=senha)
    assert usuario.senha.get_secret_value() == senha
    assert senha not in repr(usuario)


@pytest.mark.parametrize("nome", ["", "  ", "ab", "a" * 126])
def test_registro_rejeita_nome_invalido(nome):
    with pytest.raises(ValidationError):
        CadastroUsuario(nome=nome, email="ana@example.com", senha="abcdefgh")


def test_registro_exige_nome():
    with pytest.raises(ValidationError) as exc:
        CadastroUsuario(email="ana@example.com", senha="abcdefgh")
    assert exc.value.errors()[0]["type"] == "missing"


@pytest.mark.parametrize("nome", ["Ana", "a" * 125, "Ána  D'Ávila-Sá"])
def test_registro_normaliza_apenas_extremidades_do_nome(nome):
    usuario = CadastroUsuario(
        nome=f" \t{nome}\n", email="ana@example.com", senha="abcdefgh"
    )
    assert usuario.nome == nome


@pytest.mark.parametrize("senha", ["", "oi", "a" * 129])
def test_login_nao_aplica_politica_de_cadastro(senha):
    login = AutenticacaoUsuario(email="ana@example.com", senha=senha)
    assert login.senha.get_secret_value() == senha


def test_objetos_internos_imutaveis_e_resposta_sem_credenciais():
    id = uuid7()
    credenciais = CredenciaisUsuario(usuario_id=id, senha_hash="hash-secreto")
    agora = datetime.now(UTC)
    identificacao = IdentificacaoUsuario(
        id=id,
        nome="Ana",
        email="ana@example.com",
        criado_em=agora,
        atualizado_em=agora,
    )
    assert "hash-secreto" not in repr(credenciais)
    for objeto, campo, valor in (
        (credenciais, "senha_hash", "outro"),
        (identificacao, "nome", "Maria"),
    ):
        with pytest.raises(ValidationError):
            setattr(objeto, campo, valor)
    publico = UsuarioPublico(**identificacao.model_dump())
    assert set(publico.model_dump()) == {
        "id",
        "nome",
        "email",
        "criado_em",
        "atualizado_em",
    }
    assert publico.criado_em == agora
    assert publico.atualizado_em == agora


def test_openapi_documenta_limites_e_segredo():
    app = FastAPI()

    @app.post("/registro")
    def registrar(dados: CadastroUsuario):
        return None

    @app.post("/login")
    def autenticar(dados: AutenticacaoUsuario):
        return None

    schemas = app.openapi()["components"]["schemas"]
    registro = schemas["CadastroUsuario"]["properties"]
    senha = registro["senha"]
    login = schemas["AutenticacaoUsuario"]["properties"]["senha"]
    assert senha["minLength"] == SENHA_MIN_LENGTH
    assert senha["maxLength"] == SENHA_MAX_LENGTH
    assert registro["nome"]["minLength"] == 3
    assert registro["nome"]["maxLength"] == 125
    assert "nome" in schemas["CadastroUsuario"]["required"]
    assert "minLength" not in login
    assert "maxLength" not in login
    for campo in (senha, login):
        assert campo["format"] == "password"
        assert campo["writeOnly"] is True


def test_entidade_define_restricoes_de_persistencia():
    tabela = UsuarioEntity.__table__
    ddl = str(CreateTable(tabela).compile(dialect=postgresql.dialect()))
    assert "nome VARCHAR(125) NOT NULL" in ddl
    assert "CHECK" not in ddl
    assert not tabela.c.senha_hash.nullable
    assert not tabela.c.senha_hash.unique
    assert tabela.c.criado_em.type.timezone
    assert tabela.c.atualizado_em.type.timezone
    indice = next(iter(tabela.indexes))
    sql = str(CreateIndex(indice).compile(dialect=postgresql.dialect()))
    assert "UNIQUE INDEX" in sql
    assert "lower(email)" in sql
