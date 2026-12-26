# CraftMC resource pack generator

Generate deterministic Minecraft Java resource packs (pack formats 97–104, including Java 26.4.1) with Python 3.10 or later:

```sh
python -m pip install .
python -m craftmc
```

The no-argument command automatically generates every registered pack at each supported size, overwriting the ZIPs and labeled previews under `output/`:

```text
output/landscape/CraftMC Lively Landscapes 32.zip
output/landscape/CraftMC Lively Landscapes 16.zip
output/landscape/preview-32.png
output/landscape/preview-16.png
output/tools/CraftMC Tools 32.zip
output/tools/CraftMC Tools 16.zip
output/tools/preview-32.png
output/tools/preview-16.png
```

The landscape pack contains block textures and grass and foliage biome colormaps; the tools pack contains swords, pickaxes, axes, shovels, hoes and spears in wood, stone, copper, iron, gold, diamond and netherite. Spears use one drawing, exported in opposite orientations for Minecraft’s inventory and in-hand models. They are separate resource packs and can be enabled together. Minecraft displays the ZIP filename as its pack title, so it can be renamed freely.

Each pack defines its own master resolution, currently 32×32 for both. The generator also produces each successive halved size down to 16×16. Previews use the same generated textures and resolution as their ZIP; transparent textures appear on a checkerboard. They show raw textures, not biome tint or shader lighting.

To customize generation, edit the constants in `craftmc/__main__.py`: `SEED` (default 0), `SATURATION`, `CONTRAST`, `BRIGHTNESS`, and `NORMAL_STRENGTH` (default 1), or `OUTPUT_DIR` (default `output`). Color multipliers and normal strength must be finite and nonnegative; zero normal strength gives flat normals. Identical settings produce identical ZIPs with the same dependencies.

Block `_n.png` files use LabPBR-style normals: red and green encode the tangent-space normal, blue is full ambient occlusion (255), and alpha encodes luminance-derived height. Normal-map slopes wrap across texture boundaries for seamless tiling. Transparent pixels have neutral normals and zero height; neighboring visible pixels do not use transparent RGB to compute slopes. Tools also have matching LabPBR normal and specular maps, with distinct reflectance values for heads and handles. These maps require a shader that supports LabPBR; Minecraft without such a shader uses the ordinary textures instead.

The landscape pack's 256×256 grass and foliage biome colormaps tint textures and models that use biome coloring; untinted blocks are unaffected. Leaves, short and tall grass, and ferns use binary alpha (0 or 255) at both resolutions; transparent pixels use the average visible color to reduce dark mipmap fringes. Other textures, including the grass-block side overlay, can retain partially transparent edges after 16×16 resampling. The binary-alpha rule applies to color textures, not the height channel of their normal maps.
