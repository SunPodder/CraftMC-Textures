"""Build deterministic resource packs from generated block textures."""

from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
from PIL import Image, ImageDraw

from .ores import BOULDER_ORES, BOULDER_VARIANTS
from .registry import TextureGroups, get_pack


def _png(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG", compress_level=9)
    return buffer.getvalue()


_PLANT_CUTOUTS = frozenset({
    "short_grass", "tall_grass_bottom", "tall_grass_top",
    "fern", "large_fern_bottom", "large_fern_top",
})


def _resize_texture(image: Image.Image, size: int, *, name: str = "", cutout: bool = False) -> Image.Image:
    image = image.convert("RGBA")
    if image.size != (size, size):
        # Premultiplication prevents invisible RGB from bleeding into cutout edges.
        image = image.convert("RGBa").resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    if cutout or name.endswith("_leaves") or name in _PLANT_CUTOUTS:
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


def _ore_normal(image: Image.Image, specular: Image.Image, strength: float) -> Image.Image:
    """Give mineral facets strong relief while keeping host rock understated."""
    mineral = np.asarray(specular.getchannel("R")) > 100
    luminance = np.asarray(image.convert("L"), dtype=np.float32)
    height = 72 + luminance * 0.12
    if mineral.any():
        values = luminance[mineral]
        spread = float(values.max() - values.min())
        facets = (luminance - values.min()) / spread if spread else np.zeros_like(luminance)
        height[mineral] = 145 + facets[mineral] * 100
    normal = np.array(normal_map(Image.fromarray(np.rint(height).astype(np.uint8), "L"), strength))
    # Keep mineral boundaries from imposing cliffs on the surrounding rock.
    normal[..., :2][~mineral] = np.clip(normal[..., :2][~mineral], 116, 140)
    if mineral.any() and strength:
        # Discrete plane orientations keep flat-coloured facet interiors distinct.
        bands = np.minimum((facets * 4).astype(np.int32), 3)
        tilts = np.array([[-0.32, 0.24], [0.24, 0.20], [-0.20, -0.28], [0.30, -0.24]])
        slopes = tilts[bands[mineral]] * strength
        length = np.sqrt(np.sum(slopes * slopes, axis=1) + 1)
        normal[..., :2][mineral] = np.rint((0.5 + slopes / length[:, None] * 0.5) * 255).astype(np.uint8)
    normal[..., 3] = 255
    return Image.fromarray(normal, "RGBA")


def _specular_map(image: Image.Image) -> Image.Image:
    """Encode bright ore inclusions as reflective LabPBR material pixels."""
    pixels = np.asarray(image.convert("RGB"), dtype=np.uint8)
    # Saturated facet tones and bright metallic facets receive the same
    # reflectance, including shadowed crystal faces below the bright cutoff.
    mineral = (pixels.max(axis=2) - pixels.min(axis=2) >= 28) | (pixels.max(axis=2) >= 180)
    result = np.zeros((*pixels.shape[:2], 4), dtype=np.uint8)
    result[..., 0] = np.where(mineral, 230, 12).astype(np.uint8)
    result[..., 3] = 255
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


def write_pack(output: str | Path, *, pack: str = "overworld", seed: int = 0,
               saturation: float = 1.0, contrast: float = 1.0, brightness: float = 1.0,
               normal_strength: float = 1.0, resolution: int | None = None,
               groups: TextureGroups | None = None) -> Path:
    """Generate a byte-reproducible Java resource-pack ZIP at *output*."""
    definition = get_pack(pack)
    resolution = definition.resolution(resolution)
    if not all(np.isfinite(v) and v >= 0 for v in (saturation, contrast, brightness, normal_strength)):
        raise ValueError("color adjustments and normal strength must be finite and nonnegative")
    if groups is None:
        groups = definition.generate(seed, saturation, contrast, brightness, normal_strength)
    entries = {
        "pack.mcmeta": json.dumps({"pack": {"min_format": 97, "max_format": 104, "description": "CraftMC generated resource pack"}}, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n",
        "pack.png": _png(_pack_icon()),
    }
    if definition.colormaps:
        for kind in ("grass", "foliage"):
            entries[f"assets/minecraft/textures/colormap/{kind}.png"] = _png(_colormap(kind))
    block_textures = groups.get("block", {})
    for ore in BOULDER_ORES:
        if not all(f"{ore}_{i}" in block_textures for i in range(BOULDER_VARIANTS)):
            continue
        variants = [{"model": f"minecraft:block/{ore}_{i}", "weight": 1}
                    for i in range(BOULDER_VARIANTS)]
        entries[f"assets/minecraft/blockstates/{ore}.json"] = json.dumps(
            {"variants": {"": variants}}, separators=(",", ":")).encode() + b"\n"
        for i in range(BOULDER_VARIANTS):
            model = {"parent": "minecraft:block/cube_all",
                     "textures": {"all": f"minecraft:block/{ore}_{i}"}}
            entries[f"assets/minecraft/models/block/{ore}_{i}.json"] = json.dumps(
                model, separators=(",", ":")).encode() + b"\n"
    for category, textures in sorted(groups.items()):
        for name, (source, normal, specular) in sorted(textures.items()):
            if source.size != (definition.master_resolution, definition.master_resolution):
                raise ValueError(f"{category}/{name} does not match the {pack} master resolution")
            image = _resize_texture(source, resolution, name=name, cutout=category == "item")
            if pack == "ores" and category == "block" and specular is not None:
                if specular.size != (resolution, resolution):
                    specular = specular.resize((resolution, resolution), Image.Resampling.NEAREST)
                    pixels = np.array(specular)
                    mineral = pixels[..., 0] > 100
                    pixels[..., 0][mineral] = 125
                    luminance = np.asarray(image.convert("L"))
                    if mineral.any() and luminance[mineral].max() > luminance[mineral].min():
                        candidates = np.flatnonzero(mineral & (luminance == luminance[mineral].max()))
                        pixels[..., 0].flat[candidates[:2]] = 240
                    specular = Image.fromarray(pixels, "RGBA")
                normal = _ore_normal(image, specular, normal_strength)
            elif category != "particle" and (normal is None or source.size != (resolution, resolution)):
                normal = normal_map(image, normal_strength)
            if category == "item" and specular is not None and source.size != (resolution, resolution):
                reflectance = np.asarray(specular.getchannel("R"))
                blade = Image.fromarray((reflectance >= 220).astype(np.uint8) * 255)
                handle = Image.fromarray(((reflectance > 0) & (reflectance < 220)).astype(np.uint8) * 255)
                blade_coverage = np.asarray(blade.resize((resolution, resolution), Image.Resampling.BOX))
                handle_coverage = np.asarray(handle.resize((resolution, resolution), Image.Resampling.BOX))
                visible = np.asarray(image.getchannel("A")) != 0
                pixels = np.zeros((resolution, resolution, 4), dtype=np.uint8)
                pixels[..., 0] = np.where(visible, np.where(blade_coverage >= handle_coverage, 235, 35), 0)
                pixels[..., 3] = 255
                specular = Image.fromarray(pixels, "RGBA")
            if category == "block" and specular is not None and specular.size != (resolution, resolution):
                specular = specular.resize((resolution, resolution), Image.Resampling.NEAREST)
            if category == "block" and name.endswith("_ore") and specular is None:
                specular = _specular_map(image)
            base = f"assets/minecraft/textures/{category}/{name}"
            entries[f"{base}.png"] = _png(image)
            if normal is not None:
                entries[f"{base}_n.png"] = _png(normal)
            if specular is not None:
                entries[f"{base}_s.png"] = _png(specular)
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
