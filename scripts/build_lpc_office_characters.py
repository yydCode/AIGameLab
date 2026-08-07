"""Build modern LPC office character sheets used by the Godot project."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from PIL import Image


CELL_SIZE = 64
PACKED_SIZE = (576, 576)
ROW_LAYOUT = (
    (8, 9),
    (9, 9),
    (10, 9),
    (11, 9),
    (0, 7),
    (1, 7),
    (2, 7),
    (3, 7),
    (20, 6),
)


@dataclass(frozen=True)
class CharacterSpec:
    name: str
    body: str
    head: str
    top: str
    pants: str
    shoes: str
    hair: str
    eyes: str
    brows: str
    nose: str


CHARACTERS = (
    CharacterSpec(
        "player",
        "teen_light.png",
        "male_light.png",
        "player_teal_buttoned.png",
        "navy.png",
        "brown.png",
        "player.png",
        "eyes_brown.png",
        "brows_dark_brown.png",
        "nose_button_light.png",
    ),
    CharacterSpec(
        "zhang",
        "teen_amber.png",
        "male_amber.png",
        "zhang_charcoal_tshirt.png",
        "slate.png",
        "black.png",
        "zhang.png",
        "eyes_gray.png",
        "brows_black.png",
        "nose_button_amber.png",
    ),
    CharacterSpec(
        "li",
        "teen_olive.png",
        "male_olive.png",
        "li_forest_tshirt.png",
        "brown.png",
        "black.png",
        "li.png",
        "eyes_brown.png",
        "brows_chestnut.png",
        "nose_button_olive.png",
    ),
    CharacterSpec(
        "wang",
        "teen_light.png",
        "female_light.png",
        "wang_lavender_cardigan.png",
        "charcoal.png",
        "brown.png",
        "wang.png",
        "eyes_gray.png",
        "brows_raven.png",
        "nose_button_light.png",
    ),
)


def pack_layer(source: Image.Image) -> Image.Image:
    if source.width < 13 * CELL_SIZE or source.height < 21 * CELL_SIZE:
        raise ValueError(f"Unexpected LPC layer size: {source.size}")

    packed = Image.new("RGBA", PACKED_SIZE)
    for packed_row, (source_row, frame_count) in enumerate(ROW_LAYOUT):
        for column in range(frame_count):
            frame = source.crop(
                (
                    column * CELL_SIZE,
                    source_row * CELL_SIZE,
                    (column + 1) * CELL_SIZE,
                    (source_row + 1) * CELL_SIZE,
                )
            )
            packed.alpha_composite(frame, (column * CELL_SIZE, packed_row * CELL_SIZE))
    return packed


def load_full_layer(path: Path) -> Image.Image:
    with Image.open(path) as source:
        layer = source.convert("RGBA")
    if layer.width != 13 * CELL_SIZE or layer.height < 21 * CELL_SIZE:
        raise ValueError(f"Unexpected LPC layer size for {path}: {layer.size}")
    return layer


def build_character(
    spec: CharacterSpec,
    art_source: Path,
) -> Image.Image:
    full_sheet = Image.new("RGBA", (13 * CELL_SIZE, 46 * CELL_SIZE))
    layer_paths = (
        art_source / "body" / spec.body,
        art_source / "head" / spec.head,
        art_source / "pants" / spec.pants,
        art_source / "shoes" / spec.shoes,
        art_source / "tops" / spec.top,
        art_source / "face" / spec.nose,
        art_source / "face" / spec.eyes,
        art_source / "face" / spec.brows,
        art_source / "hair" / spec.hair,
    )
    for path in layer_paths:
        full_sheet.alpha_composite(load_full_layer(path), (0, 0))
    return pack_layer(full_sheet)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    default_source = repo_root / "game/assets/open_source/lpc_office_characters"
    default_art_source = repo_root / "art_sources/lpc_office_characters"

    parser = argparse.ArgumentParser()
    parser.add_argument("--art-source", type=Path, default=default_art_source)
    parser.add_argument("--output-dir", type=Path, default=default_source)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for spec in CHARACTERS:
        output = args.output_dir / f"{spec.name}_v3.png"
        build_character(spec, args.art_source).save(
            output,
            optimize=True,
        )
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
