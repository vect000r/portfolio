import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

SIZE = (1200, 750)
CELL = (24, 34)
GLYPHS = " ..::-=+*#%@"
BACKGROUND = (10, 6, 18)
INK = (112, 68, 168)
LABEL_BACKGROUND = (48, 22, 82)
PAPER = (255, 255, 255)


def demo_card(seed: str) -> bytes:
    chance = random.Random(seed)
    image = Image.new("RGB", SIZE, BACKGROUND)
    draw = ImageDraw.Draw(image)
    small = ImageFont.load_default(size=26)
    for x in range(0, SIZE[0], CELL[0]):
        for y in range(0, SIZE[1], CELL[1]):
            draw.text((x, y), chance.choice(GLYPHS), font=small, fill=INK)
    large = ImageFont.load_default(size=140)
    center = (SIZE[0] // 2, SIZE[1] // 2)
    left, top, right, bottom = draw.textbbox(center, "DEMO", font=large, anchor="mm")
    draw.rectangle((left - 40, top - 30, right + 40, bottom + 30), fill=LABEL_BACKGROUND)
    draw.text(center, "DEMO", font=large, fill=PAPER, anchor="mm")
    output = BytesIO()
    image.save(output, "PNG")
    return output.getvalue()
