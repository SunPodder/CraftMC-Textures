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

Registration in `generate_blocks` automatically includes each texture in both the ZIP and the labeled preview. `write_pack` resamples the 32×32 master to the requested 16×16 or 32×32 size, then derives a matching `<name>_n.png` using `normal_map`; don't add a separate hard-coded normal or preview list. Normal-map channels are R/G tangent-space normals, B=255 (full AO), and A=luminance-derived height; transparent source pixels are neutral with zero height. `--normal-strength` controls the slope. If the material needs a genuinely different height model, update the shared pipeline deliberately and preserve these conventions rather than silently bypassing it.

## 4. Verify the resulting artifacts

Generate both resolutions and a preview, without overwriting the user's existing files:

```sh
uv run python -m craftmc /tmp/craftmc-check-32.zip --seed 42 --preview /tmp/craftmc-check.png
uv run python -m craftmc /tmp/craftmc-check-16.zip --seed 42 --resolution 16
uv run python -m craftmc /tmp/craftmc-check-repeat.zip --seed 42
cmp /tmp/craftmc-check-32.zip /tmp/craftmc-check-repeat.zip
```

Inspect each changed texture and its `_n.png` in both ZIPs: exact names, image dimensions, appropriate alpha and tint, and normal-map channels. Inspect the contact sheet for inclusion, recognizable detail, tiling risks, and preserved pixel-art character. Also exercise any new settings and material-specific edge cases. Use an actual Minecraft scene with the relevant shader if available; otherwise explicitly report that in-game appearance and shader compatibility remain unverified. The preview shows raw textures, not Minecraft biome tint or shader lighting.
