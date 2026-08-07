# Kenney Roguelike Characters Derivatives

The four `64x64`-cell office character sheets in this directory are generated
from Kenney's **Roguelike Characters 2.0** modular spritesheet.

- Official source: https://kenney.nl/assets/roguelike-characters
- Author: Kenney / Kenney Vleugels
- License: Creative Commons Zero 1.0 Universal (CC0 1.0)
- Source pack date: 2015-05-20
- Local source: `roguelikeChar_transparent.png`
- Local license: `LICENSE.txt`
- Modifications: body, clothing, hair, glasses, facing variants, four-frame walk
  bounce, and nearest-neighbor 4x scaling were composed by this project.

Regenerate with:

```powershell
C:\Users\26248\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe `
  scripts\build_cc0_character_sheets.py `
  --source game\assets\open_source\kenney_roguelike_characters\roguelikeChar_transparent.png `
  --output game\assets\open_source\kenney_roguelike_characters
```

The generation script requires Pillow and does not run as part of the game.
