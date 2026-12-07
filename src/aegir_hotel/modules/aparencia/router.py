from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.responses import Response

from aegir_hotel.http.dependencies import media_type, require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.aparencia.domain import (
    MAX_SIDE_PX,
    MAX_SIZE_BYTES,
    SIZE_LIMITS,
    Aparencia,
    TipoImagem,
)
from aegir_hotel.modules.aparencia.errors import (
    ImagemComPixelsDemais,
    ImagemEnviadaNaoEncontrada,
    ImagemGrandeDemais,
    ImagemInvalida,
    ImagemProntaNaoEncontrada,
)
from aegir_hotel.modules.aparencia.imagens import FORMATS
from aegir_hotel.modules.aparencia.schemas import AlteracaoAparencia
from aegir_hotel.modules.aparencia.service import AparenciaService
from aegir_hotel.modules.identidade.dependencies import SessaoAtiva, SessaoAtual
from aegir_hotel.modules.identidade.errors import NaoAutenticado


class UnsupportedImageTypeError(Exception):
    def __init__(self) -> None:
        super().__init__("A imagem deve ser JPEG, PNG ou WebP.")


class ImageTooLargeError(Exception):
    def __init__(self) -> None:
        super().__init__(f"A imagem passa do limite: {SIZE_LIMITS}.")


APARENCIA_EXAMPLE = {
    "avatar": {"codigo": "serpent"},
    "capa": {"enviada_em": "2026-12-04T21:30:00Z"},
    "frase": "De volta a Milos todo verão.",
}

BINARY = {"schema": {"type": "string", "format": "binary"}}

IMAGEM_ENVIADA_BODY = {
    "requestBody": {
        "required": True,
        "content": {content_type: BINARY for content_type in FORMATS},
    }
}

# Only the session that sent it reads the image, and never as anything but WebP.
IMAGEM_HEADERS = {
    "Cache-Control": "private, no-cache",
    "X-Content-Type-Options": "nosniff",
}

# The failures of an upload, in the order the docs list them.
UPLOAD_ERRORS: tuple[tuple[type[Exception], int], ...] = (
    (ImageTooLargeError, 413),
    (ImagemGrandeDemais, 413),
    (UnsupportedImageTypeError, 415),
    (ImagemInvalida, 422),
    (ImagemComPixelsDemais, 422),
)

TAGS = [
    {
        "name": "Aparência",
        "description": "Avatar, capa e frase que o usuário escolhe para a própria conta.",
    },
]

router = APIRouter(prefix="/aparencia", tags=[tag["name"] for tag in TAGS])


class WebPResponse(Response):
    media_type: str | None = "image/webp"


def handles_image_upload[T: Callable[..., object]](endpoint: T) -> T:
    """Declare the failures of an upload once for both upload routes."""

    for exception, status_code in reversed(UPLOAD_ERRORS):
        endpoint = handles_exception(exception, status_code=status_code)(endpoint)
    return endpoint


def upload_description(tipo: TipoImagem, name: str) -> str:
    return (
        f"Recebe {name} como corpo binário, em JPEG, PNG ou WebP, de até "
        f"{MAX_SIZE_BYTES[tipo] // 1024} KB. O servidor reduz o lado maior a "
        f"{MAX_SIDE_PX[tipo]} px e regrava a imagem em WebP, sem metadados. A "
        "imagem nova substitui a escolha anterior."
    )


async def read_image_body(request: Request, tipo: TipoImagem) -> bytes:
    """Read the body as an image of the tipo, refusing it once it passes the limit."""

    if media_type(request) not in FORMATS:
        raise UnsupportedImageTypeError

    limit = MAX_SIZE_BYTES[tipo]
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        raise ImageTooLargeError

    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise ImageTooLargeError
    return bytes(body)


@router.get(
    "",
    summary="Consultar aparência",
    description=(
        "Devolve o avatar, a capa e a frase do usuário da sessão. Uma imagem nula "
        "usa o padrão do site. Uma imagem pronta traz o código. Uma imagem enviada "
        "traz o instante do envio e é lida na rota da própria imagem."
    ),
    response_description="Aparência do usuário.",
    responses={200: {"content": {"application/json": {"example": APARENCIA_EXAMPLE}}}},
)
async def consultar_aparencia(
    sessao: SessaoAtual,
    service: Annotated[AparenciaService, Depends()],
) -> Aparencia:
    return await service.consultar(sessao.usuario.id)


