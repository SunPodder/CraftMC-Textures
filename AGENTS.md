# Agent guide

## Project

CraftMC generates Minecraft Java resource packs for formats 97–104, including 26.4.1 (format 104). The target is a vibrant, cheerful, readable pixel-art landscape for mostly vanilla gameplay and Tectonic terrain, with BSL or Photon shaders. Favor rich but restrained color and contrast; avoid near-black crevices that shader ambient occlusion can crush. Maintain recognizable materials, coherent edges, and minimal large-scale tiling. Judge shader appearance in-game rather than assuming it from the raw PNGs.

## Architecture

- `craftmc/blocks.py`: deterministic 32×32 landscape masters. `generate_blocks(seed, saturation, contrast, brightness)` returns texture basenames mapped to Pillow images; `_rng(seed, name)` provides stable per-texture randomness and `_adjust` applies shared color settings.
- `craftmc/items.py`: deterministic tool textures and material maps.
- `craftmc/registry.py`: `Pack` definitions, texture groups, and the `PACKS` registry. Each pack defines its generator, master resolution, output name, and optional biome colormaps.
- `craftmc/packaging.py`: resampling, biome colormaps, LabPBR maps, and reproducible ZIP packaging. Pack metadata uses `min_format` 97 and `max_format` 104.
- `craftmc/preview.py`: labeled contact sheets generated from the same texture groups and resolution as the pack. Biome-tinted textures appear without game tint; transparent areas use a checkerboard.
- `craftmc/__main__.py`: generates every registered pack and preview at each halved resolution down to 16. Customize the seed, color multipliers, normal strength, and output directory in its constants. `pyproject.toml` and `uv.lock` specify dependencies.

Use `.agents/skills/generate-block-texture/SKILL.md` for block texture changes and `.agents/skills/create-resource-pack/SKILL.md` for new packs. Source generators are authoritative; ZIPs and previews are generated artifacts. Do not hand-edit generated images.

## Generation

```sh
uv run python -m craftmc
```

This overwrites the generated ZIPs and `preview-{size}.png` files under `output/<pack>/`. Both current packs produce 32×32 and 16×16 outputs; the 16×16 assets are derived from their 32×32 masters. Minecraft displays the ZIP filename as its pack title, so users can rename it freely. ZIP reproducibility is intended for identical settings and dependencies, not promised across dependency versions. Keep normal maps and previews derived from the same generated source textures; do not duplicate generation logic. Verify changes with focused artifact checks and visual inspection; note when Minecraft or the shaders were not actually tested.
