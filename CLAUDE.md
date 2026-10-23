# Life in the Ruins -  A Fallout 4 Modlist

This folder is a Mod Organizer 2 portable instance for Fallout 4, and the modlist repository: git holds each mod's manifest, the profiles and the instance configuration, not the mods' files. Git is the developer tool for the modlist. Wabbajack, configured by `compiler_settings.json`, builds the list players install. Modbench, a pre-alpha VS Code extension the user develops, manages the instance. [workflows.md](https://github.com/WhiskyTangoFawks/ModBench/blob/main/docs/wiki/workflows.md) says how manifests and mod folders sync; [CONTEXT.md](https://github.com/WhiskyTangoFawks/ModBench/blob/main/CONTEXT.md) holds the vocabulary.

## Tools

- `modbench` MCP server: serves only while the instance is open in Modbench. When it is unreachable, ask the user to open it.
- `mod_update_manifest`: its report is the modlist's validation.
- `mod_build`: compiles a source mod's plugin source with Mutagen. A failed compile is a plugin validation failure.
- `list_source_problems`: the Problems panel's errors on every plugin source file.
- Wabbajack compile takes about an hour. It is not a validation gate.

## Rules that matter

- Change the instance through Modbench's gestures. A gesture validates its change and carries it everywhere it applies. Modbench's watchers pick up a direct file edit, but nothing checks it.
- When Modbench misbehaves, fix it in its repository or file an issue on WhiskyTangoFawks/ModBench. Never work around it.
- The repository is public. Never whitelist another author's mod files in `.gitignore`: that republishes their assets.
- A new file at the instance root needs a `!/` line in `.gitignore`, or git ignores it, and an `Ignore` entry in `compiler_settings.json`, or Wabbajack ships it to players.
- The Wabbajack CLI reads only `compiler_settings.json`, which names mods by folder name; `meta.ini` `WABBAJACK_*` flags count only when the file is absent. Renaming or removing a mod leaves its entry stale with no error: update the entry.
- A mod folder holding only `meta.ini`, with "packed into" or "repacked into" in its name, is intentional: it shows players a mod that a repack holds. Keep it.
- Versions follow semver for saves: major breaks saves, minor keeps them but can need a step the changelog names, patch needs nothing.
