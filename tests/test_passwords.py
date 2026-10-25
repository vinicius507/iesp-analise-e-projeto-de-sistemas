from fastapi import FastAPI, Request
from pwdlib import PasswordHash

from aegir_hotel.security.passwords import PasswordService


async def test_password_service_argon2_preserves_text_and_verifies_dummy_hash():
    app = FastAPI()
    await PasswordService.initialize(app)
    request = Request({"type": "http", "app": app})
    passwords = PasswordService(request)
    password = " á🙂     "

    password_hash = await passwords.hash(password)
    assert password_hash.startswith("$argon2id$")
    assert PasswordHash.recommended().verify(password, password_hash)
    assert await passwords.verify(password, password_hash)
    assert not await passwords.verify(password.strip(), password_hash)
    assert not await passwords.verify("wrong", password_hash)
    assert not await passwords.verify("", password_hash)

    # Another per-request instance reuses the same application's preparation.
    other_instance = PasswordService(request)
    assert not await other_instance.verify("missing account")
    assert not await other_instance.verify("")
