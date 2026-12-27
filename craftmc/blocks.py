"""Deterministic 32-pixel block textures for the resource pack."""

from __future__ import annotations

import hashlib

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance


_SIZE = 32


def _rng(seed: int, name: str) -> np.random.Generator:
    digest = hashlib.blake2b(f"{seed}:{name}".encode(), digest_size=16).digest()
    return np.random.default_rng(int.from_bytes(digest, "big"))


def _surface(rng: np.random.Generator, color: tuple[int, int, int], variation: int = 15) -> Image.Image:
    """Build irregular, pixel-aligned grains without bright or crushed extremes."""
    fine = rng.normal(0, variation * 0.48, (_SIZE, _SIZE))
    coarse = rng.normal(0, variation * 0.52, (8, 8)).repeat(4, 0).repeat(4, 1)
    noise = fine + coarse
    rgb = np.asarray(color, dtype=float)[None, None, :] + noise[:, :, None]
    return Image.fromarray(np.uint8(np.clip(rgb, 18, 240)), "RGB")


def _flecks(image: Image.Image, rng: np.random.Generator, colors: list[tuple[int, int, int]], count: int, size: tuple[int, int] = (1, 3)) -> None:
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
        w, h = (int(v) for v in rng.integers(size[0], size[1] + 1, 2))
        color = colors[int(rng.integers(len(colors)))]
        draw.rectangle((x, y, x + w - 1, y + h - 1), fill=color)


