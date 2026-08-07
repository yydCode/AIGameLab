"""Build four office character sheets from Kenney's CC0 modular sprites.

Requires Pillow. The input pack is recorded under
game/assets/open_source/kenney_roguelike_characters/.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


SOURCE_TILE_SIZE = 16
SOURCE_PITCH = 17
OUTPUT_SCALE = 4
OUTPUT_CELL_SIZE = SOURCE_TILE_SIZE * OUTPUT_SCALE
FRAMES_PER_DIRECTION = 4


@dataclass(frozen=True)
class CharacterSpec:
    filename: str
    body: tuple[int, int]
    shirt: tuple[int, int]
    trousers: tuple[int, int]
    hair: str
    hair_color: str
    glasses: bool = False


CHARACTERS = (
    CharacterSpec("player.png", (0, 1), (10, 0), (24, 4), "short", "#263238"),
    CharacterSpec("zhang.png", (0, 2), (14, 5), (25, 4), "short", "#15191d", True),
    CharacterSpec("li.png", (0, 0), (6, 0), (18, 4), "side", "#6b3f22"),
    CharacterSpec("wang.png", (0, 0), (14, 0), (20, 4), "bob", "#3d2a3d"),
)


def source_tile(source: Image.Image, coordinate: tuple[int, int]) -> Image.Image:
    column, row = coordinate
    left = column * SOURCE_PITCH
    top = row * SOURCE_PITCH
    return source.crop(
        (left, top, left + SOURCE_TILE_SIZE, top + SOURCE_TILE_SIZE)
    ).convert("RGBA")


def compose_front(source: Image.Image, spec: CharacterSpec) -> Image.Image:
    sprite = Image.new("RGBA", (SOURCE_TILE_SIZE, SOURCE_TILE_SIZE))
    sprite.alpha_composite(source_tile(source, spec.body))
    sprite.alpha_composite(source_tile(source, spec.trousers))
    sprite.alpha_composite(source_tile(source, spec.shirt))
    draw = ImageDraw.Draw(sprite)
    hair = spec.hair_color
    if spec.hair == "bob":
        draw.polygon([(5, 0), (10, 0), (11, 2), (11, 6), (10, 6), (10, 2), (5, 2), (5, 6), (4, 6), (4, 2)], fill=hair)
    elif spec.hair == "side":
        draw.polygon([(5, 0), (10, 0), (10, 2), (8, 1), (7, 2), (5, 2)], fill=hair)
        draw.point((5, 3), fill=hair)
    else:
        draw.polygon([(5, 0), (10, 0), (10, 2), (9, 1), (5, 2)], fill=hair)
    if spec.glasses:
        draw.line([(5, 4), (7, 4)], fill="#d8eef2")
        draw.line([(8, 4), (10, 4)], fill="#d8eef2")
        draw.point((7, 4), fill="#4b5960")
        draw.point((8, 4), fill="#4b5960")
    return sprite


def facing_variants(front: Image.Image, spec: CharacterSpec) -> list[Image.Image]:
    left = front.copy()
    left_draw = ImageDraw.Draw(left)
    skin = front.getpixel((7, 3))
    left_draw.rectangle((8, 3, 10, 5), fill=skin)
    left_draw.point((5, 4), fill="#3a2a22")

    back = front.copy()
    back_draw = ImageDraw.Draw(back)
    back_draw.rectangle((5, 2, 10, 6), fill=spec.hair_color)
    if spec.hair == "bob":
        back_draw.rectangle((4, 3, 11, 6), fill=spec.hair_color)
    right = ImageOps.mirror(left)
    return [front, left, right, back]


def build_sheet(source: Image.Image, spec: CharacterSpec) -> Image.Image:
    sheet = Image.new(
        "RGBA",
        (
            OUTPUT_CELL_SIZE * FRAMES_PER_DIRECTION,
            OUTPUT_CELL_SIZE * 4,
        ),
    )
    directions = facing_variants(compose_front(source, spec), spec)
    bob_offsets = (0, -1, 0, -1)
    for row, direction in enumerate(directions):
        for column, offset_y in enumerate(bob_offsets):
            frame = Image.new("RGBA", (SOURCE_TILE_SIZE, SOURCE_TILE_SIZE))
            frame.alpha_composite(direction, (0, offset_y))
            scaled = frame.resize(
                (OUTPUT_CELL_SIZE, OUTPUT_CELL_SIZE), Image.Resampling.NEAREST
            )
            sheet.alpha_composite(
                scaled,
                (column * OUTPUT_CELL_SIZE, row * OUTPUT_CELL_SIZE),
            )
    return sheet


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    source = Image.open(args.source).convert("RGBA")
    for spec in CHARACTERS:
        build_sheet(source, spec).save(args.output / spec.filename, optimize=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
