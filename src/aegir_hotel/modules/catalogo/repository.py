from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import AmenidadesTipo, FotosAcomodacao, TiposAcomodacao
from aegir_hotel.modules.catalogo.domain import (
    Amenidade,
    FotoAcomodacao,
    TipoAcomodacao,
)


class TiposAcomodacaoRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def listar(self) -> list[TipoAcomodacao]:
        # The generated tables have no relationships: one query per table.
        tipos = await self._session.scalars(
            select(TiposAcomodacao).order_by(
                TiposAcomodacao.diaria_catalogo, TiposAcomodacao.nome
            )
        )
        fotos: defaultdict[UUID, list[FotoAcomodacao]] = defaultdict(list)
        for foto in await self._session.scalars(
            select(FotosAcomodacao).order_by(FotosAcomodacao.ordem)
        ):
            fotos[foto.tipo_acomodacao_id].append(
                FotoAcomodacao.model_validate(foto, from_attributes=True)
            )
        amenidades: defaultdict[UUID, list[Amenidade]] = defaultdict(list)
        for amenidade in await self._session.scalars(
            select(AmenidadesTipo).order_by(AmenidadesTipo.nome, AmenidadesTipo.codigo)
        ):
            amenidades[amenidade.tipo_acomodacao_id].append(
                Amenidade.model_validate(amenidade, from_attributes=True)
            )
        return [
            TipoAcomodacao(
                id=tipo.id,
                codigo=tipo.codigo,
                nome=tipo.nome,
                descricao=tipo.descricao,
                capacidade=tipo.capacidade,
                diaria_catalogo=tipo.diaria_catalogo,
                fotos=tuple(fotos[tipo.id]),
                amenidades=tuple(amenidades[tipo.id]),
            )
            for tipo in tipos
        ]
