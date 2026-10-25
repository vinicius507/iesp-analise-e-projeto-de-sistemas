from importlib.metadata import version

import pytest

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings

OPERATIONS = {
    ("/api/auth/register", "post"): ("register", "Cadastrar usuário"),
    ("/api/auth/login", "post"): ("login", "Autenticar usuário"),
    ("/api/auth/me", "get"): ("me", "Consultar sessão"),
    ("/api/auth/refresh", "post"): ("refresh", "Renovar sessão"),
    ("/api/auth/logout", "post"): ("logout", "Sair"),
    ("/health", "get"): ("health", "Verificar saúde da aplicação"),
}


@pytest.fixture
def schema():
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    return create_app(settings).openapi()


def operations(schema):
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            yield path, method, operation


def test_every_operation_is_documented(schema):
    assert {(path, method) for path, method, _ in operations(schema)} == set(OPERATIONS)
    for path, method, operation in operations(schema):
        assert operation["summary"], (path, method)
        assert operation["description"], (path, method)


def test_no_fastapi_default_descriptions_remain(schema):
    for default in ("Successful Response", "Validation Error"):
        assert default not in str(schema)


def test_every_tag_is_described(schema):
    described = {tag["name"]: tag.get("description") for tag in schema["tags"]}
    used = {tag for _, _, operation in operations(schema) for tag in operation["tags"]}
    assert used == {"identidade", "saúde"}
    assert all(described.get(tag) for tag in used)


@pytest.mark.parametrize(("path", "method"), OPERATIONS)
def test_operation_summary_and_id(schema, path, method):
    operation_id, summary = OPERATIONS[path, method]
    operation = schema["paths"][path][method]
    assert operation["operationId"] == operation_id
    assert operation["summary"] == summary


def test_authentication_uses_cookie_security_schemes(schema):
    schemes = schema["components"]["securitySchemes"]
    cookies = {
        name: (scheme["type"], scheme["in"], scheme["name"])
        for name, scheme in schemes.items()
    }
    assert cookies == {
        "AccessCookie": ("apiKey", "cookie", "access_token"),
        "RefreshCookie": ("apiKey", "cookie", "refresh_token"),
    }
    for scheme in schemes.values():
        assert "HttpOnly" in scheme["description"]
    paths = schema["paths"]
    assert paths["/api/auth/me"]["get"]["security"] == [{"AccessCookie": []}]
    assert paths["/api/auth/refresh"]["post"]["security"] == [{"RefreshCookie": []}]
    for path, method in (
        ("/api/auth/register", "post"),
        ("/api/auth/login", "post"),
        ("/api/auth/logout", "post"),
        ("/health", "get"),
    ):
        assert "security" not in paths[path][method]
    assert "bearer" not in str(schema).lower()


def test_info_uses_package_version_and_describes_the_api(schema):
    assert schema["info"]["version"] == version("aegir-hotel")
    description = schema["info"]["description"]
    for topic in ("HttpOnly", "X-CSRF-Protection", "application/json", "detail"):
        assert topic in description


def test_inputs_have_examples(schema):
    models = schema["components"]["schemas"]
    for name in ("CadastroUsuario", "AutenticacaoUsuario"):
        assert models[name]["examples"], name


@pytest.mark.parametrize(
    ("path", "method", "status_code", "description"),
    [
        ("/api/auth/register", "post", "201", "Usuário cadastrado."),
        ("/api/auth/login", "post", "204", "Sessão emitida nos cookies."),
        ("/api/auth/me", "get", "200", "Sessão atual."),
        ("/api/auth/refresh", "post", "204", "Nova sessão emitida nos cookies."),
        ("/api/auth/logout", "post", "204", "Cookies removidos deste navegador."),
        ("/health", "get", "200", "Aplicação saudável."),
    ],
)
def test_success_responses_are_described(
    schema, path, method, status_code, description
):
    response = schema["paths"][path][method]["responses"][status_code]
    assert response["description"] == description
    if status_code != "204":
        assert response["content"]["application/json"]["example"]


def test_domain_fields_are_described(schema):
    models = schema["components"]["schemas"]
    for name in ("Usuario", "Sessao"):
        for field, definition in models[name]["properties"].items():
            assert definition.get("description"), (name, field)
