"""Recorte da API PyJWT 2.x usado pelo projeto com chaves simétricas."""

from collections.abc import Sequence
from datetime import datetime
from typing import TypedDict

from jwt.exceptions import InvalidTokenError as InvalidTokenError

class Options(TypedDict, total=False):
    require: list[str]
    verify_signature: bool

def encode(
    payload: dict[str, str | int | datetime],
    key: str | bytes,
    algorithm: str = ...,
) -> str: ...
def decode(
    jwt: str | bytes,
    key: str | bytes = ...,
    algorithms: Sequence[str] | None = ...,
    *,
    options: Options | None = ...,
    audience: str | None = ...,
    issuer: str | None = ...,
) -> dict[str, object]: ...
