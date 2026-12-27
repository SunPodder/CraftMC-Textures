# Agent guide

## Project

CraftMC generates Minecraft Java resource packs for formats 97–104, including 26.4.1 (format 104). The target is a vibrant, cheerful, readable pixel-art landscape for mostly vanilla gameplay and Tectonic terrain, with BSL or Photon shaders. Favor rich but restrained color and contrast; avoid near-black crevices that shader ambient occlusion can crush. Maintain recognizable materials, coherent edges, and minimal large-scale tiling. Judge shader appearance in-game rather than assuming it from the raw PNGs.

## Architecture

- `craftmc/blocks.py`: deterministic 32×32 block masters. `generate_overworld_terrain`, `generate_nether_terrain_pack`, and `generate_ores` return texture basenames mapped to Pillow images; ore generation can also populate material masks. `_rng(seed, name)` provides stable per-texture randomness and `_adjust` applies shared color settings.
- `craftmc/items.py`: deterministic tool textures and material maps.
- `craftmc/registry.py`: `Pack` definitions, texture groups, and the `PACKS` registry. Overworld Terrain owns biome colormaps, Nether Terrain owns glowstone and its specular map, and Ores owns Overworld ores, Nether gold and quartz ores, ancient debris, and their maps and models. Each pack defines its generator, master resolution, output name, and optional biome colormaps.
- `craftmc/packaging.py`: resampling, biome colormaps, LabPBR maps, and reproducible ZIP packaging. Pack metadata uses `min_format` 97 and `max_format` 104.
- `craftmc/preview.py`: labeled contact sheets generated from the same texture groups and resolution as the pack. Landscape textures are ordered by material and type, with stone/deepslate ore variants adjacent and related particle frames together; tools are grouped by tool type, then material tier, with held variants adjacent. Unrecognized textures follow known groups in deterministic category/name order. Biome-tinted textures appear without game tint; transparent areas use a checkerboard.
- `craftmc/__main__.py`: generates every registered pack and preview at each halved resolution down to 16. Customize the seed, color multipliers, normal strength, and output directory in its constants. `pyproject.toml` and `uv.lock` specify dependencies.

Use `.agents/skills/generate-block-texture/SKILL.md` for block texture changes and `.agents/skills/create-resource-pack/SKILL.md` for new packs. Source generators are authoritative; ZIPs and previews are generated artifacts. Do not hand-edit generated images.

## Generation and output conventions

Run `uv run python -m craftmc` to generate every registered pack. The command overwrites ZIPs and `preview-{size}.png` files under `output/<pack>/`. All current packs produce 32×32 and 16×16 outputs; 16×16 assets derive from their 32×32 masters. Minecraft displays the ZIP filename as its pack title. ZIP reproducibility is intended for identical settings and dependencies, not promised across dependency versions. Keep normal maps and previews derived from the same generated source textures; do not duplicate generation logic. For generator changes, verify deterministic output with identical settings and dependencies, then use focused artifact checks and visual inspection. Whenever adding or modifying a texture, view the result and subjectively judge whether it looks good. Note when Minecraft or shaders were not tested in-game.

The generation settings (`SEED`, `SATURATION`, `CONTRAST`, `BRIGHTNESS`, `NORMAL_STRENGTH`, `OUTPUT_DIR`) live as constants in `craftmc/__main__.py`; the CLI does not expose arguments. Color multipliers and normal strength must be finite and nonnegative; zero normal strength gives flat normals.

Block `_n.png` files use LabPBR-style normals: red and green encode the tangent-space normal, blue is full ambient occlusion (255), and alpha encodes height, except ore-pack normals use opaque alpha (255). Other block heights are luminance-derived; ore mineral masks and facet luminance define pronounced relief against subtler host rock. Ore specular maps use low host-rock reflectance, mineral body reflectance 125 and bright catchlights 240, with green 235 for iron, copper and gold and 50 for other minerals. Ancient debris is treated as a solid material. Single-drop Overworld ores have four equally weighted blockstate/model variants and an unnumbered copy of variant 0 for vanilla inventory models. Normal-map slopes wrap across texture boundaries for seamless tiling. Transparent pixels have neutral normals and zero height; neighboring visible pixels do not use transparent RGB to compute slopes. Tools also have matching LabPBR normal and specular maps, with distinct reflectance values for heads and handles. These maps require a shader that supports LabPBR; Minecraft without such a shader uses the ordinary textures instead.

The Overworld Terrain pack's 256×256 grass and foliage biome colormaps tint textures and models that use biome coloring; untinted blocks are unaffected. Leaves, short and tall grass, and ferns use binary alpha (0 or 255) at both resolutions; transparent pixels use the average visible color to reduce dark mipmap fringes. Other textures, including the grass-block side overlay, can retain partially transparent edges after 16×16 resampling. The binary-alpha rule applies to color textures, not the height channel of their normal maps.

## Documentation and change scope

Treat this file as the canonical source for project-wide architecture, invariants, generation conventions, and contributor expectations. Before adding documentation or instructions, find and extend the existing relevant section or skill; do not create parallel guidance. When a task-specific skill needs shared context, link or briefly reference the canonical rule and add only the workflow detail needed for that task. If behavior or conventions change, update the authoritative instruction and remove or revise stale copies in the same change. Resolve contradictions in favor of the canonical project-wide rule, then align affected skills.

Keep `README.md` oriented toward Minecraft players: pack contents, installation, visual expectations, and concise generation entry point. Keep project-wide architecture, invariants, and contributor expectations here; task-specific skills may expand on the steps and edge cases for their workflow, but should not redefine shared rules.
