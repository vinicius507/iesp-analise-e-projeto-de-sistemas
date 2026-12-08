from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import Aparencias, ImagensAparencia
from aegir_hotel.modules.aparencia.domain import (
    Aparencia,
    ImagemEnviada,
    ImagemPronta,
    TipoImagem,
)


def to_chosen_image(
    codigo: str | None, atualizado_em: datetime
) -> ImagemPronta | ImagemEnviada:
    """A stored choice: an imagem pronta, or an imagem enviada and its instant."""

    if codigo is not None:
        return ImagemPronta(codigo=codigo)
    return ImagemEnviada(enviada_em=atualizado_em)


class AparenciasRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def buscar(self, usuario_id: UUID) -> Aparencia:
        """The aparência of the usuário; what was never chosen is null."""

        frase = await self._session.scalar(
            select(Aparencias.frase).where(Aparencias.usuario_id == usuario_id)
        )
        # The bytes stay in the database: only the choice is read.
        rows = await self._session.execute(
            select(
                ImagensAparencia.tipo,
                ImagensAparencia.imagem_pronta_codigo,
                ImagensAparencia.atualizado_em,
            ).where(ImagensAparencia.usuario_id == usuario_id)
        )
        images = {
            TipoImagem(tipo): to_chosen_image(codigo, atualizado_em)
            for tipo, codigo, atualizado_em in rows
        }
        return Aparencia(
            avatar=images.get(TipoImagem.AVATAR),
            capa=images.get(TipoImagem.CAPA),
            frase=frase,
        )

    async def criar_se_ausente(self, usuario_id: UUID) -> None:
        """The aparência row is the parent of the imagens: it exists before them."""

        _ = await self._session.execute(
            insert(Aparencias)
            .values(usuario_id=usuario_id)
            .on_conflict_do_nothing(index_elements=[Aparencias.usuario_id])
        )

    async def alterar_frase(self, usuario_id: UUID, frase: str | None) -> None:
        _ = await self._session.execute(
            update(Aparencias)
            .where(Aparencias.usuario_id == usuario_id)
            .values(frase=frase, atualizado_em=func.now())
        )

    async def guardar_imagem(
        self,
        usuario_id: UUID,
        tipo: TipoImagem,
        *,
        imagem_pronta: str | None = None,
        conteudo: bytes | None = None,
    ) -> None:
        """Store the choice of the tipo, replacing the previous one (UPSERT)."""

        stmt = insert(ImagensAparencia).values(
            usuario_id=usuario_id,
            tipo=tipo,
            imagem_pronta_codigo=imagem_pronta,
            conteudo=conteudo,
        )
        _ = await self._session.execute(
            stmt.on_conflict_do_update(
                index_elements=[ImagensAparencia.usuario_id, ImagensAparencia.tipo],
                set_={
                    "imagem_pronta_codigo": stmt.excluded.imagem_pronta_codigo,
                    "conteudo": stmt.excluded.conteudo,
                    "atualizado_em": func.now(),
                },
            )
        )

    async def remover_imagem(self, usuario_id: UUID, tipo: TipoImagem) -> None:
        _ = await self._session.execute(
            delete(ImagensAparencia).where(
                ImagensAparencia.usuario_id == usuario_id,
                ImagensAparencia.tipo == tipo,
            )
        )

    async def apagar(self, usuario_id: UUID) -> None:
        """Delete the aparência row; its imagens go with it (`ON DELETE CASCADE`)."""

        _ = await self._session.execute(
            delete(Aparencias).where(Aparencias.usuario_id == usuario_id)
        )

    async def ler_conteudo(self, usuario_id: UUID, tipo: TipoImagem) -> bytes | None:
        """The bytes of the imagem enviada of the tipo; None without one."""

        return await self._session.scalar(
            select(ImagensAparencia.conteudo).where(
                ImagensAparencia.usuario_id == usuario_id,
                ImagensAparencia.tipo == tipo,
            )
        )
