from collections.abc import Sequence
from typing import Annotated
from uuid import UUID

from fastapi import Depends

from aegir_hotel.modules.catalogo.domain import Acomodacao, TipoAcomodacao
from aegir_hotel.modules.catalogo.repository import (
    AcomodacoesRepository,
    TiposAcomodacaoRepository,
)


class CatalogoService:
    """
    Public read contract of the catálogo for other modules (ADR 0022).

    Reads only: the caller's transaction, if any, covers the queries.
    """

    def __init__(
        self,
        tipos: Annotated[TiposAcomodacaoRepository, Depends()],
        acomodacoes: Annotated[AcomodacoesRepository, Depends()],
    ) -> None:
        self._tipos: TiposAcomodacaoRepository = tipos
        self._acomodacoes: AcomodacoesRepository = acomodacoes

    async def buscar_tipo(self, codigo: str) -> TipoAcomodacao | None:
        return await self._tipos.buscar_por_codigo(codigo)

    async def listar_acomodacoes(self, tipo_acomodacao_id: UUID) -> list[Acomodacao]:
        """Acomodações of the tipo, by número in byte order."""

        return await self._acomodacoes.listar_por_tipo(tipo_acomodacao_id)

    async def buscar_tipos_das_acomodacoes(
        self, acomodacao_ids: Sequence[UUID]
    ) -> dict[UUID, TipoAcomodacao]:
        """The tipo of each acomodação, by acomodação id; unknown ids are left out."""

        return await self._tipos.buscar_por_acomodacoes(acomodacao_ids)
