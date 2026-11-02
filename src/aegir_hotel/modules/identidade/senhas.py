from secrets import token_urlsafe
from typing import ClassVar

from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash

from aegir_hotel.modules.identidade.domain import Senha


class SenhaService:
    _hasher: ClassVar[PasswordHash] = PasswordHash.recommended()
    # Prepared once per process, so the first verification costs the same as the rest.
    _dummy_hash: ClassVar[str] = _hasher.hash(token_urlsafe(32))

    async def gerar_hash(self, senha: Senha) -> str:
        return await run_in_threadpool(self._hasher.hash, senha.get_secret_value())

    async def verificar(self, senha: Senha, senha_hash: str | None = None) -> bool:
        """Run Argon2 even when there are no stored credentials."""
        return await run_in_threadpool(
            self._hasher.verify,
            senha.get_secret_value(),
            senha_hash if senha_hash is not None else self._dummy_hash,
        )
