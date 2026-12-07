import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID

from fastapi import BackgroundTasks
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from aegir_hotel.core.database import create_engine
from aegir_hotel.core.emails import EmailService
from aegir_hotel.core.errors import DomainError
from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.identidade.alteracoes_email import (
    AlteracaoEmailService,
    EmailAlteracaoEmailService,
)
from aegir_hotel.modules.identidade.errors import (
    TokenConfirmacaoEmailInvalido,
    TokenRecuperacaoInvalido,
)
from aegir_hotel.modules.identidade.recuperacoes import (
    EmailRecuperacaoSenhaService,
    RecuperacaoSenhaService,
)
from aegir_hotel.modules.identidade.repository import (
    AlteracoesEmailRepository,
    RecuperacoesSenhaRepository,
    UsuariosRepository,
)
from aegir_hotel.modules.identidade.schemas import (
    ConfirmacaoEmail,
    RedefinicaoSenha,
    TrocaSenha,
)
from aegir_hotel.modules.identidade.senhas import SenhaService
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.identidade.tokens import TokensService

NOVA_SENHA = "Nova-senha-forte1"
REDEFINIDA = "Senha-redefinida1"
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
        self.recuperacoes: RecuperacoesSenhaRepository = RecuperacoesSenhaRepository(
            session
        )
        self.alteracoes: AlteracoesEmailRepository = AlteracoesEmailRepository(session)
        self._session: AsyncSession = session
        self._settings = settings

    def identidade(self) -> IdentidadeService:
        return IdentidadeService(
            repository=self.usuarios,
            transactions=TransactionService(self._session),
            senhas=SenhaService(),
            tokens=TokensService(self._settings),
            recuperacoes=self.recuperacoes,
            alteracoes=self.alteracoes,
        )

    def recuperacao(self) -> RecuperacaoSenhaService:
        return RecuperacaoSenhaService(
            usuarios=self.usuarios,
            recuperacoes=self.recuperacoes,
            alteracoes=self.alteracoes,
            transactions=TransactionService(self._session),
            senhas=SenhaService(),
            emails=EmailRecuperacaoSenhaService(self._emails(), self._settings),
        )

    def alteracao_email(self) -> AlteracaoEmailService:
        return AlteracaoEmailService(
            usuarios=self.usuarios,
            recuperacoes=self.recuperacoes,
            alteracoes=self.alteracoes,
            transactions=TransactionService(self._session),
            senhas=SenhaService(),
            emails=EmailAlteracaoEmailService(self._emails(), self._settings),
        )

    def _emails(self) -> EmailService:
        return EmailService(self._settings, BackgroundTasks())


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


def registrar_e_autenticar(client, cadastro):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    assert client.post("/api/auth/login", json=cadastro).status_code == 204
    return usuario


def solicitar_confirmacao(client, emails, cadastro, email):
    body = {"email": email, "senha_atual": cadastro["senha"]}
    assert client.post("/api/auth/change-email", json=body).status_code == 204
    return next(sent for sent in emails if sent.to == email).confirmation_token


def solicitar_recuperacao(client, emails, email):
    body = {"email": email}
    assert client.post("/api/auth/forgot-password", json=body).status_code == 204
    return emails[-1].token


def autentica(client, email, senha):
    client.cookies.clear()
    body = {"email": email, "senha": senha}
    return client.post("/api/auth/login", json=body).status_code == 204


def confirmar(token):
    return lambda flows: flows.alteracao_email().confirmar(
        ConfirmacaoEmail.model_validate({"token": token})
    )


def trocar_senha(usuario_id, senha_atual):
    data = TrocaSenha.model_validate(
        {"senha_atual": senha_atual, "senha_nova": NOVA_SENHA}
    )
    return lambda flows: flows.identidade().trocar_senha(usuario_id, data)


def redefinir(token):
    data = RedefinicaoSenha.model_validate({"token": token, "senha": REDEFINIDA})
    return lambda flows: flows.recuperacao().redefinir(data)


async def test_confirmacao_de_email_and_troca_de_senha_both_succeed(
    client, cadastro, emails, settings
):
    usuario = registrar_e_autenticar(client, cadastro)
    email = "bia-c1@example.com"
    token = solicitar_confirmacao(client, emails, cadastro, email)

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.alteracoes, "consumir"),
        confirmar(token),
        trocar_senha(UUID(usuario["id"]), cadastro["senha"]),
    )

    assert failures(results) == []
    assert autentica(client, email, NOVA_SENHA)


async def test_troca_de_senha_before_confirmacao_de_email_invalidates_its_token(
    client, cadastro, emails, settings
):
    usuario = registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, "bia-c2@example.com")

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.usuarios, "alterar_senha"),
        trocar_senha(UUID(usuario["id"]), cadastro["senha"]),
        confirmar(token),
    )

    [error] = failures(results)
    assert isinstance(results[1], TokenConfirmacaoEmailInvalido)
    assert error is results[1]
    assert autentica(client, cadastro["email"], NOVA_SENHA)


async def test_confirmacao_de_email_before_redefinicao_invalidates_the_recuperacao(
    client, cadastro, emails, settings
):
    registrar_e_autenticar(client, cadastro)
    email = "bia-c3@example.com"
    token = solicitar_confirmacao(client, emails, cadastro, email)
    recuperacao = solicitar_recuperacao(client, emails, cadastro["email"])

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.alteracoes, "consumir"),
        confirmar(token),
        redefinir(recuperacao),
    )

    [error] = failures(results)
    assert isinstance(results[1], TokenRecuperacaoInvalido)
    assert error is results[1]
    assert autentica(client, email, cadastro["senha"])


async def test_redefinicao_and_troca_de_senha_both_succeed(
    client, cadastro, emails, settings
):
    usuario = registrar_e_autenticar(client, cadastro)
    recuperacao = solicitar_recuperacao(client, emails, cadastro["email"])

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.recuperacoes, "consumir"),
        redefinir(recuperacao),
        trocar_senha(UUID(usuario["id"]), cadastro["senha"]),
    )

    assert failures(results) == []
    assert autentica(client, cadastro["email"], NOVA_SENHA)


async def test_recuperacao_requested_during_confirmacao_de_email_opens_nothing(
    client, cadastro, emails, settings, execute_sql
):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, "bia-c5@example.com")

    results = await run_concurrently(
        settings,
        lambda flows: Pause(flows.alteracoes, "consumir"),
        confirmar(token),
        lambda flows: flows.recuperacao().solicitar(cadastro["email"]),
    )

    assert failures(results) == []
    [(recuperacoes,)] = execute_sql("SELECT count(*) FROM recuperacoes_senha")
    assert recuperacoes == 0
