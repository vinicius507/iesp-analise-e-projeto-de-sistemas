"""The reencoding of the imagens enviadas of the aparência (ADR 0023)."""

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from aegir_hotel.modules.aparencia.domain import (
    MAX_PIXELS,
    MAX_SIDE_PX,
    MAX_SIZE_BYTES,
    TipoImagem,
)
from aegir_hotel.modules.aparencia.errors import (
    ImagemComPixelsDemais,
    ImagemGrandeDemais,
    ImagemInvalida,
)

FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}

WEBP_QUALITY = 85


def reencode(conteudo: bytes, tipo: TipoImagem) -> bytes:
    """Decode the image, shrink it to the tipo and encode a new WebP, without metadata."""

    side = MAX_SIDE_PX[tipo]
    try:
        with Image.open(BytesIO(conteudo), formats=list(FORMATS.values())) as source:
            if source.width * source.height > MAX_PIXELS:
                raise ImagemComPixelsDemais
            # JPEG can decode at a fraction of its size, sparing memory.
            _ = source.draft("RGB", (side, side))
            # Apply the EXIF orientation before the EXIF is dropped.
            image = ImageOps.exif_transpose(source)
            image = image.convert("RGBA" if has_alpha(image) else "RGB")
            image.thumbnail((side, side))
            output = BytesIO()
            # Without `exif` and `icc_profile`, Pillow writes no metadata.
            image.save(output, "WEBP", quality=WEBP_QUALITY)
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError,
    ) as exc:
        raise ImagemInvalida from exc

    reencoded = output.getvalue()
    if len(reencoded) > MAX_SIZE_BYTES[tipo]:
        raise ImagemGrandeDemais
    return reencoded


def has_alpha(image: Image.Image) -> bool:
    return image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