def _stone(rng: np.random.Generator, base: tuple[int, int, int], dark: tuple[int, int, int], light: tuple[int, int, int], kind: str) -> Image.Image:
    # Slightly lower the broad mid-tone field while retaining each rock's tint.
    base = tuple(round(channel * 0.85) for channel in base)
    dark = tuple(round(channel * 0.88) for channel in dark)
    light = tuple(round(channel * 0.94) for channel in light)
    image = _surface(rng, base, 10)
    draw = ImageDraw.Draw(image)
    if kind in ("stone", "tuff", "deepslate", "deepslate_top"):
        # Broken, slightly wandering courses read as sediment or split slate.
        for y in range(2, _SIZE, 5 if kind.startswith("deepslate") else 7):
            offset = int(rng.integers(-1, 2))
            points = [(x, y + offset + int(rng.integers(-1, 2))) for x in range(0, 33, 4)]
            draw.line(points, fill=dark, width=2 if kind.startswith("deepslate") else 1)
            draw.line([(x, yy - 1) for x, yy in points], fill=light)
        _flecks(image, rng, [base, light], 45, (1, 2))
    else:
        _flecks(image, rng, [dark, base, light], 130, (1, 2))
        if kind in ("andesite", "diorite", "granite"):
            for _ in range(7):
                x, y = (int(v) for v in rng.integers(-4, 32, 2))
                length = int(rng.integers(3, 8))
                draw.line((x, y, x + length, y - length // 2), fill=light if rng.random() < 0.5 else dark)
    return image


def _ore(rng: np.random.Generator, base: Image.Image, colors: tuple[tuple[int, int, int], ...], crack_step: int) -> Image.Image:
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
                    path.append((x, y + int(rng.choice((-1, 1)))) )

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
    return Image.fromarray(np.uint8(np.clip(pixels, 18, 255)), "RGB")


def _cobble(rng: np.random.Generator) -> Image.Image:
    image = _surface(rng, (73, 75, 73), 10)
    draw = ImageDraw.Draw(image)
    # Offset courses make the stone shapes read as individual cobbles.
    for row, y in enumerate(range(-2, 34, 8)):
        x = -6 if row % 2 else -1
        while x < 32:
            width = int(rng.integers(7, 12))
            shade = int(rng.integers(-9, 11))
            fill = tuple(v + shade for v in (125, 128, 124))
            draw.polygon([(x + 1, y + 2), (x + 3, y + 1), (x + width - 2, y + 1),
                          (x + width - 1, y + 3), (x + width - 2, y + 6),
                          (x + 2, y + 7), (x, y + 5)], fill=fill)
            draw.line((x + 3, y + 2, x + width - 3, y + 2), fill=(153, 156, 151))
            draw.line((x + 2, y + 6, x + width - 3, y + 6), fill=(94, 97, 94))
            x += width + 1
    _flecks(image, rng, [(105, 108, 105), (141, 144, 139)], 70, (1, 2))
    return image


def _earth(rng: np.random.Generator, base: tuple[int, int, int], dark: tuple[int, int, int], light: tuple[int, int, int]) -> Image.Image:
    image = _surface(rng, base, 18)
    _flecks(image, rng, [dark, light, base], 125, (1, 3))
    return image


def _sandstone(rng: np.random.Generator, top: bool) -> Image.Image:
    image = _surface(rng, (220, 190, 127), 8)
    draw = ImageDraw.Draw(image)
    if top:
        _flecks(image, rng, [(196, 181, 137), (225, 211, 169)], 110, (1, 2))
        for y in (0, 15, 31):
            draw.line((0, y, 31, y), fill=(188, 172, 128))
        for x, y in ((0, 0), (16, 0), (0, 16), (16, 16), (31, 0), (31, 16)):
            draw.line((x, y, x, min(y + 15, 31)), fill=(188, 172, 128))
    else:
        for y in (5, 6, 15, 23, 24, 30):
            color = (189, 173, 130) if y in (6, 24) else (224, 210, 165)
            draw.line((0, y, 31, y), fill=color)
        _flecks(image, rng, [(199, 184, 141), (220, 205, 160)], 65, (1, 2))
    return image


def _snow(rng: np.random.Generator, powder: bool = False) -> Image.Image:
    image = _surface(rng, (221, 233, 239) if powder else (229, 237, 240), 5)
    _flecks(image, rng, [(207, 224, 233), (242, 247, 247), (225, 237, 242)], 55 if powder else 38, (1, 3))
    return image


def _snowy_side(rng: np.random.Generator) -> Image.Image:
    image = _earth(rng, (121, 86, 60), (91, 61, 43), (148, 107, 74))
    draw = ImageDraw.Draw(image)
    heights = rng.integers(8, 13, _SIZE // 2).repeat(2)
    for x, height in enumerate(heights):
        draw.line((x, 0, x, int(height)), fill=(229, 237, 240))
        draw.point((x, int(height)), fill=(198, 216, 222))
    return image


def _ice(rng: np.random.Generator, kind: str, cracks: int = 0) -> Image.Image:
    colors = {
        "ice": ((139, 194, 225), (184, 222, 239), (104, 166, 207)),
        "packed_ice": ((137, 190, 218), (190, 224, 235), (103, 158, 196)),
        "blue_ice": ((72, 150, 201), (135, 204, 230), (49, 117, 177)),
    }
    base, light, dark = colors[kind]
    image = _surface(rng, base, 5)
    draw = ImageDraw.Draw(image)
    # Broad, broken frozen facets remain legible in the downsampled pack.
    for _ in range(12):
        x, y = (int(v) for v in rng.integers(-3, 32, 2))
        length = int(rng.integers(4, 10))
        draw.line((x, y, x + length, y - length // 2), fill=light, width=2)
        draw.line((x + 1, y + 2, x + length - 1, y - length // 2 + 2), fill=dark)
    for _ in range(cracks):
        x, y = (int(v) for v in rng.integers(2, 28, 2))
        draw.line((x, y, x + 3, y + 3, x + 2, y + 7, x + 5, y + 10), fill=dark, width=1)
        draw.line((x + 1, y, x + 4, y + 3), fill=light, width=1)
    if kind == "ice":
        image.putalpha(170)
    return image


def _grass(rng: np.random.Generator) -> Image.Image:
    image = _surface(rng, (191, 191, 191), 15)
    _flecks(image, rng, [(152, 152, 152), (216, 216, 216), (176, 176, 176)], 160, (1, 3))
    return image


def _grass_overlay(rng: np.random.Generator) -> Image.Image:
    image = Image.new("RGBA", (_SIZE, _SIZE))
    draw = ImageDraw.Draw(image)
    heights = rng.integers(4, 9, 16).repeat(2)
    for x, height in enumerate(heights):
        shade = int(rng.integers(161, 212))
        draw.line((x, 0, x, int(height)), fill=(shade, shade, shade, 255))
        if x % 4 == 0:
            draw.line((x, int(height), x, int(height) + 2), fill=(shade - 10, shade - 10, shade - 10, 255))
    return image


def _podzol_side(rng: np.random.Generator) -> Image.Image:
    image = _earth(rng, (119, 84, 59), (91, 62, 44), (145, 105, 72))
    draw = ImageDraw.Draw(image)
    heights = rng.integers(5, 10, 16).repeat(2)
    for x, height in enumerate(heights):
        delta = int(rng.integers(-10, 11))
        draw.line((x, 0, x, int(height)), fill=(86 + delta, 65 + delta, 42 + delta))
    return image


def _leaves(rng: np.random.Generator) -> Image.Image:
    pixels = np.zeros((_SIZE, _SIZE, 4), dtype=np.uint8)
    # Place whole leaves on a transparent canvas, so openings are the irregular
    # spaces between silhouettes rather than holes cut out of a solid sheet.
    for _ in range(48):
        size = int(rng.choice((4, 5, 6, 6, 6)))
        end = size - 1
        orientation = int(rng.integers(4))
        if orientation < 2:
            points = [(0, 0), (2, 0), (end, end - 2),
                      (end, end), (end - 2, end), (0, 2)]
            vein = (1, 1, end - 1, end - 1)
            if orientation == 1:
                points = [(end - x, y) for x, y in points]
                vein = (end - 1, 1, 1, end - 1)
        else:
            middle = end // 2
            points = [(0, middle), (1, 0), (end - 1, 0),
                      (end, middle), (end - 1, end), (1, end)]
            vein = (1, middle, end - 1, middle)
            if orientation == 3:
                points = [(y, x) for x, y in points]
                vein = (middle, 1, middle, end - 1)

        shade = int(rng.integers(151, 191))
        leaf = Image.new("RGBA", (size, size))
        draw = ImageDraw.Draw(leaf)
        draw.polygon(points, fill=(shade, shade, shade, 255),
                     outline=(shade - 27, shade - 27, shade - 27, 255))
        highlight = min(shade + 25, 220)
        draw.line(vein, fill=(highlight, highlight, highlight, 255))
        stamp = np.asarray(leaf)
        sy, sx = np.nonzero(stamp[:, :, 3])

        # Sample several free-form positions, favoring coverage without imposing
        # a grid; a little overlap keeps the foliage connected and layered.
        best_score = -1.0
        for _ in range(5):
            x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
            xs, ys = (sx + x) % _SIZE, (sy + y) % _SIZE
            score = np.count_nonzero(pixels[ys, xs, 3] == 0) + rng.uniform(0, 3)
            if score > best_score:
                best_score = score
                best_x, best_y = xs, ys
        pixels[best_y, best_x] = stamp[sy, sx]

    # Neutral RGB under transparent pixels avoids dark fringes on resampling.
    visible = pixels[:, :, 3] != 0
    pixels[~visible, :3] = pixels[visible, :3].mean(axis=0).astype(np.uint8)
    return Image.fromarray(pixels, "RGBA")


def _cherry_leaves(rng: np.random.Generator) -> Image.Image:
    """Layer pink foliage and individual flowers into a flowering canopy."""
    pixels = np.zeros((_SIZE, _SIZE, 4), dtype=np.uint8)
    foliage = ((183, 112, 139), (199, 125, 151), (211, 139, 164),
               (222, 154, 176), (230, 166, 186))

    # Broad, offset foliage tufts form a different silhouette from the green
    # leaves. Wrap each stamp so the canopy joins cleanly at tile boundaries.
    for _ in range(54):
        width = int(rng.integers(5, 9))
        height = int(rng.integers(4, 7))
        leaf = Image.new("RGBA", (width, height))
        draw = ImageDraw.Draw(leaf)
        color = foliage[int(rng.integers(len(foliage)))]
        draw.polygon([(0, height // 2), (1, 1), (width // 2, 0),
                      (width - 2, 1), (width - 1, height // 2),
                      (width - 2, height - 1), (2, height - 1)],
                     fill=(*color, 255))
        draw.line((2, 1, width - 3, 1),
                  fill=(min(color[0] + 14, 255), color[1] + 14, color[2] + 14, 255))
        stamp = np.asarray(leaf)
        sy, sx = np.nonzero(stamp[:, :, 3])
        best_score = -1.0
        for _ in range(5):
            x, y = (int(v) for v in rng.integers(0, _SIZE, 2))
            xs, ys = (sx + x) % _SIZE, (sy + y) % _SIZE
            score = np.count_nonzero(pixels[ys, xs, 3] == 0) + rng.uniform(0, 3)
            if score > best_score:
                best_score = score
                best_x, best_y = xs, ys
        pixels[best_y, best_x] = stamp[sy, sx]

    # Four rounded petals and a darker center read as blossoms even after the
    # master is reduced to 16x. Jittered placement spreads them over the crown.
    for row in range(4):
        for column in range(row % 2, 4, 2):
            x = (column * 8 + int(rng.integers(1, 7))) % _SIZE
            y = (row * 8 + int(rng.integers(1, 7))) % _SIZE
            petal = (249, 205, 216, 255) if rng.integers(2) else (255, 216, 224, 255)
            for dx, dy in ((-1, -2), (0, -2), (1, -2), (0, -1),
                           (-2, -1), (-2, 0), (-2, 1), (-1, 0),
                           (2, -1), (2, 0), (2, 1), (1, 0),
                           (0, 1), (-1, 2), (0, 2), (1, 2)):
                pixels[(y + dy) % _SIZE, (x + dx) % _SIZE] = petal
            pixels[y, x] = (205, 116, 143, 255)

    visible = pixels[:, :, 3] != 0
    pixels[~visible, :3] = pixels[visible, :3].mean(axis=0).astype(np.uint8)
    return Image.fromarray(pixels, "RGBA")


def _vegetation(rng: np.random.Generator, kind: str, half: str | None = None) -> Image.Image:
    """Draw cutout blades or fern fronds, with tall plants spanning two tiles."""
    height = 64 if half else 32
    image = Image.new("RGBA", (_SIZE, height))
    # Each stem follows a curved path from its own base to its own tip.
    tips = (2, 5, 8, 11, 15, 19, 23, 26, 29)
    for index, tip_x in enumerate(tips):
        base_x = 10 + index * 11 // 8
        tip_y = int(rng.integers(2, 12 if half else 13))
        if index in (0, 1, 7, 8):
            tip_y += 12 if half else 6
        shade = int(rng.integers(180, 225))
        color = (shade, shade, shade, 255)
        length = height - 1 - tip_y
        curve = int(rng.integers(-2, 3))
        points = []
        for y in range(tip_y, height):
            t = (y - tip_y) / length
            x = round(tip_x + (base_x - tip_x) * t + curve * 4 * t * (1 - t))
            points.append((x, y))
        if kind == "grass":
            blade = Image.new("1", image.size)
            blade_draw = ImageDraw.Draw(blade)
            blade_draw.line(points, fill=1)
            for x, y in points[length * 2 // 3:]:
                blade_draw.point((x + 1, y), fill=1)
            pixels = np.array(image)
            mask = np.asarray(blade, dtype=bool)
            overlap = mask & (pixels[:, :, 3] != 0)
            pixels[mask] = color
            pixels[overlap] = (150, 150, 150, 255)
            image = Image.fromarray(pixels, "RGBA")
        else:
            frond = Image.new("1", image.size)
            draw = ImageDraw.Draw(frond)
            draw.line(points, fill=1)
            # Short, separated leaflets preserve the outline of each frond.
            for offset in range(4, length - 3, 5):
                x, y = points[offset]
                leaflet = min(3, 1 + offset // 8, 1 + (length - offset) // 6)
                for direction in (-1, 1):
                    draw.line((x, y, x + direction * leaflet, y - 2), fill=1)
            pixels = np.array(image)
            mask = np.asarray(frond, dtype=bool)
            overlap = mask & (pixels[:, :, 3] != 0)
            pixels[mask] = color
            pixels[overlap] = (150, 150, 150, 255)
            image = Image.fromarray(pixels, "RGBA")
    if half:
        top = 0 if half == "top" else 32
        image = image.crop((0, top, 32, top + 32))
    return image


def _log_side(rng: np.random.Generator, base: tuple[int, int, int], dark: tuple[int, int, int], light: tuple[int, int, int], birch: bool = False) -> Image.Image:
    image = _surface(rng, base, 9)
    draw = ImageDraw.Draw(image)
    if birch:
        for _ in range(45):
            x, y = (int(v) for v in rng.integers(0, 32, 2))
            width = int(rng.integers(2, 7))
            draw.line((x, y, min(31, x + width), y), fill=dark, width=int(rng.integers(1, 3)))
        _flecks(image, rng, [light], 30, (1, 2))
    else:
        for x in range(-1, 33, 6):
            phase = int(rng.integers(0, 4))
            points = [(x + round(2 * np.sin(2 * np.pi * y / 32 + phase)), y) for y in range(33)]
            draw.line(points, fill=dark, width=3)
            draw.line([(xx + 2, y) for xx, y in points], fill=light, width=2)
        for _ in range(25):
            x, y = (int(v) for v in rng.integers(0, 32, 2))
            draw.line((x, y, x + 1, y + int(rng.integers(2, 7))), fill=dark)
    return image


def _log_top(rng: np.random.Generator, bark: tuple[int, int, int], wood: tuple[int, int, int], ring: tuple[int, int, int]) -> Image.Image:
    image = _surface(rng, bark, 10)
    draw = ImageDraw.Draw(image)
    draw.rectangle((3, 3, 28, 28), fill=wood)
    pixels = np.array(image)
    y, x = np.mgrid[:_SIZE, :_SIZE]
    dx, dy = x - 15.5, y - 15.5
    angle = np.arctan2(dy, dx)
    phase = rng.uniform(0, 2 * np.pi)
    radius = np.hypot(dx, dy) + 0.65 * np.sin(3 * angle + phase) + 0.3 * np.sin(5 * angle - phase)
    interior = (x >= 3) & (x <= 28) & (y >= 3) & (y <= 28)
    rings = interior & (np.abs((radius + 1.5) % 4 - 2) < 0.5)
    pixels[rings] = ring
    return Image.fromarray(pixels, "RGB")


def _adjust(image: Image.Image, saturation: float, contrast: float, brightness: float) -> Image.Image:
    alpha = image.getchannel("A") if image.mode == "RGBA" else None
    rgb = image.convert("RGB")
    rgb = ImageEnhance.Color(rgb).enhance(saturation)
    rgb = ImageEnhance.Contrast(rgb).enhance(contrast)
    rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
    if alpha is not None:
        rgb.putalpha(alpha)
    return rgb


def _tile_edges(image: Image.Image, vertical: bool = True, binary_alpha: bool = True) -> Image.Image:
    """Blend a narrow border across repeat seams, retaining cutout or translucent alpha."""
    pixels = np.asarray(image, dtype=np.float32).copy()
    for axis in ((1, 0) if vertical else (1,)):
        for distance in range(3):
            first = [slice(None)] * 3
            last = [slice(None)] * 3
            first[axis], last[axis] = distance, -1 - distance
            a, b = pixels[tuple(first)].copy(), pixels[tuple(last)].copy()
            if image.mode == "RGBA":
                a_transparent = a[..., 3] == 0
                b_transparent = b[..., 3] == 0
                a[..., :3] = np.where(a_transparent[..., None], b[..., :3], a[..., :3])
                b[..., :3] = np.where(b_transparent[..., None], a[..., :3], b[..., :3])
            weight = (3 - distance) / 6
            pixels[tuple(first)] = a * (1 - weight) + b * weight
            pixels[tuple(last)] = b * (1 - weight) + a * weight
    pixels = np.uint8(np.clip(np.rint(pixels), 0, 255))
    if image.mode == "RGBA" and binary_alpha:
        pixels[:, :, 3] = np.where(pixels[:, :, 3] >= 128, 255, 0)
        pixels[pixels[:, :, 3] == 0, :3] = 0
    return Image.fromarray(pixels, image.mode)


def generate_blocks(seed: int, saturation: float, contrast: float, brightness: float,
                    *, material_masks: dict[str, Image.Image] | None = None) -> dict[str, Image.Image]:
    """Generate named block textures, preserving transparency for game tinting."""
    from .nether_terrain import generate_nether_terrain
    from .nether_resources import generate_nether_resources

    result: dict[str, Image.Image] = {}
    nether = generate_nether_terrain(seed)
    resources, masks = generate_nether_resources(seed, nether["netherrack"])
    result.update(nether)
    result.update(resources)
    if material_masks is not None:
        material_masks.update({name: _tile_edges(mask.convert("RGB")).getchannel("R")
                               for name, mask in masks.items()})

    stones = {
        "stone": ((125, 125, 122), (105, 105, 103), (145, 145, 141)),
        "andesite": ((121, 132, 143), (86, 100, 113), (158, 170, 179)),
        "diorite": ((190, 191, 184), (119, 122, 117), (215, 216, 208)),
        "granite": ((167, 113, 108), (122, 79, 78), (204, 151, 141)),
        "tuff": ((108, 111, 99), (80, 84, 76), (135, 137, 120)),
        "deepslate": ((76, 77, 80), (53, 54, 58), (99, 100, 102)),
        "deepslate_top": ((79, 80, 83), (54, 55, 58), (103, 104, 106)),
        "calcite": ((211, 213, 204), (182, 185, 177), (231, 231, 222)),
    }
    for name, (base, dark, light) in stones.items():
        result[name] = _stone(_rng(seed, name), base, dark, light, name)
    result["cobblestone"] = _cobble(_rng(seed, "cobblestone"))

    ore_colors = {
        "coal": ((37, 39, 43), (67, 70, 76), (101, 105, 112)),
        "iron": ((224, 183, 137), (245, 218, 177), (255, 235, 203)),
        "copper": ((213, 111, 64), (239, 147, 82), (255, 190, 111)),
        "gold": ((255, 190, 37), (255, 218, 75), (255, 239, 132)),
        "redstone": ((224, 44, 49), (255, 67, 66), (255, 137, 109)),
        "lapis": ((47, 91, 215), (68, 126, 245), (126, 171, 255)),
        "emerald": ((38, 190, 104), (63, 231, 132), (149, 255, 179)),
        "diamond": ((40, 197, 205), (84, 231, 226), (167, 255, 242)),
    }
    for ore, colors in ore_colors.items():
        result[f"{ore}_ore"] = _ore(_rng(seed, f"{ore}_ore"), result["stone"], colors, 7)
        result[f"deepslate_{ore}_ore"] = _ore(
            _rng(seed, f"deepslate_{ore}_ore"), result["deepslate"], colors, 5
        )

    earth = {
        "dirt": ((121, 86, 60), (91, 61, 43), (148, 107, 74)),
        "coarse_dirt": ((113, 82, 59), (82, 60, 47), (145, 110, 82)),
        "rooted_dirt": ((121, 86, 60), (91, 61, 43), (157, 121, 81)),
        "mud": ((73, 66, 64), (57, 51, 51), (94, 84, 78)),
        "gravel": ((133, 127, 122), (98, 94, 91), (158, 151, 144)),
        "sand": ((224, 195, 131), (202, 170, 106), (239, 215, 165)),
        "red_sand": ((190, 105, 47), (160, 83, 37), (216, 130, 60)),
        "podzol_top": ((94, 70, 45), (67, 52, 36), (125, 90, 53)),
    }
    for name, (base, dark, light) in earth.items():
        result[name] = _earth(_rng(seed, name), base, dark, light)
    result["snow"] = _snow(_rng(seed, "snow"))
    result["powder_snow"] = _snow(_rng(seed, "powder_snow"), powder=True)
    result["grass_block_snow"] = _snowy_side(_rng(seed, "grass_block_snow"))
    for name in ("ice", "packed_ice", "blue_ice"):
        result[name] = _ice(_rng(seed, name), name)
    for stage in range(4):
        name = f"frosted_ice_{stage}"
        result[name] = _ice(_rng(seed, "frosted_ice"), "ice", cracks=stage * 3)

    root_rng = _rng(seed, "rooted_dirt_roots")
    draw = ImageDraw.Draw(result["rooted_dirt"])
    for _ in range(13):
        x, y = (int(v) for v in root_rng.integers(0, 32, 2))
        draw.line((x, y, x + 1, y + 3, x, y + 5), fill=(185, 153, 105), width=1)

    for name, top in (("sandstone", False), ("sandstone_top", True)):
        result[name] = _sandstone(_rng(seed, name), top)
    result["grass_block_top"] = _grass(_rng(seed, "grass_block_top"))
    overlay = _grass_overlay(_rng(seed, "grass_block_side_overlay"))
    result["grass_block_side_overlay"] = overlay
    # The biome-tinted overlay supplies all grass color; the base is only dirt.
    result["grass_block_side"] = _earth(_rng(seed, "grass_block_side"), (121, 86, 60), (91, 61, 43), (148, 107, 74))
    result["podzol_side"] = _podzol_side(_rng(seed, "podzol_side"))

    logs = {
        "oak": ((108, 87, 54), (76, 60, 39), (139, 113, 70), (174, 145, 98), (140, 111, 70)),
        "spruce": ((78, 58, 37), (52, 39, 27), (105, 79, 48), (155, 119, 73), (119, 86, 49)),
        "birch": ((211, 207, 190), (62, 60, 54), (231, 227, 211), (202, 183, 143), (174, 153, 114)),
    }
    for species, (bark, dark, light, wood, ring) in logs.items():
        name = f"{species}_log"
        result[name] = _log_side(_rng(seed, name), bark, dark, light, species == "birch")
        name = f"{species}_log_top"
        result[name] = _log_top(_rng(seed, name), bark, wood, ring)
        name = f"{species}_leaves"
        result[name] = _leaves(_rng(seed, name))

    result["cherry_log"] = _log_side(
        _rng(seed, "cherry_log"), (83, 61, 68), (59, 43, 51), (115, 82, 89)
    )
    result["cherry_log_top"] = _log_top(
        _rng(seed, "cherry_log_top"), (83, 61, 68), (226, 177, 174), (192, 137, 138)
    )
    result["cherry_leaves"] = _cherry_leaves(_rng(seed, "cherry_leaves"))

    plants = {
        "short_grass": ("grass", None),
        "tall_grass_bottom": ("grass", "bottom"),
        "tall_grass_top": ("grass", "top"),
        "fern": ("fern", None),
        "large_fern_bottom": ("fern", "bottom"),
        "large_fern_top": ("fern", "top"),
    }
    for name, (kind, half) in plants.items():
        plant_seed = name.rsplit("_", 1)[0] if half else name
        result[name] = _vegetation(_rng(seed, plant_seed), kind, half)

    for name, image in result.items():
        image = _adjust(image, saturation, contrast, brightness)
        # Crossed plant planes are silhouettes, not repeating block faces.
        if name not in plants:
            image = _tile_edges(
                image,
                vertical=name not in {"grass_block_side_overlay", "podzol_side", "grass_block_snow",
                                      "crimson_nylium_side", "warped_nylium_side"},
                binary_alpha=name != "ice" and not name.startswith("frosted_ice_"),
            )
        if name.endswith("_leaves") or name in plants:
            pixels = np.array(image)
            visible = pixels[:, :, 3] != 0
            pixels[~visible, :3] = np.rint(pixels[visible, :3].mean(axis=0)).astype(np.uint8)
            image = Image.fromarray(pixels, "RGBA")
        result[name] = image
    return result
