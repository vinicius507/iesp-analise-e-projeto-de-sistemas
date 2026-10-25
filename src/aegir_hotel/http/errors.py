from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import cast

from pydantic import BaseModel

_DECLARATIONS = "__handled_exceptions__"


class ErrorResponse(BaseModel):
    detail: str


@dataclass(frozen=True)
class HandledException:
    exception: type[Exception]
    status_code: int
    message: str
    description: str


def handles_exception[T: Callable[..., object]](
    exception: type[Exception],
    *,
    status_code: int,
    description: str | None = None,
) -> Callable[[T], T]:
    """
    Declare that an endpoint or dependency translates `exception` to HTTP.

    The default description is the public message of `exception()`.
    """
    message = str(exception())
    declaration = HandledException(
        exception,
        status_code,
        message,
        description if description is not None else message,
    )

    def decorator(target: T) -> T:
        setattr(target, _DECLARATIONS, (declaration, *declared_exceptions(target)))
        return target

    return decorator


def declared_exceptions(target: object) -> tuple[HandledException, ...]:
    """Declarations made on `target` itself, in source order."""

    namespace: Mapping[str, object] = getattr(target, "__dict__", {})

    return cast(tuple[HandledException, ...], namespace.get(_DECLARATIONS, ()))
