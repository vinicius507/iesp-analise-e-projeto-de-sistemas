from typing import Annotated
from uuid import UUID

from fastapi import Depends

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.preferencias.domain import Preferencias
from aegir_hotel.modules.preferencias.repository import PreferenciasRepository
from aegir_hotel.modules.preferencias.schemas import AlteracaoPreferencias


class PreferenciasService:
    def __init__(
        self,
        repository: Annotated[PreferenciasRepository, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        identidade: Annotated[IdentidadeService, Depends()],
    ) -> None:
        self._repository: PreferenciasRepository = repository
        self._transactions: TransactionService = transactions
        self._identidade: IdentidadeService = identidade

    async def consultar(self, usuario_id: UUID) -> Preferencias:
        return await self._repository.buscar(usuario_id)

    async def alterar(
        self, usuario_id: UUID, data: AlteracaoPreferencias
    ) -> Preferencias:
        """Change only the preferências sent; `null` hands one back to the device."""

        valores = data.model_dump(include=data.model_fields_set)
        if valores:
            async with self._transactions.begin():
                await self._identidade.exigir_ativo(usuario_id)
                await self._repository.alterar(usuario_id, valores)
        return await self._repository.buscar(usuario_id)

    async def apagar_do_usuario(self, usuario_id: UUID) -> None:
        """
        Delete the preferências, in the caller's transaction, for the exclusão
        de conta (ADR 0028).
        """

        await self._repository.apagar(usuario_id)
