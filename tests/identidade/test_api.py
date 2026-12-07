import socket
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DataError, IntegrityError

from aegir_hotel.core.config import Settings
from aegir_hotel.modules.identidade.senhas import SenhaService

MISSING = object()
EXPECTED_COOKIE_PATHS = {"access_token": "/api", "refresh_token": "/api/auth"}


def set_cookie_paths(response):
    paths = {}
    for cookie in response.headers.get_list("set-cookie"):
        name = cookie.split("=", 1)[0]
        attributes = dict(
            part.strip().split("=", 1) for part in cookie.split(";")[1:] if "=" in part
        )
        paths[name] = attributes["Path"]
    return paths


@pytest.mark.parametrize(
    "route",
    ["register", "login", "forgot-password", "reset-password", "confirm-email"],
)
def test_body_requires_json(client, cadastro, route):
    assert client.post(f"/api/auth/{route}", data=cadastro).status_code == 415


@pytest.mark.parametrize("origin", ["https://localhost:8000", "HTTPS://localhost:8000"])
def test_cookies_https(make_app, migrated_database, cadastro, origin):
    settings = Settings(
        database_url=migrated_database,
        auth_origin=origin,
        auth_allow_local_http=False,
        _env_file=None,
    )
    with TestClient(make_app(settings), base_url=origin) as client:
        client.post("/api/auth/register", json=cadastro)
        response = client.post("/api/auth/login", json=cadastro)
        assert response.status_code == 204
        for cookie in response.headers.get_list("set-cookie"):
            assert "Secure" in cookie and "HttpOnly" in cookie
            assert "Domain=" not in cookie
        assert set_cookie_paths(response) == EXPECTED_COOKIE_PATHS
        assert client.get("/api/auth/me").status_code == 200
        response = client.post("/api/auth/logout")
        assert not client.cookies
        assert all("Max-Age=0" in c for c in response.headers.get_list("set-cookie"))
        assert set_cookie_paths(response) == EXPECTED_COOKIE_PATHS


def test_access_cookie_reaches_all_api_routes(client, cadastro):
    client.post("/api/auth/register", json=cadastro)
    assert set_cookie_paths(client.post("/api/auth/login", json=cadastro)) == (
        EXPECTED_COOKIE_PATHS
    )
    assert set_cookie_paths(client.post("/api/auth/refresh")) == EXPECTED_COOKIE_PATHS
    response = client.get("/api/health")
    assert response.status_code == 200
    sent = response.request.headers.get("cookie", "")
    assert f"access_token={client.cookies['access_token']}" in sent
    assert "refresh_token=" not in sent
    assert client.get("/api/auth/me").status_code == 200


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
    from aegir_hotel.modules.identidade.senhas import SenhaService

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
        client.app.dependency_overrides.pop(SenhaService)


def test_cadastro_gets_uuidv7_and_utc_instants_from_database(client, cadastro):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    assert UUID(usuario["id"]).version == 7
    client.post("/api/auth/login", json=cadastro)
    sessao = client.get("/api/auth/me").json()
    for value in (usuario, sessao["usuario"]):
        criado_em = datetime.fromisoformat(value["criado_em"])
        assert criado_em.utcoffset() == timedelta(0)
        assert datetime.fromisoformat(value["atualizado_em"]) == criado_em


def test_email_normalized_on_autenticacao_and_conflict(client, cadastro):
    client.post("/api/auth/register", json=cadastro)
    cadastro["email"] = cadastro["email"].upper()
    conflict = client.post("/api/auth/register", json=cadastro)
    assert conflict.status_code == 409
    assert conflict.json() == {"detail": "E-mail já cadastrado."}
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_access_without_matching_usuario_uses_payload(client, settings):
    from aegir_hotel.modules.identidade.domain import Usuario
    from aegir_hotel.modules.identidade.tokens import TokensService

    now = datetime.now(UTC)
    usuario = Usuario(
        id=uuid4(),
        nome="Ana",
        email="ana@example.com",
        criado_em=now,
        atualizado_em=now,
    )
    tokens = TokensService(settings).sign(usuario)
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


def test_access_with_legacy_perfil_claim_authenticates(client, cadastro):
    import os

    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    claims = jwt.decode(
        client.cookies["access_token"], options={"verify_signature": False}
    )
    token = jwt.encode(
        {**claims, "perfil": "CLIENTE"}, os.environ["JWT_SECRET"], algorithm="HS256"
    )
    client.cookies.clear()

    response = client.get("/api/auth/me", headers={"Cookie": f"access_token={token}"})

    assert response.status_code == 200
    assert "perfil" not in response.json()["usuario"]


