from typing import Protocol, cast

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash

from aegir_hotel.modules.identity.domain import Senha


class PasswordState(Protocol):
    dummy_password_hash: str


class SenhaService:
    _hasher: PasswordHash = PasswordHash.recommended()

    def __init__(self, request: Request) -> None:
        app = cast(FastAPI, request.scope["app"])
        state = cast(PasswordState, cast(object, app.state))
        self._dummy_hash: str = state.dummy_password_hash

    @classmethod
    async def initialize(cls, app: FastAPI) -> None:
        """Prepare one dummy hash per application before accepting requests."""
        from secrets import token_urlsafe

        app.state.dummy_password_hash = await run_in_threadpool(
            cls._hasher.hash,
            token_urlsafe(32),
        )

    async def gerar_hash(self, senha: Senha) -> str:
        return await run_in_threadpool(self._hasher.hash, senha.get_secret_value())

    async def verificar(self, senha: Senha, senha_hash: str | None = None) -> bool:
        """Run Argon2 even when there are no stored credentials."""
        return await run_in_threadpool(
            self._hasher.verify,
            senha.get_secret_value(),
            senha_hash if senha_hash is not None else self._dummy_hash,
        )
