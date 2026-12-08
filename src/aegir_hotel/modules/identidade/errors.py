from aegir_hotel.core.errors import DomainError


class EmailJaCadastrado(DomainError):
    def __init__(self) -> None:
        super().__init__("E-mail já cadastrado.")


class CredenciaisInvalidas(DomainError):
    def __init__(self) -> None:
        super().__init__("E-mail ou senha inválidos.")


class TokenRecuperacaoInvalido(DomainError):
    def __init__(self) -> None:
        super().__init__("Token de recuperação inválido ou expirado.")


class NaoAutenticado(DomainError):
    def __init__(self) -> None:
        super().__init__("Autenticação inválida.")


class SenhaAtualIncorreta(DomainError):
    def __init__(self) -> None:
        super().__init__("Senha atual incorreta.")


class TokenConfirmacaoEmailInvalido(DomainError):
    def __init__(self) -> None:
        super().__init__("Token de confirmação de e-mail inválido ou expirado.")
