"""Pixel-art falling cherry petals for the landscape pack."""

from PIL import Image, ImageDraw

from .blocks import _adjust


# Silhouettes suggest petals turning as they fall. Coordinates use a
# 16-pixel grid so their shapes remain legible in the downsampled pack.
_PETALS = (
    ((3, 7), (4, 4), (7, 2), (9, 3), (11, 2), (13, 5), (13, 8), (11, 11), (8, 13), (5, 11)),
    ((3, 8), (5, 5), (8, 3), (11, 3), (13, 5), (12, 8), (9, 11), (6, 12), (4, 11)),
    ((2, 9), (4, 7), (7, 5), (11, 4), (14, 5), (13, 7), (10, 9), (6, 11), (3, 11)),
    ((2, 9), (5, 8), (9, 6), (13, 5), (14, 6), (11, 8), (7, 10), (3, 11)),
    ((3, 7), (5, 4), (8, 3), (11, 4), (13, 7), (12, 10), (9, 12), (6, 11), (4, 9)),
    ((4, 3), (7, 2), (10, 4), (12, 7), (12, 10), (10, 13), (7, 12), (5, 10), (3, 6)),
    ((5, 2), (8, 3), (10, 5), (11, 9), (10, 12), (8, 14), (6, 12), (4, 9), (4, 5)),
    ((3, 5), (6, 3), (9, 3), (12, 5), (13, 8), (11, 10), (8, 12), (5, 11), (3, 9)),
    ((2, 7), (5, 5), (8, 4), (12, 5), (14, 7), (12, 9), (9, 10), (5, 10), (3, 9)),
    ((2, 8), (5, 7), (9, 6), (13, 6), (14, 7), (11, 9), (7, 10), (3, 10)),
    ((4, 4), (7, 3), (10, 4), (12, 6), (13, 9), (11, 12), (8, 13), (5, 11), (3, 8)),
    ((5, 2), (8, 2), (11, 5), (12, 8), (11, 11), (9, 13), (6, 13), (4, 10), (3, 6)),
)


# Five distinct lobes and a warm center distinguish a face-on blossom from
# the single petals, even after the 32px source is downsampled to 16px.
_BLOSSOM = (
    "................",
    "......hh.hh.....",
    ".....hhhhhhh....",
    ".....hppppph....",
    "..hh..ppppp..hh.",
    ".hhhh.ppppp.hhhh",
    ".hpppppsspspppph",
    ".hpppppscsppppph",
    "..hppppscspppph.",
    "...pppssspppp...",
    "...hppp.pppph...",
    "..hppph.hpppph..",
    "..hpph...hppph..",
    "...hh.....hhh...",
    "................",
    "................",
)
_BLOSSOM_COLORS = {
    "h": (255, 201, 214, 255),
    "p": (239, 166, 186, 255),
    "s": (210, 124, 153, 255),
    "c": (246, 204, 132, 255),
}
_BLOSSOM_FRAMES = {
    0: None,
    2: Image.Transpose.ROTATE_90,
    4: Image.Transpose.ROTATE_180,
    6: Image.Transpose.ROTATE_270,
    8: Image.Transpose.FLIP_LEFT_RIGHT,
    10: Image.Transpose.FLIP_TOP_BOTTOM,
}


def generate_particles(seed: int, saturation: float, contrast: float,
                       brightness: float) -> dict[str, Image.Image]:
    """Return deterministic, transparent 32×32 cherry blossom and petal sprites."""
    result = {}
    for index, points in enumerate(_PETALS):
        image = Image.new("RGBA", (16, 16), (236, 160, 182, 0))
        if index in _BLOSSOM_FRAMES:
            for y, row in enumerate(_BLOSSOM):
                for x, pixel in enumerate(row):
                    if pixel != ".":
                        image.putpixel((x, y), _BLOSSOM_COLORS[pixel])
            rotation = _BLOSSOM_FRAMES[index]
            if rotation is not None:
                image = image.transpose(rotation)
        else:
            draw = ImageDraw.Draw(image)
            draw.polygon(points, fill=(239, 166, 186, 255))
            # Highlights and shaded folds stay legible at native particle size.
            if index in (1, 5, 6):
                draw.line((points[0], points[1], points[2]), fill=(255, 201, 214, 255), width=1)
            draw.line((points[-3], points[-2], points[-1]), fill=(210, 124, 153, 255), width=1)
        image = image.resize((32, 32), Image.Resampling.NEAREST)
        result[f"cherry_{index}"] = _adjust(image, saturation, contrast, brightness)
    return result
