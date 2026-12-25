"""Command-line entry point for generating a resource pack."""

import argparse

from .pack import write_pack
from .preview import write_preview


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a Minecraft Java resource pack.")
    parser.add_argument("output", nargs="?", default="CraftMC Lively Landscapes.zip", help="output ZIP path (default: CraftMC Lively Landscapes.zip)")
    parser.add_argument("--seed", type=int, default=0, help="texture generation seed")
    parser.add_argument("--saturation", type=float, default=1.0, help="saturation multiplier")
    parser.add_argument("--contrast", type=float, default=1.0, help="contrast multiplier")
    parser.add_argument("--brightness", type=float, default=1.0, help="brightness multiplier")
    parser.add_argument("--normal-strength", type=float, default=1.0, help="normal-map relief strength")
    parser.add_argument("--resolution", type=int, choices=(16, 32), default=32, help="texture size (default: 32; 16 downsamples the master)")
    parser.add_argument("--preview", metavar="PATH", help="also write a labeled PNG texture contact sheet")
    args = parser.parse_args()
    try:
        path = write_pack(args.output, seed=args.seed, saturation=args.saturation,
                          contrast=args.contrast, brightness=args.brightness,
                          normal_strength=args.normal_strength, resolution=args.resolution)
        if args.preview:
            preview_path = write_preview(args.preview, seed=args.seed, saturation=args.saturation,
                                         contrast=args.contrast, brightness=args.brightness,
                                         resolution=args.resolution)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Wrote {path}")
    if args.preview:
        print(f"Wrote {preview_path}")


if __name__ == "__main__":
    main()
