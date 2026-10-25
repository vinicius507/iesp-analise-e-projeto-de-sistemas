import subprocess
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DataError, IntegrityError

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings

pytestmark = pytest.mark.integration
ORIGIN = "http://localhost:8000"
HEADERS = {"Origin": ORIGIN, "X-CSRF-Protection": "1"}
MISSING = object()


@pytest.fixture(scope="module")
def migrated_database(database_url):
    import os

    subprocess.run(
        ["uv", "run", "--locked", "alembic", "upgrade", "head"],
        env={
            **os.environ,
            "DATABASE_URL": database_url,
            "JWT_SECRET": "test-only-secret-with-at-least-32-characters",
            "AUTH_ORIGIN": ORIGIN,
            "AUTH_ALLOW_LOCAL_HTTP": "true",
        },
        check=True,
    )
    return database_url


@pytest.fixture
def client(migrated_database):
    settings = Settings(database_url=migrated_database, _env_file=None)
    with TestClient(create_app(settings), base_url=ORIGIN, headers=HEADERS) as client:
        yield client


@pytest.fixture
def cadastro():
    return {
        "nome": "  Ána  D'Ávila-Sá  ",
        "email": f"Ana-{uuid4()}@example.com",
        "senha": " Á🙂  b1  ",
    }


@pytest.mark.parametrize("route", ["register", "login", "refresh", "logout"])
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": ORIGIN},
        {"X-CSRF-Protection": "1"},
        {"Origin": "https://external.example", "X-CSRF-Protection": "1"},
        {"Origin": ORIGIN + ".external.example", "X-CSRF-Protection": "1"},
        {"Origin": "null", "Referer": ORIGIN + "/", "X-CSRF-Protection": "1"},
        {"Origin": "http://localhost:8001", "X-CSRF-Protection": "1"},
    ],
)
def test_writes_require_csrf(client, cadastro, route, headers):
    client.headers.clear()
    response = client.post(f"/api/auth/{route}", json=cadastro, headers=headers)
    assert response.status_code == 403


@pytest.mark.parametrize("route", ["register", "login"])
def test_body_requires_json(client, cadastro, route):
    assert client.post(f"/api/auth/{route}", data=cadastro).status_code == 415


@pytest.mark.parametrize("route", ["register", "login"])
def test_csrf_takes_precedence_over_body_format(client, cadastro, route):
    client.headers.clear()
    response = client.post(f"/api/auth/{route}", data=cadastro)
    assert response.status_code == 403
    assert response.json() == {"detail": "Verificação CSRF inválida."}


def test_referer_allows_cadastro(client, cadastro):
    client.headers.clear()
    response = client.post(
        "/api/auth/register",
        json=cadastro,
        headers={"Referer": ORIGIN + "/cadastro?test=1", "X-CSRF-Protection": "1"},
    )
    assert response.status_code == 201


@pytest.mark.parametrize("origin", ["https://localhost:8000", "HTTPS://localhost:8000"])
def test_cookies_https(migrated_database, cadastro, origin):
    settings = Settings(
        database_url=migrated_database,
        auth_origin=origin,
        auth_allow_local_http=False,
        _env_file=None,
    )
    with TestClient(
        create_app(settings),
        base_url=origin,
        headers={"Origin": origin, "X-CSRF-Protection": "1"},
    ) as client:
        client.post("/api/auth/register", json=cadastro)
        response = client.post("/api/auth/login", json=cadastro)
        assert response.status_code == 204
        for cookie in response.headers.get_list("set-cookie"):
            assert "Secure" in cookie and "HttpOnly" in cookie
            assert "Path=/api/auth" in cookie and "Domain=" not in cookie
        assert client.get("/api/auth/me").status_code == 200
        response = client.post("/api/auth/logout")
        assert not client.cookies
        assert all(
            "Max-Age=0" in c and "Path=/api/auth" in c
            for c in response.headers.get_list("set-cookie")
        )


def test_invalid_signature_and_algorithm(client, cadastro):
    import os

    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    claims = jwt.decode(
        client.cookies["access_token"], options={"verify_signature": False}
    )
    client.cookies.clear()
    for token in (
        jwt.encode(claims, "wrong-key-with-at-least-32-characters", algorithm="HS256"),
        jwt.encode(claims, os.environ["JWT_SECRET"] * 2, algorithm="HS384"),
    ):
        assert (
            client.get(
                "/api/auth/me", headers={"Cookie": f"access_token={token}"}
            ).status_code
            == 401
        )


