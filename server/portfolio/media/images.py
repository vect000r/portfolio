import threading
import uuid
import warnings
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from portfolio.models import MediaAsset

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 24_000_000
MAX_SIDE = 2560
ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP", "GIF")

Image.MAX_IMAGE_PIXELS = MAX_PIXELS

_one_image_at_a_time = threading.Lock()


class ImageRejected(ValueError):
    pass


def encode_webp(data: bytes) -> tuple[bytes, int, int]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            return _reencode(data)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ImageRejected("The image has too many pixels") from error
    except (UnidentifiedImageError, OSError, SyntaxError) as error:
        raise ImageRejected("Upload a JPEG, PNG, WebP or GIF image") from error


def _reencode(data: bytes) -> tuple[bytes, int, int]:
    with Image.open(BytesIO(data), formats=ALLOWED_FORMATS) as source:
        source.thumbnail((MAX_SIDE, MAX_SIDE))
        upright = ImageOps.exif_transpose(source)
        keeps_profile = upright.mode in ("RGB", "RGBA")
        profile = upright.info.get("icc_profile") if keeps_profile else None
        clean = upright.convert("RGBA" if upright.has_transparency_data else "RGB")
    clean.info.clear()
    output = BytesIO()
    clean.save(output, "WEBP", quality=85, icc_profile=profile)
    return output.getvalue(), clean.width, clean.height


def store_image(session: Session, media_dir: Path, data: bytes, alt: str = "") -> MediaAsset:
    with _one_image_at_a_time:
        encoded, width, height = encode_webp(data)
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
