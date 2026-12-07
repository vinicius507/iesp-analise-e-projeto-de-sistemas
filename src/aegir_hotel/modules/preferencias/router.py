from typing import Annotated

from fastapi import Depends

from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.identidade.dependencies import SessaoAtiva, SessaoAtual
from aegir_hotel.modules.identidade.errors import NaoAutenticado
from aegir_hotel.modules.preferencias.domain import Preferencias
from aegir_hotel.modules.preferencias.schemas import AlteracaoPreferencias
from aegir_hotel.modules.preferencias.service import PreferenciasService

PREFERENCIAS_EXAMPLE = {
    "tema": "dark",
    "cursor": "ring",
    "cor_cursor": "sea",
    "efeito_toque": None,
    "cor_toque": None,
    "foco": "frame",
    "cor_foco": "ink",
    "fonte": "easy",
    "tamanho_texto": "large",
    "alto_contraste": True,
    "foco_reforcado": False,
    "rodape": None,
    "formato_fotos": "rounded",
}

TAGS = [
    {
        "name": "Preferências",
        "description": (
            "Preferências de exibição e de acessibilidade que acompanham o usuário "
            "em qualquer aparelho."
        ),
    },
]

router = APIRouter(prefix="/preferencias", tags=[tag["name"] for tag in TAGS])


@router.get(
    "",
    summary="Consultar preferências",
    description=(
        "Devolve as preferências do usuário da sessão. Uma preferência nula nunca "
        "foi escolhida: vale a do aparelho."
    ),
    response_description="Preferências do usuário.",
    responses={
        200: {"content": {"application/json": {"example": PREFERENCIAS_EXAMPLE}}}
    },
)
async def consultar_preferencias(
    sessao: SessaoAtual,
    service: Annotated[PreferenciasService, Depends()],
) -> Preferencias:
    return await service.consultar(sessao.usuario.id)


@router.patch(
    "",
    summary="Alterar preferências",
    description=(
        "Altera só as preferências enviadas; `null` apaga a escolha, que volta a "
        "seguir o aparelho. Cada preferência aceita só os códigos das opções do "
        "site; um código desconhecido responde 422."
    ),
    response_description="Preferências alteradas.",
    responses={
        200: {"content": {"application/json": {"example": PREFERENCIAS_EXAMPLE}}}
    },
    dependencies=[Depends(require_json)],
)
@handles_exception(NaoAutenticado, status_code=401)
async def alterar_preferencias(
    data: AlteracaoPreferencias,
    sessao: SessaoAtiva,
    service: Annotated[PreferenciasService, Depends()],
) -> Preferencias:
    return await service.alterar(sessao.usuario.id, data)
