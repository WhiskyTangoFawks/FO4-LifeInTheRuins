# Migrating an MO2 modlist into Modbench and git

Lessons from moving Life in the Ruins, a Mod Organizer 2 modlist published through Wabbajack, into Modbench and a git repository. Each lesson is added as it is learned. [workflows.md](https://github.com/WhiskyTangoFawks/ModBench/blob/main/docs/wiki/workflows.md) says how manifests and mod folders sync.

## The repository

- A commit holds no path true only on this machine. Tokens hold paths into the instance, game and downloads folders. Any other machine path goes stale after a clone: clean it out.
- Search every ref for binaries, not only `main`: `git rev-list --objects --all`. Tags can hold a history that `main` no longer reaches.
- Keep the list image in the instance, so `ModListImage` gets a path token.
- A manifest sits only in a mod's folder or a source mod's source folder. The mod manager, its plugins and the game installation are the user's environment, and get none.

## MO2's configuration

- Clean MO2's executable registry down to launching the game. Players get no dev tools: stop shipping them through Wabbajack, and make them VS Code user tasks.
- MO2's `optional/` folder holds files moved by hand out of the author's layout. Install the mod as shipped, and call exclude file on each: the manifest's `exclude` records them.
- A mod whose files come from no download ships only with an Include publisher tag. Once `compiler_settings.json` exists, the Wabbajack CLI ignores the `WABBAJACK_*` flags in `meta.ini`, so an old list can carry a mod whose flag never reached the file. Read Modbench's no-way-to-ship problems on `compiler_settings.json`.

## Permissions

The modlist repository and each source mod's remote are public. A commit holds another author's work only as follows:

- Read the mod's Nexus permissions first.
- By default, commit the delta: a patch, or a build step that edits the author's file from its download. A delta is safer, and keeps to Nexus's terms.
- A replacer that ships a whole plugin is sometimes needed, to clean up an old plugin. It is acceptable when it still takes its assets and archives from the original mod.
- A configuration file is not content: a custom one ships whole. It stops working when the author's update changes the configuration.

## Source mods

- A source mod with a repository of its own is pinned as a submodule. Its noHost status clears only once the pin is staged.
- A mod the user authored keeps its assets in its repository, beside its plugin source, and its source manifest names no package: Nexus is where it publishes, not what it is made from. Version in git leaves them out (#2229). Let them in through the repository's `.gitignore` and commit them; update manifest then drops the package.
- A mod whose whole folder git holds needs no manifest. Git holds every file the manifest would record, and update manifest refuses the mod.
- To fold a source mod's own repository into the modlist repository, keep its history: commit in the source, move its `.git` aside, then `git merge -s ours --allow-unrelated-histories` its HEAD and `git read-tree --prefix=source/<name>/` it. Modbench writes the folder's `.gitignore` line once the `.git` is gone. After a mod rename, fix the source's manifest line in its `.gitignore` by hand (#2337).
- A merge made to hide complexity, with no history to hold it, loses its reason once git and a spec hold that complexity. Split it back: each author's mod as shipped, LitR's edits as replacers and patches, with history.
- No gesture turns a source mod back into a downloaded mod: a manifest that names a repository makes the mod a source mod. Delete the manifest, upgrade the mod from its download, then update manifest.

## The game

- Steam still serves old depot versions: `download_depot` in Steam's console fetched 1.10.163's `Fallout4.exe` byte for byte. 7 of Fallout 4's 14 depots changed after 1.10.163.
- Fetch the depots before the game mods' first update manifest: a manifest keeps its depot versions while its files' bytes are unchanged, so one written first names the install's versions until deleted and made again.
- A game downgraded by another author's patches can hold repacked archives. LitR's Meshes, Materials and Sounds BA2s held 1.10.163's files byte for byte, less four that next-gen dropped, in archives of other bytes.
- An old modlist's masters and Creation Club plugins can be cleaned copies. Compare a master's record count with the depot's copy before you read a difference as a game version.
- Ship the game's masters as their depots ship them, uncleaned. An ITM in a DLC master does nothing, as the DLCs load right after `Fallout4.esm`. A cleaned master is a replacer of Bethesda's records, and Mutagen refuses some masters: `DLCCoast.esm` holds deleted records that keep their fields.

## Plugin types

- A plugin is a master by an `.esm` or `.esl` extension or the Master flag, and light by an `.esl` extension or the Small flag. An `.esp` flagged only light is a non-master: the game loads it after every master, whatever its line in `plugins.txt`.

## Plugin order

- A new plugin's line lands at the winning end, in Modbench as in MO2. Place it when it lands, in its mod's block: unplaced, the cleanup's new plugins collected after the generated patches, and two cell-edit patches won their cells from the previs plugins.

## Texture repacks

A repack becomes a source mod whose build rebuilds it from its originals. Its mod source holds only directions, the build file and the manifest, so the modlist repository holds it, with no remote of its own.

- The compiled `.wabbajack` maps each file to its source. Its `modlist` JSON has a `CreateBSA` directive per archive, and one directive per entry whose `To` starts with that directive's `TempID`. `FromArchive` takes the entry unchanged from `ArchiveHashPath`: the download's hash, then the path inside it, through nested archives. `PatchedFromArchive` changed the entry, as texture optimization does.
- Version in git on the repack as it is tracks its BA2s as assets, since no package yields them. Put the originals' files in the source folder instead; git holds none of them.
- The source folder's manifest records each original's package: update manifest finds the download that holds each file's bytes.
- The build file unpacks or copies the entries the repack keeps, packs them under the repack's archive names, and compiles its dummy plugin. A changed entry needs the step that changed it, such as texture optimization run as a task.
- A pack of hundreds of loose files hangs while the build trashes them (#2338). Once the archive is written, delete the packed loose files from the mod folder by hand. The build then finishes, but its manifest still names them: remove their lines.
- A texture pack's archive stacks by its loader's place in the plugin order. By default the loader is a light master in one block after the Creation Club plugins, so every other archive wins over it: a LitR loader is an `.esl`, and an author's takes the Master flag in its manifest. A pack whose archive must win over another mod's stays a non-master after that mod's plugin. Decide by the archive conflicts, not by name.
- Loose files win over every archive. A repack of loose files loses what they won: check it before you place the loader.
