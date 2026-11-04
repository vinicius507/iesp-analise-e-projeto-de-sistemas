class DomainError(Exception):
    """Expected domain failure with a safe public message and no HTTP status."""


class InvalidInput(ValueError):
    """Input validation failure with a public Portuguese message and no input data.

    Subclassing ValueError makes pydantic report it as a value_error carrying the
    exception, which the HTTP validation handler turns into `code` and the message.
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code: str = code
