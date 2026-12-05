from io import BytesIO

from PIL import Image


def imagem(formato="PNG", tamanho=(800, 600), exif=None):
    """The bytes of an image of the test, in one colour."""

    saida = BytesIO()
    extra = {"exif": exif.tobytes()} if exif is not None else {}
    Image.new("RGB", tamanho, "teal").save(saida, formato, **extra)
    return saida.getvalue()


PADRAO = {"foto_perfil": None, "capa": None, "frase": None}


def enviar(client, rota, conteudo, content_type="image/png"):
    return client.put(
        f"/api/aparencia/{rota}",
        content=conteudo,
        headers={"Content-Type": content_type},
    )


def test_aparencia_starts_with_the_defaults(client, usuario):
    response = client.get("/api/aparencia")

    assert response.status_code == 200
    assert response.json() == PADRAO


def test_without_session_returns_401(client):
    assert client.get("/api/aparencia").status_code == 401


def test_patch_chooses_imagens_prontas_and_frase(client, usuario):
    response = client.patch(
        "/api/aparencia",
        json={"foto_perfil": "serpent", "capa": "main-pool", "frase": "  Oi, Milos. "},
    )

    assert response.status_code == 200
    assert response.json() == {
        "foto_perfil": {"imagem_pronta": "serpent", "enviada_em": None},
        "capa": {"imagem_pronta": "main-pool", "enviada_em": None},
        "frase": "Oi, Milos.",
    }


def test_patch_changes_only_the_fields_sent(client, usuario):
    client.patch("/api/aparencia", json={"foto_perfil": "serpent", "frase": "Oi."})

    response = client.patch("/api/aparencia", json={"foto_perfil": "orion"})

    assert response.json()["foto_perfil"]["imagem_pronta"] == "orion"
    assert response.json()["frase"] == "Oi."


def test_patch_null_goes_back_to_the_default(client, usuario):
    client.patch("/api/aparencia", json={"foto_perfil": "serpent", "frase": "Oi."})

    response = client.patch("/api/aparencia", json={"foto_perfil": None, "frase": ""})

    assert response.json() == PADRAO


def test_imagem_pronta_of_another_tipo_returns_404(client, usuario):
    # "main-pool" is a capa: it does not serve as foto de perfil.
    response = client.patch("/api/aparencia", json={"foto_perfil": "main-pool"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Imagem pronta não encontrada."}


def test_frase_above_80_characters_returns_422(client, usuario):
    response = client.patch("/api/aparencia", json={"frase": "a" * 81})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "frase"]


def test_patch_requires_json(client, usuario):
    response = client.patch(
        "/api/aparencia", content="frase=Oi", headers={"Content-Type": "text/plain"}
    )

    assert response.status_code == 415


def test_foto_perfil_is_reencoded_as_webp_of_320_px(client, usuario):
    response = enviar(client, "foto-perfil", imagem(tamanho=(800, 600)))

    assert response.status_code == 200
    foto = response.json()["foto_perfil"]
    assert foto["imagem_pronta"] is None
    assert foto["enviada_em"]

    lida = client.get("/api/aparencia/foto-perfil")
    assert lida.status_code == 200
    assert lida.headers["content-type"] == "image/webp"
    assert lida.headers["cache-control"] == "private, no-cache"
    assert lida.headers["x-content-type-options"] == "nosniff"
    with Image.open(BytesIO(lida.content)) as webp:
        assert webp.format == "WEBP"
        assert webp.size == (320, 240)


def test_capa_is_reencoded_as_webp_of_960_px(client, usuario):
    response = enviar(client, "capa", imagem("JPEG", tamanho=(1600, 900)))

    assert response.status_code == 200
    lida = client.get("/api/aparencia/capa")
    with Image.open(BytesIO(lida.content)) as webp:
        assert webp.size == (960, 540)


def test_exif_turns_the_image_and_is_dropped(client, usuario):
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientation: rotate 90 degrees.
    exif[0x8825] = {2: (22.0, 44.0, 0.0)}  # GPS latitude.

    enviar(client, "foto-perfil", imagem("JPEG", tamanho=(800, 600), exif=exif))

    lida = client.get("/api/aparencia/foto-perfil")
    with Image.open(BytesIO(lida.content)) as webp:
        assert webp.size == (240, 320)
        assert not webp.getexif()


def test_imagem_pronta_replaces_the_imagem_enviada(client, usuario):
    enviar(client, "foto-perfil", imagem())

    client.patch("/api/aparencia", json={"foto_perfil": "serpent"})

    assert client.get("/api/aparencia/foto-perfil").status_code == 404


def test_imagem_enviada_of_another_usuario_is_not_read(client, usuario, outro_usuario):
    enviar(client, "capa", imagem())
    outro_usuario()

    response = client.get("/api/aparencia/capa")

    assert response.status_code == 404
    assert response.json() == {"detail": "Nenhuma imagem enviada."}


def test_image_above_the_limit_returns_413(client, usuario):
    response = enviar(client, "foto-perfil", b"0" * (100 * 1024 + 1))

    assert response.status_code == 413


def test_unsupported_format_returns_415(client, usuario):
    response = enviar(client, "capa", imagem("GIF"), content_type="image/gif")

    assert response.status_code == 415


def test_bytes_that_are_not_an_image_return_422(client, usuario):
    response = enviar(
        client, "capa", b"<svg onload=alert(1)>", content_type="image/png"
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Não foi possível ler a imagem."}