def test_other_modules_depend_on_sessao(make_app, settings, cadastro):
    from aegir_hotel.http.routing import APIRouter
    from aegir_hotel.modules.identidade.dependencies import SessaoAtual

    router = APIRouter(prefix="/api/reservas")

    @router.get("/minhas")
    async def minhas(sessao: SessaoAtual) -> dict[str, str]:
        return {"usuario_id": str(sessao.usuario.id)}

    app = make_app(settings)
    app.include_router(router)
    with TestClient(app, base_url=settings.auth_origin) as client:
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
    schema = client.get("/api/openapi.json").json()
    assert "bearer" not in str(schema).lower()


def test_expiration_and_sliding_refresh(client, cadastro, clock):
    client.post("/api/auth/register", json=cadastro)
    clock.instant += timedelta(minutes=1)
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
            assert row["criado_em"] == datetime.fromisoformat(usuario["criado_em"])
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
                    "INSERT INTO usuarios (id, nome, email, senha_hash) "
                    "SELECT :id, nome, upper(email), senha_hash FROM usuarios WHERE id = :original"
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
    assert set(usuario) == {
        "id",
        "nome",
        "email",
        "criado_em",
        "atualizado_em",
    }
    assert usuario["criado_em"].endswith("Z")
    assert not response.headers.get_list("set-cookie")
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/register", json=cadastro).status_code == 409
    assert client.get("/api/health").json() == {"status": "ok"}


NOVA_SENHA = "Nova-senha-forte1"
TOKEN_INVALIDO = {"detail": "Token de recuperação inválido ou expirado."}


def solicitar_token(client, emails, email):
    response = client.post("/api/auth/forgot-password", json={"email": email})
    assert response.status_code == 204
    return emails[-1].token


def redefinir(client, token, senha=NOVA_SENHA):
    return client.post(
        "/api/auth/reset-password", json={"token": token, "senha": senha}
    )


def test_recuperacao_de_senha_flow(client, cadastro, emails):
    client.post("/api/auth/register", json=cadastro)

    response = client.post(
        "/api/auth/forgot-password", json={"email": cadastro["email"]}
    )
    assert response.status_code == 204
    assert response.content == b""
    assert not response.headers.get_list("set-cookie")

    response = redefinir(client, emails[-1].token)
    assert response.status_code == 204
    assert response.content == b""
    assert not response.headers.get_list("set-cookie")
    assert client.get("/api/auth/me").status_code == 401

    credenciais = {"email": cadastro["email"], "senha": NOVA_SENHA}
    assert client.post("/api/auth/login", json=credenciais).status_code == 204
    client.cookies.clear()
    assert client.post("/api/auth/login", json=cadastro).status_code == 401


def test_solicitacao_without_cadastro_responds_the_same_and_sends_nothing(
    client, emails
):
    response = client.post(
        "/api/auth/forgot-password", json={"email": "sem-cadastro@example.com"}
    )
    assert response.status_code == 204
    assert response.content == b""
    assert emails == []


