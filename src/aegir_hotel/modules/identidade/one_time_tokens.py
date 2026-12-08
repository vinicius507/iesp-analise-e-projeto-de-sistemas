from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe

VALIDADE_TOKEN = timedelta(minutes=30)


def gerar_token() -> str:
    return token_urlsafe(32)


def gerar_hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()
