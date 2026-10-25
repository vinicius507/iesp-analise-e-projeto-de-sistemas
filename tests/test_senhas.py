from fastapi import FastAPI, Request
from pwdlib import PasswordHash

from aegir_hotel.modules.identity.domain import Senha
from aegir_hotel.modules.identity.senhas import SenhaService


async def test_senha_service_argon2_preserves_text_and_verifies_dummy_hash():
    app = FastAPI()
    await SenhaService.initialize(app)
    request = Request({"type": "http", "app": app})
    senhas = SenhaService(request)
    senha = " á🙂     "

    senha_hash = await senhas.gerar_hash(Senha(senha))
    assert senha_hash.startswith("$argon2id$")
    assert PasswordHash.recommended().verify(senha, senha_hash)
    assert await senhas.verificar(Senha(senha), senha_hash)
    assert not await senhas.verificar(Senha(senha.strip()), senha_hash)
    assert not await senhas.verificar(Senha("wrong"), senha_hash)
    assert not await senhas.verificar(Senha(""), senha_hash)

    # Another per-request instance reuses the same application's preparation.
    other_instance = SenhaService(request)
    assert not await other_instance.verificar(Senha("missing account"))
    assert not await other_instance.verificar(Senha(""))
