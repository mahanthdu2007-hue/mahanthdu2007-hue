"""Writes ascii.txt, the art on the left of the card. Run by hand, only when the art changes.

  python make_ascii.py            -> an "M" monogram
  python make_ascii.py photo.jpg  -> your photo (plain background, face filling the frame)

Needs: pip install pillow
"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

COLS, ROWS = 44, 27
RAMP = " .:-=+*#%@"


def monogram():
    """An extruded M: a dim copy repeated diagonally, with a bright face on top."""
    size = 900
    img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(img)
    for path in ("C:/Windows/Fonts/ariblk.ttf", "DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(path, 760)
            break
        except OSError:
            continue
    for step in range(110, 0, -2):
        draw.text((400 + step, 450 + step), "M", font=font, fill=45 + (110 - step) // 2, anchor="mm")
    draw.text((400, 450), "M", font=font, fill=255, anchor="mm")
    return img.crop(img.getbbox())


def photo(path):
    img = ImageOps.exif_transpose(Image.open(path)).convert("L")
    img = ImageOps.fit(img, (880, 1080), centering=(0.5, 0.35))
    return ImageOps.autocontrast(img, cutoff=2)


img = photo(sys.argv[1]) if len(sys.argv) > 1 else monogram()
img = img.resize((COLS, ROWS), Image.LANCZOS)
lines = [
    "".join(RAMP[img.getpixel((x, y)) * (len(RAMP) - 1) // 255] for x in range(COLS)).rstrip()
    for y in range(ROWS)
]
with open("ascii.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
