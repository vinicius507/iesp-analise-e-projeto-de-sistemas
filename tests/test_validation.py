import pytest
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings
from aegir_hotel.core.errors import DomainError
from aegir_hotel.modules.identity.schema import AutenticacaoUsuario


@pytest.fixture
def client():
    settings = Settings(
        database_url="postgresql+psycopg://teste:teste@localhost:1/teste",
        _env_file=None,
    )
    with TestClient(
        create_app(settings),
        base_url="http://localhost:8000",
        headers={"Origin": "http://localhost:8000", "X-CSRF-Protection": "1"},
    ) as client:
        yield client


@pytest.mark.parametrize("rota,campo", [("register", "nome"), ("login", "senha")])
def test_campo_obrigatorio_tem_mensagem_em_portugues(client, rota, campo):
    dados = {"nome": "Ana", "email": "ana@example.com", "senha": "abcdefgh"}
    dados.pop(campo)
    response = client.post(f"/api/auth/{rota}", json=dados)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {"loc": ["body", campo], "type": "missing", "msg": "Campo obrigatório."}
        ]
    }


@pytest.mark.parametrize(
    "campo,valor,codigo,mensagem",
    [
        ("nome", "ab", "string_too_short", "Deve conter pelo menos 3 caracteres."),
        ("nome", "a" * 126, "string_too_long", "Deve conter no máximo 125 caracteres."),
        ("senha", "a" * 7, "too_short", "Deve conter pelo menos 8 caracteres."),
        ("senha", "a" * 129, "too_long", "Deve conter no máximo 128 caracteres."),
        ("nome", 123, "string_type", "Deve ser um texto."),
        ("senha", 123, "string_type", "Deve ser um texto."),
        ("email", 123, "string_type", "Deve ser um texto."),
    ],
)
def test_cadastro_traduz_tipo_e_comprimento(client, campo, valor, codigo, mensagem):
    dados = {"nome": "Ana", "email": "ana@example.com", "senha": "abcdefgh"}
    dados[campo] = valor
    response = client.post("/api/auth/register", json=dados)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [{"loc": ["body", campo], "type": codigo, "msg": mensagem}]
    }


@pytest.mark.parametrize("rota", ["register", "login"])
def test_email_invalido_tem_codigo_especifico(client, rota):
    response = client.post(
        f"/api/auth/{rota}",
        json={"nome": "Ana", "email": "ana@", "senha": "abcdefgh"},
    )
    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {
                "loc": ["body", "email"],
                "type": "email_invalid",
                "msg": "Endereço de e-mail inválido.",
            }
        ]
    }


