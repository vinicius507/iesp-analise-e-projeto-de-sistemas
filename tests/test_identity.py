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


@pytest.fixture(scope="module")
def migrated_database(database_url):
    import os

    subprocess.run(
        ["uv", "run", "--locked", "alembic", "upgrade", "head"],
        env={
            **os.environ,
            "DATABASE_URL": database_url,
            "JWT_SECRET": "segredo-exclusivo-dos-testes-com-32-caracteres",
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
        "senha": " á🙂     ",
    }


@pytest.mark.parametrize("rota", ["register", "login", "refresh", "logout"])
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": ORIGIN},
        {"X-CSRF-Protection": "1"},
        {"Origin": "https://externo.example", "X-CSRF-Protection": "1"},
        {"Origin": ORIGIN + ".externo.example", "X-CSRF-Protection": "1"},
        {"Origin": "null", "Referer": ORIGIN + "/", "X-CSRF-Protection": "1"},
        {"Origin": "http://localhost:8001", "X-CSRF-Protection": "1"},
    ],
)
def test_escritas_exigem_csrf(client, cadastro, rota, headers):
    client.headers.clear()
    response = client.post(f"/api/auth/{rota}", json=cadastro, headers=headers)
    assert response.status_code == 403


@pytest.mark.parametrize("rota", ["register", "login"])
def test_corpo_exige_json(client, cadastro, rota):
    assert client.post(f"/api/auth/{rota}", data=cadastro).status_code == 415


@pytest.mark.parametrize("rota", ["register", "login"])
def test_csrf_tem_precedencia_sobre_formato_do_corpo(client, cadastro, rota):
    client.headers.clear()
    response = client.post(f"/api/auth/{rota}", data=cadastro)
    assert response.status_code == 403
    assert response.json() == {"detail": "Verificação CSRF inválida."}


def test_referer_permite_cadastro(client, cadastro):
    client.headers.clear()
    response = client.post(
        "/api/auth/register",
        json=cadastro,
        headers={"Referer": ORIGIN + "/cadastro?teste=1", "X-CSRF-Protection": "1"},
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


def test_assinatura_e_algoritmo_invalidos(client, cadastro):
    import os

    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    claims = jwt.decode(
        client.cookies["access_token"], options={"verify_signature": False}
    )
    client.cookies.clear()
    for token in (
        jwt.encode(
            claims, "chave-incorreta-com-pelo-menos-32-caracteres", algorithm="HS256"
        ),
        jwt.encode(claims, os.environ["JWT_SECRET"] * 2, algorithm="HS384"),
    ):
        assert (
            client.get(
                "/api/auth/me", headers={"Cookie": f"access_token={token}"}
            ).status_code
            == 401
        )


def test_fluxo_autenticacao(client, cadastro):
    usuario = client.post("/api/auth/register", json=cadastro).json()
    response = client.post("/api/auth/login", json=cadastro)
    assert response.status_code == 204
    assert response.content == b""
    assert set(client.cookies.keys()) == {"access_token", "refresh_token"}
    for cookie in response.headers.get_list("set-cookie"):
        assert "HttpOnly" in cookie and "SameSite=lax" in cookie
        assert "Domain=" not in cookie and "Secure" not in cookie
        assert "expires=" in cookie
    assert client.get("/api/auth/me").json() == usuario
    anteriores = dict(client.cookies)
    assert client.post("/api/auth/refresh").status_code == 204
    assert all(client.cookies[k] != v for k, v in anteriores.items())
    response = client.post("/api/auth/logout")
    assert response.status_code == 204
    assert not client.cookies
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.update(anteriores)
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/refresh").status_code == 204


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("nome", None),
        ("nome", ""),
        ("nome", "  "),
        ("nome", "ab"),
        ("nome", "a" * 126),
        ("senha", "a" * 7),
        ("senha", "a" * 129),
    ],
)
def test_cadastro_rejeita_dados_invalidos(client, cadastro, campo, valor):
    if valor is None:
        cadastro.pop(campo)
    else:
        cadastro[campo] = valor
    assert client.post("/api/auth/register", json=cadastro).status_code == 422


@pytest.mark.parametrize("nome,senha", [("Ana", "a" * 8), ("a" * 125, "a" * 128)])
def test_cadastro_aceita_limites(client, cadastro, nome, senha):
    cadastro.update(nome=nome, senha=senha)
    assert client.post("/api/auth/register", json=cadastro).status_code == 201
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_login_invalido_nao_distingue_conta_de_senha(client, cadastro):
    inexistente = client.post("/api/auth/login", json=cadastro)
    client.post("/api/auth/register", json=cadastro)
    cadastro["senha"] = "errada"
    incorreta = client.post("/api/auth/login", json=cadastro)
    assert inexistente.status_code == incorreta.status_code == 401
    assert (
        inexistente.json()
        == incorreta.json()
        == {"detail": "E-mail ou senha inválidos."}
    )


