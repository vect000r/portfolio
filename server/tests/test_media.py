import threading
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from zlib import compress, crc32

import pytest
from PIL import Image

from portfolio.media import images


def picture(fmt="PNG", size=(40, 30), mode="RGB", **options):
    output = BytesIO()
    Image.new(mode, size).save(output, fmt, **options)
    return output.getvalue()


@pytest.fixture
def signed(admin):
    admin.sign_in()
    return admin


def upload(signed, data, **params):
    return signed.client.post(
        "/api/admin/media", content=data, params=params, headers=signed.write_headers()
    )


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP", "GIF"])
def test_uploads_become_webp_files_with_long_caching(signed, fmt):
    response = upload(signed, picture(fmt), alt=" Demo card ")

    assert response.status_code == 201
    body = response.json()
    assert (body["width"], body["height"], body["alt"]) == (40, 30, "Demo card")
    served = signed.client.get(body["url"])
    assert served.headers["content-type"] == "image/webp"
    assert "immutable" in served.headers["cache-control"]
    assert Image.open(BytesIO(served.content)).format == "WEBP"


def test_exif_is_applied_then_removed(signed):
    exif = Image.Exif()
    exif[0x0112] = 6
    exif[0x010F] = "SecretCamera"

    body = upload(signed, picture("JPEG", exif=exif)).json()

    stored = signed.client.get(body["url"]).content
    assert (body["width"], body["height"]) == (30, 40)
    assert b"SecretCamera" not in stored
    assert not Image.open(BytesIO(stored)).getexif()


def test_transparency_is_kept(signed):
    body = upload(signed, picture(mode="RGBA")).json()

    assert Image.open(BytesIO(signed.client.get(body["url"]).content)).mode == "RGBA"


def test_large_images_are_scaled_down(signed):
    body = upload(signed, picture(size=(5000, 1000))).json()

    assert (body["width"], body["height"]) == (2048, 410)


@pytest.mark.parametrize(
    "data",
    [b"", b"not an image", b"<svg xmlns='http://www.w3.org/2000/svg'/>", picture("BMP")],
)
def test_other_files_are_rejected(signed, data):
    assert upload(signed, data).status_code == 422
    assert not list(signed.client.app.state.settings.media_dir.glob("*"))


def test_truncated_images_are_rejected(signed):
    assert upload(signed, picture("JPEG", size=(400, 300))[:200]).status_code == 422


@pytest.mark.parametrize(
    ("fmt", "mode", "size"),
    [
        ("PNG", "1", (4000, 3100)),
        ("WEBP", "RGB", (3000, 2200)),
        ("JPEG", "CMYK", (3000, 2200)),
    ],
)
def test_too_many_pixels_are_rejected(signed, fmt, mode, size):
    response = upload(signed, picture(fmt, size=size, mode=mode))

    assert response.status_code == 422
    assert response.json()["detail"] == "The image has too many pixels"


def test_phone_sized_photos_are_accepted(signed):
    body = upload(signed, picture("JPEG", size=(4032, 3024))).json()

    assert (body["width"], body["height"]) == (2048, 1536)


def test_oversized_png_metadata_is_rejected(signed):
    chunk = b"zTXt" + b"k\0\0" + compress(b"a" * 2_000_000)
    framed = (len(chunk) - 4).to_bytes(4, "big") + chunk + crc32(chunk).to_bytes(4, "big")
    png = picture()

    assert upload(signed, png[:33] + framed + png[33:]).status_code == 422


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "GIF"])
def test_appended_script_is_dropped(signed, fmt):
    data = picture(fmt) + b"<script>alert(1)</script>"

    body = upload(signed, data).json()

    assert b"<script>" not in signed.client.get(body["url"]).content


def test_oversized_uploads_are_refused(signed):
    data = b"x" * (images.MAX_UPLOAD_BYTES + 1)

    assert upload(signed, data).status_code == 413


def test_uploaded_image_can_be_used_by_a_project(signed):
    image_id = upload(signed, picture()).json()["id"]
    project = {
        "title": "Demo",
        "slug": "demo",
        "short_description": "Short",
        "live_url": "https://example.com",
        "image_id": image_id,
    }

    created = signed.client.post(
        "/api/admin/projects", json=project, headers=signed.write_headers()
    )

    assert created.json()["image"]["url"].startswith("/media/")


@pytest.mark.parametrize("name", ["missing.webp", "a" * 32 + ".webp", "..%2Fapp.db"])
def test_unknown_media_names_are_404(signed, name):
    assert signed.client.get(f"/media/{name}").status_code == 404


def test_uploads_are_encoded_on_one_thread(monkeypatch):
    seen = []
    monkeypatch.setattr(images, "encode_webp", lambda data: seen.append(threading.get_ident()))

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(images.encode_in_turn, [b""] * 8))

    assert len(set(seen)) == 1
