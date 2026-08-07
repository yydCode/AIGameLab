# LPC Office Characters

This directory contains four project-specific character sheets composed from
layers in the Universal LPC Spritesheet Character Generator.

- Upstream project: https://github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator
- Source snapshot used: https://github.com/sanderfrenken/Universal-LPC-Spritesheet-Character-Generator
- Cell size: 64x64 pixels
- Packed sheet: 576x576 pixels
- Rows 0-3: 9-frame walk, ordered up, left, down, right
- Rows 4-7: 7-frame work/gesture, ordered up, left, down, right
- Row 8: 6-frame reaction/hurt animation

## Compositions

- `player.png`: light male base, dark-brown parted hair, teal collared jacket,
  charcoal formal trousers, brown shoes.
- `zhang.png`: amber male base, black high-and-tight hair, charcoal collared
  jacket, navy formal trousers, black shoes.
- `li.png`: olive male base, chestnut plain hair, forest collared jacket, brown
  formal trousers, black shoes.
- `wang.png`: light female base, raven pixie hair, lavender blouse, charcoal
  trousers, brown shoes.

The original layers were composited without resampling, then only the animation
rows used by this game were copied into the packed sheets. Pixel colors and the
64x64 frame grid remain unchanged.

The upstream assets have per-layer attribution and licensing. `CREDITS.csv.txt` is
the authoritative attribution list. This project distributes the combined
character sheets under CC BY-SA 3.0 as the common compatible asset license.
License texts are retained in this directory.
