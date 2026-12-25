"""Build deterministic resource packs from generated block textures."""

from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
from PIL import Image, ImageDraw

from .blocks import generate_blocks


def _png(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG", compress_level=9)
    return buffer.getvalue()


_PLANT_CUTOUTS = frozenset({
    "short_grass", "tall_grass_bottom", "tall_grass_top",
    "fern", "large_fern_bottom", "large_fern_top",
})


def _resize_texture(image: Image.Image, size: int, *, name: str = "") -> Image.Image:
    image = image.convert("RGBA")
    if image.size != (size, size):
        # Premultiplication prevents invisible RGB from bleeding into cutout edges.
        image = image.convert("RGBa").resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    if name.endswith("_leaves") or name in _PLANT_CUTOUTS:
        pixels = np.array(image)
        visible = pixels[..., 3] >= 128
        pixels[..., 3] = np.where(visible, 255, 0)
        if visible.any():
            pixels[~visible, :3] = np.rint(pixels[visible, :3].mean(axis=0)).astype(np.uint8)
        image = Image.fromarray(pixels, "RGBA")
    return image


def normal_map(image: Image.Image, strength: float) -> Image.Image:
    """Encode luminance-derived normals, full AO and height in LabPBR layout."""
    pixels = np.asarray(image.convert("RGBA"), dtype=np.float32)
    height = (pixels[..., 0] * 0.2126 + pixels[..., 1] * 0.7152 + pixels[..., 2] * 0.0722) / 255.0
    visible = pixels[..., 3] > 0
    # Wrap tiled edges; at cutouts use the center height instead of
    # transparent RGB, avoiding artificial cliffs and dark halos.
    h = np.pad(height, 1, mode="wrap")
    mask = np.pad(visible, 1, mode="wrap")
    center = h[1:-1, 1:-1]
    left = np.where(mask[1:-1, :-2], h[1:-1, :-2], center)
    right = np.where(mask[1:-1, 2:], h[1:-1, 2:], center)
    up = np.where(mask[:-2, 1:-1], h[:-2, 1:-1], center)
    down = np.where(mask[2:, 1:-1], h[2:, 1:-1], center)
    dx = (right - left) * strength
    dy = (down - up) * strength
    length = np.sqrt(dx * dx + dy * dy + 1.0)
    result = np.empty((*height.shape, 4), dtype=np.uint8)
    result[..., 0] = np.rint((-dx / length * 0.5 + 0.5) * 255).astype(np.uint8)
    result[..., 1] = np.rint((-dy / length * 0.5 + 0.5) * 255).astype(np.uint8)
    result[..., 2] = 255
    result[..., 3] = np.where(visible, np.rint(height * 255), 0).astype(np.uint8)
    result[~visible, 0:2] = 128
    return Image.fromarray(result, "RGBA")


def _pack_icon() -> Image.Image:
    """Draw a pixel-art mountain and forest landscape for the pack list."""
    image = Image.new("RGB", (128, 128), (112, 192, 222))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 49, 127, 82), fill=(159, 215, 222))
    draw.ellipse((89, 12, 108, 31), fill=(255, 229, 146))
    for x, y in ((9, 16), (50, 25), (103, 40)):
        draw.rectangle((x, y + 4, x + 22, y + 8), fill=(228, 244, 233))
        draw.rectangle((x + 5, y, x + 16, y + 11), fill=(228, 244, 233))
    draw.polygon([(0, 76), (30, 34), (49, 59), (67, 21), (112, 79)], fill=(100, 146, 153))
    draw.polygon([(30, 34), (15, 55), (25, 51), (30, 54), (35, 49), (42, 51)], fill=(225, 240, 225))
    draw.polygon([(67, 21), (49, 50), (57, 46), (62, 49), (68, 41), (75, 48), (83, 48)], fill=(239, 246, 225))
    draw.polygon([(67, 21), (112, 79), (75, 65), (70, 46)], fill=(119, 166, 162))
    draw.polygon([(0, 83), (25, 67), (48, 81), (78, 62), (127, 82), (127, 127), (0, 127)], fill=(91, 157, 112))
    draw.polygon([(0, 102), (31, 86), (57, 99), (87, 78), (127, 93), (127, 127), (0, 127)], fill=(72, 135, 91))
    # A sunlit river winds through the foreground between the fir trees.
    draw.polygon([(72, 84), (82, 84), (74, 96), (89, 104), (109, 127), (70, 127), (60, 111), (69, 100), (59, 94)], fill=(100, 187, 194))
    draw.polygon([(72, 86), (76, 86), (69, 96), (80, 103), (90, 117), (75, 111), (65, 108), (73, 99), (64, 94)], fill=(166, 221, 209))
    for x, y, size in ((4, 78, 34), (23, 87, 29), (103, 74, 38), (120, 90, 30), (43, 103, 25)):
        draw.rectangle((x - 2, y + size - 5, x + 2, y + size + 4), fill=(100, 90, 58))
        draw.polygon([(x, y), (x - size // 3, y + size * 2 // 3), (x - size // 5, y + size * 2 // 3), (x - size // 2, y + size), (x + size // 2, y + size), (x + size // 5, y + size * 2 // 3), (x + size // 3, y + size * 2 // 3)], fill=(39, 105, 76))
        draw.polygon([(x, y + 3), (x - size // 4, y + size * 2 // 3), (x, y + size // 2)], fill=(76, 145, 91))
    return image


def _colormap(kind: str) -> Image.Image:
    """Create a biome tint lookup using Minecraft's temperature/humidity axes."""
    axis = np.arange(256, dtype=np.float32) / 255.0
    temperature = 1.0 - axis[None, :]
    humidity = 1.0 - axis[:, None]
    # Three climate anchors: cold, warm/dry, warm/wet. Minecraft samples the
    # vertical coordinate using temperature multiplied by rainfall.
    cold, dry, wet = {
        "grass": ((128, 180, 151), (191, 183, 85), (71, 169, 55)),
        "foliage": ((112, 163, 139), (174, 164, 66), (57, 151, 48)),
    }[kind]
    cold = np.asarray(cold, dtype=np.float32)
    dry = np.asarray(dry, dtype=np.float32)
    wet = np.asarray(wet, dtype=np.float32)
    colors = ((1 - temperature)[..., None] * cold
              + temperature[..., None] * ((1 - humidity)[..., None] * dry + humidity[..., None] * wet))
    return Image.fromarray(np.rint(colors).astype(np.uint8), "RGB")


def write_pack(output: str | Path, *, seed: int = 0, saturation: float = 1.0,
               contrast: float = 1.0, brightness: float = 1.0,
               normal_strength: float = 1.0, resolution: int = 32) -> Path:
    """Generate a byte-reproducible Java resource-pack ZIP at *output*."""
    if resolution not in (16, 32):
        raise ValueError("resolution must be 16 or 32")
    if not all(np.isfinite(v) and v >= 0 for v in (saturation, contrast, brightness, normal_strength)):
        raise ValueError("color adjustments and normal strength must be finite and nonnegative")
    blocks = generate_blocks(seed, saturation, contrast, brightness)
    entries = {
        "pack.mcmeta": json.dumps({"pack": {"min_format": 97, "max_format": 104, "description": "CraftMC generated resource pack"}}, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n",
        "pack.png": _png(_pack_icon()),
        "assets/minecraft/textures/colormap/grass.png": _png(_colormap("grass")),
        "assets/minecraft/textures/colormap/foliage.png": _png(_colormap("foliage")),
    }
    for name, source in sorted(blocks.items()):
        image = _resize_texture(source, resolution, name=name)
        base = f"assets/minecraft/textures/block/{name}"
        entries[f"{base}.png"] = _png(image)
        entries[f"{base}_n.png"] = _png(normal_map(image, normal_strength))
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    return output
