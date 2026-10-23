from fastapi import HTTPException, Request


class RequireJSON:
    def __init__(self, request: Request) -> None:
        media_type = request.headers.get("content-type", "").split(";", 1)[0].strip()

        if media_type.lower() != "application/json":
            raise HTTPException(415, "O corpo deve usar application/json.")
