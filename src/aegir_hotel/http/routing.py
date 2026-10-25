# This module extends FastAPI's routing API, which is typed with Any.
# pyright: reportAny=false, reportExplicitAny=false

from collections.abc import Callable, Coroutine, Iterator, Sequence
from typing import Any, override

from fastapi import params, routing
from fastapi.dependencies.models import Dependant
from fastapi.dependencies.utils import get_dependant, get_parameterless_sub_dependant
from fastapi.responses import JSONResponse
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import compile_path

from aegir_hotel.http.csrf import CSRF_HEADER_NAME, SAFE_METHODS, require_csrf
from aegir_hotel.http.errors import ErrorResponse, HandledException, declared_exceptions
from aegir_hotel.http.validation import ValidationErrorResponse

FASTAPI_RESPONSE_DESCRIPTION = "Successful Response"
RESPONSE_DESCRIPTION = "Resposta bem-sucedida."
CSRF_HEADER = {
    "name": CSRF_HEADER_NAME,
    "in": "header",
    "required": True,
    "description": "Proteção contra CSRF. Envie sempre o valor `1`.",
    "schema": {"type": "string", "enum": ["1"], "default": "1"},
}


def _dependants(
    path: str,
    endpoint: Callable[..., Any],
    dependencies: Sequence[params.Depends] | None,
) -> list[Dependant]:
    path_format = compile_path(path)[1]
    return [
        get_dependant(path=path_format, call=endpoint),
        *(
            get_parameterless_sub_dependant(depends=depends, path=path_format)
            for depends in dependencies or []
        ),
    ]


def _calls(dependant: Dependant) -> Iterator[Callable[..., Any]]:
    if dependant.call is not None:
        yield dependant.call
    for dependency in dependant.dependencies:
        yield from _calls(dependency)


def _is_write(methods: set[str] | list[str] | None) -> bool:
    return bool({method.upper() for method in methods or ["GET"]} - SAFE_METHODS)


def _with_csrf_header(openapi_extra: dict[str, Any] | None) -> dict[str, Any]:
    openapi_extra = dict(openapi_extra or {})
    openapi_extra["parameters"] = [
        *openapi_extra.get("parameters", []),
        dict(CSRF_HEADER),
    ]
    return openapi_extra


def _declarations(calls: Sequence[Callable[..., Any]]) -> list[HandledException]:
    return list(
        dict.fromkeys(
            declaration for call in calls for declaration in declared_exceptions(call)
        )
    )


def _has_input(dependant: Dependant) -> bool:
    return bool(
        dependant.path_params
        or dependant.query_params
        or dependant.header_params
        or dependant.cookie_params
        or dependant.body_params
        or any(_has_input(dependency) for dependency in dependant.dependencies)
    )


def _error_responses(
    declarations: Sequence[HandledException],
) -> dict[int | str, dict[str, Any]]:
    by_status: dict[int, list[HandledException]] = {}
    for declaration in declarations:
        by_status.setdefault(declaration.status_code, []).append(declaration)
    return {
        status_code: {
            "model": ErrorResponse,
            "description": " ".join(dict.fromkeys(d.description for d in group)),
            "content": {
                "application/json": {
                    "examples": {
                        d.exception.__name__: {
                            "summary": d.description,
                            "value": {"detail": d.message},
                        }
                        for d in group
                    }
                }
            },
        }
        for status_code, group in by_status.items()
    }


def _responses(
    declarations: Sequence[HandledException],
    dependants: Sequence[Dependant],
    responses: dict[int | str, dict[str, Any]] | None,
) -> dict[int | str, dict[str, Any]]:
    documented = _error_responses(declarations)
    if any(_has_input(dependant) for dependant in dependants):
        documented[422] = {
            "model": ValidationErrorResponse,
            "description": "Entrada inválida.",
        }
    return {**documented, **(responses or {})}


class DocumentedRoute(routing.APIRoute):
    """
    Route that handles and documents the exceptions declared with
    `handles_exception` by its endpoint and its whole dependency tree.
    """

    def __init__(
        self,
        path: str,
        endpoint: Callable[..., Any],
        *,
        methods: set[str] | list[str] | None = None,
        dependencies: Sequence[params.Depends] | None = None,
        responses: dict[int | str, dict[str, Any]] | None = None,
        openapi_extra: dict[str, Any] | None = None,
        response_description: str = FASTAPI_RESPONSE_DESCRIPTION,
        **kwargs: Any,
    ) -> None:
        if response_description == FASTAPI_RESPONSE_DESCRIPTION:
            response_description = RESPONSE_DESCRIPTION

        dependants = _dependants(path, endpoint, dependencies)
        calls = [call for dependant in dependants for call in _calls(dependant)]

        if not _is_write(methods):
            calls = [call for call in calls if call is not require_csrf]

        if require_csrf in calls:
            openapi_extra = _with_csrf_header(openapi_extra)

        declarations = _declarations(calls)
        self._statuses: dict[type[Exception], int] = {
            d.exception: d.status_code for d in declarations
        }

        super().__init__(
            path,
            endpoint,
            methods=methods,
            dependencies=dependencies,
            responses=_responses(declarations, dependants, responses),
            openapi_extra=openapi_extra,
            response_description=response_description,
            **kwargs,
        )

    @override
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()
        statuses = self._statuses
        handled = tuple(statuses)

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except handled as exc:
                # Only the exact declared type; subclasses are undeclared.
                status_code = statuses.get(type(exc))
                if status_code is None:
                    raise
                return JSONResponse({"detail": str(exc)}, status_code=status_code)

        return handle


class APIRouter(routing.APIRouter):
    """`APIRouter` whose routes are `DocumentedRoute`s."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(route_class=DocumentedRoute, **kwargs)
