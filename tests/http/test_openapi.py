from importlib.metadata import version

import pytest
from fastapi.routing import APIRoute, iter_route_contexts

from aegir_hotel.core.config import Settings
from aegir_hotel.http.routing import collect_calls
from aegir_hotel.modules.identidade.dependencies import get_sessao_atual


@pytest.fixture
def app(make_app):
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    return make_app(settings)


@pytest.fixture
def schema(app):
    return app.openapi()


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


def test_authentication_uses_cookie_security_schemes(app, schema):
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
    # Every route that uses the session declares
    # AccessCookie; only the renewal declares RefreshCookie.
    with_sessao = {
        (route.path, method.lower()): [{"AccessCookie": []}]
        for route in iter_route_contexts(app.routes)
        if isinstance(route.original_route, APIRoute)
        and get_sessao_atual in collect_calls(route.dependant)
        for method in route.methods
    }
    assert ("/api/reservas", "post") in with_sessao
    assert ("/api/reservas", "get") in with_sessao
    assert ("/api/reservas/{reserva_id}/cancelar", "post") in with_sessao
    assert ("/api/reservas/{reserva_id}/pix", "post") in with_sessao
    assert secured == {
        **with_sessao,
        ("/api/auth/refresh", "post"): [{"RefreshCookie": []}],
    }
    assert "bearer" not in str(schema).lower()


def test_only_routes_with_senha_atual_declare_403(schema):
    declaring = {
        (path, method)
        for path, method, operation in operations(schema)
        if "403" in operation["responses"]
    }

    assert declaring == {
        ("/api/auth/change-password", "post"),
        ("/api/auth/change-email", "post"),
        ("/api/conta/excluir", "post"),
    }
    for path, method in declaring:
        responses = schema["paths"][path][method]["responses"]
        assert responses["403"]["description"] == "Senha atual incorreta."


@pytest.mark.parametrize(
    ("path", "method", "expected"),
    [
        ("/api/auth/me", "patch", {"200", "401", "415", "422"}),
        ("/api/auth/change-password", "post", {"204", "401", "403", "415", "422"}),
        ("/api/auth/change-email", "post", {"204", "401", "403", "415", "422"}),
        ("/api/auth/confirm-email", "post", {"204", "400", "409", "415", "422"}),
    ],
)
def test_alteracoes_da_conta_document_their_responses(schema, path, method, expected):
    assert set(schema["paths"][path][method]["responses"]) == expected


def test_status_reserva_lists_only_three_status(schema):
    status = schema["components"]["schemas"]["StatusReserva"]["enum"]

    assert status == ["PENDENTE", "CONFIRMADA", "CANCELADA"]


def test_info_uses_package_version_and_describes_the_api(schema):
    assert schema["info"]["version"] == version("aegir-hotel")
    description = schema["info"]["description"]
    for topic in ("HttpOnly", "application/json", "detail"):
        assert topic in description


BINARY = {"type": "string", "format": "binary"}


def test_inputs_have_examples(schema):
    models = schema["components"]["schemas"]
    bodies = [
        (media_type, media["schema"])
        for _, _, operation in operations(schema)
        if "requestBody" in operation
        for media_type, media in operation["requestBody"]["content"].items()
    ]
    # Imagens enviadas of the aparência are the only binary bodies (ADR 0023).
    images = [body for media_type, body in bodies if media_type.startswith("image/")]
    assert images
    assert all(body == BINARY for body in images)
    inputs = [
        body["$ref"].rsplit("/", 1)[-1]
        for media_type, body in bodies
        if media_type == "application/json"
    ]
    assert inputs
    assert len(inputs) + len(images) == len(bodies)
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
            if status == "204":
                continue
            content = response["content"]
            if "image/webp" in content:
                # A binary response has no JSON example (ADR 0023).
                assert content == {"image/webp": {"schema": BINARY}}, (path, method)
            else:
                assert content["application/json"]["example"], (path, method, status)


def test_domain_fields_are_described(schema):
    models = schema["components"]["schemas"]
    for name in (
        "Usuario",
        "Sessao",
        "TipoAcomodacao",
        "Amenidade",
        "Reserva",
        "TipoAcomodacaoReservado",
        "Aparencia",
        "ImagemPronta",
        "ImagemEnviada",
        "Preferencias",
        "PagamentoPix",
        "Disponibilidade",
        "CheckInDisponivel",
    ):
        for field, definition in models[name]["properties"].items():
            assert definition.get("description"), (name, field)