@router.patch(
    "",
    summary="Alterar aparência",
    description=(
        "Altera só os campos enviados. `avatar` e `capa` recebem o código de uma "
        "imagem pronta, que substitui a imagem enviada do mesmo tipo; `null` volta "
        "ao padrão do site. A frase vazia ou `null` é apagada."
    ),
    response_description="Aparência alterada.",
    responses={200: {"content": {"application/json": {"example": APARENCIA_EXAMPLE}}}},
    dependencies=[Depends(require_json)],
)
@handles_exception(ImagemProntaNaoEncontrada, status_code=404)
@handles_exception(NaoAutenticado, status_code=401)
async def alterar_aparencia(
    data: AlteracaoAparencia,
    sessao: SessaoAtiva,
    service: Annotated[AparenciaService, Depends()],
) -> Aparencia:
    return await service.alterar(sessao.usuario.id, data)


@router.put(
    "/avatar",
    summary="Enviar avatar",
    description=upload_description(TipoImagem.AVATAR, "o avatar"),
    response_description="Aparência com o avatar enviado.",
    responses={200: {"content": {"application/json": {"example": APARENCIA_EXAMPLE}}}},
    openapi_extra=IMAGEM_ENVIADA_BODY,
)
@handles_image_upload
@handles_exception(NaoAutenticado, status_code=401)
async def enviar_avatar(
    request: Request,
    sessao: SessaoAtiva,
    service: Annotated[AparenciaService, Depends()],
) -> Aparencia:
    conteudo = await read_image_body(request, TipoImagem.AVATAR)
    return await service.enviar_imagem(sessao.usuario.id, TipoImagem.AVATAR, conteudo)


@router.get(
    "/avatar",
    summary="Ler avatar enviado",
    description="Devolve em WebP o avatar enviado pelo usuário da sessão.",
    response_class=WebPResponse,
    response_description="Avatar em WebP.",
    responses={200: {"content": {"image/webp": BINARY}}},
)
@handles_exception(ImagemEnviadaNaoEncontrada, status_code=404)
async def ler_avatar(
    sessao: SessaoAtual,
    service: Annotated[AparenciaService, Depends()],
) -> WebPResponse:
    conteudo = await service.ler_imagem(sessao.usuario.id, TipoImagem.AVATAR)
    return WebPResponse(conteudo, headers=IMAGEM_HEADERS)


@router.put(
    "/capa",
    summary="Enviar capa",
    description=upload_description(TipoImagem.CAPA, "a capa"),
    response_description="Aparência com a capa enviada.",
    responses={200: {"content": {"application/json": {"example": APARENCIA_EXAMPLE}}}},
    openapi_extra=IMAGEM_ENVIADA_BODY,
)
@handles_image_upload
@handles_exception(NaoAutenticado, status_code=401)
async def enviar_capa(
    request: Request,
    sessao: SessaoAtiva,
    service: Annotated[AparenciaService, Depends()],
) -> Aparencia:
    conteudo = await read_image_body(request, TipoImagem.CAPA)
    return await service.enviar_imagem(sessao.usuario.id, TipoImagem.CAPA, conteudo)


@router.get(
    "/capa",
    summary="Ler capa enviada",
    description="Devolve em WebP a capa enviada pelo usuário da sessão.",
    response_class=WebPResponse,
    response_description="Capa em WebP.",
    responses={200: {"content": {"image/webp": BINARY}}},
)
@handles_exception(ImagemEnviadaNaoEncontrada, status_code=404)
async def ler_capa(
    sessao: SessaoAtual,
    service: Annotated[AparenciaService, Depends()],
) -> WebPResponse:
    conteudo = await service.ler_imagem(sessao.usuario.id, TipoImagem.CAPA)
    return WebPResponse(conteudo, headers=IMAGEM_HEADERS)
