"""Render a labeled contact sheet of the generated block textures."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .ores import BOULDER_ORES, BOULDER_VARIANTS
from .packaging import _resize_texture
from .registry import TextureGroups, get_pack


# Keep related surfaces and variants together rather than sorting by basename.
_BLOCK_ORDER = (
    "stone", "cobblestone", "andesite", "diorite", "granite", "tuff",
    "deepslate", "deepslate_top", "calcite",
    *(variant for ore in ("coal", "iron", "copper", "gold", "redstone", "lapis", "emerald", "diamond")
      for name in (f"{ore}_ore", f"deepslate_{ore}_ore")
      for variant in (tuple(f"{name}_{i}" for i in range(BOULDER_VARIANTS))
                      if name in BOULDER_ORES else (name,))),
    "dirt", "coarse_dirt", "rooted_dirt", "mud", "gravel",
    "grass_block_top", "grass_block_side", "grass_block_side_overlay", "grass_block_snow",
    "podzol_top", "podzol_side", "sand", "red_sand", "sandstone", "sandstone_top",
    "snow", "powder_snow", "ice", "packed_ice", "blue_ice",
    *(f"frosted_ice_{stage}" for stage in range(4)),
    *(f"{species}_{part}" for species in ("oak", "spruce", "birch", "cherry")
      for part in ("log", "log_top", "leaves")),
    "short_grass", "tall_grass_bottom", "tall_grass_top",
    "fern", "large_fern_bottom", "large_fern_top",
    "netherrack", "nether_quartz_ore", "nether_gold_ore",
    "ancient_debris_side", "ancient_debris_top", "glowstone",
    "soul_sand", "soul_soil", "blackstone", "blackstone_top", "basalt_side", "basalt_top",
    "crimson_nylium", "crimson_nylium_side", "warped_nylium", "warped_nylium_side",
)
_BLOCK_RANK = {name: index for index, name in enumerate(_BLOCK_ORDER)}
_TOOL_TYPES = ("sword", "pickaxe", "axe", "shovel", "hoe", "spear")
_TOOL_MATERIALS = ("wooden", "stone", "copper", "iron", "golden", "diamond", "netherite")
_TOOL_RANK = {
    f"{material}_{kind}{suffix}": (kind_index, material_index, variant_index)
    for kind_index, kind in enumerate(_TOOL_TYPES)
    for material_index, material in enumerate(_TOOL_MATERIALS)
    for variant_index, suffix in enumerate(("", "_in_hand"))
}


def _preview_order(entry: tuple[str, str]) -> tuple:
    category, name = entry
    if category == "block" and name in _BLOCK_RANK:
        return (0, _BLOCK_RANK[name])
    if category == "item" and name in _TOOL_RANK:
        return (1, *_TOOL_RANK[name])
    if category == "particle" and name.startswith("cherry_") and name[7:].isdigit():
        return (2, int(name[7:]), name)
    # Unknown names and categories remain visible and have a stable order.
    return (3, category, name)


def write_preview(output: str | Path, *, pack: str = "overworld", seed: int = 0,
                  saturation: float = 1.0, contrast: float = 1.0, brightness: float = 1.0,
                  resolution: int | None = None, groups: TextureGroups | None = None) -> Path:
    """Write a PNG contact sheet using the selected pack's textures."""
    definition = get_pack(pack)
    resolution = definition.resolution(resolution)
    if not all(np.isfinite(v) and v >= 0 for v in (saturation, contrast, brightness)):
        raise ValueError("color adjustments must be finite and nonnegative")

    if groups is None:
        groups = definition.generate(seed, saturation, contrast, brightness, 1.0)
    textures = {(category, name): images[0] for category, group in groups.items()
                for name, images in group.items()
                if not (category == "block" and name in BOULDER_ORES
                        and f"{name}_0" in group)}
    font = ImageFont.load_default()
    tile_size = 192
    text_scale = 2
    padding = 20
    columns = 6
    label_width = max(font.getbbox(name)[2] for _, name in textures) * text_scale
    label_height = max(font.getbbox(name)[3] for _, name in textures) * text_scale
    cell_width = max(tile_size, label_width) + padding * 2
    cell_height = tile_size + label_height + padding * 3
    rows = (len(textures) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell_width, rows * cell_height), (35, 38, 42))

    for index, (category, name) in enumerate(sorted(textures, key=_preview_order)):
        source = textures[category, name]
        x = (index % columns) * cell_width + (cell_width - tile_size) // 2
        y = (index // columns) * cell_height + padding
        # Composite every cutout onto a checkerboard after scaling so its alpha
        # matches the actual texture, including partially transparent edges.
        tile = Image.new("RGBA", (tile_size, tile_size), (195, 195, 195, 255))
        draw = ImageDraw.Draw(tile)
        checker = 24
        for cy in range(0, tile_size, checker):
            for cx in range(0, tile_size, checker):
                if (cx // checker + cy // checker) % 2:
                    draw.rectangle((cx, cy, cx + checker - 1, cy + checker - 1), fill=(235, 235, 235, 255))
        texture = _resize_texture(source, resolution, name=name, cutout=category == "item").resize((tile_size, tile_size), Image.Resampling.NEAREST)
        tile.alpha_composite(texture)
        sheet.paste(tile.convert("RGB"), (x, y))

        bbox = font.getbbox(name)
        label = Image.new("RGBA", (bbox[2] - bbox[0], bbox[3] - bbox[1]))
        ImageDraw.Draw(label).text((-bbox[0], -bbox[1]), name, font=font, fill=(240, 240, 240, 255))
        label = label.resize((label.width * text_scale, label.height * text_scale), Image.Resampling.NEAREST)
        sheet.paste(label, (x + (tile_size - label.width) // 2, y + tile_size + padding), label)

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, format="PNG")
    return output


