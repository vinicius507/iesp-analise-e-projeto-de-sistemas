from datetime import UTC, datetime, timedelta
from typing import Literal, NamedTuple
from uuid import UUID, uuid4

import jwt
from pydantic import ValidationError

from aegir_hotel.core.config import AppSettings
from aegir_hotel.modules.identidade.domain import Sessao, Usuario

ACCESS_SECONDS = 5 * 60
REFRESH_SECONDS = 7 * 24 * 60 * 60
ISSUER = "aegir-hotel"
AUDIENCE = "aegir-hotel"
ALGORITHM = "HS256"
USER_CLAIMS = ("nome", "email", "criado_em", "atualizado_em")


class InvalidTokenError(Exception):
    """Token missing or rejected by technical validation."""


class AuthTokens(NamedTuple):
    access: str
    refresh: str


class RefreshToken(NamedTuple):
    usuario_id: UUID
    emitido_em: datetime


class TokensService:
    def __init__(self, settings: AppSettings) -> None:
        self._secret: str = settings.jwt_secret.get_secret_value()

    def sign(self, user: Usuario, now: datetime | None = None) -> AuthTokens:
        """Sign a new pair; `now` lets the caller share one instant with the database."""
        now = now if now is not None else datetime.now(UTC)

        return AuthTokens(
            access=self._sign(
                user.id,
                "access",
                now,
                user.model_dump(mode="json", include=set(USER_CLAIMS)),
            ),
            refresh=self._sign(user.id, "refresh", now),
        )

    def _sign(
        self,
        user_id: UUID,
        kind: Literal["access", "refresh"],
        now: datetime,
        user_claims: dict[str, str] | None = None,
    ) -> str:
        duration = ACCESS_SECONDS if kind == "access" else REFRESH_SECONDS

        return jwt.encode(
            {
                **(user_claims or {}),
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

    def validate_access(self, token: str | None) -> Sessao:
        claims = self._decode(token, "access", list(USER_CLAIMS))

        try:
            return Sessao.model_validate(
                {
                    "usuario": {
                        "id": self._user_id(claims),
                        **{claim: claims[claim] for claim in USER_CLAIMS},
                    },
                    "emitida_em": claims["iat"],
                    "expira_em": claims["exp"],
                }
            )
        except ValidationError as exc:
            raise InvalidTokenError from exc

    def validate_refresh(self, token: str | None) -> RefreshToken:
        claims = self._decode(token, "refresh")
        issued_at = claims["iat"]

        if not isinstance(issued_at, int):
            raise InvalidTokenError
        return RefreshToken(
            usuario_id=self._user_id(claims),
            emitido_em=datetime.fromtimestamp(issued_at, UTC),
        )

    def _decode(
        self,
        token: str | None,
        kind: Literal["access", "refresh"],
        user_claims: list[str] | None = None,
    ) -> dict[str, object]:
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
                    "require": [
                        "sub",
                        "type",
                        "iat",
                        "exp",
                        "iss",
                        "aud",
                        "jti",
                        *(user_claims or []),
                    ],
                },
            )
        except jwt.InvalidTokenError as exc:
            raise InvalidTokenError from exc

        if claims["type"] != kind:
            raise InvalidTokenError
        return claims

    def _user_id(self, claims: dict[str, object]) -> UUID:
        sub = claims["sub"]

        if not isinstance(sub, str):
            raise InvalidTokenError

        try:
            return UUID(sub)
        except ValueError as exc:
            raise InvalidTokenError from exc
