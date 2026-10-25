import pytest
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings
from aegir_hotel.core.errors import InvalidInput
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.identity.schema import AutenticacaoUsuario


@pytest.fixture
def client():
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    with TestClient(
        create_app(settings),
        base_url="http://localhost:8000",
        headers={"Origin": "http://localhost:8000", "X-CSRF-Protection": "1"},
    ) as client:
        yield client


@pytest.mark.parametrize("route,field", [("register", "nome"), ("login", "senha")])
def test_missing_field_has_portuguese_message(client, route, field):
    data = {"nome": "Ana", "email": "ana@example.com", "senha": "Abcdef1!"}
    data.pop(field)
    response = client.post(f"/api/auth/{route}", json=data)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {"loc": ["body", field], "type": "missing", "msg": "Campo obrigatório."}
        ]
    }


@pytest.mark.parametrize(
    "field,value,code,message",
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
def test_cadastro_translates_type_and_length(client, field, value, code, message):
    data = {"nome": "Ana", "email": "ana@example.com", "senha": "Abcdef1!"}
    data[field] = value
    response = client.post("/api/auth/register", json=data)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [{"loc": ["body", field], "type": code, "msg": message}]
    }


@pytest.mark.parametrize("route", ["register", "login"])
def test_invalid_email_has_specific_code(client, route):
    response = client.post(
        f"/api/auth/{route}",
        json={"nome": "Ana", "email": "ana@", "senha": "Abcdef1!"},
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


@pytest.mark.parametrize(
    "senha,message",
    [
        ("abcdef1!", "A senha deve conter ao menos uma letra maiúscula."),
        ("ABCDEF1!", "A senha deve conter ao menos uma letra minúscula."),
        ("Abcdefg!", "A senha deve conter ao menos um número."),
        ("Abcdefg1", "A senha deve conter ao menos um símbolo."),
        ("abcdefg1", "A senha deve conter ao menos uma letra maiúscula e um símbolo."),
        (
            "        ",
            "A senha deve conter ao menos uma letra maiúscula, uma letra minúscula, "
            "um número e um símbolo.",
        ),
    ],
)
def test_senha_fraca_lists_missing_requirements(client, senha, message):
    data = {"nome": "Ana", "email": "ana@example.com", "senha": senha}
    response = client.post("/api/auth/register", json=data)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [{"loc": ["body", "senha"], "type": "senha_fraca", "msg": message}]
    }


@pytest.mark.parametrize("route", ["register", "login"])
@pytest.mark.parametrize(
    "body,code,message",
    [
        ('{"senha":"secret-body",', "json_invalid", "JSON inválido."),
        ("[]", "model_attributes_type", "O corpo deve ser um objeto JSON."),
        (
            '"secret-body"',
            "model_attributes_type",
            "O corpo deve ser um objeto JSON.",
        ),
        ("", "missing", "Campo obrigatório."),
    ],
)
def test_invalid_body_does_not_expose_input(client, caplog, route, body, code, message):
    response = client.post(
        f"/api/auth/{route}",
        content=body,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    (error,) = response.json()["detail"]
    assert error["loc"][0] == "body"
    assert error["type"] == code
    assert error["msg"] == message
    assert set(error) == {"loc", "type", "msg"}
    assert "secret-body" not in response.text + caplog.text


@pytest.mark.parametrize(
    "code,context,message",
    [
        ("unknown", {"error": "secret-context"}, "Valor inválido."),
        ("value_error", {"error": "secret-context"}, "Valor inválido."),
        ("value_error", {"error": ValueError("secret-context")}, "Valor inválido."),
        ("senha_fraca", {}, "Valor inválido."),
        ("zoneinfo_str", {"value": "secret-context"}, "Valor inválido."),
        ("string_too_short", {}, "Valor inválido."),
        ("string_too_short", {"min_length": "secret-context"}, "Valor inválido."),
        ("string_too_short", {"min_length": True}, "Valor inválido."),
        ("string_too_short", {"min_length": -1}, "Valor inválido."),
        ("string_too_short", {"min_length": None}, "Valor inválido."),
        ("too_short", {"min_length": 8, "field_type": "List"}, "Valor inválido."),
        ("too_long", {"max_length": 128}, "Valor inválido."),
        (
            "string_too_short",
            {"min_length": 3, "error": "secret-context", "extra": object()},
            "Deve conter pelo menos 3 caracteres.",
        ),
    ],
)
def test_catalog_has_safe_fallback(client, caplog, code, context, message):
    @client.app.get("/input-error")
    def input_error():
        raise RequestValidationError(
            [
                {
                    "loc": ("query", "field", 0),
                    "type": code,
                    "msg": "internal-message",
                    "input": "secret-input",
                    "ctx": context,
                }
            ],
            body={"senha": "secret-body"},
        )

    response = client.get("/input-error")
    assert response.status_code == 422
    assert response.json() == {
        "detail": [{"loc": ["query", "field", 0], "type": code, "msg": message}]
    }
    for secret in (
        "secret-context",
        "secret-input",
        "secret-body",
        "internal-message",
    ):
        assert secret not in response.text + caplog.text


def test_invalid_input_keeps_its_type_and_message(client):
    @client.app.get("/invalid-input")
    def invalid_input():
        raise RequestValidationError(
            [
                {
                    "loc": ("query", "field"),
                    "type": "value_error",
                    "msg": "Value error, Mensagem do validador.",
                    "input": "secret-input",
                    "ctx": {
                        "error": InvalidInput(
                            "reserva_indisponivel", "Mensagem do validador."
                        )
                    },
                }
            ]
        )

    response = client.get("/invalid-input")
    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {
                "loc": ["query", "field"],
                "type": "reserva_indisponivel",
                "msg": "Mensagem do validador.",
            }
        ]
    }


