# LitR - Fallout 4 Archives

This mod replaces the `Fallout 4` mod's `Fallout4 - Meshes.ba2` and `Fallout4 - Sounds.ba2`. Each replacer is the 1.10.163 archive without the paths that no next-gen archive holds.

## Why

LitR runs on game version 1.10.163, and players install the next-gen version. Wabbajack makes LitR's game archives from the player's next-gen files. It matches each file by name, and ships a delta where the bytes differ. A file whose name next-gen does not hold has no source, so Wabbajack ships the whole file. That file is Bethesda's. This mod drops those files, so Wabbajack ships none.

`compiler_settings.json` ignores the `Fallout 4` mod's two archives, so Wabbajack ships only the replacers.

## Build

`write_build.py` writes `build.json`. Run it again when the source folder's archives or the next-gen game's archives change. It logs each path it drops. Check that no plugin references a dropped path.

## Removal

Remove this mod when LitR upgrades to the newest game version. Remove its two `Ignore` entries in `compiler_settings.json` with it.
