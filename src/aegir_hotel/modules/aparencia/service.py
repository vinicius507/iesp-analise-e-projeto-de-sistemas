from typing import Annotated
from uuid import UUID

from fastapi import Depends
from psycopg.errors import ForeignKeyViolation
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.aparencia.domain import Aparencia, TipoImagem
from aegir_hotel.modules.aparencia.errors import (
    ImagemEnviadaNaoEncontrada,
    ImagemProntaNaoEncontrada,
)
from aegir_hotel.modules.aparencia.imagens import reencode
from aegir_hotel.modules.aparencia.repository import AparenciasRepository
from aegir_hotel.modules.aparencia.schemas import AlteracaoAparencia
from aegir_hotel.modules.identidade.service import IdentidadeService

IMAGEM_PRONTA_CONSTRAINT = "fk_imagens_aparencia_imagem_pronta"


def is_unknown_imagem_pronta(exc: IntegrityError) -> bool:
    return (
        isinstance(exc.orig, ForeignKeyViolation)
        and exc.orig.diag.constraint_name == IMAGEM_PRONTA_CONSTRAINT
    )


class AparenciaService:
    def __init__(
        self,
        repository: Annotated[AparenciasRepository, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        identidade: Annotated[IdentidadeService, Depends()],
    ) -> None:
        self._repository: AparenciasRepository = repository
        self._transactions: TransactionService = transactions
        self._identidade: IdentidadeService = identidade

    async def consultar(self, usuario_id: UUID) -> Aparencia:
        return await self._repository.buscar(usuario_id)

    async def alterar(self, usuario_id: UUID, data: AlteracaoAparencia) -> Aparencia:
        """Change only the fields sent, all of them or none."""

        try:
            async with self._transactions.begin():
                await self._identidade.exigir_ativo(usuario_id)
                await self._repository.criar_se_ausente(usuario_id)
                if "frase" in data.model_fields_set:
                    await self._repository.alterar_frase(usuario_id, data.frase)
                for field, tipo, codigo in (
                    ("avatar", TipoImagem.AVATAR, data.avatar),
                    ("capa", TipoImagem.CAPA, data.capa),
                ):
                    if field not in data.model_fields_set:
                        continue
                    if codigo is None:
                        await self._repository.remover_imagem(usuario_id, tipo)
                    else:
                        await self._repository.guardar_imagem(
                            usuario_id, tipo, imagem_pronta=codigo
                        )
        except IntegrityError as exc:
            if is_unknown_imagem_pronta(exc):
                raise ImagemProntaNaoEncontrada from exc
            raise
        return await self._repository.buscar(usuario_id)

    async def enviar_imagem(
        self, usuario_id: UUID, tipo: TipoImagem, conteudo: bytes
    ) -> Aparencia:
        """Store the reencoded image, replacing the previous choice of the tipo."""

        # Decoding is CPU work: off the event loop.
        reencoded = await run_in_threadpool(reencode, conteudo, tipo)
        async with self._transactions.begin():
            await self._identidade.exigir_ativo(usuario_id)
            await self._repository.criar_se_ausente(usuario_id)
            await self._repository.guardar_imagem(usuario_id, tipo, conteudo=reencoded)
        return await self._repository.buscar(usuario_id)

    async def apagar_do_usuario(self, usuario_id: UUID) -> None:
        """
        Delete the aparência and its imagens, in the caller's transaction, for
        the exclusão de conta (ADR 0028).
        """

        await self._repository.apagar(usuario_id)

    async def ler_imagem(self, usuario_id: UUID, tipo: TipoImagem) -> bytes:
        conteudo = await self._repository.ler_conteudo(usuario_id, tipo)
        if conteudo is None:
            raise ImagemEnviadaNaoEncontrada
        return conteudo
