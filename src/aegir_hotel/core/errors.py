class DomainError(Exception):
    """Expected domain failure with a safe public message and no HTTP status."""


class InvalidInput(ValueError):
    """Input validation failure with a public Portuguese message and no input data."""

    def __init__(self, type: str, message: str) -> None:
        super().__init__(message)
        self.type: str = type
