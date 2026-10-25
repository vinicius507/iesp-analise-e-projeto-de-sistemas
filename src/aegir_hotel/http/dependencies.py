from fastapi import Request

from aegir_hotel.http.errors import handles_exception


class JSONRequiredError(Exception):
    def __init__(self) -> None:
        super().__init__("O corpo deve usar application/json.")


@handles_exception(JSONRequiredError, status_code=415)
class RequireJSON:
    def __init__(self, request: Request) -> None:
        media_type = request.headers.get("content-type", "").split(";", 1)[0].strip()

        if media_type.lower() != "application/json":
            raise JSONRequiredError
