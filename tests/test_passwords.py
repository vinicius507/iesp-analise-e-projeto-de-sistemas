from fastapi import FastAPI, Request
from pwdlib import PasswordHash

from aegir_hotel.security.passwords import PasswordService


async def test_senha_service_argon2_preserva_texto_e_verifica_hash_ficticio():
    app = FastAPI()
    await PasswordService.initialize(app)
    request = Request({"type": "http", "app": app})
    senhas = PasswordService(request)
    senha = " á🙂     "

    senha_hash = await senhas.hash(senha)
    assert senha_hash.startswith("$argon2id$")
    assert PasswordHash.recommended().verify(senha, senha_hash)
    assert await senhas.verify(senha, senha_hash)
    assert not await senhas.verify(senha.strip(), senha_hash)
    assert not await senhas.verify("errada", senha_hash)
    assert not await senhas.verify("", senha_hash)

    # Outra instância por requisição utiliza a preparação da mesma aplicação.
    outra_instancia = PasswordService(request)
    assert not await outra_instancia.verify("conta inexistente")
    assert not await outra_instancia.verify("")
