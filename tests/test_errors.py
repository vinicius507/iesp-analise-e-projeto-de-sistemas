from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.routing import APIRoute, iter_route_contexts
from fastapi.testclient import TestClient

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings
from aegir_hotel.http.csrf import SAFE_METHODS, require_csrf
from aegir_hotel.http.errors import declared_exceptions, handles_exception
from aegir_hotel.http.routing import APIRouter, DocumentedRoute


class UnavailableError(Exception):
    def __init__(self) -> None:
        super().__init__("Recurso indisponível.")


class SoldOutError(Exception):
    def __init__(self) -> None:
        super().__init__("Recurso esgotado.")


class UndeclaredError(Exception):
    def __init__(self) -> None:
        super().__init__("Falha não declarada.")


@handles_exception(UnavailableError, status_code=409)
def require_available() -> None:
    raise UnavailableError


def make_probes() -> APIRouter:
    router = APIRouter(prefix="/probe")

    @router.get("/first", dependencies=[Depends(require_available)])
    def first() -> None:
        return None

    @router.get("/second")
    def second(_: Annotated[None, Depends(require_available)]) -> None:
        return None

    @router.get("/undeclared")
    @handles_exception(SoldOutError, status_code=409)
    def undeclared() -> None:
        raise UndeclaredError

    @router.get("/shared-status")
    @handles_exception(UnavailableError, status_code=409)
    @handles_exception(SoldOutError, status_code=409)
    def shared_status() -> None:
        raise SoldOutError

    @router.get("/described")
    @handles_exception(SoldOutError, status_code=409, description="Não há mais vagas.")
    def described() -> None:
        raise SoldOutError

    protected = APIRouter(prefix="/csrf", dependencies=[Depends(require_csrf)])

    @protected.get("/read")
    def read() -> None:
        return None

    @protected.post("/write", status_code=204)
    def write() -> None:
        return None

    @router.get("/query")
    def query(page: int) -> None:
        return None

    router.include_router(protected)
    return router


@pytest.fixture
def client():
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    app = create_app(settings)
    app.include_router(make_probes())
    with TestClient(
        app,
        base_url="http://localhost:8000",
        headers={"Origin": "http://localhost:8000", "X-CSRF-Protection": "1"},
    ) as client:
        yield client


def calls(dependant):
    yield dependant.call
    for dependency in dependant.dependencies:
        yield from calls(dependency)


def test_app_routes_follow_exception_conventions():
    app = create_app(
        Settings(
            database_url="postgresql+psycopg://test:test@localhost:1/test",
            _env_file=None,
        )
    )
    paths = app.openapi()["paths"]
    statuses = {}
    routes = [
        context
        for context in iter_route_contexts(app.routes)
        if isinstance(context.original_route, APIRoute)
    ]
    assert routes
    for route in routes:
        assert isinstance(route.original_route, DocumentedRoute), route.path
        for method in route.methods:
            documented = paths[route.path][method.lower()]["responses"]
            for call in calls(route.dependant):
                # CSRF reaches reads through the router, but only rejects writes.
                if call is require_csrf and method in SAFE_METHODS:
                    continue
                for declaration in declared_exceptions(call):
                    statuses.setdefault(declaration.exception, set()).add(
                        declaration.status_code
                    )
                    response = documented[str(declaration.status_code)]
                    examples = response["content"]["application/json"]["examples"]
                    assert declaration.exception.__name__ in examples, route.path
    assert statuses
    assert {exc: codes for exc, codes in statuses.items() if len(codes) > 1} == {}


def responses(client, path, method="get"):
    return client.get("/openapi.json").json()["paths"][path][method]["responses"]


@pytest.mark.parametrize("route", ["first", "second"])
def test_dependency_declaration_is_handled_and_documented(client, route):
    response = client.get(f"/probe/{route}")
    assert response.status_code == 409
    assert response.json() == {"detail": "Recurso indisponível."}
    documented = responses(client, f"/probe/{route}")["409"]
    assert documented["description"] == "Recurso indisponível."
    assert documented["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorResponse"
    }
    assert documented["content"]["application/json"]["examples"] == {
        "UnavailableError": {
            "summary": "Recurso indisponível.",
            "value": {"detail": "Recurso indisponível."},
        }
    }


def test_undeclared_exception_propagates(client):
    with pytest.raises(UndeclaredError):
        client.get("/probe/undeclared")


def test_route_responses_cannot_replace_generated_ones():
    router = APIRouter()
    with pytest.raises(ValueError, match="409"):

        @router.get("/conflict", responses={409: {"description": "Outro."}})
        @handles_exception(SoldOutError, status_code=409)
        def conflict() -> None:
            return None

    with pytest.raises(ValueError, match="422"):

        @router.get("/invalid", responses={"422": {"description": "Outro."}})
        def invalid(page: int) -> None:
            return None


def test_exceptions_with_same_status_are_distinct_examples(client):
    response = client.get("/probe/shared-status")
    assert response.status_code == 409
    assert response.json() == {"detail": "Recurso esgotado."}
    documented = responses(client, "/probe/shared-status")["409"]
    assert documented["description"] == "Recurso indisponível. Recurso esgotado."
    assert documented["content"]["application/json"]["examples"] == {
        "UnavailableError": {
            "summary": "Recurso indisponível.",
            "value": {"detail": "Recurso indisponível."},
        },
        "SoldOutError": {
            "summary": "Recurso esgotado.",
            "value": {"detail": "Recurso esgotado."},
        },
    }


def test_csrf_is_handled_and_documented_only_on_writes(client):
    assert client.get("/probe/csrf/read", headers={"Origin": "null"}).status_code == 200
    response = client.post("/probe/csrf/write", headers={"X-CSRF-Protection": "0"})
    assert response.status_code == 403
    assert response.json() == {"detail": "Verificação CSRF inválida."}
    schema = client.get("/openapi.json").json()["paths"]
    read, write = schema["/probe/csrf/read"]["get"], schema["/probe/csrf/write"]["post"]
    assert "parameters" not in read
    assert "403" not in read["responses"]
    assert write["parameters"] == [
        {
            "name": "X-CSRF-Protection",
            "in": "header",
            "required": True,
            "description": "Proteção contra CSRF. Envie sempre o valor `1`.",
            "schema": {"type": "string", "enum": ["1"], "default": "1"},
        }
    ]
    assert write["responses"]["403"]["description"] == "Verificação CSRF inválida."


def test_validation_is_documented_only_with_input(client):
    schema = client.get("/openapi.json").json()
    validation = schema["paths"]["/probe/query"]["get"]["responses"]["422"]
    assert validation["description"] == "Entrada inválida."
    assert validation["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ValidationErrorResponse"
    }
    assert "422" not in schema["paths"]["/probe/first"]["get"]["responses"]
    assert "HTTPValidationError" not in schema["components"]["schemas"]


def test_description_overrides_message_in_documentation(client):
    response = client.get("/probe/described")
    assert response.json() == {"detail": "Recurso esgotado."}
    documented = responses(client, "/probe/described")["409"]
    assert documented["description"] == "Não há mais vagas."
    assert documented["content"]["application/json"]["examples"] == {
        "SoldOutError": {
            "summary": "Não há mais vagas.",
            "value": {"detail": "Recurso esgotado."},
        }
    }
