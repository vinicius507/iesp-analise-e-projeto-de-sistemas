from aegir_hotel.core.errors import DomainError


class TipoAcomodacaoNaoEncontrado(DomainError):
    def __init__(self) -> None:
        super().__init__("Tipo de acomodação não encontrado.")


class CapacidadeExcedida(DomainError):
    def __init__(self) -> None:
        super().__init__(
            "A quantidade de hóspedes excede a capacidade do tipo de acomodação."
        )


class AcomodacaoIndisponivel(DomainError):
    def __init__(self) -> None:
        super().__init__("Nenhuma acomodação livre no período.")


class ReservaNaoEncontrada(DomainError):
    def __init__(self) -> None:
        super().__init__("Reserva não encontrada.")


class ReservaNaoCancelavel(DomainError):
    def __init__(self) -> None:
        super().__init__("A reserva não pode ser cancelada.")


class ReservaNaoPendente(DomainError):
    def __init__(self) -> None:
        super().__init__("A reserva não está pendente.")


class PrazoCancelamentoEncerrado(DomainError):
    def __init__(self) -> None:
        super().__init__("Prazo de cancelamento encerrado. Fale com a recepção.")