def test_solicitacao_rejects_malformed_email(client, emails):
    response = client.post("/api/auth/forgot-password", json={"email": "not-an-email"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "email_invalid"
    assert emails == []


def test_solicitacao_ignores_email_case(client, cadastro, emails):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    solicitar_token(client, emails, cadastro["email"].upper())
    assert emails[-1].to == usuario["email"]


def test_email_has_nome_link_validade_and_how_to_ignore(client, cadastro, emails):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    token = solicitar_token(client, emails, cadastro["email"])
    email = emails[-1]
    assert email.to == usuario["email"]
    assert "Recuperação de senha" in email.subject
    assert usuario["nome"] in email.body
    assert f"http://localhost:8000/redefinir-senha#token={token}" in email.body
    assert "30 minutos" in email.body
    assert "ignore esta mensagem" in email.body


def test_token_lasts_30_minutes(client, cadastro, emails, execute_sql):
    client.post("/api/auth/register", json=cadastro)
    solicitar_token(client, emails, cadastro["email"])
    [(duration,)] = execute_sql("SELECT expira_em - now() FROM recuperacoes_senha")
    assert timedelta(minutes=29) < duration <= timedelta(minutes=30)


def test_unknown_token_is_rejected(client):
    response = redefinir(client, "token-desconhecido")
    assert response.status_code == 400
    assert response.json() == TOKEN_INVALIDO


def test_expired_token_is_rejected(client, cadastro, emails, execute_sql):
    client.post("/api/auth/register", json=cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    execute_sql("UPDATE recuperacoes_senha SET expira_em = now() - interval '1 second'")
    response = redefinir(client, token)
    assert response.status_code == 400
    assert response.json() == TOKEN_INVALIDO
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_token_works_only_once(client, cadastro, emails):
    client.post("/api/auth/register", json=cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, token).status_code == 204
    response = redefinir(client, token, "Outra-senha-forte2")
    assert response.status_code == 400
    assert response.json() == TOKEN_INVALIDO
    credenciais = {"email": cadastro["email"], "senha": NOVA_SENHA}
    assert client.post("/api/auth/login", json=credenciais).status_code == 204


@pytest.mark.parametrize(
    "senha", ["abcdefg1", "Aa1!", "Ab1!" * 33], ids=["weak", "short", "long"]
)
def test_invalid_senha_does_not_consume_token(client, cadastro, emails, senha):
    client.post("/api/auth/register", json=cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    response = redefinir(client, token, senha)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "senha"]
    assert redefinir(client, token).status_code == 204


@pytest.mark.parametrize(
    "body", [{}, {"token": "t"}, {"token": 1, "senha": NOVA_SENHA}]
)
def test_redefinicao_rejects_invalid_input(client, body):
    assert client.post("/api/auth/reset-password", json=body).status_code == 422


def test_redefinicao_accepts_the_current_senha(client, cadastro, emails):
    cadastro["senha"] = NOVA_SENHA
    client.post("/api/auth/register", json=cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, token, NOVA_SENHA).status_code == 204
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_new_solicitacao_keeps_earlier_tokens_valid(client, cadastro, emails):
    client.post("/api/auth/register", json=cadastro)
    first = solicitar_token(client, emails, cadastro["email"])
    second = solicitar_token(client, emails, cadastro["email"])
    assert first != second
    assert redefinir(client, first).status_code == 204


def test_redefinicao_invalidates_other_open_tokens(client, cadastro, emails):
    client.post("/api/auth/register", json=cadastro)
    first = solicitar_token(client, emails, cadastro["email"])
    second = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, second).status_code == 204
    response = redefinir(client, first, "Outra-senha-forte2")
    assert response.status_code == 400
    assert response.json() == TOKEN_INVALIDO


def test_invalidated_token_is_not_recorded_as_used(
    client, cadastro, emails, execute_sql
):
    client.post("/api/auth/register", json=cadastro)
    solicitar_token(client, emails, cadastro["email"])
    token = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, token).status_code == 204
    [(used, unused)] = execute_sql(
        "SELECT count(utilizado_em), count(*) - count(utilizado_em) "
        "FROM recuperacoes_senha"
    )
    assert (used, unused) == (1, 1)


def test_redefinicao_keeps_tokens_of_other_usuarios(client, cadastro, emails):
    outro = {**cadastro, "email": f"outro-{uuid4()}@example.com"}
    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/register", json=outro)
    token = solicitar_token(client, emails, cadastro["email"])
    token_outro = solicitar_token(client, emails, outro["email"])
    assert redefinir(client, token).status_code == 204
    assert redefinir(client, token_outro).status_code == 204
    assert client.post("/api/auth/login", json=cadastro).status_code == 401


def test_redefinicao_updates_atualizado_em(client, cadastro, emails, execute_sql):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    token = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, token).status_code == 204
    [(atualizado_em, senha_alterada_em)] = execute_sql(
        "SELECT atualizado_em, senha_alterada_em FROM usuarios WHERE id = :id",
        id=usuario["id"],
    )
    assert atualizado_em > datetime.fromisoformat(usuario["atualizado_em"])
    assert senha_alterada_em == atualizado_em


def set_senha_alterada_after_refresh_iat(client, execute_sql, usuario_id, offset):
    claims = jwt.decode(
        client.cookies["refresh_token"], options={"verify_signature": False}
    )
    execute_sql(
        "UPDATE usuarios SET senha_alterada_em = "
        "to_timestamp(:iat) + CAST(:offset AS interval) WHERE id = :id",
        iat=claims["iat"],
        offset=offset,
        id=usuario_id,
    )


def test_refresh_issued_before_senha_change_is_rejected(client, cadastro, execute_sql):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    client.post("/api/auth/login", json=cadastro)
    set_senha_alterada_after_refresh_iat(client, execute_sql, usuario["id"], "1 second")
    response = client.post("/api/auth/refresh")
    assert response.status_code == 401
    assert response.json() == {"detail": "Autenticação inválida."}


def test_refresh_issued_in_the_same_second_of_senha_change_is_accepted(
    client, cadastro, execute_sql
):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    client.post("/api/auth/login", json=cadastro)
    set_senha_alterada_after_refresh_iat(
        client, execute_sql, usuario["id"], "0.999 second"
    )
    assert client.post("/api/auth/refresh").status_code == 204


