from importlib.metadata import version

import pytest

from aegir_hotel.core.config import Settings


@pytest.fixture
def schema(make_app):
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    return make_app(settings).openapi()


def operations(schema):
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            yield path, method, operation


def test_every_operation_is_documented(schema):
    for path, method, operation in operations(schema):
        # Without an explicit summary, FastAPI derives one from the function name.
        generated = operation["operationId"].replace("_", " ").title()
        assert operation["summary"] != generated, (path, method)
        assert operation["description"], (path, method)
        assert len(operation["tags"]) == 1, (path, method)


def test_operation_ids_are_unique(schema):
    ids = [operation["operationId"] for _, _, operation in operations(schema)]
    assert len(ids) == len(set(ids))


def test_no_fastapi_default_descriptions_remain(schema):
    for default in ("Successful Response", "Validation Error"):
        assert default not in str(schema)


def test_every_tag_is_described(schema):
    described = {tag["name"]: tag.get("description") for tag in schema["tags"]}
    used = {tag for _, _, operation in operations(schema) for tag in operation["tags"]}
    assert used == set(described)
    assert all(described.values())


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
    secured = {
        (path, method): operation["security"]
        for path, method, operation in operations(schema)
        if "security" in operation
    }
    assert secured == {
        ("/api/auth/me", "get"): [{"AccessCookie": []}],
        ("/api/auth/refresh", "post"): [{"RefreshCookie": []}],
    }
    assert "bearer" not in str(schema).lower()


def test_info_uses_package_version_and_describes_the_api(schema):
    assert schema["info"]["version"] == version("aegir-hotel")
    description = schema["info"]["description"]
    for topic in ("HttpOnly", "application/json", "detail"):
        assert topic in description


def test_inputs_have_examples(schema):
    models = schema["components"]["schemas"]
    inputs = [
        media["schema"]["$ref"].rsplit("/", 1)[-1]
        for _, _, operation in operations(schema)
        if "requestBody" in operation
        for media in operation["requestBody"]["content"].values()
    ]
    assert inputs
    for name in inputs:
        assert models[name].get("examples"), name


def test_success_responses_are_described(schema):
    for path, method, operation in operations(schema):
        success = {
            status: response
            for status, response in operation["responses"].items()
            if status.startswith("2")
        }
        assert success, (path, method)
        for status, response in success.items():
            assert response["description"], (path, method, status)
            if status != "204":
                content = response["content"]["application/json"]
                assert content["example"], (path, method, status)


def test_domain_fields_are_described(schema):
    models = schema["components"]["schemas"]
    for name in ("Usuario", "Sessao", "TipoAcomodacao", "FotoAcomodacao", "Amenidade"):
        for field, definition in models[name]["properties"].items():
            assert definition.get("description"), (name, field)
