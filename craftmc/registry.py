"""Definitions of independently generated resource packs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from PIL import Image

from .blocks import generate_nether_terrain_pack, generate_overworld_terrain
from .ores import generate_ores
from .items import generate_items
from .particles import generate_particles

# Texture entries contain a color image and, when supplied, its normal and
# specular maps. Block normals and ore specular maps are derived at output size.
Texture = tuple[Image.Image, Image.Image | None, Image.Image | None]
TextureGroups = dict[str, dict[str, Texture]]
Generator = Callable[[int, float, float, float, float], TextureGroups]


@dataclass(frozen=True)
class Pack:
    name: str
    output: str
    master_resolution: int
    generate: Generator
    colormaps: bool = False

    def resolution(self, resolution: int | None) -> int:
        size = self.master_resolution if resolution is None else resolution
        if size < 16 or size > self.master_resolution or size & (size - 1):
            raise ValueError(f"resolution must be a power of two between 16 and the {self.name} master ({self.master_resolution})")
        return size


def _overworld(seed: int, saturation: float, contrast: float, brightness: float,
               normal_strength: float) -> TextureGroups:
    blocks = generate_overworld_terrain(seed, saturation, contrast, brightness)
    return {
        "block": {name: (image, None, None) for name, image in blocks.items()},
        "particle": {name: (image, None, None) for name, image in
                     generate_particles(seed, saturation, contrast, brightness).items()},
    }


def _nether(seed: int, saturation: float, contrast: float, brightness: float,
            normal_strength: float) -> TextureGroups:
    masks: dict[str, Image.Image] = {}
    blocks = generate_nether_terrain_pack(seed, saturation, contrast, brightness, material_masks=masks)
    textures = {name: (image, None, None) for name, image in blocks.items()}
    glowstone = Image.new("RGBA", blocks["glowstone"].size, (12, 0, 0, 255))
    glowstone.paste((12, 0, 0, 180), mask=masks["glowstone"].point(lambda value: 255 if value >= 128 else 0))
    textures["glowstone"] = (blocks["glowstone"], None, glowstone)
    return {"block": textures}


def _ores(seed: int, saturation: float, contrast: float, brightness: float,
          normal_strength: float) -> TextureGroups:
    masks: dict[str, Image.Image] = {}
    blocks = generate_ores(seed, saturation, contrast, brightness, material_masks=masks)
    textures = {name: (image, None, None) for name, image in blocks.items()}
    # Ancient debris is a solid material rather than inclusions in host rock.
    for name in ("ancient_debris_side", "ancient_debris_top"):
        masks[name] = Image.new("L", blocks[name].size, 255)
    for name, mask in masks.items():
        mineral = np.asarray(mask) >= 128
        luminance = np.asarray(blocks[name].convert("L"))
        specular = np.zeros((*mineral.shape, 4), dtype=np.uint8)
        specular[..., 0] = np.where(mineral, 125, 12)
        if mineral.any():
            values = luminance[mineral]
            # Select at most two of the brightest pixels, even when a whole
            # facet shares the maximum brightness.
            if values.max() > values.min():
                candidates = np.flatnonzero(mineral & (luminance == values.max()))
                specular[..., 0].flat[candidates[:2]] = 240
        metallic = any(material in name for material in ("iron_ore", "copper_ore", "gold_ore"))
        specular[..., 1] = np.where(mineral, 235 if metallic else 50, 0)
        specular[..., 3] = 255
        textures[name] = (blocks[name], None, Image.fromarray(specular, "RGBA"))
    return {"block": textures}


def _tools(seed: int, saturation: float, contrast: float, brightness: float,
           normal_strength: float) -> TextureGroups:
    return {"item": generate_items(seed, saturation, contrast, brightness, normal_strength)}


PACKS = {
    "overworld": Pack("Overworld Terrain", "CraftMC Overworld Terrain.zip", 32, _overworld, colormaps=True),
    "nether": Pack("Nether Terrain", "CraftMC Nether Terrain.zip", 32, _nether),
    "ores": Pack("Ores", "CraftMC Ores.zip", 32, _ores),
    "tools": Pack("tools", "CraftMC Tools.zip", 32, _tools),
}


def get_pack(name: str) -> Pack:
    try:
        return PACKS[name]
    except KeyError:
        raise ValueError(f"unknown pack: {name}") from None
