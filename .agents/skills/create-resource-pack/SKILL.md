---
name: create-resource-pack
description: Add a deterministic Minecraft resource pack to the registry and shared generation pipeline.
---

# Create a resource pack

Read `AGENTS.md`, `craftmc/registry.py`, `craftmc/packaging.py`, `craftmc/preview.py`, and the relevant generators before editing. Use the block-texture skill for individual landscape block assets.

## Define and register the pack

- Identify the target Minecraft texture paths and basenames, including all required faces and transparency or tint behavior. Design deterministic master-resolution Pillow images consistent with the pack's art direction; use explicit seeded randomness rather than process-global randomness or randomized hashes.
- Add a generator with the existing `(seed, saturation, contrast, brightness, normal_strength)` signature. Return `TextureGroups`: a mapping of texture category (such as `block` or `item`) to basename mappings, whose values are `(color, normal, specular)` image tuples. Use `None` for maps to be derived or omitted by the shared pipeline. All color images must match the pack's square master resolution.
- Add a `Pack` to `PACKS` in `craftmc/registry.py` with a unique registry key and name, ZIP output name, master resolution, generator, and `colormaps=True` only if grass and foliage biome colormaps are needed. Follow existing pack definitions. Sizes must be powers of two and at least 16; the entrypoint repeatedly halves the master size through 16.

## Use the shared pipeline

`python -m craftmc` generates each registered pack once, then passes the same texture groups to `write_pack` and `write_preview` for each size. The ZIP and contact sheet go under `output/<registry-key>/`, named from the pack's output stem plus the size and `preview-<size>.png`, respectively. Shared packaging writes metadata and an icon, resizes textures, derives missing normals, and handles existing block ore and item specular behavior. Supplied normals are regenerated when downsampling; review the pipeline if a new material requires different map handling. Do not create a parallel packaging or preview implementation.

## Verify

Run `uv run python -m craftmc` and inspect every size of the new pack and preview. Check ZIP paths, metadata, image sizes, color and alpha, normal/specular maps, and preview inclusion; check that unrelated packs remain correct. Generate twice with identical settings and dependencies and compare ZIPs for reproducibility. Exercise relevant settings and material-specific edge cases with focused tests or artifact checks. Inspect the textures in Minecraft with the intended shaders when available; otherwise report that in-game and shader appearance were not verified. Generated outputs are artifacts: change source generators, not ZIP contents or preview images by hand.
