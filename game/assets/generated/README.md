# AI Startup Office Map

`ai_startup_office_map.png` was finalized on 2026-08-06 with `gpt-image-2`
through a user-provided OpenAI-compatible image endpoint. No API credentials are
stored in this repository.

The adopted map is a style-transfer iteration based on the initial four-zone
office layout. The generated source was reduced to 640x360 and enlarged to the
game's exact 1280x720 canvas with nearest-neighbor sampling. This creates stable
2x pixel blocks instead of relying on a smooth pixel-art filter. Godot renders
all characters, labels, HUD, live indicators and collision separately.

## Final Prompt

```text
Use case: style-transfer
Asset type: optimized candidate background map for a cozy pixel-art Godot life-simulation game
Input image: Image 1 is the layout reference and edit target. Preserve its four-room office layout and central cross-shaped walkway.
Primary request: Rebuild the complete image as authentic low-resolution handcrafted pixel art for a warm and healing AI startup company game. Keep the engineering room upper left, product room upper right, UX design room lower left, meeting room lower right, and coffee bar bottom center, but simplify every object into a clean readable game sprite.
Pixel-art rules: use a strict 32x32 tile vocabulary; visibly square pixels; deliberate 1-pixel and 2-pixel clusters; hard stair-step edges; flat color ramps; at most four shades per material; compact shadows directly under objects; no sub-pixel detail; no smooth highlights; no texture noise. The result must look drawn at 640x360 and enlarged 2x with nearest-neighbor scaling.
Healing mood: soft morning light, quiet productivity, warm desk lamps, small green plants, mugs, notebooks, cushions and a few personal desk objects. Calm, welcoming, playful and uncluttered while remaining a real AI startup office.
Palette: a limited balanced palette of warm honey wood, sage green, muted teal, soft sky blue, pale warm gray, butter yellow, dusty coral and gentle lavender accents. Light and airy; preserve strong floor/wall contrast for gameplay readability.
Composition: true orthographic top-down RPG map, no perspective and no isometric view. Entire rectangular office boundary visible. Broad unobstructed central paths. Furniture aligned to a visible tile grid with generous standing space in front of every desk and doorway.
Constraints: no people, no characters, no UI, no HUD, no text, no letters, no logos, no watermark. No realistic monitor content, no photorealism, no 3D rendering, no painterly brushwork, no gradients, no anti-aliasing, no blurry pixel filter, no excessive tiny details, no fantasy items, no weapons, no bedroom furniture. Do not crop any outer wall.
```
