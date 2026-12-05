from uuid import uuid4

import pytest

CAMPOS = (
    "tema",
    "cursor",
    "cor_cursor",
    "efeito_toque",
    "cor_toque",
    "foco",
    "cor_foco",
    "fonte",
    "tamanho_texto",
    "alto_contraste",
    "foco_reforcado",
    "rodape",
    "formato_fotos",
)

NENHUMA = dict.fromkeys(CAMPOS)


def autenticar(client):
    cadastro = {
        "nome": "Ana Souza",
        "email": f"ana-{uuid4()}@example.com",
        "senha": "Senha-de-teste1",
    }
    usuario = client.post("/api/auth/register", json=cadastro).json()
    assert client.post("/api/auth/login", json=cadastro).status_code == 204
    return usuario


@pytest.fixture
def usuario(client):
    return autenticar(client)


def test_preferencias_start_null(client, usuario):
    response = client.get("/api/preferencias")

    assert response.status_code == 200
    assert response.json() == NENHUMA


def test_without_session_returns_401(client):
    assert client.get("/api/preferencias").status_code == 401


def test_patch_stores_the_preferencias_sent(client, usuario):
    response = client.patch(
        "/api/preferencias",
        json={"tema": "dark", "fonte": "easy", "alto_contraste": True},
    )

    assert response.status_code == 200
    assert response.json() == NENHUMA | {
        "tema": "dark",
        "fonte": "easy",
        "alto_contraste": True,
    }
    assert client.get("/api/preferencias").json() == response.json()


def test_patch_changes_only_the_preferencias_sent(client, usuario):
    client.patch("/api/preferencias", json={"tema": "dark", "fonte": "easy"})

    response = client.patch("/api/preferencias", json={"fonte": "modern"})

    assert response.json()["tema"] == "dark"
    assert response.json()["fonte"] == "modern"


def test_patch_null_hands_the_preferencia_back_to_the_device(client, usuario):
    client.patch("/api/preferencias", json={"tema": "dark", "fonte": "easy"})

    response = client.patch("/api/preferencias", json={"tema": None})

    assert response.json() == NENHUMA | {"fonte": "easy"}


def test_preferencias_of_another_usuario_are_not_shared(client, usuario):
    client.patch("/api/preferencias", json={"tema": "dark"})
    autenticar(client)

    assert client.get("/api/preferencias").json() == NENHUMA


def test_unknown_code_returns_422(client, usuario):
    response = client.patch("/api/preferencias", json={"cursor": "arrow"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "cursor"]


def test_unknown_field_returns_422(client, usuario):
    # Performance choices stay on the device: the API does not take them.
    response = client.patch("/api/preferencias", json={"rolagem_suave": True})

    assert response.status_code == 422


def test_patch_requires_json(client, usuario):
    response = client.patch(
        "/api/preferencias", content="tema=dark", headers={"Content-Type": "text/plain"}
    )

    assert response.status_code == 415
