from uuid import UUID

from sqlalchemy import ColumnExpressionArgument, Label, func, select, text
from sqlalchemy.dialects.postgresql import JSONB, aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import AmenidadesTipo, FotosAcomodacao, TiposAcomodacao
from aegir_hotel.modules.catalogo.domain import TipoAcomodacao


def json_array(
    name: str,
    *,
    tipo_acomodacao_id: InstrumentedAttribute[UUID],
    fields: dict[str, ColumnExpressionArgument[object]],
    order_by: tuple[ColumnExpressionArgument[object], ...],
) -> Label[object]:
    """Aggregate the children of each tipo into an ordered JSON array, `[]` if none."""

    item = func.jsonb_build_object(
        *(arg for key, column in fields.items() for arg in (key, column))
    )
    aggregated = func.jsonb_agg(aggregate_order_by(item, *order_by), type_=JSONB)
    return (
        select(func.coalesce(aggregated, text("'[]'::jsonb")))
        .where(tipo_acomodacao_id == TiposAcomodacao.id)
        .scalar_subquery()
        .label(name)
    )


class TiposAcomodacaoRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def listar(self) -> list[TipoAcomodacao]:
        fotos = json_array(
            "fotos",
            tipo_acomodacao_id=FotosAcomodacao.tipo_acomodacao_id,
            fields={"url": FotosAcomodacao.url, "ordem": FotosAcomodacao.ordem},
            order_by=(FotosAcomodacao.ordem,),
        )
        amenidades = json_array(
            "amenidades",
            tipo_acomodacao_id=AmenidadesTipo.tipo_acomodacao_id,
            fields={
                "nome": AmenidadesTipo.nome,
                "codigo": AmenidadesTipo.codigo,
                "descricao": AmenidadesTipo.descricao,
            },
            order_by=(AmenidadesTipo.nome, AmenidadesTipo.codigo),
        )
        stmt = select(
            TiposAcomodacao.id,
            TiposAcomodacao.nome,
            TiposAcomodacao.codigo,
            TiposAcomodacao.descricao,
            TiposAcomodacao.capacidade,
            TiposAcomodacao.diaria_catalogo,
            fotos,
            amenidades,
        ).order_by(TiposAcomodacao.diaria_catalogo, TiposAcomodacao.nome)
        rows = await self._session.execute(stmt)
        return [TipoAcomodacao.model_validate(row) for row in rows.mappings()]
