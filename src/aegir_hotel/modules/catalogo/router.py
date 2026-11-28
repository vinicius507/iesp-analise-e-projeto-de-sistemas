from typing import Annotated

from fastapi import Depends

from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.catalogo.domain import TipoAcomodacao
from aegir_hotel.modules.catalogo.repository import TiposAcomodacaoRepository

TIPO_ACOMODACAO_EXAMPLE = {
    "id": "0199a3c4-5e6f-7a8b-9c0d-1e2f3a4b5c6d",
    "codigo": "duna",
    "nome": "Suíte Duna",
    "descricao": "Suíte de casal com varanda voltada para as dunas.",
    "capacidade": 2,
    "diaria_catalogo": "1280.00",
    "fotos": [{"url": "/photos/suite-dune.webp", "ordem": 0}],
    "amenidades": [
        {
            "codigo": "ar-condicionado",
            "nome": "Ar-condicionado",
            "descricao": "Ar-condicionado com controle individual.",
        }
    ],
}

TAGS = [
    {
        "name": "Catálogo",
        "description": "Tipos de acomodação oferecidos pelo hotel, sem sessão.",
    },
]

router = APIRouter(prefix="/catalogo", tags=[tag["name"] for tag in TAGS])


@router.get(
    "/tipos-acomodacao",
    summary="Listar tipos de acomodação",
    description=(
        "Lista o catálogo: todos os tipos de acomodação, com descrição, "
        "capacidade, diária de catálogo, fotos e amenidades. Não exige sessão. "
        "Os tipos vêm por diária de catálogo e depois por nome; as fotos, por "
        "ordem; e as amenidades, por nome e depois por código. A diária de "
        "catálogo é uma string decimal com 2 casas."
    ),
    response_description="Tipos de acomodação do catálogo.",
    responses={
        200: {"content": {"application/json": {"example": [TIPO_ACOMODACAO_EXAMPLE]}}}
    },
)
async def listar_tipos_acomodacao(
    repository: Annotated[TiposAcomodacaoRepository, Depends()],
) -> list[TipoAcomodacao]:
    return await repository.listar()
