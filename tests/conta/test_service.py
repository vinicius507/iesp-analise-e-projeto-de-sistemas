import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi import BackgroundTasks
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from aegir_hotel.core.database import create_engine
from aegir_hotel.core.emails import EmailService
from aegir_hotel.core.errors import DomainError
from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.aparencia.repository import AparenciasRepository
from aegir_hotel.modules.aparencia.service import AparenciaService
from aegir_hotel.modules.catalogo.repository import (
    AcomodacoesRepository,
    TiposAcomodacaoRepository,
)
from aegir_hotel.modules.catalogo.service import CatalogoService
from aegir_hotel.modules.conta.emails import EmailExclusaoContaService
from aegir_hotel.modules.conta.schemas import ExclusaoConta
from aegir_hotel.modules.conta.service import ContaService
from aegir_hotel.modules.identidade.errors import NaoAutenticado
from aegir_hotel.modules.identidade.repository import (
    AlteracoesEmailRepository,
    RecuperacoesSenhaRepository,
    UsuariosRepository,
)
from aegir_hotel.modules.identidade.senhas import SenhaService
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.identidade.tokens import TokensService
from aegir_hotel.modules.pagamentos.service import criar_pagamentos_service
from aegir_hotel.modules.preferencias.repository import PreferenciasRepository
from aegir_hotel.modules.preferencias.service import PreferenciasService
from aegir_hotel.modules.reservas.emails import EmailConfirmacaoReservaService
from aegir_hotel.modules.reservas.errors import ReservaNaoPendente, ReservasPagasPorVir
from aegir_hotel.modules.reservas.repository import ReservasRepository
from aegir_hotel.modules.reservas.schemas import SolicitacaoReserva
from aegir_hotel.modules.reservas.service import ReservasService, executar_expiracao

SENHA = "Senha-de-teste1"
LOCK_WAIT_SECONDS = 5
WAITING_ON_LOCK = (
    "SELECT count(*) FROM pg_stat_activity"
    " WHERE datname = current_database() AND wait_event_type = 'Lock'"
)


class Pause:
    """Hold a flow right after one repository call, inside its transaction."""

    def __init__(self, repository: object, method: str) -> None:
        self.reached: asyncio.Event = asyncio.Event()
        self.release: asyncio.Event = asyncio.Event()
        original = getattr(repository, method)

        async def paused(*args, **kwargs):
            result = await original(*args, **kwargs)
            self.reached.set()
            await self.release.wait()
            return result

        setattr(repository, method, paused)


class Flows:
    """Services of one flow, built by hand on their own session."""

    def __init__(self, session: AsyncSession, settings) -> None:
        self.usuarios: UsuariosRepository = UsuariosRepository(session)
        self.reservas_repository: ReservasRepository = ReservasRepository(session)
        transactions = TransactionService(session)
        emails = EmailService(settings, BackgroundTasks())
        self.identidade: IdentidadeService = IdentidadeService(
            repository=self.usuarios,
            transactions=transactions,
            senhas=SenhaService(),
            tokens=TokensService(settings),
            recuperacoes=RecuperacoesSenhaRepository(session),
            alteracoes=AlteracoesEmailRepository(session),
        )
        self.reservas: ReservasService = ReservasService(
            repository=self.reservas_repository,
            catalogo=CatalogoService(
                TiposAcomodacaoRepository(session), AcomodacoesRepository(session)
            ),
            transactions=transactions,
            pagamentos=criar_pagamentos_service(session, settings),
            identidade=self.identidade,
            emails=EmailConfirmacaoReservaService(emails),
        )
        self.conta: ContaService = ContaService(
            identidade=self.identidade,
            reservas=self.reservas,
            aparencia=AparenciaService(
                AparenciasRepository(session), transactions, self.identidade
            ),
            preferencias=PreferenciasService(
                PreferenciasRepository(session), transactions, self.identidade
            ),
            transactions=transactions,
            emails=EmailExclusaoContaService(emails),
        )