@pytest.mark.parametrize("rota", ["register", "login"])
@pytest.mark.parametrize(
    "corpo,codigo,mensagem",
    [
        ('{"senha":"segredo-corpo",', "json_invalid", "JSON inválido."),
        ("[]", "model_attributes_type", "O corpo deve ser um objeto JSON."),
        (
            '"segredo-corpo"',
            "model_attributes_type",
            "O corpo deve ser um objeto JSON.",
        ),
        ("", "missing", "Campo obrigatório."),
    ],
)
def test_corpo_invalido_nao_expoe_entrada(
    client, caplog, rota, corpo, codigo, mensagem
):
    response = client.post(
        f"/api/auth/{rota}",
        content=corpo,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    (erro,) = response.json()["detail"]
    assert erro["loc"][0] == "body"
    assert erro["type"] == codigo
    assert erro["msg"] == mensagem
    assert set(erro) == {"loc", "type", "msg"}
    assert "segredo-corpo" not in response.text + caplog.text


@pytest.mark.parametrize(
    "codigo,contexto,mensagem",
    [
        ("desconhecido", {"error": "segredo-contexto"}, "Valor inválido."),
        ("value_error", {"error": "segredo-contexto"}, "Valor inválido."),
        ("string_too_short", {}, "Valor inválido."),
        ("string_too_short", {"min_length": "segredo-contexto"}, "Valor inválido."),
        ("string_too_short", {"min_length": True}, "Valor inválido."),
        ("string_too_short", {"min_length": -1}, "Valor inválido."),
        ("string_too_short", {"min_length": None}, "Valor inválido."),
        ("too_short", {"min_length": 8, "field_type": "List"}, "Valor inválido."),
        ("too_long", {"max_length": 128}, "Valor inválido."),
        (
            "string_too_short",
            {"min_length": 3, "error": "segredo-contexto", "extra": object()},
            "Deve conter pelo menos 3 caracteres.",
        ),
    ],
)
def test_catalogo_tem_fallback_seguro(client, caplog, codigo, contexto, mensagem):
    @client.app.get("/erro-de-entrada")
    def erro_de_entrada():
        raise RequestValidationError(
            [
                {
                    "loc": ("query", "campo", 0),
                    "type": codigo,
                    "msg": "mensagem-interna",
                    "input": "segredo-entrada",
                    "ctx": contexto,
                }
            ],
            body={"senha": "segredo-corpo"},
        )

    response = client.get("/erro-de-entrada")
    assert response.status_code == 422
    assert response.json() == {
        "detail": [{"loc": ["query", "campo", 0], "type": codigo, "msg": mensagem}]
    }
    for segredo in (
        "segredo-contexto",
        "segredo-entrada",
        "segredo-corpo",
        "mensagem-interna",
    ):
        assert segredo not in response.text + caplog.text


@pytest.mark.parametrize("tipo", ["resposta", "pydantic", "programacao", "dominio"])
def test_falhas_internas_nao_viram_validacao_de_entrada(client, tipo):
    class Saida(BaseModel):
        quantidade: int

    @client.app.get("/falha-interna", response_model=Saida)
    def falha_interna():
        if tipo == "resposta":
            return {"quantidade": "invalida"}
        if tipo == "pydantic":
            return Saida(quantidade="invalida")
        if tipo == "dominio":
            raise DomainError("Falha não mapeada.")
        raise RuntimeError("Falha de programação.")

    esperado = {
        "resposta": ResponseValidationError,
        "pydantic": ValidationError,
        "programacao": RuntimeError,
        "dominio": DomainError,
    }[tipo]
    with pytest.raises(esperado):
        client.get("/falha-interna")


def test_openapi_documenta_resposta_422_e_preserva_restricoes(client):
    schema = client.get("/openapi.json").json()
    modelos = schema["components"]["schemas"]
    for rota in ("register", "login"):
        resposta = schema["paths"][f"/api/auth/{rota}"]["post"]["responses"]["422"]
        referencia = resposta["content"]["application/json"]["schema"]["$ref"]
        envelope = modelos[referencia.rsplit("/", 1)[1]]
        assert envelope["required"] == ["detail"]
        referencia_erro = envelope["properties"]["detail"]["items"]["$ref"]
        erro = modelos[referencia_erro.rsplit("/", 1)[1]]
        assert set(erro["properties"]) == {"loc", "type", "msg"}
        assert set(erro["required"]) == {"loc", "type", "msg"}
        assert erro["properties"]["loc"]["items"]["anyOf"] == [
            {"type": "string"},
            {"type": "integer"},
        ]
    for rota, metodo in (
        ("/health", "get"),
        ("/api/auth/me", "get"),
        ("/api/auth/refresh", "post"),
        ("/api/auth/logout", "post"),
    ):
        assert "422" not in schema["paths"][rota][metodo]["responses"]
    for nome in ("CadastroUsuario", "AutenticacaoUsuario"):
        email = modelos[nome]["properties"]["email"]
        assert email["type"] == "string"
        assert email["format"] == "email"
    cadastro = modelos["CadastroUsuario"]["properties"]
    assert cadastro["senha"]["minLength"] == 8
    assert cadastro["senha"]["maxLength"] == 128
    assert cadastro["nome"]["minLength"] == 3
    assert cadastro["nome"]["maxLength"] == 125
    senha_login = modelos["AutenticacaoUsuario"]["properties"]["senha"]
    assert "minLength" not in senha_login
    assert "maxLength" not in senha_login


@pytest.mark.parametrize("senha", ["", "oi", "a" * 129, " á🙂     "])
def test_login_preserva_senha_e_normalizacao_de_email(client, senha):
    # Endpoint de prova do contrato HTTP, sem executar autenticação/persistência.
    @client.app.post("/contrato-login")
    def contrato_login(dados: AutenticacaoUsuario):
        assert dados.senha.get_secret_value() == senha
        return {"email": dados.email}

    response = client.post(
        "/contrato-login", json={"email": "  Ana@EXAMPLE.COM  ", "senha": senha}
    )
    assert response.status_code == 200
    assert response.json() == {"email": "Ana@example.com"}


@pytest.mark.parametrize("rota", ["register", "login"])
@pytest.mark.parametrize("campo", ["email", "senha"])
@pytest.mark.parametrize("valor", [None, [], {}])
def test_tipo_incorreto_nao_vira_erro_de_formato_de_email(client, rota, campo, valor):
    dados = {"nome": "Ana", "email": "ana@example.com", "senha": "abcdefgh"}
    dados[campo] = valor
    response = client.post(f"/api/auth/{rota}", json=dados)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {"loc": ["body", campo], "type": "string_type", "msg": "Deve ser um texto."}
        ]
    }
