"""Deterministic Nether terrain textures at the landscape master resolution."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .blocks import _flecks, _rng, _surface

_SIZE = 32


def _netherrack(rng: np.random.Generator) -> Image.Image:
    """Porous red rock, with irregular mineral patches and shallow fissures."""
    image = _surface(rng, (139, 66, 64), 12)
    draw = ImageDraw.Draw(image)
    for _ in range(58):
        x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
        w, h = (int(v) for v in rng.integers(2, 6, 2))
        color = [(111, 48, 49), (160, 78, 73), (179, 91, 83), (126, 56, 57)][int(rng.integers(4))]
        draw.polygon([(x, y + 1), (x + 1, y), (x + w - 1, y),
                      (x + w, y + h - 1), (x + 1, y + h)], fill=color)
    for _ in range(18):
        x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
        draw.line([(x, y), (x + 2, y + 1), (x + 3, y + 1)], fill=(101, 45, 47))
    return image


def _crimson_netherrack(base: Image.Image, rng: np.random.Generator) -> Image.Image:
    """Deepen the rock while retaining its original porous structure."""
    pixels = np.asarray(base, dtype=np.float32) * (0.86, 0.55, 0.64)
    image = Image.fromarray(np.uint8(np.clip(pixels, 0, 255)), "RGB")
    draw = ImageDraw.Draw(image)
    for _ in range(20):
        x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
        draw.line([(x, y), (x + 1, y + 1), (x + 3, y + 1),
                   (x + 4, y + 2)], fill=(66, 25, 31))
    return image


def _soul_ground(rng: np.random.Generator, sand: bool) -> Image.Image:
    base = (104, 79, 65) if sand else (96, 76, 64)
    image = _surface(rng, base, 11)
    draw = ImageDraw.Draw(image)
    if sand:
        # Recessed, lumpy hollows evoke soul sand without black pits.
        for _ in range(18):
            x, y = (int(v) for v in rng.integers(-2, _SIZE, 2))
            w, h = (int(v) for v in rng.integers(3, 7, 2))
            draw.rectangle((x + 1, y, x + w - 1, y + h), fill=(79, 60, 53))
            draw.line((x + 1, y, x + w - 1, y), fill=(132, 103, 82))
            draw.line((x + w, y + 1, x + w, y + h - 1), fill=(118, 91, 73))
        _flecks(image, rng, [(126, 96, 76), (91, 68, 58)], 40, (1, 2))
    else:
        # Broken horizontal fibers distinguish loose soul soil from sand.
        for _ in range(75):
            x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
            length = int(rng.integers(2, 6))
            color = [(79, 62, 55), (117, 91, 73), (130, 101, 79)][int(rng.integers(3))]
            draw.line((x, y, x + length, y), fill=color)
    return image


def _blackstone(rng: np.random.Generator, top: bool) -> Image.Image:
    image = _surface(rng, (72, 66, 75), 8)
    draw = ImageDraw.Draw(image)
    if top:
        _flecks(image, rng, [(59, 54, 64), (88, 79, 88), (102, 90, 98)], 110, (1, 3))
        for _ in range(12):
            x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
            draw.line((x, y, x + 3, y + 2), fill=(58, 53, 62))
    else:
        for y in range(3, _SIZE, 7):
            points = [(x, y + int(rng.integers(-1, 2))) for x in range(0, 33, 4)]
            draw.line(points, fill=(56, 52, 62), width=2)
            draw.line([(x, yy - 1) for x, yy in points], fill=(96, 86, 96))
        _flecks(image, rng, [(82, 75, 84), (100, 88, 98)], 45, (1, 2))
    return image


def _basalt(rng: np.random.Generator, top: bool) -> Image.Image:
    image = _surface(rng, (100, 97, 95), 7)
    draw = ImageDraw.Draw(image)
    if top:
        # Angular cut ends rather than the vertical grain of the side.
        for _ in range(24):
            x, y = (int(v) for v in rng.integers(-3, _SIZE, 2))
            w, h = (int(v) for v in rng.integers(3, 8, 2))
            draw.polygon([(x, y + 1), (x + w - 1, y), (x + w, y + h - 1),
                          (x + 1, y + h)], outline=(48, 47, 51))
            draw.line((x + 1, y + 1, x + w - 2, y + 1), fill=(142, 138, 132))
    else:
        for x in range(0, _SIZE, 4):
            shift = int(rng.integers(-1, 2))
            draw.line([(x, 0), (x + shift, 9), (x + shift, 19), (x, 32)], fill=(47, 46, 50), width=2)
            draw.line([(x + 2, 0), (x + 2 + shift, 9), (x + 2 + shift, 19), (x + 2, 32)], fill=(151, 146, 139))
        _flecks(image, rng, [(87, 84, 85), (112, 108, 104)], 35, (1, 2))
    return image


def _nylium(rng: np.random.Generator, warped: bool) -> Image.Image:
    if warped:
        base, shades = (40, 126, 119), [(30, 103, 99), (55, 151, 137), (76, 166, 149), (37, 117, 112)]
    else:
        base, shades = (150, 49, 53), [(121, 39, 47), (178, 62, 62), (195, 80, 72), (144, 45, 55)]
    image = _surface(rng, base, 10)
    _flecks(image, rng, shades, 150, (1, 3))
    return image


def _nylium_side(base: Image.Image, rng: np.random.Generator, warped: bool) -> Image.Image:
    """Cover the same netherrack face with an uneven, opaque nylium cap."""
    image = base.copy()
    cap = _nylium(rng, warped)
    mask = Image.new("L", (_SIZE, _SIZE))
    draw = ImageDraw.Draw(mask)
    heights = rng.integers(4, 9, 16).repeat(2)
    for x, height in enumerate(heights):
        draw.line((x, 0, x, int(height)), fill=255)
    image.paste(cap, (0, 0), mask)
    return image


def generate_nether_terrain(seed: int) -> dict[str, Image.Image]:
    """Return opaque, directly colored 32×32 Nether terrain masters by basename.

    Callers apply color adjustment, edge treatment, and normal-map generation.
    The original substrate is retained for unchanged nylium side faces.
    """
    netherrack = _netherrack(_rng(seed, "netherrack"))
    result = {"netherrack": _crimson_netherrack(netherrack, _rng(seed, "netherrack_cracks"))}
    for name, sand in (("soul_sand", True), ("soul_soil", False)):
        result[name] = _soul_ground(_rng(seed, name), sand)
    for name, top in (("blackstone", False), ("blackstone_top", True)):
        result[name] = _blackstone(_rng(seed, name), top)
    for name, top in (("basalt_side", False), ("basalt_top", True)):
        result[name] = _basalt(_rng(seed, name), top)
    for name, warped in (("crimson_nylium", False), ("warped_nylium", True)):
        result[name] = _nylium(_rng(seed, name), warped)
        side = f"{name}_side"
        result[side] = _nylium_side(netherrack, _rng(seed, side), warped)
    return result
