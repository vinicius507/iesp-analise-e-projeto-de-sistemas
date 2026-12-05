from aegir_hotel.core.errors import DomainError


class ImagemProntaNaoEncontrada(DomainError):
    def __init__(self) -> None:
        super().__init__("Imagem pronta não encontrada.")


class ImagemEnviadaNaoEncontrada(DomainError):
    def __init__(self) -> None:
        super().__init__("Nenhuma imagem enviada.")


class ImagemGrandeDemais(DomainError):
    def __init__(self) -> None:
        super().__init__(
            "A imagem passa do limite: 100 KB na foto de perfil e 300 KB na capa."
        )


class FormatoImagemNaoSuportado(DomainError):
    def __init__(self) -> None:
        super().__init__("A imagem deve ser JPEG, PNG ou WebP.")


class ImagemInvalida(DomainError):
    def __init__(self) -> None:
        super().__init__("Não foi possível ler a imagem.")