async def wait_for_lock(engine: AsyncEngine, task: asyncio.Task) -> None:
    """Poll from a third connection until a flow waits on a lock."""

    deadline = asyncio.get_running_loop().time() + LOCK_WAIT_SECONDS
    while not task.done():
        # A new connection per poll: a transaction keeps its first snapshot of
        # pg_stat_activity.
        async with engine.connect() as connection:
            if await connection.scalar(text(WAITING_ON_LOCK)):
                return
        assert asyncio.get_running_loop().time() < deadline, "No flow waited on a lock."
    raise AssertionError("The flow ended without waiting on a lock.")


async def run_concurrently(
    settings,
    paused: Callable[[Flows], Pause],
    first: Callable[[Flows], Awaitable[object]],
    second: Callable[[Flows], Awaitable[object]],
) -> list[object]:
    """
    Run `first` until its pause, start `second` until it waits on a lock, then
    release `first`. Return both results, exceptions included.
    """

    engine = create_engine(settings)
    try:
        async with (
            AsyncSession(engine, expire_on_commit=False) as first_session,
            AsyncSession(engine, expire_on_commit=False) as second_session,
        ):
            first_flows = Flows(first_session, settings)
            pause = paused(first_flows)
            tasks = [asyncio.create_task(first(first_flows))]
            try:
                await asyncio.wait_for(pause.reached.wait(), LOCK_WAIT_SECONDS)
                tasks.append(
                    asyncio.create_task(second(Flows(second_session, settings)))
                )
                await wait_for_lock(engine, tasks[1])
            finally:
                pause.release.set()
                results = await asyncio.gather(*tasks, return_exceptions=True)
    finally:
        await engine.dispose()
    return results


def failures(results: list[object]) -> list[BaseException]:
    """Return the exceptions; a database error, such as a deadlock, fails the test."""

    errors = [result for result in results if isinstance(result, BaseException)]
    unexpected = [error for error in errors if not isinstance(error, DomainError)]
    assert not unexpected, f"A flow answered 500: {unexpected!r}"
    return errors


def excluir(usuario_id):
    data = ExclusaoConta(senha_atual=SecretStr(SENHA))
    return lambda flows: flows.conta.excluir(usuario_id, data)


def solicitar(usuario_id, hoje):
    check_in = hoje + timedelta(days=10)
    data = SolicitacaoReserva.model_validate(
        {
            "codigo": "tipo-teste",
            "data_check_in": check_in.isoformat(),
            "data_check_out": (check_in + timedelta(days=2)).isoformat(),
            "quantidade_hospedes": 2,
        }
    )
    return lambda flows: flows.reservas.solicitar(usuario_id, data)


def confirmar(token):
    return lambda flows: flows.reservas.confirmar_pelo_pagamento(SecretStr(token))


@pytest.fixture
def usuario_id(cliente):
    return UUID(cliente["id"])


async def test_reserva_solicitada_during_the_exclusao_is_refused(
    client, usuario_id, create_tipo, hoje, settings, read_sql
):
    create_tipo()

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.usuarios, "travar_para_exclusao"),
        excluir(usuario_id),
        solicitar(usuario_id, hoje),
    )

    [error] = failures(results)
    assert isinstance(results[1], NaoAutenticado)
    assert error is results[1]
    assert read_sql("SELECT count(*) FROM reservas") == [(0,)]


async def test_reserva_solicitada_before_the_exclusao_is_cancelled_by_it(
    client, usuario_id, create_tipo, hoje, settings, read_sql
):
    create_tipo()

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.usuarios, "travar_contra_exclusao"),
        solicitar(usuario_id, hoje),
        excluir(usuario_id),
    )

    assert failures(results) == []
    assert read_sql("SELECT status::text FROM reservas") == [("CANCELADA",)]


async def test_confirmacao_before_the_exclusao_blocks_it(
    client, usuario_id, create_tipo, reservar, gerar_pix, settings, status_reserva
):
    create_tipo()
    reserva = reservar()
    token = gerar_pix(reserva["id"])

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.reservas_repository, "buscar_para_atualizar"),
        confirmar(token),
        excluir(usuario_id),
    )

    [error] = failures(results)
    assert isinstance(results[1], ReservasPagasPorVir)
    assert error is results[1]
    assert status_reserva(reserva["id"]) == "CONFIRMADA"


