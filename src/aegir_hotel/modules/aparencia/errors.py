from aegir_hotel.core.errors import DomainError
from aegir_hotel.modules.aparencia.domain import MAX_DECODED_SIDE_PX, SIZE_LIMITS


class ImagemProntaNaoEncontrada(DomainError):
    def __init__(self) -> None:
        super().__init__("Imagem pronta não encontrada.")


class ImagemEnviadaNaoEncontrada(DomainError):
    def __init__(self) -> None:
        super().__init__("Nenhuma imagem enviada.")


class ImagemGrandeDemais(DomainError):
    def __init__(self) -> None:
        super().__init__(f"A imagem em WebP passa do limite: {SIZE_LIMITS}.")


class ImagemComPixelsDemais(DomainError):
    def __init__(self) -> None:
        side = MAX_DECODED_SIDE_PX
        super().__init__(f"A imagem passa do limite de {side} × {side} pixels.")


class ImagemInvalida(DomainError):
    def __init__(self) -> None:
        super().__init__("Não foi possível ler a imagem.")
