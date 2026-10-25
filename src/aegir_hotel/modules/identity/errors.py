from aegir_hotel.core.errors import DomainError


class EmailJaCadastrado(DomainError):
    def __init__(self) -> None:
        super().__init__("E-mail já cadastrado.")


class CredenciaisInvalidas(DomainError):
    def __init__(self) -> None:
        super().__init__("E-mail ou senha inválidos.")


class NaoAutenticado(DomainError):
    def __init__(self) -> None:
        super().__init__("Autenticação inválida.")
