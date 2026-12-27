"""Deterministic Nether minerals and their material masks."""

from __future__ import annotations

import hashlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


_SIZE = 32


def _rng(seed: int, name: str) -> np.random.Generator:
    digest = hashlib.blake2b(f"{seed}:{name}".encode(), digest_size=16).digest()
    return np.random.default_rng(int.from_bytes(digest, "big"))


def _ore(seed: int, name: str, base: Image.Image, quartz: bool) -> tuple[Image.Image, Image.Image]:
    """Inset angular crystal shards or small gold nuggets into the host rock."""
    rng = _rng(seed, name)
    mask = Image.new("L", (_SIZE, _SIZE))
    facets = Image.new("RGB", (_SIZE, _SIZE))
    m = ImageDraw.Draw(mask)
    d = ImageDraw.Draw(facets)
    # Distributed clusters retain the large red areas that identify Nether ore.
    centers = [(5, 5), (17, 4), (27, 9), (9, 16), (22, 19), (5, 27), (16, 28), (29, 29)]
    for cx, cy in centers:
        cx += int(rng.integers(-2, 3))
        cy += int(rng.integers(-2, 3))
        if quartz:
            w, h = int(rng.integers(3, 5)), int(rng.integers(5, 8))
            shape = [(cx, cy - h // 2), (cx + w // 2, cy - h // 2 + 2),
                     (cx + w // 2, cy + h // 2 - 1), (cx - 1, cy + h // 2),
                     (cx - w // 2, cy + h // 2 - 2), (cx - w // 2, cy - h // 2 + 2)]
            m.polygon(shape, fill=255)
            d.polygon(shape, fill=(194, 176, 161))
            d.line([(cx - w // 2 + 1, cy + h // 2 - 2), (cx, cy - h // 2 + 1)], fill=(250, 239, 219), width=2)
            d.line([(cx + 1, cy), (cx + 1, cy + h // 2 - 1)], fill=(220, 206, 189))
        else:
            # Two differently sized, blocky nuggets form a compact cluster.
            for ox, oy, radius in ((-1, 0, 2), (2, -2, 1)):
                x, y = cx + ox, cy + oy
                shape = [(x, y - radius), (x + radius, y - radius + 1),
                         (x + radius, y + radius - 1), (x, y + radius),
                         (x - radius, y + radius - 1), (x - radius, y - radius + 1)]
                m.polygon(shape, fill=255)
                d.polygon(shape, fill=(183, 111, 31))
                d.line([(x - radius + 1, y), (x, y - radius + 1), (x + radius - 1, y - radius + 1)], fill=(255, 218, 87))
                d.point((x, y), fill=(240, 177, 48))
    rim = mask.filter(ImageFilter.MaxFilter(3))
    rock = np.asarray(base.convert("RGB"), dtype=np.uint8).copy()
    socket = (np.asarray(rim) > 0) & (np.asarray(mask) == 0)
    # Keep the red host legible even in shadow-heavy shader ambient occlusion.
    rock[socket] = np.maximum(np.rint(rock[socket] * 0.72), (56, 35, 32)).astype(np.uint8)
    image = Image.fromarray(rock, "RGB")
    image.paste(facets, mask=mask)
    return image, mask


def _debris(seed: int, top: bool) -> Image.Image:
    name = "ancient_debris_top" if top else "ancient_debris_side"
    rng = _rng(seed, name)
    image = Image.new("RGB", (_SIZE, _SIZE), (97, 69, 57))
    d = ImageDraw.Draw(image)
    if top:
        # A square spiral is unmistakable at both 32x and 16x, with uneven
        # one-pixel highlights suggesting compacted, ancient metal layers.
        d.rectangle((2, 2, 29, 29), fill=(122, 88, 67))
        d.rectangle((5, 5, 26, 26), fill=(78, 58, 52))
        d.rectangle((8, 8, 23, 23), fill=(147, 108, 78))
        d.rectangle((11, 11, 20, 20), fill=(88, 62, 53))
        d.rectangle((14, 14, 17, 17), fill=(173, 133, 94))
        d.line((3, 3, 28, 3), fill=(171, 130, 96))
        d.line((9, 9, 22, 9), fill=(187, 144, 104))
    else:
        # Alternating curved, interlocking bands convey the characteristic
        # layered debris rather than an ordinary brown stone.
        for y in range(-3, 35, 7):
            shift = int(rng.integers(-2, 3))
            points = [(0, y + 2), (6, y + shift), (13, y + 1),
                      (20, y + 3), (26, y + 1 + shift), (31, y + 2)]
            d.line(points, fill=(68, 51, 47), width=3)
            d.line([(x, yy - 2) for x, yy in points], fill=(160, 117, 84), width=2)
            d.line([(x, yy + 2) for x, yy in points], fill=(112, 77, 60))
        for _ in range(18):
            x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
            d.line((x, y, min(x + 2, 31), y), fill=(130, 92, 70))
    return image


def _glowstone(seed: int) -> tuple[Image.Image, Image.Image]:
    rng = _rng(seed, "glowstone")
    image = Image.new("RGB", (_SIZE, _SIZE), (111, 76, 44))
    mask = Image.new("L", (_SIZE, _SIZE), 0)
    d, m = ImageDraw.Draw(image), ImageDraw.Draw(mask)
    # Uneven luminous cells set in a warm, contiguous brown lattice.
    for row, y in enumerate(range(-4, 36, 8)):
        for x in range(-5 + (row % 2) * 4, 36, 9):
            x += int(rng.integers(-1, 2))
            yy = y + int(rng.integers(-1, 2))
            w, h = int(rng.integers(6, 9)), int(rng.integers(5, 8))
            poly = [(x + 2, yy), (x + w - 2, yy), (x + w - 1, yy + 2),
                    (x + w - 2, yy + h - 1), (x + 1, yy + h - 1), (x, yy + 2)]
            d.polygon(poly, fill=(209, 151, 70))
            m.polygon(poly, fill=255)
            d.line([(x + 2, yy + 1), (x + w - 2, yy + 1)], fill=(255, 232, 160), width=2)
            d.line([(x + 1, yy + 3), (x + w - 2, yy + 3)], fill=(242, 195, 110), width=2)
    return image, mask


def generate_nether_resources(seed: int, netherrack: Image.Image) -> tuple[dict[str, Image.Image], dict[str, Image.Image]]:
    """Return RGB textures and binary L masks for ore minerals and glowstone cells.

    All images are 32x32. Ore masks and glowstone emission masks are drawn
    alongside their textures; ancient debris uses full-texture reflectance.
    """
    quartz, quartz_mask = _ore(seed, "nether_quartz_ore", netherrack, True)
    gold, gold_mask = _ore(seed, "nether_gold_ore", netherrack, False)
    glowstone, glowstone_mask = _glowstone(seed)
    textures = {
        "nether_quartz_ore": quartz,
        "nether_gold_ore": gold,
        "ancient_debris_side": _debris(seed, False),
        "ancient_debris_top": _debris(seed, True),
        "glowstone": glowstone,
    }
    masks = {
        "nether_quartz_ore": quartz_mask,
        "nether_gold_ore": gold_mask,
        "glowstone": glowstone_mask,
    }
    return textures, masks
