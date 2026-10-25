from datetime import UTC, datetime, timedelta
from typing import Literal, NamedTuple
from uuid import UUID, uuid4

import jwt

from aegir_hotel.core.config import AppSettings

ACCESS_SECONDS = 5 * 60
REFRESH_SECONDS = 7 * 24 * 60 * 60
ISSUER = "aegir-hotel"
AUDIENCE = "aegir-hotel"
ALGORITHM = "HS256"


class InvalidTokenError(Exception):
    """Token missing or rejected by technical validation."""


class AuthTokens(NamedTuple):
    access: str
    refresh: str


class TokensService:
    def __init__(self, settings: AppSettings) -> None:
        self._secret: str = settings.jwt_secret.get_secret_value()

    def sign(self, user_id: UUID) -> AuthTokens:
        now = datetime.now(UTC)

        return AuthTokens(
            access=self._sign(user_id, "access", now),
            refresh=self._sign(user_id, "refresh", now),
        )

    def _sign(
        self,
        user_id: UUID,
        kind: Literal["access", "refresh"],
        now: datetime,
    ) -> str:
        duration = ACCESS_SECONDS if kind == "access" else REFRESH_SECONDS

        return jwt.encode(
            {
                "sub": str(user_id),
                "type": kind,
                "iat": now,
                "exp": now + timedelta(seconds=duration),
                "iss": ISSUER,
                "aud": AUDIENCE,
                "jti": str(uuid4()),
            },
            self._secret,
            algorithm=ALGORITHM,
        )

    def validate(self, token: str | None, kind: Literal["access", "refresh"]) -> UUID:
        if not token:
            raise InvalidTokenError

        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[ALGORITHM],
                issuer=ISSUER,
                audience=AUDIENCE,
                options={
                    "require": ["sub", "type", "iat", "exp", "iss", "aud", "jti"],
                },
            )

            if claims["type"] != kind:
                raise InvalidTokenError

            sub = claims["sub"]

            if not isinstance(sub, str):
                raise InvalidTokenError

            return UUID(sub)
        except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
            raise InvalidTokenError from exc