@pytest.mark.parametrize("kind", ["response", "pydantic", "programming"])
def test_internal_failures_do_not_become_input_validation(client, kind):
    class Output(BaseModel):
        quantity: int

    # The app's default router does not use DocumentedRoute.
    router = APIRouter()

    @router.get("/internal-failure", response_model=Output)
    def internal_failure():
        if kind == "response":
            return {"quantity": "invalid"}
        if kind == "pydantic":
            return Output(quantity="invalid")
        raise RuntimeError("Programming failure.")

    client.app.include_router(router)
    expected = {
        "response": ResponseValidationError,
        "pydantic": ValidationError,
        "programming": RuntimeError,
    }[kind]
    with pytest.raises(expected):
        client.get("/internal-failure")


def test_openapi_documents_422_response_and_preserves_constraints(client):
    schema = client.get("/openapi.json").json()
    models = schema["components"]["schemas"]
    for route in ("register", "login"):
        error_response = schema["paths"][f"/api/auth/{route}"]["post"]["responses"][
            "422"
        ]
        ref = error_response["content"]["application/json"]["schema"]["$ref"]
        envelope = models[ref.rsplit("/", 1)[1]]
        assert envelope["required"] == ["detail"]
        error_ref = envelope["properties"]["detail"]["items"]["$ref"]
        error = models[error_ref.rsplit("/", 1)[1]]
        assert set(error["properties"]) == {"loc", "type", "msg"}
        assert set(error["required"]) == {"loc", "type", "msg"}
        assert error["properties"]["loc"]["items"]["anyOf"] == [
            {"type": "string"},
            {"type": "integer"},
        ]
    for route, method in (
        ("/health", "get"),
        ("/api/auth/me", "get"),
        ("/api/auth/refresh", "post"),
        ("/api/auth/logout", "post"),
    ):
        assert "422" not in schema["paths"][route][method]["responses"]
    for nome in ("CadastroUsuario", "AutenticacaoUsuario"):
        email = models[nome]["properties"]["email"]
        assert email["type"] == "string"
        assert email["format"] == "email"
    cadastro = models["CadastroUsuario"]["properties"]
    assert cadastro["senha"]["minLength"] == 8
    assert cadastro["senha"]["maxLength"] == 128
    assert cadastro["nome"]["minLength"] == 3
    assert cadastro["nome"]["maxLength"] == 125
    login_senha = models["AutenticacaoUsuario"]["properties"]["senha"]
    assert "minLength" not in login_senha
    assert "maxLength" not in login_senha


@pytest.mark.parametrize("senha", ["", "oi", "a" * 129, " á🙂     "])
def test_autenticacao_preserves_senha_and_email_normalization(client, senha):
    # Probe endpoint for the HTTP contract, without running authentication/persistence.
    @client.app.post("/login-contract")
    def login_contract(data: AutenticacaoUsuario):
        assert data.senha.get_secret_value() == senha
        return {"email": data.email}

    response = client.post(
        "/login-contract", json={"email": "  Ana@EXAMPLE.COM  ", "senha": senha}
    )
    assert response.status_code == 200
    assert response.json() == {"email": "Ana@example.com"}


@pytest.mark.parametrize("route", ["register", "login"])
@pytest.mark.parametrize("field", ["email", "senha"])
@pytest.mark.parametrize("value", [None, [], {}])
def test_wrong_type_does_not_become_email_format_error(client, route, field, value):
    data = {"nome": "Ana", "email": "ana@example.com", "senha": "Abcdef1!"}
    data[field] = value
    response = client.post(f"/api/auth/{route}", json=data)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {"loc": ["body", field], "type": "string_type", "msg": "Deve ser um texto."}
        ]
    }
