from fastapi import FastAPI, Request
from pwdlib import PasswordHash

from aegir_hotel.security.passwords import SenhaService


async def test_senha_service_argon2_preserva_texto_e_verifica_hash_ficticio():
    app = FastAPI()
    await SenhaService.initialize(app)
    request = Request({"type": "http", "app": app})
    senhas = SenhaService(request)
    senha = " á🙂     "

    senha_hash = await senhas.gerar_hash(senha)
    assert senha_hash.startswith("$argon2id$")
    assert PasswordHash.recommended().verify(senha, senha_hash)
    assert await senhas.verificar(senha, senha_hash)
    assert not await senhas.verificar(senha.strip(), senha_hash)
    assert not await senhas.verificar("errada", senha_hash)
    assert not await senhas.verificar("", senha_hash)

    # Outra instância por requisição utiliza a preparação da mesma aplicação.
    outra_instancia = SenhaService(request)
    assert not await outra_instancia.verificar("conta inexistente")
    assert not await outra_instancia.verificar("")
