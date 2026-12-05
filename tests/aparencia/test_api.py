import random
from io import BytesIO

from PIL import Image


def image(format_="PNG", size=(800, 600), exif=None, mode="RGB"):
    """The bytes of an image of the test, in one colour."""

    output = BytesIO()
    extra = {"exif": exif.tobytes()} if exif is not None else {}
    Image.new(mode, size, "teal" if mode == "RGB" else 128).save(
        output, format_, **extra
    )
    return output.getvalue()


def noise_jpeg(side, quality):
    """A JPEG of seeded noise: small at low quality, large once reencoded."""

    rng = random.Random(7)
    noise = Image.frombytes("RGB", (side, side), rng.randbytes(side * side * 3))
    output = BytesIO()
    noise.save(output, "JPEG", quality=quality)
    return output.getvalue()


DEFAULTS = {"avatar": None, "capa": None, "frase": None}


def upload(client, route, body, content_type="image/png"):
    return client.put(
        f"/api/aparencia/{route}",
        content=body,
        headers={"Content-Type": content_type},
    )


def test_aparencia_starts_with_the_defaults(client, usuario):
    response = client.get("/api/aparencia")

    assert response.status_code == 200
    assert response.json() == DEFAULTS


def test_without_session_returns_401(client):
    assert client.get("/api/aparencia").status_code == 401


def test_patch_chooses_imagens_prontas_and_frase(client, usuario):
    response = client.patch(
        "/api/aparencia",
        json={"avatar": "serpent", "capa": "main-pool", "frase": "  Oi, Milos. "},
    )

    assert response.status_code == 200
    assert response.json() == {
        "avatar": {"codigo": "serpent"},
        "capa": {"codigo": "main-pool"},
        "frase": "Oi, Milos.",
    }


def test_patch_changes_only_the_fields_sent(client, usuario):
    client.patch("/api/aparencia", json={"avatar": "serpent", "frase": "Oi."})

    response = client.patch("/api/aparencia", json={"avatar": "orion"})

    assert response.json()["avatar"] == {"codigo": "orion"}
    assert response.json()["frase"] == "Oi."


def test_patch_null_goes_back_to_the_default(client, usuario):
    client.patch("/api/aparencia", json={"avatar": "serpent", "frase": "Oi."})

    response = client.patch("/api/aparencia", json={"avatar": None, "frase": ""})

    assert response.json() == DEFAULTS


def test_imagem_pronta_of_another_tipo_returns_404(client, usuario):
    # "main-pool" is a capa: it does not serve as avatar.
    response = client.patch("/api/aparencia", json={"avatar": "main-pool"})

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


def test_avatar_is_reencoded_as_webp_of_320_px(client, usuario):
    response = upload(client, "avatar", image(size=(800, 600)))

    assert response.status_code == 200
    assert set(response.json()["avatar"]) == {"enviada_em"}

    read = client.get("/api/aparencia/avatar")
    assert read.status_code == 200
    assert read.headers["content-type"] == "image/webp"
    assert read.headers["cache-control"] == "private, no-cache"
    assert read.headers["x-content-type-options"] == "nosniff"
    with Image.open(BytesIO(read.content)) as webp:
        assert webp.format == "WEBP"
        assert webp.size == (320, 240)


def test_capa_is_reencoded_as_webp_of_960_px(client, usuario):
    response = upload(client, "capa", image("JPEG", size=(1600, 900)))

    assert response.status_code == 200
    read = client.get("/api/aparencia/capa")
    with Image.open(BytesIO(read.content)) as webp:
        assert webp.size == (960, 540)


def test_exif_turns_the_image_and_is_dropped(client, usuario):
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientation: rotate 90 degrees.
    exif[0x8825] = {2: (22.0, 44.0, 0.0)}  # GPS latitude.

    upload(client, "avatar", image("JPEG", size=(800, 600), exif=exif))

    read = client.get("/api/aparencia/avatar")
    with Image.open(BytesIO(read.content)) as webp:
        assert webp.size == (240, 320)
        assert not webp.getexif()


def test_imagem_pronta_replaces_the_imagem_enviada(client, usuario):
    upload(client, "avatar", image())

    client.patch("/api/aparencia", json={"avatar": "serpent"})

    assert client.get("/api/aparencia/avatar").status_code == 404


def test_imagem_enviada_of_another_usuario_is_not_read(client, usuario, outro_usuario):
    upload(client, "capa", image())
    outro_usuario()

    response = client.get("/api/aparencia/capa")

    assert response.status_code == 404
    assert response.json() == {"detail": "Nenhuma imagem enviada."}


def test_avatar_above_100_kb_returns_413(client, usuario):
    response = upload(client, "avatar", b"0" * (100 * 1024 + 1))

    assert response.status_code == 413
    assert response.json() == {
        "detail": "A imagem passa do limite: 100 KB no avatar e 300 KB na capa."
    }


def test_capa_above_300_kb_returns_413(client, usuario):
    response = upload(client, "capa", b"0" * (300 * 1024 + 1))

    assert response.status_code == 413


def test_body_without_content_length_is_refused_while_read(client, usuario):
    # A generator body goes chunked, so only the reading can refuse it.
    chunks = (b"0" * 1024 for _ in range(101))

    response = upload(client, "avatar", chunks)

    assert response.status_code == 413


def test_image_above_the_limit_once_reencoded_returns_413(client, usuario):
    body = noise_jpeg(960, quality=10)
    assert len(body) <= 300 * 1024

    response = upload(client, "capa", body, content_type="image/jpeg")

    assert response.status_code == 413
    assert response.json() == {
        "detail": "A imagem em WebP passa do limite: 100 KB no avatar e 300 KB na capa."
    }


def test_image_above_4096_x_4096_pixels_returns_422(client, usuario):
    body = image(size=(4097, 4096), mode="L")

    response = upload(client, "capa", body)

    assert response.status_code == 422
    assert response.json() == {
        "detail": "A imagem passa do limite de 4096 × 4096 pixels."
    }


def test_unsupported_format_returns_415(client, usuario):
    response = upload(client, "capa", image("GIF"), content_type="image/gif")

    assert response.status_code == 415


def test_bytes_that_are_not_an_image_return_422(client, usuario):
    response = upload(
        client, "capa", b"<svg onload=alert(1)>", content_type="image/png"
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Não foi possível ler a imagem."}