async def test_exclusao_before_the_confirmacao_refuses_the_payment(
    client, usuario_id, create_tipo, reservar, gerar_pix, settings, status_reserva
):
    create_tipo()
    reserva = reservar()
    token = gerar_pix(reserva["id"])

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.reservas_repository, "travar_para_exclusao"),
        excluir(usuario_id),
        confirmar(token),
    )

    [error] = failures(results)
    assert isinstance(results[1], ReservaNaoPendente)
    assert error is results[1]
    assert status_reserva(reserva["id"]) == "CANCELADA"


async def test_cancelamento_and_exclusao_both_succeed(
    client, usuario_id, create_tipo, reservar, settings, eventos_auditoria
):
    create_tipo()
    reserva = reservar()

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.reservas_repository, "buscar_do_cliente"),
        lambda flows: flows.reservas.cancelar(usuario_id, UUID(reserva["id"])),
        excluir(usuario_id),
    )

    assert failures(results) == []
    assert eventos_auditoria(reserva["id"]) == [
        ("CRIADA", usuario_id),
        ("CANCELADA", usuario_id),
    ]


async def test_pix_gerado_during_the_exclusao_is_refused(
    client, usuario_id, create_tipo, reservar, settings, read_sql, status_reserva
):
    create_tipo()
    reserva = reservar()

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.usuarios, "travar_para_exclusao"),
        excluir(usuario_id),
        lambda flows: flows.reservas.gerar_pix(usuario_id, UUID(reserva["id"])),
    )

    [error] = failures(results)
    assert isinstance(results[1], NaoAutenticado)
    assert error is results[1]
    assert status_reserva(reserva["id"]) == "CANCELADA"
    assert read_sql("SELECT count(*) FROM pagamentos_pix") == [(0,)]


async def test_expiracao_during_the_exclusao_skips_its_reservas(
    client, usuario_id, create_tipo, reservar, database, settings, eventos_auditoria
):
    create_tipo()
    reserva = reservar()
    database.execute(
        text("UPDATE reservas SET criado_em = :criado_em WHERE id = :id"),
        {"criado_em": datetime.now(UTC) - timedelta(hours=73), "id": reserva["id"]},
    )
    database.commit()

    engine = create_engine(settings)
    try:
        async with (
            AsyncSession(engine, expire_on_commit=False) as exclusao_session,
            AsyncSession(engine, expire_on_commit=False) as expiracao_session,
        ):
            flows = Flows(exclusao_session, settings)
            pause = Pause(flows.reservas_repository, "travar_para_exclusao")
            task = asyncio.create_task(excluir(usuario_id)(flows))
            try:
                await asyncio.wait_for(pause.reached.wait(), LOCK_WAIT_SECONDS)
                expiradas = await asyncio.wait_for(
                    executar_expiracao(expiracao_session, settings),
                    LOCK_WAIT_SECONDS,
                )
            finally:
                pause.release.set()
                await task
    finally:
        await engine.dispose()

    assert expiradas == 0
    assert eventos_auditoria(reserva["id"]) == [
        ("CRIADA", usuario_id),
        ("CANCELADA", usuario_id),
    ]


async def test_no_read_of_the_identidade_returns_a_conta_excluida(
    client, cliente, usuario_id, settings
):
    assert (
        client.post("/api/conta/excluir", json={"senha_atual": SENHA}).status_code
        == 204
    )

    engine = create_engine(settings)
    try:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            flows = Flows(session, settings)
            with pytest.raises(NaoAutenticado):
                await flows.identidade.conferir_senha(usuario_id, SecretStr(SENHA))
            assert await flows.identidade.buscar_usuario(usuario_id) is None
            assert await flows.usuarios.buscar_por_email(cliente["email"]) is None
            assert await flows.usuarios.buscar_credenciais(cliente["email"]) is None
    finally:
        await engine.dispose()
