# Life in the Ruins -  A Fallout 4 Modlist

This folder is a Mod Organizer 2 portable instance for Fallout 4, and the modlist repository: git holds each mod's manifest, the profiles and the instance configuration, not the mods' files. Git is the developer tool for the modlist. Wabbajack, configured by `compiler_settings.json`, builds the list players install. Modbench, a pre-alpha VS Code extension the user develops, manages the instance. [workflows.md](https://github.com/WhiskyTangoFawks/ModBench/blob/main/docs/wiki/workflows.md) says how manifests and mod folders sync; [CONTEXT.md](https://github.com/WhiskyTangoFawks/ModBench/blob/main/CONTEXT.md) holds the vocabulary.

## Tools

- `modbench` MCP server: serves only while the instance is open in Modbench. When it is unreachable, ask the user to open it.
- `mod_update_manifest`: its report is the modlist's validation.
- `mod_build`: compiles a source mod's plugin source with Mutagen. A failed compile is a plugin validation failure.
- `list_source_problems`: the Problems panel's errors on every plugin source file.
- Wabbajack compile takes about an hour. It is not a validation gate.

## Rules that matter

- Change the instance through Modbench's gestures where they exist, and through files where they don't. A gesture validates its change and carries it everywhere it applies. Modbench's watchers pick up a direct file edit, but nothing checks it.
- When Modbench misbehaves, report it to the user- Modbench is still in alpha, and the user is the developer of it. Leave a bug a regular user would hit in place; fix by hand a state only Modbench's development left, such as a file an older build wrote wrong.
- The repository is public. Never whitelist another author's mod files in `.gitignore`: that republishes their assets.
- A new file at the instance root needs a `!/` line in `.gitignore`, or git ignores it, and an `Ignore` entry in `compiler_settings.json`, or Wabbajack ships it to players.
- The Wabbajack CLI reads only `compiler_settings.json`, through `~/Games/FO4/LitR.compiler_settings`, which links to it. The file names mods by folder name; `meta.ini` `WABBAJACK_*` flags count only when the file is absent. Renaming or removing a mod leaves its entry stale with no error: update the entry.
- Versions follow semver for saves: major breaks saves, minor keeps them but can need a step the changelog names, patch needs nothing.
- Dogfooding progress is the checklist in `docs/dogfooding.md`. Resume at its first unchecked item that isn't blocked, and tick items and add blockers and new items as the work happens.
- Commit a manifest that shows a Modbench bug once the bug is filed: what matters is that manifests and build files are correct.
- Delete a source folder only when its HEAD is in the history that replaces it and nothing in it is uncommitted.
- Keep each source mod's plugin source and built plugin in step, so either can be pulled from: build after every source change, and when a Modbench update changes the plugin source it writes, decompile and build.
- Compare two copies of a plugin by normalised body, not `content_hash`: the hash covers `VersionControl`, `FormVersion` and the cell group timestamps, so a re-save differs everywhere.
- Add each lesson about moving an MO2 modlist into Modbench and git to `docs/migration.md`.
- Settle a question about the data with the files and Modbench's reads, and a question about the running game by asking the user to test it in game. Treat modding folklore, your own included, as a hypothesis: much of it is Skyrim's, and a claim often fails across games and game versions. Check it against this instance's game and game version, which list_profiles gives.

## Modlist policy

How each mod comes to match its manifest.

- A mod is installed as its author ships it: the same paths, bytes and archives as its package. A change LitR makes lives in a LitR mod.
- A settings file LitR changes is an override in a `LitR Config - <mod>` mod, on the winning side of the mod it configures.
- A `_DISTR.ini` (Spell Perk Item Distributor) or `_SWAP.ini` (Base Object Swapper) is a mod's own file, not a setting: it changes records at runtime, as a plugin does at load.
- A LitR patch holds LitR's edits to other mods' records, one mod per responsibility. A patch between two mods names both. A patch that edits cells loads in the Previs - LitR Cell Edits separator, before the previs mods; the rest load in LitR - Patches, after them. A patch switches a recipe off with a condition that never holds, and a reference off by the Initially Disabled flag.
- A mod whose plugin holds only overrides, ships no other file and is no plugin's master becomes a LitR patch.
- When LitR removes an author's edits, the author's mod stays installed as shipped, and a source mod builds a replacer that wins its plugin's file name. Removals that follow a rule, `clean` among them, are a script step that reads the author's plugin and writes the replacer, so the author's update is a rebuild. A replacer whose removals are chosen by hand is a repository of its own, one commit per step: Init the author's plugin, `clean`, then LitR's removals. A patch cannot remove an override.
- The user's own mods are one mod and one repository per Nexus page. An edit LitR makes to one of them is published as a new file version.
- One of the user's own mods whose download holds more than one plugin ships a FOMOD installer. Its build zips every option to release.zip, and its fomod step keeps LitR's choices.
- A repack exists for content, disk space or texture performance. The BA2 limit is no reason: Addictol's `bArchiveLimits` lifts it. A repack is a source mod whose build rebuilds it from its originals.
- A texture pack packs DDS into `<plugin> - Textures.ba2` and the rest into `<plugin> - Main.ba2`, loaded by the mod's plugin or a header-only ESL dummy. Every dummy loads after the Creation Club plugins. Face textures keep one resolution per set, against the rusty face bug.
- The manifest says what a file is and where it comes from; the build says how it is made. An ESL flag and a texture pack are build steps.
- The game's files are mods. The stock game folder holds only `Fallout4.exe`.
- Runtime output is in no mod: manifests and Wabbajack exclude it. A runtime file the user edits by hand and ships is in a LitR config mod.
- A separator's name is its group, then ` - ` and a subgroup where the group has subgroups, such as `Textures - Objects`. A group's separators sit together in the mod order.
- A mod that no download provides is the user's decision.
- A download whose author forbids automation stays in its manifest, and the player fetches it by hand.
- `downloads/` holds only the downloads the modlist installs from. When a mod moves to a new download, the download it replaces is deleted, and the mod's `meta.ini` names the new one.
