from datetime import UTC, datetime, time, timedelta
from uuid import UUID

import pytest
from fastapi import BackgroundTasks
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import create_engine
from aegir_hotel.core.emails import EmailService
from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.catalogo.repository import (
    AcomodacoesRepository,
    TiposAcomodacaoRepository,
)
from aegir_hotel.modules.catalogo.service import CatalogoService
from aegir_hotel.modules.identidade.repository import (
    AlteracoesEmailRepository,
    RecuperacoesSenhaRepository,
    UsuariosRepository,
)
from aegir_hotel.modules.identidade.senhas import SenhaService
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.identidade.tokens import TokensService
from aegir_hotel.modules.pagamentos.service import criar_pagamentos_service
from aegir_hotel.modules.reservas.domain import HOTEL_TIMEZONE
from aegir_hotel.modules.reservas.emails import EmailConfirmacaoReservaService
from aegir_hotel.modules.reservas.repository import ReservasRepository
from aegir_hotel.modules.reservas.service import ReservasService, executar_expiracao

RESERVAS_ROUTE = "/api/reservas"


def solicitacao(hoje, *, inicio=10, noites=2):
    check_in = hoje + timedelta(days=inicio)
    return {
        "codigo": "tipo-teste",
        "data_check_in": check_in.isoformat(),
        "data_check_out": (check_in + timedelta(days=noites)).isoformat(),
        "quantidade_hospedes": 2,
    }


@pytest.fixture
def alterar_criado_em(database):
    def write(reserva_id, criado_em):
        database.execute(
            text("UPDATE reservas SET criado_em = :criado_em WHERE id = :id"),
            {"criado_em": criado_em, "id": reserva_id},
        )
        database.commit()

    return write


@pytest.fixture
def eventos_auditoria(database):
    def read(reserva_id):
        rows = database.execute(
            text(
                "SELECT r.acao::text, e.ator_usuario_id FROM eventos_auditoria_reserva r"
                " JOIN eventos_auditoria e ON e.id = r.evento_auditoria_id"
                " WHERE r.reserva_id = :id ORDER BY e.id"
            ),
            {"id": reserva_id},
        ).all()
        database.commit()
        return [tuple(row) for row in rows]

    return read


@pytest.fixture
def expirar(settings):
    async def run(agora=None):
        engine = create_engine(settings)
        try:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                return await executar_expiracao(session, settings, agora=agora)
        finally:
            await engine.dispose()

    return run


def status_da_reserva(client, reserva_id):
    itens = client.get(RESERVAS_ROUTE).json()["itens"]
    return next(item["status"] for item in itens if item["id"] == reserva_id)


async def test_expired_pending_reserva_with_pix_is_cancelled_and_frees_period(
    client,
    cliente,
    create_tipo,
    hoje,
    gerar_pix,
    cobranca,
    alterar_criado_em,
    eventos_auditoria,
    expirar,
):
    create_tipo(numeros=("T-101",))
    body = solicitacao(hoje, inicio=10)
    reserva = client.post(RESERVAS_ROUTE, json=body).json()
    token = gerar_pix(reserva["id"])
    agora = datetime.now(UTC)
    alterar_criado_em(reserva["id"], agora - timedelta(hours=73))

    canceladas = await expirar(agora=agora)

    assert canceladas == 1
    assert status_da_reserva(client, reserva["id"]) == "CANCELADA"
    assert cobranca(reserva["id"]) == {
        "status": "CANCELADA",
        "reembolsada": False,
        "pix": ["CANCELADO"],
    }
    confirmacao = client.post("/api/pagamentos/pix/confirmar", json={"token": token})
    assert confirmacao.status_code == 409
    assert eventos_auditoria(reserva["id"]) == [
        ("CRIADA", UUID(cliente["id"])),
        ("CANCELADA", None),
    ]
    nova = client.post(RESERVAS_ROUTE, json=body)
    assert nova.status_code == 201


async def test_pending_reserva_created_yesterday_expires_after_15h_in_milos(
    client, cliente, create_tipo, hoje, alterar_criado_em, expirar
):
    create_tipo()
    reserva = client.post(RESERVAS_ROUTE, json=solicitacao(hoje, inicio=0)).json()
    criado_em = datetime.combine(
        hoje - timedelta(days=1), time(18, 0), tzinfo=HOTEL_TIMEZONE
    ).astimezone(UTC)
    alterar_criado_em(reserva["id"], criado_em)

    antes = datetime.combine(hoje, time(14, 59), tzinfo=HOTEL_TIMEZONE).astimezone(UTC)
    assert await expirar(agora=antes) == 0
    assert status_da_reserva(client, reserva["id"]) == "PENDENTE"

    depois = datetime.combine(hoje, time(15, 1), tzinfo=HOTEL_TIMEZONE).astimezone(UTC)
    assert await expirar(agora=depois) == 1
    assert status_da_reserva(client, reserva["id"]) == "CANCELADA"


