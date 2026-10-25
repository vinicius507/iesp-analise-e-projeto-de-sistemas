from typing import Protocol, cast

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash


class PasswordState(Protocol):
    dummy_password_hash: str


class PasswordService:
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

    async def hash(self, password: str) -> str:
        return await run_in_threadpool(self._hasher.hash, password)

    async def verify(self, password: str, password_hash: str | None = None) -> bool:
        """Run Argon2 even when there are no stored credentials."""
        return await run_in_threadpool(
            self._hasher.verify,
            password,
            password_hash if password_hash is not None else self._dummy_hash,
        )
