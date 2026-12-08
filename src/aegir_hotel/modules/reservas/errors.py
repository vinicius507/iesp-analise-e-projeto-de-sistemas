from collections.abc import Sequence

from aegir_hotel.core.errors import DomainError
from aegir_hotel.modules.reservas.domain import Reserva, format_estadia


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
        super().__init__("Prazo de cancelamento encerrado.")


class ReservasPagasPorVir(DomainError):
    """
    Reservas pagas por vir block the exclusão de conta (ADR 0028). The message
    names the nearest, the first of `reservas`, and says how to unblock.
    """

    def __init__(
        self, reservas: Sequence[Reserva] = (), *, prazo_encerrado: bool = False
    ) -> None:
        if not reservas:
            super().__init__("Há reservas pagas por vir.")
            return

        stay = format_estadia(reservas[0])
        if len(reservas) == 1:
            summary = f"Você tem 1 reserva paga por vir: {stay}."
            instruction = "Cancele-a antes de excluir a conta."
        else:
            summary = (
                f"Você tem {len(reservas)} reservas pagas por vir. "
                f"A mais próxima: {stay}."
            )
            instruction = "Cancele-as antes de excluir a conta."
        if prazo_encerrado:
            instruction = (
                "O prazo de cancelamento dessa reserva já terminou. A exclusão da "
                "conta é possível a partir do dia seguinte ao check-in."
            )
        super().__init__(f"{summary} {instruction}")
