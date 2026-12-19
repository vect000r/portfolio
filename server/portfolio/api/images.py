from portfolio.models import MediaAsset
from portfolio.schemas.content import ImageRead


def image_read(asset: MediaAsset | None) -> ImageRead | None:
    if asset is None:
        return None
    return ImageRead(
        url=f"/media/{asset.path}", width=asset.width, height=asset.height, alt=asset.alt
    )
