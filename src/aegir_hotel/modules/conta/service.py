from typing import Annotated
from uuid import UUID

from fastapi import Depends

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.aparencia.service import AparenciaService
from aegir_hotel.modules.conta.emails import EmailExclusaoContaService
from aegir_hotel.modules.conta.schemas import ExclusaoConta
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.preferencias.service import PreferenciasService
from aegir_hotel.modules.reservas.service import ReservasService


class ContaService:
    """
    Coordinator of the exclusão de conta (ADR 0028). It has no table: each
    module changes its own data, in the transaction opened here.
    """

    def __init__(
        self,
        identidade: Annotated[IdentidadeService, Depends()],
        reservas: Annotated[ReservasService, Depends()],
        aparencia: Annotated[AparenciaService, Depends()],
        preferencias: Annotated[PreferenciasService, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        emails: Annotated[EmailExclusaoContaService, Depends()],
    ) -> None:
        self._identidade: IdentidadeService = identidade
        self._reservas: ReservasService = reservas
        self._aparencia: AparenciaService = aparencia
        self._preferencias: PreferenciasService = preferencias
        self._transactions: TransactionService = transactions
        self._emails: EmailExclusaoContaService = emails

    async def excluir(self, usuario_id: UUID, data: ExclusaoConta) -> None:
        """
        End the access of the conta and keep its identidade and reservas.

        Both Argon2 run before the transaction: no connection waits on them.
        The usuário is locked first, then the reservas by id, then the
        cobranças and the PIX: the order of every other flow, with no cycle.
        The cancellations are audited with the usuário as ator (ADR 0017).
        """

        credenciais = await self._identidade.conferir_senha(
            usuario_id, data.senha_atual
        )
        senha_descartada = await self._identidade.gerar_senha_descartada()

        async with self._transactions.begin(ator=usuario_id):
            await self._identidade.bloquear_para_exclusao(credenciais)
            canceladas = await self._reservas.encerrar_por_exclusao(usuario_id)
            await self._aparencia.apagar_do_usuario(usuario_id)
            await self._preferencias.apagar_do_usuario(usuario_id)
            await self._identidade.encerrar(usuario_id, senha_descartada)

        # After the commit: the e-mail does not undo the exclusão (ADR 0019).
        self._emails.enviar(credenciais.usuario, canceladas)
