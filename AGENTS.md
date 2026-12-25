# Agent guide

## Project

CraftMC generates a Minecraft Java resource pack for formats 97–104, including 26.4.1 (format 104). The target is a vibrant, cheerful, readable pixel-art landscape for mostly vanilla gameplay and Tectonic terrain, with BSL or Photon shaders. Favor rich but restrained color and contrast; avoid near-black crevices that shader ambient occlusion can crush. Maintain recognizable materials, coherent edges, and minimal large-scale tiling. Judge shader appearance in-game rather than assuming it from the raw PNGs.

## Architecture

- `craftmc/blocks.py`: deterministic 32×32 master images. `generate_blocks(seed, saturation, contrast, brightness)` returns a mapping from Minecraft texture basename (without `.png`) to Pillow image. `_rng(seed, name)` creates a stable per-texture random generator. `_adjust` applies the shared color settings.
- `craftmc/pack.py`: resampling, biome colormaps, luminance-derived LabPBR normal maps, and reproducible ZIP packaging. The pack metadata uses `min_format` 97 and `max_format` 104, and the ZIP includes a generated landscape icon.
- `craftmc/preview.py`: labeled contact sheet generated from the same block mapping and resolution as the pack. Raw biome-tinted textures appear grayscale here; transparent areas use a checkerboard.
- `craftmc/__main__.py`: CLI; `README.md` documents options. `pyproject.toml` and `uv.lock` specify dependencies.

Use the project skill at `.agents/skills/generate-block-texture/SKILL.md` when adding or changing block textures. The source generators are authoritative; ZIPs and previews are generated artifacts. Do not hand-edit output images or overwrite existing artifacts unless requested.

## Commands

```sh
uv run python -m craftmc /tmp/craftmc-32.zip --preview /tmp/craftmc-preview.png
uv run python -m craftmc /tmp/craftmc-16.zip --resolution 16
uv run python -m craftmc --help
```

Defaults are 32×32, seed 0, multipliers 1, and output `CraftMC Lively Landscapes.zip`. Minecraft displays the ZIP filename as its pack title, so users can rename it freely; explicit output paths remain supported. The 16×16 option downsamples 32×32 masters. ZIP reproducibility is intended for identical settings and dependencies, not promised across dependency versions. Keep normal maps and previews derived from the same generated source textures; do not duplicate generation logic. Verify changes with focused artifact checks and visual inspection; note when Minecraft or the shaders were not actually tested.