def test_autenticacao_flow(client, cadastro):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    response = client.post("/api/auth/login", json=cadastro)
    assert response.status_code == 204
    assert response.content == b""
    assert set(client.cookies.keys()) == {"access_token", "refresh_token"}
    for cookie in response.headers.get_list("set-cookie"):
        assert "HttpOnly" in cookie and "SameSite=lax" in cookie
        assert "Domain=" not in cookie and "Secure" not in cookie
        assert "expires=" in cookie
    sessao = client.get("/api/auth/me").json()
    assert sessao["usuario"] == usuario
    assert set(sessao) == {"usuario", "emitida_em", "expira_em"}
    previous_cookies = dict(client.cookies)
    assert client.post("/api/auth/refresh").status_code == 204
    assert all(client.cookies[k] != v for k, v in previous_cookies.items())
    response = client.post("/api/auth/logout")
    assert response.status_code == 204
    assert not client.cookies
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.update(previous_cookies)
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/refresh").status_code == 204


@pytest.mark.parametrize(
    "field,value",
    [
        ("nome", None),
        ("nome", ""),
        ("nome", "  "),
        ("nome", "ab"),
        ("nome", "a" * 126),
        ("senha", "a" * 7),
        ("senha", "a" * 129),
        ("senha", "abcdefgh"),
    ],
)
def test_cadastro_rejects_invalid_data(client, cadastro, field, value):
    if value is None:
        cadastro.pop(field)
    else:
        cadastro[field] = value
    assert client.post("/api/auth/register", json=cadastro).status_code == 422


@pytest.mark.parametrize("nome,senha", [("Ana", "Abcdef1!"), ("a" * 125, "Ab1!" * 32)])
def test_cadastro_accepts_limits(client, cadastro, nome, senha):
    cadastro.update(nome=nome, senha=senha)
    assert client.post("/api/auth/register", json=cadastro).status_code == 201
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_cadastro_rejects_senha_fraca(client, cadastro):
    cadastro["senha"] = "abcdefg1"
    response = client.post("/api/auth/register", json=cadastro)
    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {
                "loc": ["body", "senha"],
                "type": "senha_fraca",
                "msg": "A senha deve conter ao menos uma letra maiúscula e um símbolo.",
            }
        ]
    }


def test_usuario_before_senha_policy_still_authenticates(
    client, cadastro, migrated_database
):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    senha_fraca = "abcdefgh"
    engine = create_engine(migrated_database)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE usuarios SET senha_hash = :hash WHERE id = :id"),
                {
                    "hash": PasswordHash.recommended().hash(senha_fraca),
                    "id": usuario["id"],
                },
            )
    finally:
        engine.dispose()
    cadastro["senha"] = senha_fraca
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_failed_autenticacao_does_not_distinguish_account_from_senha(client, cadastro):
    unknown = client.post("/api/auth/login", json=cadastro)
    client.post("/api/auth/register", json=cadastro)
    cadastro["senha"] = "wrong"
    wrong = client.post("/api/auth/login", json=cadastro)
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json() == {"detail": "E-mail ou senha inválidos."}


@pytest.mark.parametrize("result", [False, True])
def test_unknown_account_verifies_senha_without_authenticating(
    client, cadastro, result
):
    from aegir_hotel.modules.identity.senhas import SenhaService

    verified = []

    class StubSenhaService:
        async def verificar(self, senha, senha_hash=None):
            verified.append(senha.get_secret_value())
            return result

    client.app.dependency_overrides[SenhaService] = StubSenhaService
    try:
        response = client.post("/api/auth/login", json=cadastro)
        assert cadastro["senha"] in verified
        assert response.status_code == 401
        assert response.json() == {"detail": "E-mail ou senha inválidos."}
        assert not response.headers.get_list("set-cookie")
        assert client.get("/api/auth/me").status_code == 401
    finally:
        client.app.dependency_overrides.clear()


def test_email_normalized_on_autenticacao_and_conflict(client, cadastro):
    client.post("/api/auth/register", json=cadastro)
    cadastro["email"] = cadastro["email"].upper()
    conflict = client.post("/api/auth/register", json=cadastro)
    assert conflict.status_code == 409
    assert conflict.json() == {"detail": "E-mail já cadastrado."}
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_identity_errors_have_public_message_without_personal_data():
    from aegir_hotel.core.errors import DomainError
    from aegir_hotel.modules.identity.errors import (
        CredenciaisInvalidas,
        EmailJaCadastrado,
        NaoAutenticado,
    )

    for error, message in (
        (CredenciaisInvalidas(), "E-mail ou senha inválidos."),
        (EmailJaCadastrado(), "E-mail já cadastrado."),
        (NaoAutenticado(), "Autenticação inválida."),
    ):
        assert isinstance(error, DomainError)
        assert str(error) == message


