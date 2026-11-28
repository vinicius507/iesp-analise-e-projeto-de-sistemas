from importlib import import_module
from uuid import uuid4

import pytest
from pwdlib import PasswordHash
from sqlalchemy import create_engine, text

main = import_module("criar_recepcionista").main

SENHA = "Recepcionista-Forte1!"


def set_senhas(monkeypatch, senha=SENHA, confirmacao=None):
    values = iter([senha, senha if confirmacao is None else confirmacao])

    def getpass(prompt):
        return next(values)

    monkeypatch.setattr("criar_recepcionista.getpass.getpass", getpass)


def buscar_usuario(database_url, email):
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return connection.execute(
                text(
                    "SELECT nome, email, senha_hash, perfil FROM usuarios WHERE lower(email) = :email"
                ),
                {"email": email.lower()},
            ).one_or_none()
    finally:
        engine.dispose()


@pytest.mark.integration
def test_cria_recepcionista(monkeypatch, migrated_database):
    email = f"recepcionista-{uuid4()}@example.com"
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    set_senhas(monkeypatch)

    exit_code = main(["--nome", "Ana Souza", "--email", email.upper()])

    assert exit_code == 0
    row = buscar_usuario(migrated_database, email)
    assert row is not None
    assert row.nome == "Ana Souza"
    assert row.email == email
    assert row.perfil == "RECEPCIONISTA"
    assert PasswordHash.recommended().verify(SENHA, row.senha_hash)


@pytest.mark.integration
def test_rejeita_e_mail_existente(monkeypatch, migrated_database):
    email = f"duplicado-{uuid4()}@example.com"
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    set_senhas(monkeypatch)

    assert main(["--nome", "Primeiro", "--email", email]) == 0
    set_senhas(monkeypatch, confirmacao=SENHA)

    assert main(["--nome", "Segundo", "--email", email.upper()]) == 1


def test_rejeita_senhas_diferentes(monkeypatch):
    set_senhas(monkeypatch, confirmacao="Outra-Senha1!")

    assert main(["--nome", "Ana Souza", "--email", "ana@example.com"]) == 1


def test_rejeita_entrada_invalida(monkeypatch):
    set_senhas(monkeypatch)

    assert main(["--nome", "Ana", "--email", "email-invalido"]) == 1


def test_rejeita_senha_fraca(monkeypatch):
    set_senhas(monkeypatch, senha="fraca", confirmacao="fraca")

    assert main(["--nome", "Ana Souza", "--email", "ana@example.com"]) == 1


@pytest.mark.parametrize(
    "argv", [[], ["--nome", "Ana"], ["--email", "ana@example.com"]]
)
def test_rejeita_argumentos_obrigatorios(monkeypatch, argv):
    set_senhas(monkeypatch)

    assert main(argv) == 1


@pytest.mark.integration
def test_recepcionista_autentica_na_api(monkeypatch, client, migrated_database):
    email = f"autenticavel-{uuid4()}@example.com"
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    set_senhas(monkeypatch)

    assert main(["--nome", "Ana Souza", "--email", email.upper()]) == 0

    response = client.post(
        "/api/auth/login",
        json={"email": email, "senha": SENHA},
        headers={"X-CSRF-Protection": "1", "Origin": "http://localhost:8000"},
    )

    assert response.status_code == 204
