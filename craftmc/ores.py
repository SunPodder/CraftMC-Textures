"""Deterministic Overworld and Nether ore textures and material masks."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .blocks import _SIZE, _rng, _stone, _finish_textures, _tile_edges
from .nether_resources import generate_nether_ores
from .nether_terrain import _crimson_netherrack, _netherrack

def _ore(rng: np.random.Generator, base: Image.Image, colors: tuple[tuple[int, int, int], ...], crack_step: int) -> tuple[Image.Image, Image.Image]:
    """Draw short, crack-following mineral seams with shaded facets and sockets."""
    pixels = np.asarray(base.convert("RGB"), dtype=np.int16).copy()
    mineral = np.zeros((_SIZE, _SIZE), dtype=bool)

    for _ in range(8):
        # The base strata repeat at these intervals; small offsets let veins
        # ride the broken crack rather than forming perfectly straight rows.
        y = int(rng.integers(2, _SIZE - 2))
        y = 2 + ((y - 2) // crack_step) * crack_step + int(rng.integers(-1, 2))
        x = int(rng.integers(2, _SIZE - 9))
        length = int(rng.integers(3, 9))
        path: list[tuple[int, int]] = []
        for index in range(length):
            x += int(rng.integers(1, 3)) if index else 0
            y += int(rng.integers(-1, 2))
            if 1 <= x < _SIZE - 1 and 1 <= y < _SIZE - 1:
                path.append((x, y))
                # A sparse shoulder gives the vein a broken, jagged width.
                if rng.random() < 0.42:
                    path.append((x, y + int(rng.choice((-1, 1)))))

        for index, (px, py) in enumerate(path):
            # Light catches the upper-left edge; the lower-right edge recedes.
            if index == 0 or (py <= y and rng.random() < 0.45):
                color = colors[-1]
            elif index == len(path) - 1 or rng.random() < 0.28:
                color = colors[0]
            else:
                color = colors[min(1, len(colors) - 1)]
            pixels[py, px] = color
            mineral[py, px] = True

    # Shade only the one-pixel host-rock rim adjacent to the mineral. The
    # mineral pixels themselves remain untouched; no black outline is drawn.
    rim = np.zeros_like(mineral)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                rim |= np.roll(np.roll(mineral, dy, axis=0), dx, axis=1)
    rim &= ~mineral
    pixels[rim] = np.rint(pixels[rim] * 0.75).astype(np.int16)
    return (Image.fromarray(np.uint8(np.clip(pixels, 18, 255)), "RGB"),
            Image.fromarray(mineral.astype(np.uint8) * 255, "L"))


BOULDER_ORES = tuple(f"{host}{ore}_ore" for ore in
                     ("coal", "iron", "copper", "gold", "emerald", "diamond")
                     for host in ("", "deepslate_"))
BOULDER_VARIANTS = 4


def _boulder(rng: np.random.Generator, base: Image.Image,
             colors: tuple[tuple[int, int, int], ...], coal: bool,
             variant: int) -> tuple[Image.Image, Image.Image]:
    """An irregular mineral mass, inset behind a narrow broken stone rim."""
    # Four different proportions, positions and contours prevent the blockstate
    # variants from reading as the same centered pebble. Keep a host-rock margin.
    profiles = (
        (1.10, .85, -3, -2, [(7, 13), (11, 9), (16, 8), (21, 10), (24, 13),
                              (22, 17), (24, 19), (20, 22), (15, 23), (10, 21), (8, 18)]),
        (.85, 1.10, 3, -2, [(9, 10), (14, 8), (18, 9), (22, 8), (23, 13),
                             (21, 16), (23, 20), (19, 23), (15, 22), (11, 24), (8, 19), (9, 15)]),
        (1.05, 1.00, 2, 2, [(7, 14), (10, 10), (14, 11), (18, 8), (22, 10),
                             (24, 14), (22, 18), (20, 21), (16, 24), (13, 21), (9, 22), (8, 18)]),
        (.90, 1.00, -3, 3, [(8, 11), (12, 8), (16, 10), (20, 9), (23, 12),
                              (22, 16), (24, 19), (20, 23), (16, 21), (12, 24), (8, 20), (10, 16)]),
    )
    sx, sy, ox, oy, outline = profiles[variant]
    ox += int(rng.integers(-1, 2))
    oy += int(rng.integers(-1, 2))

    def pt(x: int, y: int) -> tuple[int, int]:
        return round(16 + (x - 16) * sx) + ox, round(16 + (y - 16) * sy) + oy

    outline = [pt(x + int(rng.integers(-1, 2)), y + int(rng.integers(-1, 2)))
               for x, y in outline]
    mask = Image.new("L", (_SIZE, _SIZE))
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    socket = np.asarray(mask.filter(ImageFilter.MaxFilter(5))) > 0
    rock = np.array(base.convert("RGB"))
    rock[socket] = np.maximum(rock[socket].astype(float) * 0.72, 30).astype(np.uint8)
    image = Image.fromarray(rock, "RGB")

    dark, mid, light = colors
    def blend(a, b, t):
        return tuple(round(x * (1 - t) + y * t) for x, y in zip(a, b))
    facets = Image.new("RGB", (_SIZE, _SIZE), mid)
    draw = ImageDraw.Draw(facets)
    # Offset, interlocking planes; no common central convergence point.
    draw.polygon([pt(7, 12), pt(11, 8), pt(17, 8), pt(15, 11), pt(11, 14), pt(8, 15)], fill=light)
    draw.polygon([pt(15, 9), pt(19, 8), pt(23, 11), pt(22, 14), pt(17, 13), pt(14, 14)], fill=blend(mid, light, .42))
    draw.polygon([pt(10, 14), pt(15, 11), pt(17, 13), pt(16, 18), pt(12, 20), pt(9, 18)], fill=blend(mid, light, .18))
    draw.polygon([pt(17, 13), pt(22, 14), pt(24, 18), pt(21, 20), pt(17, 19), pt(16, 18)], fill=blend(mid, dark, .35))
    draw.polygon([pt(12, 20), pt(16, 18), pt(21, 20), pt(20, 24), pt(14, 24), pt(10, 22)], fill=dark)
    draw.line([pt(11, 15), pt(13, 13), pt(15, 12)], fill=blend(mid, light, .65))
    draw.line([pt(18, 19), pt(21, 20), pt(22, 19)], fill=blend(mid, dark, .65))
    glint = (118, 125, 132) if coal else blend(light, (255, 255, 255), .75)
    draw.point(pt(11, 11), fill=glint)
    draw.point(pt(12, 11), fill=glint)
    image.paste(facets, mask=mask)

    # Broken stone teeth overlap the mineral, rather than outlining it uniformly.
    teeth = Image.new("L", (_SIZE, _SIZE))
    td = ImageDraw.Draw(teeth)
    for polygon in ([(8, 16), (10, 17), (8, 19)], [(18, 22), (21, 20), (21, 23)],
                    [(21, 10), (23, 11), (22, 13)]):
        td.polygon([pt(x, y) for x, y in polygon], fill=255)
    teeth = Image.fromarray(np.minimum(np.asarray(teeth), np.asarray(mask)).astype(np.uint8), "L")
    image.paste(base.convert("RGB"), mask=teeth)
    exposed = np.asarray(mask).copy()
    exposed[np.asarray(teeth) != 0] = 0
    return image, Image.fromarray(exposed, "L")


def generate_ores(seed: int, saturation: float, contrast: float, brightness: float,
                  *, material_masks: dict[str, Image.Image] | None = None) -> dict[str, Image.Image]:
    """Generate both dimensions' ores from the same unprocessed host masters."""
    result = {
        "stone": _stone(_rng(seed, "stone"), (125, 125, 122), (105, 105, 103), (145, 145, 141), "stone"),
        "deepslate": _stone(_rng(seed, "deepslate"), (76, 77, 80), (53, 54, 58), (99, 100, 102), "deepslate"),
    }
    ore_colors = {
        "coal": ((24, 26, 29), (34, 37, 41), (52, 56, 61)),
        "iron": ((224, 183, 137), (245, 218, 177), (255, 235, 203)),
        "copper": ((213, 111, 64), (239, 147, 82), (255, 190, 111)),
        "gold": ((255, 190, 37), (255, 218, 75), (255, 239, 132)),
        "redstone": ((224, 44, 49), (255, 67, 66), (255, 137, 109)),
        "lapis": ((47, 91, 215), (68, 126, 245), (126, 171, 255)),
        "emerald": ((38, 190, 104), (63, 231, 132), (149, 255, 179)),
        "diamond": ((40, 197, 205), (84, 231, 226), (167, 255, 242)),
    }
    for ore, colors in ore_colors.items():
        for host, rock in (("", "stone"), ("deepslate_", "deepslate")):
            name = f"{host}{ore}_ore"
            if name not in BOULDER_ORES:
                image, mask = _ore(_rng(seed, name), result[rock], colors, 5 if host else 7)
                result[name] = image
                if material_masks is not None:
                    material_masks[name] = _tile_edges(mask.convert("RGB")).getchannel("R")
                continue
            for variant in range(BOULDER_VARIANTS):
                variant_name = f"{name}_{variant}"
                image, mask = _boulder(_rng(seed, variant_name), result[rock], colors, ore == "coal", variant)
                result[variant_name] = image
                if material_masks is not None:
                    material_masks[variant_name] = mask
                if variant == 0:
                    # The vanilla inventory model still references the unnumbered texture.
                    result[name] = image.copy()
                    if material_masks is not None:
                        material_masks[name] = mask.copy()

    del result["stone"], result["deepslate"]
    netherrack = _netherrack(_rng(seed, "netherrack"))
    netherrack = _crimson_netherrack(netherrack, _rng(seed, "netherrack_cracks"))
    nether, masks = generate_nether_ores(seed, netherrack)
    result.update(nether)
    if material_masks is not None:
        material_masks.update({name: _tile_edges(mask.convert("RGB")).getchannel("R")
                               for name, mask in masks.items()})
    return _finish_textures(result, saturation, contrast, brightness)