@pytest.mark.parametrize("resultado", [False, True])
def test_conta_inexistente_verifica_senha_sem_autenticar(client, cadastro, resultado):
    from aegir_hotel.security.passwords import PasswordService

    verificadas = []

    class SenhaControlada:
        async def verify(self, password, password_hash=None):
            verificadas.append(password)
            return resultado

    client.app.dependency_overrides[PasswordService] = SenhaControlada
    try:
        response = client.post("/api/auth/login", json=cadastro)
        assert cadastro["senha"] in verificadas
        assert response.status_code == 401
        assert response.json() == {"detail": "E-mail ou senha inválidos."}
        assert not response.headers.get_list("set-cookie")
        assert client.get("/api/auth/me").status_code == 401
    finally:
        client.app.dependency_overrides.clear()


def test_email_normalizado_no_login_e_conflito(client, cadastro):
    client.post("/api/auth/register", json=cadastro)
    cadastro["email"] = cadastro["email"].upper()
    conflito = client.post("/api/auth/register", json=cadastro)
    assert conflito.status_code == 409
    assert conflito.json() == {"detail": "E-mail já cadastrado."}
    assert client.post("/api/auth/login", json=cadastro).status_code == 204


def test_erros_de_identidade_tem_mensagem_publica_sem_dados_pessoais():
    from aegir_hotel.core.errors import DomainError
    from aegir_hotel.modules.identity.errors import (
        CredenciaisInvalidas,
        EmailJaCadastrado,
        NaoAutorizado,
    )

    for erro, mensagem in (
        (CredenciaisInvalidas(), "E-mail ou senha inválidos."),
        (EmailJaCadastrado(), "E-mail já cadastrado."),
        (NaoAutorizado(), "Autenticação inválida."),
    ):
        assert isinstance(erro, DomainError)
        assert str(erro) == mensagem


@pytest.mark.parametrize("rota,tipo", [("me", "access"), ("refresh", "refresh")])
def test_autenticacao_sem_usuario_correspondente(client, rota, tipo):
    from aegir_hotel.security.tokens import Tokens

    token = getattr(Tokens(client.app.state.settings).sign(uuid4()), tipo)
    response = client.request(
        "GET" if rota == "me" else "POST",
        f"/api/auth/{rota}",
        headers={"Cookie": f"{tipo}_token={token}"},
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "Autenticação inválida."}


def test_tokens_invalidos_tipos_e_bearer(client, cadastro):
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
    for token in ("invalido", refresh):
        assert (
            client.get(
                "/api/auth/me", headers={"Cookie": f"access_token={token}"}
            ).status_code
            == 401
        )
    for token in ("invalido", access, ""):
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
    from aegir_hotel.security import tokens

    class Clock(datetime):
        instante = datetime.now(UTC).replace(microsecond=0)

        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(cls.instante.timestamp(), tz)

    monkeypatch.setattr(tokens, "datetime", Clock)
    monkeypatch.setattr(jwt.api_jwt, "datetime", Clock)
    return Clock


def test_expiracao_e_renovacao_deslizante(client, cadastro, clock):
    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    antigos = dict(client.cookies)
    inicio = int(clock.instante.timestamp())
    clock.instante += timedelta(minutes=5)
    assert client.get("/api/auth/me").status_code == 401
    clock.instante += timedelta(days=6)
    assert client.post("/api/auth/refresh").status_code == 204
    novos = dict(client.cookies)
    for nome, prazo in (("access_token", 300), ("refresh_token", 604800)):
        claims = jwt.decode(novos[nome], options={"verify_signature": False})
        assert claims["iat"] == inicio + 518700
        assert claims["exp"] == inicio + 518700 + prazo
    # O refresh antigo continua válido dentro de seu prazo.
    client.cookies.clear()
    assert (
        client.post(
            "/api/auth/refresh",
            headers={"Cookie": f"refresh_token={antigos['refresh_token']}"},
        ).status_code
        == 204
    )
    clock.instante += timedelta(days=1)
    client.cookies.clear()
    assert (
        client.post(
            "/api/auth/refresh",
            headers={"Cookie": f"refresh_token={antigos['refresh_token']}"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/refresh",
            headers={"Cookie": f"refresh_token={novos['refresh_token']}"},
        ).status_code
        == 204
    )


@pytest.mark.parametrize(
    "alteracao",
    [
        {"iss": "outro"},
        {"aud": "outro"},
        {"sub": "nao-e-uuid"},
        {"exp": None},
    ],
)
def test_claims_invalidas(client, cadastro, alteracao):
    import os

    client.post("/api/auth/register", json=cadastro)
    client.post("/api/auth/login", json=cadastro)
    claims = jwt.decode(
        client.cookies["access_token"], options={"verify_signature": False}
    )
    claims.update(alteracao)
    token = jwt.encode(claims, os.environ["JWT_SECRET"], algorithm="HS256")
    client.cookies.clear()
    assert (
        client.get(
            "/api/auth/me", headers={"Cookie": f"access_token={token}"}
        ).status_code
        == 401
    )


def test_persistencia_hash_e_restricoes_postgresql(client, cadastro, migrated_database):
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
        for nome, erro in ((None, IntegrityError), ("a" * 126, DataError)):
            with pytest.raises(erro), engine.begin() as connection:
                connection.execute(
                    text("UPDATE usuarios SET nome = :nome WHERE id = :id"),
                    {"nome": nome, "id": usuario["id"]},
                )
        with engine.begin() as connection:
            # O mínimo do nome pertence à aplicação, não ao banco.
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


def test_cadastro_sem_login_automatico(client, cadastro):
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
