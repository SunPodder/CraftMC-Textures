# CraftMC resource pack generator

Generate a deterministic Minecraft Java resource pack (pack formats 97–104, including Java 26.4.1) with Python 3.10 or later:

```sh
python -m pip install .
python -m craftmc --seed 42
```

By default, the pack is written to `CraftMC Lively Landscapes.zip` and includes a generated mountain landscape icon. Minecraft's resource pack list displays the ZIP filename as the title, not a metadata display name. You can freely rename the ZIP, or pass an explicit output path to the command.

Add `--preview preview.png` to also generate a high-resolution, labeled PNG contact sheet of all block textures. It uses the same seed, color adjustments, and resolution as the ZIP; transparent textures are shown on a checkerboard. For example:

```sh
python -m craftmc craftmc.zip --seed 42 --resolution 16 --preview preview.png
```

The default block textures are 32×32. Use `--resolution 16` to downsample the 32×32 masters. `--saturation`, `--contrast`, and `--brightness` are nonnegative multipliers (default 1); `--normal-strength` controls relief (default 1, zero is flat). Run `python -m craftmc --help` for all options. Identical settings produce identical ZIPs with the same dependencies.

Each block has a LabPBR-style `_n.png`: red and green encode the tangent-space normal, blue is full ambient occlusion (255), and alpha encodes luminance-derived height. Normal-map slopes wrap across texture boundaries for seamless tiling. Transparent pixels have neutral normals and zero height; neighboring visible pixels do not use transparent RGB to compute slopes. These normal maps require a shader that supports LabPBR; Minecraft without such a shader uses the ordinary textures instead.

The pack includes 256×256 grass and foliage biome colormaps. Minecraft applies these as tints to textures/models that use biome coloring; untinted blocks are unaffected. Leaves, short and tall grass, and ferns use binary alpha (0 or 255) at both resolutions; transparent pixels use the average visible color to reduce dark mipmap fringes. Other textures, including the grass-block side overlay, can retain partially transparent edges after 16×16 resampling. The binary-alpha rule applies to color textures, not the height channel of their normal maps.