async def test_pending_reserva_created_after_15h_on_check_in_date_expires_after_30_minutes(
    client, cliente, create_tipo, hoje, alterar_criado_em, expirar
):
    create_tipo()
    reserva = client.post(RESERVAS_ROUTE, json=solicitacao(hoje, inicio=0)).json()
    criado_em = datetime.combine(hoje, time(16, 0), tzinfo=HOTEL_TIMEZONE).astimezone(
        UTC
    )
    alterar_criado_em(reserva["id"], criado_em)

    antes = datetime.combine(hoje, time(16, 29), tzinfo=HOTEL_TIMEZONE).astimezone(UTC)
    assert await expirar(agora=antes) == 0
    assert status_da_reserva(client, reserva["id"]) == "PENDENTE"

    depois = datetime.combine(hoje, time(16, 31), tzinfo=HOTEL_TIMEZONE).astimezone(UTC)
    assert await expirar(agora=depois) == 1
    assert status_da_reserva(client, reserva["id"]) == "CANCELADA"


async def test_expired_pending_reserva_without_cobranca_is_cancelled(
    client, cliente, create_tipo, hoje, cobranca, alterar_criado_em, expirar
):
    create_tipo()
    reserva = client.post(RESERVAS_ROUTE, json=solicitacao(hoje, inicio=10)).json()
    agora = datetime.now(UTC)
    alterar_criado_em(reserva["id"], agora - timedelta(hours=73))

    assert await expirar(agora=agora) == 1
    assert status_da_reserva(client, reserva["id"]) == "CANCELADA"
    assert cobranca(reserva["id"]) is None


async def test_within_prazo_pending_and_old_confirmed_reservas_are_not_cancelled(
    client, cliente, create_tipo, hoje, pagar, alterar_criado_em, expirar
):
    create_tipo()
    pendente_no_prazo = client.post(
        RESERVAS_ROUTE, json=solicitacao(hoje, inicio=10)
    ).json()
    confirmada_antiga = client.post(
        RESERVAS_ROUTE, json=solicitacao(hoje, inicio=15)
    ).json()
    pagar(confirmada_antiga["id"])

    agora = datetime.now(UTC)
    alterar_criado_em(pendente_no_prazo["id"], agora - timedelta(hours=1))
    alterar_criado_em(confirmada_antiga["id"], agora - timedelta(hours=73))

    assert await expirar(agora=agora) == 0
    assert status_da_reserva(client, pendente_no_prazo["id"]) == "PENDENTE"
    assert status_da_reserva(client, confirmada_antiga["id"]) == "CONFIRMADA"


async def test_reservas_service_expirar_pendentes_cancels_expired_reserva(
    client, cliente, create_tipo, hoje, alterar_criado_em, settings
):
    create_tipo()
    reserva = client.post(RESERVAS_ROUTE, json=solicitacao(hoje, inicio=10)).json()
    agora = datetime.now(UTC)
    alterar_criado_em(reserva["id"], agora - timedelta(hours=73))

    engine = create_engine(settings)
    try:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            service = ReservasService(
                repository=ReservasRepository(session),
                catalogo=CatalogoService(
                    TiposAcomodacaoRepository(session),
                    AcomodacoesRepository(session),
                ),
                transactions=TransactionService(session),
                pagamentos=criar_pagamentos_service(session, settings),
                identidade=IdentidadeService(
                    repository=UsuariosRepository(session),
                    transactions=TransactionService(session),
                    senhas=SenhaService(),
                    tokens=TokensService(settings),
                    recuperacoes=RecuperacoesSenhaRepository(session),
                    alteracoes=AlteracoesEmailRepository(session),
                ),
                emails=EmailConfirmacaoReservaService(
                    EmailService(settings, BackgroundTasks())
                ),
            )
            canceladas = await service.expirar_pendentes(agora=agora)
    finally:
        await engine.dispose()

    assert canceladas == 1
    assert status_da_reserva(client, reserva["id"]) == "CANCELADA"


def test_disabled_expiration_answers_health_and_keeps_expired_reserva_pending(
    client, cliente, create_tipo, hoje, alterar_criado_em, settings
):
    assert settings.expiration_interval_seconds == 0
    create_tipo()
    reserva = client.post(RESERVAS_ROUTE, json=solicitacao(hoje, inicio=10)).json()
    alterar_criado_em(reserva["id"], datetime.now(UTC) - timedelta(hours=73))

    health = client.get("/api/health")

    assert health.status_code == 200
    assert status_da_reserva(client, reserva["id"]) == "PENDENTE"
