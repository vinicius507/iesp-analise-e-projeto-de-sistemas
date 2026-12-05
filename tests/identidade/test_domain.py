from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest
from pydantic import ValidationError

from aegir_hotel.modules.identidade.domain import (
    Perfil,
    Sessao,
    Usuario,
    UsuarioComCredenciais,
)


def test_domain_objects_are_immutable_and_hide_senha_hash():
    now = datetime.now(UTC)
    usuario = Usuario(
        id=uuid7(),
        nome="Ana",
        email="ana@example.com",
        perfil=Perfil.CLIENTE,
        criado_em=now,
        atualizado_em=now,
    )
    credenciais = UsuarioComCredenciais(
        usuario=usuario, senha_hash="secret-hash", senha_alterada_em=now
    )
    sessao = Sessao(
        usuario=usuario, emitida_em=now, expira_em=now + timedelta(minutes=5)
    )
    assert "secret-hash" not in repr(credenciais)
    for obj, field, value in (
        (credenciais, "senha_hash", "outro"),
        (usuario, "nome", "Maria"),
        (sessao, "usuario", usuario),
    ):
        with pytest.raises(ValidationError):
            setattr(obj, field, value)


def test_usuario_does_not_apply_cadastro_policy():
    now = datetime.now(UTC)
    usuario = Usuario(
        id=uuid7(),
        nome=" Al ",
        email="al@example.com",
        perfil=Perfil.CLIENTE,
        criado_em=now,
        atualizado_em=now,
    )
    assert usuario.nome == " Al "
