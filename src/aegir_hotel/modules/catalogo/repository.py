from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    ColumnExpressionArgument,
    Label,
    Select,
    collate,
    func,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import Acomodacoes, AmenidadesTipo, TiposAcomodacao
from aegir_hotel.modules.catalogo.domain import Acomodacao, TipoAcomodacao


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


def select_tipos() -> Select[UUID, str, str, str, int, Decimal, str, object]:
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
    return select(
        TiposAcomodacao.id,
        TiposAcomodacao.nome,
        TiposAcomodacao.codigo,
        TiposAcomodacao.descricao,
        TiposAcomodacao.capacidade,
        TiposAcomodacao.diaria_catalogo,
        TiposAcomodacao.foto_url,
        amenidades,
    )


class TiposAcomodacaoRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def listar(self) -> list[TipoAcomodacao]:
        stmt = select_tipos().order_by(
            TiposAcomodacao.diaria_catalogo, TiposAcomodacao.nome
        )
        rows = await self._session.execute(stmt)
        return [TipoAcomodacao.model_validate(row) for row in rows.mappings()]

    async def buscar_por_codigo(self, codigo: str) -> TipoAcomodacao | None:
        stmt = select_tipos().where(TiposAcomodacao.codigo == codigo)
        row = (await self._session.execute(stmt)).mappings().one_or_none()
        return TipoAcomodacao.model_validate(row) if row is not None else None

    async def buscar_por_acomodacoes(
        self, acomodacao_ids: Sequence[UUID]
    ) -> dict[UUID, TipoAcomodacao]:
        """The tipo of each acomodação, by acomodação id."""

        stmt = (
            select_tipos()
            .add_columns(Acomodacoes.id.label("acomodacao_id"))
            .join(Acomodacoes, Acomodacoes.tipo_acomodacao_id == TiposAcomodacao.id)
            .where(Acomodacoes.id.in_(acomodacao_ids))
        )
        rows = (await self._session.execute(stmt)).mappings()
        return {
            row["acomodacao_id"]: TipoAcomodacao.model_validate(row) for row in rows
        }


class AcomodacoesRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def listar_por_tipo(self, tipo_acomodacao_id: UUID) -> list[Acomodacao]:
        # Byte order, so that the order does not depend on the database collation.
        stmt = (
            select(Acomodacoes)
            .where(Acomodacoes.tipo_acomodacao_id == tipo_acomodacao_id)
            .order_by(collate(Acomodacoes.numero, "C"))
        )
        acomodacoes = await self._session.scalars(stmt)
        return [
            Acomodacao.model_validate(acomodacao, from_attributes=True)
            for acomodacao in acomodacoes
        ]
