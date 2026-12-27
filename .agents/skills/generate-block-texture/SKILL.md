---
name: generate-block-texture
description: Add or change a deterministic Minecraft block texture and its generated normal map, preview, and resource-pack assets.
---

# Generate a block texture

Use this workflow when adding or revising a block texture in CraftMC. Read `AGENTS.md` and the relevant generators before editing.

## 1. Identify the Minecraft assets

Determine the exact `assets/minecraft/textures/block/` basenames used by the target Minecraft version, including distinct top, side, bottom, overlay, or other required faces. A block name is not always a texture name. Check the target version's asset/model definitions when uncertain; do not guess that one file covers every face. Respect biome tinting, cutout transparency, and existing model behavior. Keep ordinary opaque block faces opaque; an overlay is not a substitute for the underlying face.

## 2. Generate the 32×32 master

In `craftmc/blocks.py`, reuse an existing material helper when suitable, or add a small dedicated helper taking an explicit `numpy.random.Generator` and returning a 32×32 Pillow RGB/RGBA image. Use pixel-aligned shapes, a material-specific palette, and a recognizable silhouette; avoid excessively noisy high-frequency details and near-black crevices. Preserve the cheerful, shader-friendly art direction in `AGENTS.md`.

Register each required texture basename in the dictionary inside `generate_blocks`. Seed random work with `_rng(seed, texture_name)` (use a stable, distinct name for any independent substream), never process-global randomness or Python's randomized `hash()`. Existing shared `_adjust` applies saturation, contrast, and brightness after generation and preserves alpha; do not apply these a second time in a new helper. Biome-tinted assets should use suitable neutral/grayscale source colors so the game tint can do its job; retain alpha only where the asset actually needs it.

## 3. Pack, normal maps, and preview

Registering a basename in `generate_blocks` includes it in the landscape packs and previews; do not add separate packaging or preview lists. The shared pipeline resamples each 32×32 master and derives its `<name>_n.png`; follow the normal-map conventions in `AGENTS.md`. `NORMAL_STRENGTH` in `craftmc/__main__.py` controls slope. If a material needs a different height model, change the shared pipeline deliberately and keep its rules consistent.

## 4. Generate and inspect artifacts

Run `uv run python -m craftmc` after source changes. The landscape outputs are `output/landscape/CraftMC Lively Landscapes {32,16}.zip` and `output/landscape/preview-{32,16}.png`. Configure seed and other settings in `craftmc/__main__.py` only when needed; restore intended settings after temporary changes.

Inspect the changed texture and its generated normal in both sizes. Confirm expected inclusion, dimensions, alpha/tint behavior, recognizable pixel art, and tiling. Follow the project-wide artifact, repeatability, and visual-review expectations in `AGENTS.md`; the preview shows raw textures, not Minecraft biome tint or shader lighting. Report if in-game appearance or shader compatibility was not tested.
