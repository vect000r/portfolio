import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

SIZE = (1200, 750)
CELL = (24, 34)
GLYPHS = " ..::-=+*#%@"
BACKGROUND = (0, 0, 0)
INK = (75, 29, 143)
LABEL_BACKGROUND = (22, 10, 41)
PAPER = (255, 255, 255)
LABEL_SIZE = 140
LABEL_MARGIN = 160


def ascii_card(seed: str, label: str, size: tuple[int, int] = SIZE) -> bytes:
    chance = random.Random(seed)
    image = Image.new("RGB", size, BACKGROUND)
    draw = ImageDraw.Draw(image)
    small = ImageFont.load_default(size=26)
    for x in range(0, size[0], CELL[0]):
        for y in range(0, size[1], CELL[1]):
            draw.text((x, y), chance.choice(GLYPHS), font=small, fill=INK)
    large = _fitting_font(draw, label, size[0] - LABEL_MARGIN)
    center = (size[0] // 2, size[1] // 2)
    left, top, right, bottom = draw.textbbox(center, label, font=large, anchor="mm")
    draw.rectangle((left - 40, top - 30, right + 40, bottom + 30), fill=LABEL_BACKGROUND)
    draw.text(center, label, font=large, fill=PAPER, anchor="mm")
    output = BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def _fitting_font(draw: ImageDraw.ImageDraw, label: str, width: int) -> ImageFont.FreeTypeFont:
    size = LABEL_SIZE
    font = ImageFont.load_default(size=size)
    while size > 24 and draw.textlength(label, font=font) > width:
        size -= 8
        font = ImageFont.load_default(size=size)
    return font
