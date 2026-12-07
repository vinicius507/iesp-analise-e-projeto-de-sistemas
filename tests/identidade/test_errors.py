from aegir_hotel.core.errors import DomainError
from aegir_hotel.modules.identidade.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutenticado,
    SenhaAtualIncorreta,
)


def test_identidade_errors_have_public_message_without_personal_data():
    for error, message in (
        (CredenciaisInvalidas(), "E-mail ou senha inválidos."),
        (EmailJaCadastrado(), "E-mail já cadastrado."),
        (NaoAutenticado(), "Autenticação inválida."),
        (SenhaAtualIncorreta(), "Senha atual incorreta."),
    ):
        assert isinstance(error, DomainError)
        assert str(error) == message
