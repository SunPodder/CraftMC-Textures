"""Definitions of independently generated resource packs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PIL import Image

from .blocks import generate_blocks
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


def _landscape(seed: int, saturation: float, contrast: float, brightness: float,
               normal_strength: float) -> TextureGroups:
    return {
        "block": {name: (image, None, None) for name, image in
                  generate_blocks(seed, saturation, contrast, brightness).items()},
        "particle": {name: (image, None, None) for name, image in
                     generate_particles(seed, saturation, contrast, brightness).items()},
    }


def _tools(seed: int, saturation: float, contrast: float, brightness: float,
           normal_strength: float) -> TextureGroups:
    return {"item": generate_items(seed, saturation, contrast, brightness, normal_strength)}


PACKS = {
    "landscape": Pack("landscape", "CraftMC Lively Landscapes.zip", 32, _landscape, colormaps=True),
    "tools": Pack("tools", "CraftMC Tools.zip", 32, _tools),
}


def get_pack(name: str) -> Pack:
    try:
        return PACKS[name]
    except KeyError:
        raise ValueError(f"unknown pack: {name}") from None
