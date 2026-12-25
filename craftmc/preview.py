"""Render a labeled contact sheet of the generated block textures."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .blocks import generate_blocks
from .pack import _resize_texture


def write_preview(output: str | Path, *, seed: int = 0, saturation: float = 1.0,
                  contrast: float = 1.0, brightness: float = 1.0,
                  resolution: int = 32) -> Path:
    """Write a PNG contact sheet using the same block textures as the pack."""
    if resolution not in (16, 32):
        raise ValueError("resolution must be 16 or 32")
    if not all(np.isfinite(v) and v >= 0 for v in (saturation, contrast, brightness)):
        raise ValueError("color adjustments must be finite and nonnegative")

    blocks = generate_blocks(seed, saturation, contrast, brightness)
    font = ImageFont.load_default()
    tile_size = 192
    text_scale = 2
    padding = 20
    columns = 6
    label_width = max(font.getbbox(name)[2] for name in blocks) * text_scale
    label_height = max(font.getbbox(name)[3] for name in blocks) * text_scale
    cell_width = max(tile_size, label_width) + padding * 2
    cell_height = tile_size + label_height + padding * 3
    rows = (len(blocks) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell_width, rows * cell_height), (35, 38, 42))

    for index, (name, source) in enumerate(sorted(blocks.items())):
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
        texture = _resize_texture(source, resolution, name=name).resize((tile_size, tile_size), Image.Resampling.NEAREST)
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
