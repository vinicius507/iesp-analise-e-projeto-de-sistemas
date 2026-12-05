from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field

# The codes of the options of the site. A new option needs a migration too.
Tema = Literal["light", "dark"]
Cursor = Literal[
    "system", "circle", "ring", "dot", "ring-dot", "crosshair", "diamond", "trail"
]
Cor = Literal["ink", "moss", "sea"]
EfeitoToque = Literal["none", "wave", "ring", "dot", "spark"]
Foco = Literal["frame", "thick", "glow", "fill"]
Fonte = Literal["classic", "elegant", "modern", "easy"]
TamanhoTexto = Literal["normal", "large", "larger"]
Rodape = Literal["simple", "fragments", "shell"]
FormatoFotos = Literal["rounded", "square", "arch", "fragment"]


class Preferencias(BaseModel):
    """Every preferência is null until chosen: then the device decides."""

    tema: Tema | None = Field(default=None, description="Tema claro ou escuro.")
    cursor: Cursor | None = Field(default=None, description="Forma do cursor.")
    cor_cursor: Cor | None = Field(default=None, description="Cor do cursor.")
    efeito_toque: EfeitoToque | None = Field(
        default=None, description="Efeito desenhado onde a tela é tocada."
    )
    cor_toque: Cor | None = Field(default=None, description="Cor do efeito de toque.")
    foco: Foco | None = Field(
        default=None, description="Moldura do elemento com o foco do teclado."
    )
    cor_foco: Cor | None = Field(default=None, description="Cor da moldura do foco.")
    fonte: Fonte | None = Field(default=None, description="Par de fontes do site.")
    tamanho_texto: TamanhoTexto | None = Field(
        default=None, description="Tamanho do texto."
    )
    alto_contraste: bool | None = Field(
        default=None, description="Textos secundários e bordas mais fortes."
    )
    foco_reforcado: bool | None = Field(
        default=None, description="Moldura do foco mais grossa."
    )
    rodape: Rodape | None = Field(default=None, description="Desenho do rodapé.")
    formato_fotos: FormatoFotos | None = Field(
        default=None, description="Formato das fotos do site."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
