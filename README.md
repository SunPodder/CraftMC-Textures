# CraftMC

![CraftMC — Colorful worlds. Crafted pixel by pixel.](assets/readme-hero-titled.webp)

**Bright, readable pixel-art terrain for Minecraft Java.** CraftMC builds colorful resource packs with crisp block textures designed to feel at home in lush landscapes and dramatic terrain.

## Packs

- **Lively Landscapes** — a coordinated set of terrain textures, including Nether landscapes and ores, cherry trees, snow, and ice, with biome-aware grass and foliage colors.
- **Tools** — matching swords, pickaxes, axes, shovels, hoes, and spears across familiar Minecraft materials.

Enable either pack—or both—in Minecraft's Resource Packs menu. They are separate packs, so you can choose the look you want. Each generated pack includes 32×32 and 16×16 versions, plus a labeled preview image for each size.

## Build the packs locally

Ready-made resource-pack ZIPs are not included in the source repository yet. Generate them on your computer (or use ZIPs from the project's Releases section when those become available).

With [uv](https://docs.astral.sh/uv/), Python 3.10 or newer, and the repository checked out:

```sh
uv sync --locked
uv run --locked python -m craftmc
```

The command generates every registered pack at 32×32 and 16×16, along with labeled previews, under `output/`. For example, the landscape ZIPs are in `output/landscape/` and the tool ZIPs are in `output/tools/`. Re-running the command replaces those generated files.

Alternatively, install with Python's pip and run the generator:

```sh
python -m pip install .
python -m craftmc
```

## Install in Minecraft

Use the generated ZIP for the pack and resolution you want. Keep it zipped, then place it in Minecraft's resource-pack folder:

- **Windows:** `%APPDATA%\\.minecraft\\resourcepacks`
- **macOS:** `~/Library/Application Support/minecraft/resourcepacks`
- **Linux:** `~/.minecraft/resourcepacks`

Open Minecraft, go to **Options → Resource Packs**, and move the pack into the active column. You can rename the ZIP; Minecraft uses its filename as the pack title.

## License

CraftMC is free software, licensed under the [GNU General Public License v3 or later](LICENSE). Copyright © 2026 Sun Podder.

