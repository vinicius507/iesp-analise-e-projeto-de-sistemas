from datetime import datetime, timedelta
from decimal import Decimal
from secrets import token_urlsafe
from typing import Annotated
from uuid import UUID, uuid4

import segno
from fastapi import Depends
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.config import AppSettings, Settings
from aegir_hotel.modules.pagamentos.domain import PagamentoPix, StatusPagamentoPix
from aegir_hotel.modules.pagamentos.errors import (
    PagamentoPixExpirado,
    PagamentoPixNaoEncontrado,
    PagamentoPixNaoPendente,
)
from aegir_hotel.modules.pagamentos.repository import (
    CobrancasRepository,
    PagamentosPixRepository,
    StoredPagamentoPix,
)

VALIDADE_PIX = timedelta(minutes=30)


def gerar_token() -> str:
    return token_urlsafe(32)


def gerar_end_to_end_id() -> str:
    """A simulated, unique end-to-end id, as the PIX network would assign."""

    return f"E{uuid4().hex}"


def gerar_qr_code(link: str) -> str:
    # Without scale, each module of the QR code is 1 pixel wide.
    return segno.make(link).svg_data_uri(scale=8, border=2)


def is_expired(pix: StoredPagamentoPix) -> bool:
    return pix.status == StatusPagamentoPix.EXPIRADO or (
        pix.status == StatusPagamentoPix.PENDENTE and pix.expirado
    )


class PagamentosService:
    """
    Public service of the pagamentos module. It writes only to the module's
    tables and runs in the transaction of the caller, which locks the reserva.
    """

    def __init__(
        self,
        cobrancas: Annotated[CobrancasRepository, Depends()],
        pix: Annotated[PagamentosPixRepository, Depends()],
        settings: AppSettings,
    ) -> None:
        self._cobrancas: CobrancasRepository = cobrancas
        self._pix: PagamentosPixRepository = pix
        # The link opens a page of the site, like the link of the recuperação de
        # senha; both use the origin of the site from the settings.
        self._origin: str = settings.auth_origin

    async def gerar_pix(self, reserva_id: UUID, valor: Decimal) -> PagamentoPix:
        """The PIX of the reserva: the pending one while valid, or a new one."""

        cobranca = await self._cobrancas.buscar_da_reserva(reserva_id)
        if cobranca is None:
            cobranca = await self._cobrancas.criar(reserva_id, valor)

        pendente = await self._pix.buscar_pendente(cobranca.id)
        if pendente is not None and not is_expired(pendente):
            return self._pagamento(pendente.codigo, cobranca.valor, pendente.expira_em)

        if pendente is not None:
            # A unique index accepts a single pending PIX per cobrança.
            await self._pix.marcar_expirado(pendente.id)

        token = gerar_token()
        link = f"{self._origin}/pix?token={token}"
        expira_em = await self._pix.criar(
            cobranca_id=cobranca.id, txid=token, codigo=link, validade=VALIDADE_PIX
        )
        return self._pagamento(link, cobranca.valor, expira_em)

    async def buscar_reserva_do_token(self, token: SecretStr) -> UUID:
        """The reserva paid by the PIX of the token, without locking it."""

        reserva_id = await self._pix.buscar_reserva_do_txid(token)
        if reserva_id is None:
            raise PagamentoPixNaoEncontrado
        return reserva_id

    async def confirmar_pix(self, token: SecretStr) -> None:
        """Confirm the PIX of the token and pay its cobrança."""

        pix = await self._pix.buscar_por_txid(token)
        if pix is None:
            raise PagamentoPixNaoEncontrado

        if is_expired(pix):
            raise PagamentoPixExpirado

        # A defense: the caller already requires a pending reserva, and the PIX
        # leaves PENDENTE only with it. Reached only if the PIX is CONFIRMADO or
        # CANCELADO while the reserva is still PENDENTE.
        if pix.status != StatusPagamentoPix.PENDENTE:
            raise PagamentoPixNaoPendente

        await self._pix.confirmar(pix.id, gerar_end_to_end_id())
        await self._cobrancas.marcar_paga(pix.cobranca_id)

    async def cancelar_da_reserva(self, reserva_id: UUID) -> None:
        """Cancel the awaiting cobrança of the reserva and its pending PIX."""

        cobranca_id = await self._cobrancas.cancelar_aguardando(reserva_id)
        if cobranca_id is not None:
            await self._pix.cancelar_pendente(cobranca_id)

    async def reembolsar_da_reserva(self, reserva_id: UUID) -> None:
        """
        Refund the paid cobrança of the reserva. The refund is simulated: no
        value is transferred, and the confirmed PIX does not change.
        """

        await self._cobrancas.reembolsar_paga(reserva_id)

    def _pagamento(
        self, link: str, valor: Decimal, expira_em: datetime
    ) -> PagamentoPix:
        return PagamentoPix(
            link=link, qr_code=gerar_qr_code(link), valor=valor, expira_em=expira_em
        )


def criar_pagamentos_service(
    session: AsyncSession, settings: Settings
) -> PagamentosService:
    """Build `PagamentosService` outside FastAPI dependency injection."""

    return PagamentosService(
        cobrancas=CobrancasRepository(session),
        pix=PagamentosPixRepository(session),
        settings=settings,
    )