def test_access_without_matching_usuario_uses_payload(client):
    from aegir_hotel.modules.identity.domain import Usuario
    from aegir_hotel.modules.identity.tokens import TokensService

    now = datetime.now(UTC)
    usuario = Usuario(
        id=uuid4(),
        nome="Ana",
        email="ana@example.com",
        criado_em=now,
        atualizado_em=now,
    )
    tokens = TokensService(client.app.state.settings).sign(usuario)
    response = client.get(
        "/api/auth/me", headers={"Cookie": f"access_token={tokens.access}"}
    )
    assert response.status_code == 200
    assert response.json()["usuario"] == usuario.model_dump(mode="json")
    response = client.post(
        "/api/auth/refresh", headers={"Cookie": f"refresh_token={tokens.refresh}"}
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "Autenticação inválida."}


def test_refresh_reflects_current_usuario(client, cadastro, migrated_database):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    client.post("/api/auth/login", json=cadastro)
    engine = create_engine(migrated_database)
    try:
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE usuarios SET nome = 'Ana Renomeada' WHERE id = :id"),
                {"id": usuario["id"]},
            )
    finally:
        engine.dispose()
    # The access token keeps the previous data until it is renewed.
    assert client.get("/api/auth/me").json()["usuario"]["nome"] == usuario["nome"]
    assert client.post("/api/auth/refresh").status_code == 204
    assert client.get("/api/auth/me").json()["usuario"] == {
        **usuario,
        "nome": "Ana Renomeada",
    }
    claims = jwt.decode(
        client.cookies["refresh_token"], options={"verify_signature": False}
    )
    assert "nome" not in claims and "email" not in claims


def test_other_modules_depend_on_sessao(migrated_database, cadastro):
    from typing import Annotated

    from fastapi import Depends

    from aegir_hotel.http.routing import APIRouter
    from aegir_hotel.modules.identity.dependencies import get_session
    from aegir_hotel.modules.identity.domain import Sessao

    router = APIRouter(prefix="/api/reservas")

    @router.get("/minhas")
    async def minhas(
        sessao: Annotated[Sessao, Depends(get_session)],
    ) -> dict[str, str]:
        return {"usuario_id": str(sessao.usuario.id)}

    app = create_app(Settings(database_url=migrated_database, _env_file=None))
    app.include_router(router)
    with TestClient(app, base_url=ORIGIN, headers=HEADERS) as client:
        usuario = client.post("/api/auth/register", json=cadastro).json()
        client.post("/api/auth/login", json=cadastro)
        access = client.cookies["access_token"]
        client.cookies.clear()
        response = client.get("/api/reservas/minhas")
        assert response.status_code == 401
        assert response.json() == {"detail": "Autenticação inválida."}
        response = client.get(
            "/api/reservas/minhas", headers={"Cookie": f"access_token={access}"}
        )
        assert response.json() == {"usuario_id": usuario["id"]}
        schema = app.openapi()["paths"]["/api/reservas/minhas"]["get"]
        assert "parameters" not in schema
        assert schema["security"] == [{"AccessCookie": []}]
        assert (
            "NaoAutenticado"
            in (schema["responses"]["401"]["content"]["application/json"]["examples"])
        )


def test_invalid_tokens_kinds_and_bearer(client, cadastro):
    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    access, refresh = client.cookies["access_token"], client.cookies["refresh_token"]
    client.cookies.clear()
    assert (
        client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {access}"}
        ).status_code
        == 401
    )
    for token in ("invalid", refresh):
        assert (
            client.get(
                "/api/auth/me", headers={"Cookie": f"access_token={token}"}
            ).status_code
            == 401
        )
    for token in ("invalid", access, ""):
        assert (
            client.post(
                "/api/auth/refresh", headers={"Cookie": f"refresh_token={token}"}
            ).status_code
            == 401
        )
    schema = client.get("/openapi.json").json()
    assert "bearer" not in str(schema).lower()


@pytest.fixture
def clock(monkeypatch):
    from aegir_hotel.modules.identity import tokens

    class Clock(datetime):
        instant = datetime.now(UTC).replace(microsecond=0)

        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(cls.instant.timestamp(), tz)

    monkeypatch.setattr(tokens, "datetime", Clock)
    monkeypatch.setattr(jwt.api_jwt, "datetime", Clock)
    return Clock


