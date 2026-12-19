import uuid
import warnings
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from portfolio.models import MediaAsset

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 12_200_000
MAX_COSTLY_PIXELS = 6_500_000
MAX_SIDE = 2048
ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP", "GIF")

Image.MAX_IMAGE_PIXELS = MAX_PIXELS

_encoder = ThreadPoolExecutor(max_workers=1)


class ImageRejected(ValueError):
    pass


def encode_webp(data: bytes) -> tuple[bytes, int, int]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            return _reencode(data)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ImageRejected("The image has too many pixels") from error
    except ImageRejected:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as error:
        raise ImageRejected("Upload a JPEG, PNG, WebP or GIF image") from error


def encode_in_turn(data: bytes) -> tuple[bytes, int, int]:
    return _encoder.submit(encode_webp, data).result()


def _reencode(data: bytes) -> tuple[bytes, int, int]:
    with Image.open(BytesIO(data), formats=ALLOWED_FORMATS) as source:
        costly = source.format == "WEBP" or source.mode == "CMYK"
        if costly and source.width * source.height > MAX_COSTLY_PIXELS:
            raise ImageRejected("The image has too many pixels")
        source.thumbnail((MAX_SIDE, MAX_SIDE))
        ImageOps.exif_transpose(source, in_place=True)
        keeps_profile = source.mode in ("RGB", "RGBA")
        profile = source.info.get("icc_profile") if keeps_profile else None
        wanted = "RGBA" if source.has_transparency_data else "RGB"
        clean = source if source.mode == wanted else source.convert(wanted)
        clean.info.clear()
        output = BytesIO()
        clean.save(output, "WEBP", quality=85, icc_profile=profile)
        return output.getvalue(), clean.width, clean.height


def store_image(session: Session, media_dir: Path, data: bytes, alt: str = "") -> MediaAsset:
    encoded, width, height = encode_in_turn(data)
    name = f"{uuid.uuid4().hex}.webp"
    media_dir.mkdir(parents=True, exist_ok=True)
    (media_dir / name).write_bytes(encoded)
    asset = MediaAsset(path=name, mime="image/webp", width=width, height=height, alt=alt)
    session.add(asset)
    try:
        session.commit()
    except Exception:
        (media_dir / name).unlink(missing_ok=True)
        raise
    return asset
