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
    """Token ausente ou rejeitado pela validação técnica."""


class AuthTokens(NamedTuple):
    access: str
    refresh: str


class Tokens:
    def __init__(self, settings: AppSettings) -> None:
        self._secret: str = settings.jwt_secret.get_secret_value()

    def sign(self, usuario_id: UUID) -> AuthTokens:
        agora = datetime.now(UTC)

        return AuthTokens(
            access=self._sign(usuario_id, "access", agora),
            refresh=self._sign(usuario_id, "refresh", agora),
        )

    def _sign(
        self,
        usuario_id: UUID,
        tipo: Literal["access", "refresh"],
        agora: datetime,
    ) -> str:
        duracao = ACCESS_SECONDS if tipo == "access" else REFRESH_SECONDS

        return jwt.encode(
            {
                "sub": str(usuario_id),
                "type": tipo,
                "iat": agora,
                "exp": agora + timedelta(seconds=duracao),
                "iss": ISSUER,
                "aud": AUDIENCE,
                "jti": str(uuid4()),
            },
            self._secret,
            algorithm=ALGORITHM,
        )

    def validate(self, token: str | None, tipo: Literal["access", "refresh"]) -> UUID:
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

            if claims["type"] != tipo:
                raise InvalidTokenError

            sub = claims["sub"]

            if not isinstance(sub, str):
                raise InvalidTokenError

            return UUID(sub)
        except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
            raise InvalidTokenError from exc
