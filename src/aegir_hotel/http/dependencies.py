from fastapi import Request

from aegir_hotel.http.errors import handles_exception


class JSONRequiredError(Exception):
    def __init__(self) -> None:
        super().__init__("O corpo deve usar application/json.")


def media_type(request: Request) -> str:
    """The media type of the body, without its parameters, in lower case."""

    return request.headers.get("content-type", "").split(";", 1)[0].strip().lower()


@handles_exception(JSONRequiredError, status_code=415)
def require_json(request: Request) -> None:
    if media_type(request) != "application/json":
        raise JSONRequiredError
