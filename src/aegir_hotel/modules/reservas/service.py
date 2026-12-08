from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from psycopg.errors import ExclusionViolation
from pydantic import SecretStr
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.config import Settings
from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.catalogo.domain import TipoAcomodacao
from aegir_hotel.modules.catalogo.service import CatalogoService
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.pagamentos.domain import PagamentoPix
from aegir_hotel.modules.pagamentos.service import (
    PagamentosService,
    criar_pagamentos_service,
)
from aegir_hotel.modules.reservas.domain import (
    CheckInDisponivel,
    Reserva,
    StatusReserva,
    TipoAcomodacaoReservado,
    check_ins_disponiveis,
    prazo_cancelamento,
    prazo_expiracao,
)
from aegir_hotel.modules.reservas.emails import EmailConfirmacaoReservaService
from aegir_hotel.modules.reservas.errors import (
    AcomodacaoIndisponivel,
    CapacidadeExcedida,
    PrazoCancelamentoEncerrado,
    ReservaNaoCancelavel,
    ReservaNaoEncontrada,
    ReservaNaoPendente,
    ReservasPagasPorVir,
    TipoAcomodacaoNaoEncontrado,
)
from aegir_hotel.modules.reservas.repository import ReservasRepository, StoredReserva
from aegir_hotel.modules.reservas.schemas import (
    ConsultaDisponibilidade,
    Disponibilidade,
    ReservasPage,
    SolicitacaoReserva,
)

PERIODO_CONSTRAINT = "ex_reservas_periodo_acomodacao"

CANCELAVEIS = frozenset({StatusReserva.PENDENTE, StatusReserva.CONFIRMADA})


def is_periodo_conflict(exc: IntegrityError) -> bool:
    """Another reserva for the same acomodação and period was stored meanwhile."""

    return (
        isinstance(exc.orig, ExclusionViolation)
        and exc.orig.diag.constraint_name == PERIODO_CONSTRAINT
    )


def tipo_summary(tipo: TipoAcomodacao) -> TipoAcomodacaoReservado:
    """The summary of the tipo that a reserva exposes (ADR 0022)."""

    return TipoAcomodacaoReservado(
        codigo=tipo.codigo, nome=tipo.nome, foto_url=tipo.foto_url
    )


