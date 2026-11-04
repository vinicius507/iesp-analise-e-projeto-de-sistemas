class DatabaseUnavailableError(Exception):
    """Persistence availability could not be verified."""

    def __init__(self) -> None:
        super().__init__("Não foi possível acessar o banco de dados.")