def test_redefinicao_rejects_old_refresh_but_keeps_issued_access(
    client, cadastro, emails, execute_sql
):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    client.post("/api/auth/login", json=cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, token).status_code == 204
    set_senha_alterada_after_refresh_iat(client, execute_sql, usuario["id"], "1 second")
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/refresh").status_code == 401


def test_login_right_after_redefinicao_can_refresh(client, cadastro, emails):
    client.post("/api/auth/register", json=cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, token).status_code == 204
    credenciais = {"email": cadastro["email"], "senha": NOVA_SENHA}
    assert client.post("/api/auth/login", json=credenciais).status_code == 204
    assert client.post("/api/auth/refresh").status_code == 204


def test_delivery_failure_keeps_the_response_and_logs_no_personal_data(
    make_app, migrated_database, cadastro, caplog
):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        closed_port = sock.getsockname()[1]
    settings = Settings(
        database_url=migrated_database,
        smtp_host="127.0.0.1",
        smtp_port=closed_port,
        _env_file=None,
    )
    with TestClient(make_app(settings), base_url=settings.auth_origin) as client:
        client.post("/api/auth/register", json=cadastro)
        response = client.post(
            "/api/auth/forgot-password", json={"email": cadastro["email"]}
        )
    assert response.status_code == 204
    assert "E-mail delivery failed" in caplog.text
    assert cadastro["email"].lower() not in caplog.text.lower()
    assert "redefinir-senha" not in caplog.text


SENHA_ATUAL_INCORRETA = {"detail": "Senha atual incorreta."}


def registrar_e_autenticar(client, cadastro):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    assert client.post("/api/auth/login", json=cadastro).status_code == 204
    return usuario


def trocar_senha(client, senha_atual, senha_nova=NOVA_SENHA):
    return client.post(
        "/api/auth/change-password",
        json={"senha_atual": senha_atual, "senha_nova": senha_nova},
    )


def test_alteracao_de_nome_flow(client, cadastro):
    usuario = registrar_e_autenticar(client, cadastro)
    previous_cookies = dict(client.cookies)
    response = client.patch("/api/auth/me", json={"nome": "  Beatriz Lima  "})
    assert response.status_code == 200
    alterado = response.json()
    assert alterado["nome"] == "Beatriz Lima"
    assert alterado["id"] == usuario["id"]
    assert alterado["email"] == usuario["email"]
    assert alterado["criado_em"] == usuario["criado_em"]
    assert datetime.fromisoformat(alterado["atualizado_em"]) > datetime.fromisoformat(
        usuario["atualizado_em"]
    )
    assert set_cookie_paths(response) == EXPECTED_COOKIE_PATHS
    assert all(client.cookies[k] != v for k, v in previous_cookies.items())
    assert client.get("/api/auth/me").json()["usuario"] == alterado


def test_alteracao_de_nome_accepts_the_same_nome(client, cadastro):
    usuario = registrar_e_autenticar(client, cadastro)
    response = client.patch("/api/auth/me", json={"nome": usuario["nome"]})
    assert response.status_code == 200
    alterado = response.json()
    assert alterado["nome"] == usuario["nome"]
    assert datetime.fromisoformat(alterado["atualizado_em"]) > datetime.fromisoformat(
        usuario["atualizado_em"]
    )