def test_expiration_and_sliding_refresh(client, cadastro, clock):
    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    old_cookies = dict(client.cookies)
    start = int(clock.instant.timestamp())
    clock.instant += timedelta(minutes=5)
    assert client.get("/api/auth/me").status_code == 401
    clock.instant += timedelta(days=6)
    assert client.post("/api/auth/refresh").status_code == 204
    new_cookies = dict(client.cookies)
    for name, ttl in (("access_token", 300), ("refresh_token", 604800)):
        claims = jwt.decode(new_cookies[name], options={"verify_signature": False})
        assert claims["iat"] == start + 518700
        assert claims["exp"] == start + 518700 + ttl
    # The old refresh token remains valid until it expires.
    client.cookies.clear()
    assert (
        client.post(
            "/api/auth/refresh",
            headers={"Cookie": f"refresh_token={old_cookies['refresh_token']}"},
        ).status_code
        == 204
    )
    clock.instant += timedelta(days=1)
    client.cookies.clear()
    assert (
        client.post(
            "/api/auth/refresh",
            headers={"Cookie": f"refresh_token={old_cookies['refresh_token']}"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/refresh",
            headers={"Cookie": f"refresh_token={new_cookies['refresh_token']}"},
        ).status_code
        == 204
    )


@pytest.mark.parametrize(
    "change",
    [
        {"iss": "other"},
        {"aud": "other"},
        {"sub": "not-a-uuid"},
        {"exp": None},
        {"nome": None},
        {"nome": MISSING},
        {"email": "not-an-email"},
        {"email": MISSING},
        {"criado_em": "not-a-date"},
        {"criado_em": MISSING},
        {"atualizado_em": MISSING},
    ],
)
def test_invalid_claims(client, cadastro, change):
    import os

    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    claims = jwt.decode(
        client.cookies["access_token"], options={"verify_signature": False}
    )
    claims.update(change)
    claims = {key: value for key, value in claims.items() if value is not MISSING}
    token = jwt.encode(claims, os.environ["JWT_SECRET"], algorithm="HS256")
    client.cookies.clear()
    assert (
        client.get(
            "/api/auth/me", headers={"Cookie": f"access_token={token}"}
        ).status_code
        == 401
    )


def test_persisted_hash_and_postgresql_constraints(client, cadastro, migrated_database):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    engine = create_engine(migrated_database)
    try:
        with engine.connect() as connection:
            row = (
                connection.execute(
                    text("SELECT * FROM usuarios WHERE id = :id"), {"id": usuario["id"]}
                )
                .mappings()
                .one()
            )
            assert row["senha_hash"].startswith("$argon2id$")
            assert PasswordHash.recommended().verify(
                cadastro["senha"], row["senha_hash"]
            )
            assert cadastro["senha"] not in str(row)
            assert row["nome"] == usuario["nome"]
            assert row["criado_em"].utcoffset() == timedelta(0)
        for nome, error in ((None, IntegrityError), ("a" * 126, DataError)):
            with pytest.raises(error), engine.begin() as connection:
                connection.execute(
                    text("UPDATE usuarios SET nome = :nome WHERE id = :id"),
                    {"nome": nome, "id": usuario["id"]},
                )
        with engine.begin() as connection:
            # The nome minimum length belongs to the application, not the database.
            connection.execute(
                text("UPDATE usuarios SET nome = 'a' WHERE id = :id"),
                {"id": usuario["id"]},
            )
        with pytest.raises(IntegrityError), engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO usuarios SELECT :id, nome, upper(email), senha_hash, criado_em, atualizado_em FROM usuarios WHERE id = :original"
                ),
                {"id": uuid4(), "original": usuario["id"]},
            )
    finally:
        engine.dispose()


def test_cadastro_without_automatic_autenticacao(client, cadastro):
    response = client.post("/api/auth/register", json=cadastro)
    assert response.status_code == 201, response.text
    usuario = response.json()
    assert usuario["nome"] == "Ána  D'Ávila-Sá"
    assert usuario["email"] == cadastro["email"].lower()
    assert set(usuario) == {"id", "nome", "email", "criado_em", "atualizado_em"}
    assert usuario["criado_em"].endswith("Z")
    assert not response.headers.get_list("set-cookie")
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/register", json=cadastro).status_code == 409
    assert client.get("/health").json() == {"status": "ok"}
