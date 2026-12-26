"""Generate every registered resource pack and its previews."""

from pathlib import Path

from .packaging import write_pack
from .registry import PACKS
from .preview import write_preview

# Adjust these values to customize all generated packs.
SEED = 0
SATURATION = 1.0
CONTRAST = 1.0
BRIGHTNESS = 1.0
NORMAL_STRENGTH = 1.0
OUTPUT_DIR = Path("output")


def main() -> None:
    for name, definition in PACKS.items():
        groups = definition.generate(SEED, SATURATION, CONTRAST, BRIGHTNESS, NORMAL_STRENGTH)
        size = definition.master_resolution
        while size >= 16:
            directory = OUTPUT_DIR / name
            zip_name = f"{Path(definition.output).stem} {size}.zip"
            path = write_pack(directory / zip_name, pack=name, seed=SEED,
                              saturation=SATURATION, contrast=CONTRAST, brightness=BRIGHTNESS,
                              normal_strength=NORMAL_STRENGTH, resolution=size, groups=groups)
            preview = write_preview(directory / f"preview-{size}.png", pack=name, seed=SEED,
                                    saturation=SATURATION, contrast=CONTRAST, brightness=BRIGHTNESS,
                                    resolution=size, groups=groups)
            print(f"Wrote {path}")
            print(f"Wrote {preview}")
            size //= 2


if __name__ == "__main__":
    main()
