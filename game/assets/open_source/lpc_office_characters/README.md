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

The `*_v3.png` sheets rebuild the cast with slimmer teen bodies, explicit
opaque human head layers, restrained facial details, and modern office-casual
clothes while preserving the same frame grid. Source layers are retained under
`art_sources/lpc_office_characters/`; rebuild them with
`scripts/build_lpc_office_characters.py`.

## Compositions

- `player.png`: light male base, dark-brown parted hair, teal collared jacket,
  charcoal formal trousers, brown shoes.
- `zhang.png`: amber male base, black high-and-tight hair, charcoal collared
  jacket, navy formal trousers, black shoes.
- `li.png`: olive male base, chestnut plain hair, forest collared jacket, brown
  formal trousers, black shoes.
- `wang.png`: light female base, raven pixie hair, lavender blouse, charcoal
  trousers, brown shoes.

## Modern V3 identities

- `player_v3.png`: light skin, brown eyes, parted hair, teal buttoned T-shirt,
  navy trousers, and brown casual shoes.
- `zhang_v3.png`: amber skin, gray eyes, high-and-tight hair, charcoal T-shirt,
  slate trousers, and black casual shoes.
- `li_v3.png`: olive skin, brown eyes, chestnut fringe, forest T-shirt, brown
  trousers, and black casual shoes.
- `wang_v3.png`: light skin, gray eyes, raven pixie hair, lavender cardigan,
  charcoal trousers, and brown casual shoes.

The original layers were composited without resampling, then only the animation
rows used by this game were copied into the packed sheets. Pixel colors and the
64x64 frame grid remain unchanged.

The upstream assets have per-layer attribution and licensing. `CREDITS.csv.txt` is
the authoritative attribution list. This project distributes the combined
character sheets under CC BY-SA 3.0 as the common compatible asset license.
License texts are retained in this directory.