def test_alteracao_de_nome_ignores_extra_fields(client, cadastro):
    usuario = registrar_e_autenticar(client, cadastro)
    response = client.patch(
        "/api/auth/me", json={"nome": "Beatriz Lima", "email": "outro@example.com"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == usuario["email"]


@pytest.mark.parametrize("nome", ["Ana", "a" * 125])
def test_alteracao_de_nome_accepts_limits(client, cadastro, nome):
    registrar_e_autenticar(client, cadastro)
    assert client.patch("/api/auth/me", json={"nome": nome}).status_code == 200


@pytest.mark.parametrize(
    ("body", "error_type"),
    [
        ({}, "missing"),
        ({"nome": "ab"}, "string_too_short"),
        ({"nome": "  "}, "string_too_short"),
        ({"nome": "a" * 126}, "string_too_long"),
    ],
)
def test_alteracao_de_nome_rejects_invalid_nome(client, cadastro, body, error_type):
    registrar_e_autenticar(client, cadastro)
    response = client.patch("/api/auth/me", json=body)
    assert response.status_code == 422
    assert [error["type"] for error in response.json()["detail"]] == [error_type]


@pytest.mark.parametrize(
    "method,route,body",
    [
        ("PATCH", "/api/auth/me", {"nome": "Beatriz Lima"}),
        ("POST", "/api/auth/change-password", {"senha_atual": "x", "senha_nova": "y"}),
        (
            "POST",
            "/api/auth/change-email",
            {"email": "x@example.com", "senha_atual": "x"},
        ),
    ],
)
def test_alteracoes_da_conta_require_sessao_and_json(
    client, cadastro, method, route, body
):
    response = client.request(method, route, json=body)
    assert response.status_code == 401
    assert response.json() == {"detail": "Autenticação inválida."}
    registrar_e_autenticar(client, cadastro)
    response = client.request(method, route, content=b"nome=Ana")
    assert response.status_code == 415


def test_alteracao_de_nome_of_a_removed_usuario_is_unauthenticated(
    client, cadastro, execute_sql
):
    usuario = registrar_e_autenticar(client, cadastro)
    execute_sql("DELETE FROM usuarios WHERE id = :id", id=usuario["id"])
    response = client.patch("/api/auth/me", json={"nome": "Beatriz Lima"})
    assert response.status_code == 401
    assert not response.headers.get_list("set-cookie")


def test_troca_de_senha_flow(client, cadastro):
    registrar_e_autenticar(client, cadastro)
    previous_cookies = dict(client.cookies)
    response = trocar_senha(client, cadastro["senha"])
    assert response.status_code == 204
    assert response.content == b""
    assert set_cookie_paths(response) == EXPECTED_COOKIE_PATHS
    assert all(client.cookies[k] != v for k, v in previous_cookies.items())
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/refresh").status_code == 204
    antigas = {"email": cadastro["email"], "senha": cadastro["senha"]}
    novas = {"email": cadastro["email"], "senha": NOVA_SENHA}
    assert client.post("/api/auth/login", json=antigas).status_code == 401
    assert client.post("/api/auth/login", json=novas).status_code == 204


def test_troca_de_senha_with_wrong_senha_atual_changes_nothing(client, cadastro):
    registrar_e_autenticar(client, cadastro)
    previous_cookies = dict(client.cookies)
    response = trocar_senha(client, "Senha-errada1")
    assert response.status_code == 403
    assert response.json() == SENHA_ATUAL_INCORRETA
    assert not response.headers.get_list("set-cookie")
    assert dict(client.cookies) == previous_cookies
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_troca_de_senha_with_wrong_senha_atual_keeps_open_recuperacoes(
    client, cadastro, emails
):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    assert trocar_senha(client, "Senha-errada1").status_code == 403
    assert redefinir(client, token).status_code == 204


@pytest.mark.parametrize("senha_atual", ["x", "x" * 128])
def test_troca_de_senha_checks_senha_atual_at_its_limits(client, cadastro, senha_atual):
    registrar_e_autenticar(client, cadastro)
    response = trocar_senha(client, senha_atual)
    assert response.status_code == 403
    assert response.json() == SENHA_ATUAL_INCORRETA


@pytest.mark.parametrize(
    "body",
    [
        {"senha_nova": NOVA_SENHA},
        {"senha_atual": "", "senha_nova": NOVA_SENHA},
        {"senha_atual": "a" * 129, "senha_nova": NOVA_SENHA},
        {"senha_atual": "qualquer"},
        {"senha_atual": "qualquer", "senha_nova": "abcdefg1"},
        {"senha_atual": "qualquer", "senha_nova": "Ab1!" * 32 + "x"},
    ],
)
def test_troca_de_senha_rejects_invalid_input(client, cadastro, body):
    registrar_e_autenticar(client, cadastro)
    assert client.post("/api/auth/change-password", json=body).status_code == 422
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_troca_de_senha_accepts_senha_atual_before_senha_policy(
    client, cadastro, execute_sql
):
    usuario = registrar_e_autenticar(client, cadastro)
    senha_fraca = "abcdefgh"
    execute_sql(
        "UPDATE usuarios SET senha_hash = :hash WHERE id = :id",
        hash=PasswordHash.recommended().hash(senha_fraca),
        id=usuario["id"],
    )
    assert trocar_senha(client, senha_fraca).status_code == 204


def test_troca_de_senha_refuses_older_refresh_and_keeps_the_new_one(
    client, cadastro, clock, monkeypatch
):
    from aegir_hotel.modules.identidade import service

    registrar_e_autenticar(client, cadastro)
    refresh_antigo = client.cookies["refresh_token"]
    clock.instant += timedelta(seconds=2)
    monkeypatch.setattr(service, "datetime", clock)
    assert trocar_senha(client, cadastro["senha"]).status_code == 204
    assert client.post("/api/auth/refresh").status_code == 204
    client.cookies.clear()
    client.cookies.update({"refresh_token": refresh_antigo})
    assert client.post("/api/auth/refresh").status_code == 401


def test_troca_de_senha_stores_the_instant_of_the_new_tokens(
    client, cadastro, execute_sql
):
    usuario = registrar_e_autenticar(client, cadastro)
    assert trocar_senha(client, cadastro["senha"]).status_code == 204
    claims = jwt.decode(
        client.cookies["refresh_token"], options={"verify_signature": False}
    )
    ((senha_alterada_em, atualizado_em),) = execute_sql(
        "SELECT senha_alterada_em, atualizado_em FROM usuarios WHERE id = :id",
        id=usuario["id"],
    )
    assert int(senha_alterada_em.timestamp()) == claims["iat"]
    assert atualizado_em == senha_alterada_em


def test_troca_de_senha_invalidates_open_recuperacoes(client, cadastro, emails):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_token(client, emails, cadastro["email"])
    assert trocar_senha(client, cadastro["senha"]).status_code == 204
    response = redefinir(client, token, senha="Outra-senha-forte1")
    assert response.status_code == 400
    assert response.json() == TOKEN_INVALIDO


TOKEN_CONFIRMACAO_INVALIDO = {
    "detail": "Token de confirmação de e-mail inválido ou expirado."
}
EMAIL_JA_CADASTRADO = {"detail": "E-mail já cadastrado."}


def novo_email():
    return f"Bia-{uuid4()}@Example.com"


def alterar_email(client, email, senha_atual):
    return client.post(
        "/api/auth/change-email", json={"email": email, "senha_atual": senha_atual}
    )


def solicitar_confirmacao(client, emails, cadastro, email):
    assert alterar_email(client, email, cadastro["senha"]).status_code == 204
    sent = next(sent for sent in reversed(emails) if sent.to == email.lower())
    return sent.confirmation_token


def confirmar_email(client, token):
    return client.post("/api/auth/confirm-email", json={"token": token})


def registrar_outro(client, cadastro):
    other = {**cadastro, "email": f"outro-{uuid4()}@example.com"}
    return client.post("/api/auth/register", json=other).json()


def test_alteracao_de_email_flow(client, cadastro, emails):
    usuario = registrar_e_autenticar(client, cadastro)
    email = novo_email()
    response = alterar_email(client, email, cadastro["senha"])
    assert response.status_code == 204
    assert response.content == b""
    assert not response.headers.get_list("set-cookie")
    assert [sent.to for sent in emails] == [email.lower(), usuario["email"]]
    old = {"email": cadastro["email"], "senha": cadastro["senha"]}
    new = {"email": email, "senha": cadastro["senha"]}
    assert client.post("/api/auth/login", json=new).status_code == 401
    assert client.post("/api/auth/login", json=old).status_code == 204

    response = confirmar_email(client, emails[0].confirmation_token)
    assert response.status_code == 204
    assert response.content == b""
    assert not response.headers.get_list("set-cookie")
    assert client.post("/api/auth/refresh").status_code == 204
    changed = client.get("/api/auth/me").json()["usuario"]
    assert changed["id"] == usuario["id"]
    assert changed["email"] == email.lower()
    assert datetime.fromisoformat(changed["atualizado_em"]) > datetime.fromisoformat(
        usuario["atualizado_em"]
    )
    client.cookies.clear()
    assert client.post("/api/auth/login", json=old).status_code == 401
    assert client.post("/api/auth/login", json=new).status_code == 204


def test_solicitacao_sends_token_to_novo_email_and_aviso_to_current(
    client, cadastro, emails
):
    usuario = registrar_e_autenticar(client, cadastro)
    email = f"bia-{uuid4()}@example.com"
    assert alterar_email(client, email, cadastro["senha"]).status_code == 204
    confirmation, notice = emails
    token = confirmation.confirmation_token
    assert confirmation.to == email
    assert "Confirmação de e-mail" in confirmation.subject
    assert usuario["nome"] in confirmation.body
    assert f"http://localhost:8000/confirmar-email#token={token}" in confirmation.body
    assert "30 minutos" in confirmation.body
    assert "ignore esta mensagem" in confirmation.body
    assert notice.to == usuario["email"]
    assert "Alteração de e-mail" in notice.subject
    assert usuario["nome"] in notice.body
    assert "b***@example.com" in notice.body
    assert email not in notice.body
    assert token not in notice.body
    assert "troque a sua senha" in notice.body


@pytest.mark.parametrize("owner", ["other", "own"])
def test_solicitacao_to_an_email_in_use_responds_the_same_and_sends_nothing(
    client, cadastro, emails, execute_sql, owner
):
    other = registrar_outro(client, cadastro)
    registrar_e_autenticar(client, cadastro)
    in_use = other["email"] if owner == "other" else cadastro["email"]
    response = alterar_email(client, in_use.upper(), cadastro["senha"])
    assert response.status_code == 204
    assert response.content == b""
    assert emails == []
    [(alteracoes,)] = execute_sql("SELECT count(*) FROM alteracoes_email")
    assert alteracoes == 0


@pytest.mark.parametrize("owner", ["other", "own"])
def test_solicitacao_to_an_email_in_use_invalidates_open_alteracoes(
    client, cadastro, emails, owner
):
    # Otherwise the open token would tell whether the e-mail has an account.
    other = registrar_outro(client, cadastro)
    registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    in_use = other["email"] if owner == "other" else cadastro["email"]
    assert alterar_email(client, in_use, cadastro["senha"]).status_code == 204
    response = confirmar_email(client, token)
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO


@pytest.mark.parametrize("owner", ["other", "own"])
def test_solicitacao_to_an_email_in_use_with_wrong_senha_atual_is_forbidden(
    client, cadastro, emails, owner
):
    other = registrar_outro(client, cadastro)
    registrar_e_autenticar(client, cadastro)
    in_use = other["email"] if owner == "other" else cadastro["email"]
    response = alterar_email(client, in_use, "Senha-errada1")
    assert response.status_code == 403
    assert response.json() == SENHA_ATUAL_INCORRETA
    assert emails == []


def test_solicitacao_with_wrong_senha_atual_changes_nothing(client, cadastro, emails):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    sent = len(emails)
    response = alterar_email(client, novo_email(), "Senha-errada1")
    assert response.status_code == 403
    assert response.json() == SENHA_ATUAL_INCORRETA
    assert not response.headers.get_list("set-cookie")
    assert len(emails) == sent
    assert confirmar_email(client, token).status_code == 204


def test_solicitacao_refuses_a_senha_changed_during_the_check(
    client, cadastro, emails, execute_sql
):
    usuario = registrar_e_autenticar(client, cadastro)

    class SenhaChangedDuringCheck(SenhaService):
        async def verificar(self, senha, senha_hash=None):
            result = await super().verificar(senha, senha_hash)
            execute_sql(
                "UPDATE usuarios SET senha_alterada_em = now() WHERE id = :id",
                id=usuario["id"],
            )
            return result

    client.app.dependency_overrides[SenhaService] = SenhaChangedDuringCheck
    response = alterar_email(client, novo_email(), cadastro["senha"])
    assert response.status_code == 403
    assert response.json() == SENHA_ATUAL_INCORRETA
    assert emails == []
    [(alteracoes,)] = execute_sql("SELECT count(*) FROM alteracoes_email")
    assert alteracoes == 0


@pytest.mark.parametrize("senha_atual", ["x", "x" * 128])
def test_solicitacao_checks_senha_atual_at_its_limits(
    client, cadastro, emails, senha_atual
):
    registrar_e_autenticar(client, cadastro)
    response = alterar_email(client, novo_email(), senha_atual)
    assert response.status_code == 403
    assert response.json() == SENHA_ATUAL_INCORRETA
    assert emails == []


@pytest.mark.parametrize(
    ("body", "error_type"),
    [
        ({"senha_atual": "qualquer"}, "missing"),
        ({"email": "not-an-email", "senha_atual": "qualquer"}, "email_invalid"),
        ({"email": "bia@example.com"}, "missing"),
        ({"email": "bia@example.com", "senha_atual": ""}, "too_short"),
        ({"email": "bia@example.com", "senha_atual": "a" * 129}, "too_long"),
    ],
)
def test_solicitacao_rejects_invalid_input(client, cadastro, emails, body, error_type):
    registrar_e_autenticar(client, cadastro)
    response = client.post("/api/auth/change-email", json=body)
    assert response.status_code == 422
    assert [error["type"] for error in response.json()["detail"]] == [error_type]
    assert emails == []


def test_solicitacao_of_a_removed_usuario_is_unauthenticated(
    client, cadastro, emails, execute_sql
):
    usuario = registrar_e_autenticar(client, cadastro)
    execute_sql("DELETE FROM usuarios WHERE id = :id", id=usuario["id"])
    response = alterar_email(client, novo_email(), cadastro["senha"])
    assert response.status_code == 401
    assert emails == []


def test_solicitacao_invalidates_open_alteracoes(client, cadastro, emails):
    registrar_e_autenticar(client, cadastro)
    first = solicitar_confirmacao(client, emails, cadastro, novo_email())
    email = novo_email()
    second = solicitar_confirmacao(client, emails, cadastro, email)
    response = confirmar_email(client, first)
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO
    assert confirmar_email(client, second).status_code == 204
    credenciais = {"email": email, "senha": cadastro["senha"]}
    assert client.post("/api/auth/login", json=credenciais).status_code == 204


def test_confirmacao_de_email_invalidates_other_open_alteracoes(
    client, cadastro, emails, execute_sql
):
    usuario = registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    # The lock leaves at most one open alteração; the insert checks the
    # invalidation anyway.
    other_token = "other-open-token"
    execute_sql(
        "INSERT INTO alteracoes_email (usuario_id, novo_email, token_hash, expira_em)"
        " VALUES (:id, :email, encode(sha256(convert_to(:token, 'UTF8')), 'hex'),"
        " now() + interval '30 minutes')",
        id=usuario["id"],
        email=f"outro-{uuid4()}@example.com",
        token=other_token,
    )
    assert confirmar_email(client, token).status_code == 204
    response = confirmar_email(client, other_token)
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO


def test_confirmacao_de_email_token_lasts_30_minutes(
    client, cadastro, emails, execute_sql
):
    registrar_e_autenticar(client, cadastro)
    solicitar_confirmacao(client, emails, cadastro, novo_email())
    [(duration,)] = execute_sql("SELECT expira_em - now() FROM alteracoes_email")
    assert timedelta(minutes=29) < duration <= timedelta(minutes=30)


def test_confirmacao_de_email_token_works_only_once(client, cadastro, emails):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    assert confirmar_email(client, token).status_code == 204
    response = confirmar_email(client, token)
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO


def test_confirmacao_de_email_rejects_unknown_token(client):
    response = confirmar_email(client, "token-desconhecido")
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO


def test_confirmacao_de_email_rejects_expired_token(
    client, cadastro, emails, execute_sql
):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    execute_sql("UPDATE alteracoes_email SET expira_em = now() - interval '1 second'")
    response = confirmar_email(client, token)
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_confirmacao_de_email_conflict_does_not_consume_the_token(
    client, cadastro, emails, execute_sql
):
    registrar_e_autenticar(client, cadastro)
    email = novo_email()
    token = solicitar_confirmacao(client, emails, cadastro, email)
    other = client.post(
        "/api/auth/register", json={**cadastro, "email": email.upper()}
    ).json()
    response = confirmar_email(client, token)
    assert response.status_code == 409
    assert response.json() == EMAIL_JA_CADASTRADO
    execute_sql("DELETE FROM usuarios WHERE id = :id", id=other["id"])
    assert confirmar_email(client, token).status_code == 204


@pytest.mark.parametrize(
    ("body", "error_type"), [({}, "missing"), ({"token": 1}, "string_type")]
)
def test_confirmacao_de_email_rejects_invalid_input(client, body, error_type):
    response = client.post("/api/auth/confirm-email", json=body)
    assert response.status_code == 422
    assert [error["type"] for error in response.json()["detail"]] == [error_type]


def test_troca_de_senha_invalidates_open_alteracoes_de_email(client, cadastro, emails):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    assert trocar_senha(client, cadastro["senha"]).status_code == 204
    response = confirmar_email(client, token)
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO


def test_redefinicao_de_senha_invalidates_open_alteracoes_de_email(
    client, cadastro, emails
):
    registrar_e_autenticar(client, cadastro)
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    recuperacao = solicitar_token(client, emails, cadastro["email"])
    assert redefinir(client, recuperacao).status_code == 204
    response = confirmar_email(client, token)
    assert response.status_code == 400
    assert response.json() == TOKEN_CONFIRMACAO_INVALIDO


def test_confirmacao_de_email_invalidates_open_recuperacoes(client, cadastro, emails):
    registrar_e_autenticar(client, cadastro)
    recuperacao = solicitar_token(client, emails, cadastro["email"])
    token = solicitar_confirmacao(client, emails, cadastro, novo_email())
    assert confirmar_email(client, token).status_code == 204
    response = redefinir(client, recuperacao)
    assert response.status_code == 400
    assert response.json() == TOKEN_INVALIDO


def test_solicitacao_delivery_failure_keeps_the_response(
    make_app, migrated_database, cadastro, caplog
):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        closed_port = sock.getsockname()[1]
    settings = Settings(
        database_url=migrated_database,
        smtp_host="127.0.0.1",
        smtp_port=closed_port,
        _env_file=None,
    )
    with TestClient(make_app(settings), base_url=settings.auth_origin) as client:
        registrar_e_autenticar(client, cadastro)
        response = alterar_email(client, novo_email(), cadastro["senha"])
    assert response.status_code == 204
    assert "E-mail delivery failed" in caplog.text
    assert "confirmar-email" not in caplog.text
