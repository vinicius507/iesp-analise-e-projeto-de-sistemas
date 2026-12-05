from aegir_hotel.core.errors import DomainError


class PagamentoPixNaoEncontrado(DomainError):
    def __init__(self) -> None:
        super().__init__("Pagamento PIX não encontrado.")


class PagamentoPixNaoPendente(DomainError):
    def __init__(self) -> None:
        super().__init__("A reserva não está pendente.")


class PagamentoPixExpirado(DomainError):
    def __init__(self) -> None:
        super().__init__("O pagamento PIX expirou. Gere um novo QR code.")
