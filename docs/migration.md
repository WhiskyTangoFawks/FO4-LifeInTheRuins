# Migrating an MO2 modlist into Modbench and git

Lessons from moving Life in the Ruins, a Mod Organizer 2 modlist published through Wabbajack, into Modbench and a git repository. Each lesson is added as it is learned. [workflows.md](https://github.com/WhiskyTangoFawks/ModBench/blob/main/docs/wiki/workflows.md) says how manifests and mod folders sync.

## The repository

- A commit holds no path true only on this machine. Tokens hold paths into the instance, game and downloads folders. Any other machine path goes stale after a clone: clean it out.
- Search every ref for binaries, not only `main`: `git rev-list --objects --all`. Tags can hold a history that `main` no longer reaches.
- Keep the list image in the instance, so `ModListImage` gets a path token.

## MO2's configuration

- Clean MO2's executable registry down to launching the game. Players get no dev tools: stop shipping them through Wabbajack, and make them VS Code user tasks.

## Permissions

The modlist repository and each source mod's remote are public. A commit holds another author's work only as follows:

- Read the mod's Nexus permissions first.
- By default, commit the delta: a patch, or a build step that edits the author's file from its download. A delta is safer, and keeps to Nexus's terms.
- A replacer that ships a whole plugin is sometimes needed, to clean up an old plugin. It is acceptable when it still takes its assets and archives from the original mod.
- A configuration file is not content: a custom one ships whole. It stops working when the author's update changes the configuration.

## Source mods

- A source mod with a repository of its own is pinned as a submodule. Its noHost status clears only once the pin is staged.

## Texture repacks

A repack becomes a source mod whose build rebuilds it from its originals.

- The compiled `.wabbajack` maps each file to its source. Its `modlist` JSON has a `CreateBSA` directive per archive, and one directive per entry whose `To` starts with that directive's `TempID`. `FromArchive` takes the entry unchanged from `ArchiveHashPath`: the download's hash, then the path inside it, through nested archives. `PatchedFromArchive` changed the entry, as texture optimization does.
- Version in git on the repack as it is tracks its BA2s as assets, since no package yields them. Put the originals' files in the source folder instead; git holds none of them.
- The source folder's manifest records each original's package: update manifest finds the download that holds each file's bytes.
- The build file unpacks or copies the entries the repack keeps, packs them under the repack's archive names, and compiles its dummy plugin. A changed entry needs the step that changed it, such as texture optimization run as a task.