class ReservasService:
    def __init__(
        self,
        repository: Annotated[ReservasRepository, Depends()],
        catalogo: Annotated[CatalogoService, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        pagamentos: Annotated[PagamentosService, Depends()],
        identidade: Annotated[IdentidadeService, Depends()],
        emails: Annotated[EmailConfirmacaoReservaService, Depends()],
    ) -> None:
        self._repository: ReservasRepository = repository
        self._catalogo: CatalogoService = catalogo
        self._transactions: TransactionService = transactions
        self._pagamentos: PagamentosService = pagamentos
        self._identidade: IdentidadeService = identidade
        self._emails: EmailConfirmacaoReservaService = emails

    async def solicitar(self, cliente_id: UUID, data: SolicitacaoReserva) -> Reserva:
        """Create a pending reserva in a free acomodação of the requested tipo."""

        try:
            async with self._transactions.begin(ator=cliente_id):
                return await self._criar(cliente_id, data)
        except IntegrityError as exc:
            if is_periodo_conflict(exc):
                raise AcomodacaoIndisponivel from exc
            raise

    async def consultar_disponibilidade(
        self, consulta: ConsultaDisponibilidade
    ) -> Disponibilidade:
        """The possible check-ins of the tipo in the period; it reserves nothing."""

        tipo = await self._catalogo.buscar_tipo(consulta.tipo)

        if tipo is None:
            raise TipoAcomodacaoNaoEncontrado

        acomodacao_ids = [
            a.id for a in await self._catalogo.listar_acomodacoes(tipo.id)
        ]
        check_ins: list[CheckInDisponivel] = []
        if acomodacao_ids:
            periodos = await self._repository.listar_periodos_ocupados(
                acomodacao_ids, inicio=consulta.inicio, fim=consulta.fim
            )
            check_ins = check_ins_disponiveis(
                acomodacao_ids, periodos, inicio=consulta.inicio, fim=consulta.fim
            )

        return Disponibilidade(
            tipo=tipo.codigo,
            inicio=consulta.inicio,
            fim=consulta.fim,
            check_ins=check_ins,
        )

    async def listar(
        self, cliente_id: UUID, *, tamanho: int, cursor: UUID | None
    ) -> ReservasPage:
        """A page of the cliente's reservas, newest first, of every status."""

        # One more than the page, to know whether another page follows.
        rows = await self._repository.listar_por_cliente(
            cliente_id, before=cursor, limit=tamanho + 1
        )

        page = rows[:tamanho]
        itens = await self._completar(page)
        proximo_cursor = page[-1].id if len(rows) > tamanho else None
        return ReservasPage(itens=itens, proximo_cursor=proximo_cursor)

    async def proxima(self, cliente_id: UUID) -> Reserva | None:
        """The cliente's next stay, or None when there is none."""

        stored = await self._repository.buscar_proxima(cliente_id)
        if stored is None:
            return None

        [reserva] = await self._completar([stored])
        return reserva

    async def cancelar(self, cliente_id: UUID, reserva_id: UUID) -> Reserva:
        """
        Cancel the cliente's reserva, which frees its period. A pending reserva
        cancels its cobrança and PIX; a confirmed one refunds its cobrança.
        """

        async with self._transactions.begin(ator=cliente_id):
            # The usuário before the reserva, as in the exclusão de conta: the
            # audit event of the cancellation also locks the usuário.
            await self._identidade.exigir_ativo(cliente_id)
            stored = await self._repository.buscar_do_cliente(reserva_id, cliente_id)

            if stored is None:
                raise ReservaNaoEncontrada

            if stored.status not in CANCELAVEIS:
                raise ReservaNaoCancelavel

            prazo = prazo_cancelamento(stored.data_check_in)
            if stored.status == StatusReserva.CONFIRMADA and datetime.now(UTC) > prazo:
                raise PrazoCancelamentoEncerrado

            await cancelar_travada(
                self._repository, self._pagamentos, stored.id, stored.status
            )

            cancelada = stored._replace(status=StatusReserva.CANCELADA)
            [reserva] = await self._completar([cancelada])
            return reserva

    async def encerrar_por_exclusao(self, cliente_id: UUID) -> list[Reserva]:
        """
        Cancel the cliente's pending reservas for the exclusão de conta, in the
        caller's transaction, and return them (ADR 0028).

        A reserva paga por vir, confirmed with check-in from today on, raises
        `ReservasPagasPorVir` before anything is cancelled.
        """

        abertas = await self._repository.travar_para_exclusao(cliente_id)

        pagas = sorted(
            (r for r in abertas if r.status == StatusReserva.CONFIRMADA),
            key=lambda r: (r.data_check_in, r.id),
        )
        if pagas:
            prazo = prazo_cancelamento(pagas[0].data_check_in)
            raise ReservasPagasPorVir(
                await self._completar(pagas),
                prazo_encerrado=datetime.now(UTC) > prazo,
            )

        canceladas: list[StoredReserva] = []
        for reserva in abertas:
            await cancelar_travada(
                self._repository, self._pagamentos, reserva.id, reserva.status
            )
            canceladas.append(reserva._replace(status=StatusReserva.CANCELADA))
        return await self._completar(canceladas)

    async def gerar_pix(self, cliente_id: UUID, reserva_id: UUID) -> PagamentoPix:
        """The PIX that pays the cliente's pending reserva."""

        async with self._transactions.begin(ator=cliente_id):
            # The usuário before the reserva, as in `cancelar` (ADR 0028).
            await self._identidade.exigir_ativo(cliente_id)
            stored = await self._repository.buscar_do_cliente(reserva_id, cliente_id)

            if stored is None:
                raise ReservaNaoEncontrada

            if stored.status != StatusReserva.PENDENTE:
                raise ReservaNaoPendente

            return await self._pagamentos.gerar_pix(stored.id, stored.valor_total)

    async def confirmar_pelo_pagamento(self, token: SecretStr) -> Reserva:
        """
        Confirm the pending reserva paid by the PIX of the token, and send it to
        the cliente by e-mail after the commit.
        """

        async with self._transactions.begin(ator="sistema"):
            reserva_id = await self._pagamentos.buscar_reserva_do_token(token)

            # Lock order: the reserva first, then the cobrança and the PIX.
            stored = await self._repository.buscar_para_atualizar(reserva_id)

            # Every cobrança references an existing reserva (foreign key).
            if stored is None or stored.status != StatusReserva.PENDENTE:
                raise ReservaNaoPendente

            await self._pagamentos.confirmar_pix(token)

            confirmada = stored._replace(status=StatusReserva.CONFIRMADA)
            await self._repository.alterar_status(confirmada.id, confirmada.status)

            [reserva] = await self._completar([confirmada])

        # After the commit: the e-mail does not undo the confirmação (ADR 0019).
        cliente = await self._identidade.buscar_usuario(confirmada.cliente_id)
        if cliente is not None:
            self._emails.enviar(cliente, reserva)
        return reserva

    async def expirar_pendentes(self, agora: datetime | None = None) -> int:
        """Cancel pending reservas whose prazo de expiração ended."""

        return await expirar_reservas_pendentes(
            self._repository, self._pagamentos, self._transactions, agora
        )

    async def _completar(self, rows: list[StoredReserva]) -> list[Reserva]:
        """Complete stored reservas with the tipo of their acomodação."""

        # Every reserva references an existing acomodação (foreign key).
        tipos = await self._catalogo.buscar_tipos_das_acomodacoes(
            [row.acomodacao_id for row in rows]
        )

        return [
            Reserva.model_validate(
                row._asdict()
                | {"tipo_acomodacao": tipo_summary(tipos[row.acomodacao_id])}
            )
            for row in rows
        ]

    async def _criar(self, cliente_id: UUID, data: SolicitacaoReserva) -> Reserva:
        # An exclusão de conta waits for this reserva, and then cancels it.
        await self._identidade.exigir_ativo(cliente_id)
        tipo = await self._catalogo.buscar_tipo(data.codigo)

        if tipo is None:
            raise TipoAcomodacaoNaoEncontrado

        if data.quantidade_hospedes > tipo.capacidade:
            raise CapacidadeExcedida

        acomodacoes = await self._catalogo.listar_acomodacoes(tipo.id)
        ocupadas = await self._repository.listar_acomodacoes_ocupadas(
            [acomodacao.id for acomodacao in acomodacoes],
            data_check_in=data.data_check_in,
            data_check_out=data.data_check_out,
        )
        livre = next((a for a in acomodacoes if a.id not in ocupadas), None)

        if livre is None:
            raise AcomodacaoIndisponivel
        return await self._repository.criar(
            cliente_id=cliente_id,
            acomodacao_id=livre.id,
            tipo_acomodacao=tipo_summary(tipo),
            data_check_in=data.data_check_in,
            data_check_out=data.data_check_out,
            quantidade_hospedes=data.quantidade_hospedes,
            diaria_contratada=tipo.diaria_catalogo,
        )


async def cancelar_travada(
    repository: ReservasRepository,
    pagamentos: PagamentosService,
    reserva_id: UUID,
    status: StatusReserva,
) -> None:
    """
    Cancel a reserva that the caller's transaction has locked, which frees its
    period. A pending reserva cancels its cobrança and PIX; a confirmed one
    refunds its cobrança.
    """

    if status == StatusReserva.PENDENTE:
        await pagamentos.cancelar_da_reserva(reserva_id)
    elif status == StatusReserva.CONFIRMADA:
        await pagamentos.reembolsar_da_reserva(reserva_id)

    await repository.alterar_status(reserva_id, StatusReserva.CANCELADA)


async def expirar_reservas_pendentes(
    repository: ReservasRepository,
    pagamentos: PagamentosService,
    transactions: TransactionService,
    agora: datetime | None = None,
) -> int:
    """
    Cancel pending reservas whose prazo de expiração ended, cancelling their
    awaiting cobrança and pending PIX in the same transaction.
    """

    instante = datetime.now(UTC) if agora is None else agora.astimezone(UTC)
    async with transactions.begin(ator="sistema"):
        candidatas = await repository.listar_pendentes_para_expirar(
            instante - timedelta(minutes=30)
        )
        vencidas = [
            reserva
            for reserva in candidatas
            if prazo_expiracao(reserva.criado_em, reserva.data_check_in) <= instante
        ]
        for reserva in vencidas:
            await cancelar_travada(
                repository, pagamentos, reserva.id, StatusReserva.PENDENTE
            )
    return len(vencidas)


async def executar_expiracao(
    session: AsyncSession,
    settings: Settings,
    agora: datetime | None = None,
) -> int:
    """Run one expiration cycle outside FastAPI dependency injection."""

    return await expirar_reservas_pendentes(
        ReservasRepository(session),
        criar_pagamentos_service(session, settings),
        TransactionService(session),
        agora,
    )
