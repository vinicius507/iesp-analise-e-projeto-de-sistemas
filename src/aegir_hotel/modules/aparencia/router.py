from typing import Annotated

from fastapi import Depends, Request
from fastapi.responses import Response

from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.aparencia.domain import TAMANHO_MAXIMO, Aparencia, TipoImagem
from aegir_hotel.modules.aparencia.errors import (
    FormatoImagemNaoSuportado,
    ImagemEnviadaNaoEncontrada,
    ImagemGrandeDemais,
    ImagemInvalida,
    ImagemProntaNaoEncontrada,
)
from aegir_hotel.modules.aparencia.imagens import FORMATOS
from aegir_hotel.modules.aparencia.schemas import AlteracaoAparencia
from aegir_hotel.modules.aparencia.service import AparenciaService
from aegir_hotel.modules.identidade.dependencies import SessaoAtual

APARENCIA_EXAMPLE = {
    "foto_perfil": {"imagem_pronta": "serpent", "enviada_em": None},
    "capa": {"imagem_pronta": None, "enviada_em": "2026-12-04T21:30:00Z"},
    "frase": "De volta a Milos todo verão.",
}

BINARY = {"schema": {"type": "string", "format": "binary"}}

IMAGEM_ENVIADA_BODY = {
    "requestBody": {
        "required": True,
        "content": {media_type: BINARY for media_type in FORMATOS},
    }
}

# Only the session that sent it reads the image, and never as anything but WebP.
IMAGEM_HEADERS = {
    "Cache-Control": "private, no-cache",
    "X-Content-Type-Options": "nosniff",
}

TAGS = [
    {
        "name": "Aparência",
        "description": (
            "Foto de perfil, capa e frase com que o usuário se apresenta no site."
        ),
    },
]

router = APIRouter(prefix="/aparencia", tags=[tag["name"] for tag in TAGS])


class WebPResponse(Response):
    media_type: str | None = "image/webp"


async def receber_imagem(request: Request, tipo: TipoImagem) -> bytes:
    """Read the body as an image of the tipo, refusing it once it passes the limit."""

    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip()
    if media_type.lower() not in FORMATOS:
        raise FormatoImagemNaoSuportado

    limite = TAMANHO_MAXIMO[tipo]
    declarado = request.headers.get("content-length", "")
    if declarado.isdigit() and int(declarado) > limite:
        raise ImagemGrandeDemais

    conteudo = bytearray()
    async for chunk in request.stream():
        conteudo += chunk
        if len(conteudo) > limite:
            raise ImagemGrandeDemais
    return bytes(conteudo)


@router.get(
    "",
    summary="Consultar aparência",
    description=(
        "Devolve a foto de perfil, a capa e a frase do usuário da sessão. Uma "
        "imagem nula usa o padrão do site; uma imagem enviada traz o instante do "
        "envio e é lida na rota da própria imagem."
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
        "Altera só os campos enviados. `foto_perfil` e `capa` recebem o código de "
        "uma imagem pronta, que substitui a imagem enviada do mesmo tipo; `null` "
        "volta ao padrão do site. A frase vazia ou `null` é apagada."
    ),
    response_description="Aparência alterada.",
    responses={200: {"content": {"application/json": {"example": APARENCIA_EXAMPLE}}}},
    dependencies=[Depends(require_json)],
)
@handles_exception(ImagemProntaNaoEncontrada, status_code=404)
async def alterar_aparencia(
    data: AlteracaoAparencia,
    sessao: SessaoAtual,
    service: Annotated[AparenciaService, Depends()],
) -> Aparencia:
    return await service.alterar(sessao.usuario.id, data)


@router.put(
    "/foto-perfil",
    summary="Enviar foto de perfil",
    description=(
        "Recebe a foto de perfil como corpo binário, em JPEG, PNG ou WebP, de até "
        "100 KB. O servidor reduz o lado maior a 320 px e grava de novo em WebP, "
        "sem metadados, substituindo a escolha anterior."
    ),
    response_description="Aparência com a foto de perfil enviada.",
    responses={200: {"content": {"application/json": {"example": APARENCIA_EXAMPLE}}}},
    openapi_extra=IMAGEM_ENVIADA_BODY,
)
@handles_exception(ImagemGrandeDemais, status_code=413)
@handles_exception(FormatoImagemNaoSuportado, status_code=415)
@handles_exception(ImagemInvalida, status_code=422)
async def enviar_foto_perfil(
    request: Request,
    sessao: SessaoAtual,
    service: Annotated[AparenciaService, Depends()],
) -> Aparencia:
    conteudo = await receber_imagem(request, TipoImagem.FOTO_PERFIL)
    return await service.enviar_imagem(
        sessao.usuario.id, TipoImagem.FOTO_PERFIL, conteudo
    )


@router.get(
    "/foto-perfil",
    summary="Ler foto de perfil enviada",
    description="Devolve em WebP a foto de perfil enviada pelo usuário da sessão.",
    response_class=WebPResponse,
    response_description="Foto de perfil em WebP.",
    responses={200: {"content": {"image/webp": BINARY}}},
)
@handles_exception(ImagemEnviadaNaoEncontrada, status_code=404)
async def ler_foto_perfil(
    sessao: SessaoAtual,
    service: Annotated[AparenciaService, Depends()],
) -> WebPResponse:
    conteudo = await service.ler_imagem(sessao.usuario.id, TipoImagem.FOTO_PERFIL)
    return WebPResponse(conteudo, headers=IMAGEM_HEADERS)


@router.put(
    "/capa",
    summary="Enviar capa",
    description=(
        "Recebe a capa como corpo binário, em JPEG, PNG ou WebP, de até 300 KB. O "
        "servidor reduz o lado maior a 960 px e grava de novo em WebP, sem "
        "metadados, substituindo a escolha anterior."
    ),
    response_description="Aparência com a capa enviada.",
    responses={200: {"content": {"application/json": {"example": APARENCIA_EXAMPLE}}}},
    openapi_extra=IMAGEM_ENVIADA_BODY,
)
@handles_exception(ImagemGrandeDemais, status_code=413)
@handles_exception(FormatoImagemNaoSuportado, status_code=415)
@handles_exception(ImagemInvalida, status_code=422)
async def enviar_capa(
    request: Request,
    sessao: SessaoAtual,
    service: Annotated[AparenciaService, Depends()],
) -> Aparencia:
    conteudo = await receber_imagem(request, TipoImagem.CAPA)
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
