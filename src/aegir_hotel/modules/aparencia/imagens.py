"""The re-encoding of the imagens enviadas of the aparência (ADR 0023)."""

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from aegir_hotel.modules.aparencia.domain import LADO_MAXIMO, TAMANHO_MAXIMO, TipoImagem
from aegir_hotel.modules.aparencia.errors import ImagemGrandeDemais, ImagemInvalida

FORMATOS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}

# Checked before decoding: an image small in bytes can be huge in memory.
MAX_PIXELS = 4096 * 4096

WEBP_QUALITY = 85


def regravar(conteudo: bytes, tipo: TipoImagem) -> bytes:
    """Decode the image, shrink it to the tipo and encode a new WebP, without metadata."""

    lado = LADO_MAXIMO[tipo]
    try:
        with Image.open(BytesIO(conteudo), formats=list(FORMATOS.values())) as imagem:
            if imagem.width * imagem.height > MAX_PIXELS:
                raise ImagemInvalida
            # JPEG can decode at a fraction of its size, sparing memory.
            _ = imagem.draft("RGB", (lado, lado))
            # Apply the EXIF orientation before the EXIF is dropped.
            pronta = ImageOps.exif_transpose(imagem)
            pronta = pronta.convert("RGBA" if has_alpha(pronta) else "RGB")
            pronta.thumbnail((lado, lado))
            saida = BytesIO()
            # Without `exif` and `icc_profile`, Pillow writes no metadata.
            pronta.save(saida, "WEBP", quality=WEBP_QUALITY)
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError,
    ) as exc:
        raise ImagemInvalida from exc

    regravada = saida.getvalue()
    if len(regravada) > TAMANHO_MAXIMO[tipo]:
        raise ImagemGrandeDemais
    return regravada


def has_alpha(imagem: Image.Image) -> bool:
    return imagem.mode in ("RGBA", "LA", "PA") or "transparency" in imagem.info
