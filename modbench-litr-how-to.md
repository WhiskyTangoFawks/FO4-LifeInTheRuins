# Set up LitR in Modbench

This page is for a modder who wants to work on Life in the Ruins in [Modbench](https://github.com/WhiskyTangoFawks/ModBench). To play LitR, install it with Wabbajack: the [README](README.md) says how.

## What you need

- Fallout 4 on Steam, with all six DLCs, at the current version. LitR runs game version 1.10.163, and Steam still serves its files.
- About 220 GB free on one drive: about 110 GB of mods, 100 GB of downloads, and the deployment folder's hardlinks.
- Git access to GitHub. The modlist names its source mods' repositories by SSH URLs. Without a GitHub SSH key, run `git config --global url."https://github.com/".insteadOf git@github.com:`, and git fetches them over HTTPS.
- VS Code 1.101 or later, git, 7-Zip on `PATH` (`7z`, `7za` or `7zz`), and Python 3 (`python3`, or `python` on Windows). Source mods' builds run Python scripts.
- Modbench 0.4.0 or later, from its [releases](https://github.com/WhiskyTangoFawks/ModBench/releases).
- A Nexus Premium account. Restore downloads each mod's file from Nexus. Without Premium, put the files in `downloads/` yourself: the downloads folder of a Wabbajack install of the same LitR version holds them.

## Steps

### 1. Fetch the old game files

Open Steam's console: enter `steam://open/console` in a browser, or in Windows' Run dialog. Run each line, and wait for each download to finish:

```
download_depot 377160 377161 7497069378349273908
download_depot 377160 377162 5847529232406005096
download_depot 377160 377163 5819088023757897745
download_depot 377160 435870 1691678129192680960
download_depot 377160 435871 5106118861901111234
download_depot 377160 435880 1255562923187931216
```

Steam writes each depot to `steamapps/content/app_377160/depot_<depot>`, and prints the folder. Leave the downloads there: Modbench finds them.

### 2. Clone the modlist

```
git clone https://github.com/WhiskyTangoFawks/FO4-LifeInTheRuins.git LitR
```

Put the clone on the drive with the space. Then copy `Fallout4.exe` from the `depot_377162` download into the clone's `Stock Game Folder/`. It is the game folder LitR runs from: the game's other files are mods. Copy it before you open the folder, or Modbench finds your Steam install as the game folder.

### 3. Open it in Modbench

1. Install Modbench: `code --install-extension modbench-<platform>-<version>.vsix`.
2. Open the clone's folder in VS Code, and trust it.
3. Log in to Nexus from the Toolbox.
4. Run Modbench: Update Masterlist, which fetches LOOT's masterlist. Git does not hold it.

### 4. Restore

Run Restore from Manifests… from the overflow menu of the Source Control view's title bar. It clones each source mod's repository, writes each mod's files from its download, and builds each source mod. It can take hours.

When it ends, read its report. It names each mod it refused, and why. Fix what you can, such as a file you put in `downloads/` by hand, and run it again: a second restore does only what is left.

A restore of the current LitR refuses these mods. They ship only through Wabbajack:

- H.A.R.D.Core - Fusion Generator Overhaul, and LitR - H.A.R.D.Core Patch, which needs it: its download holds a FOMOD inside a FOMOD.
- Pip-Boy Flashlight: its textures come from a FOMOD option that crashes.
- [PC] ENB Series and True Sight's three edited INIs: the ENB binaries have no download to restore from.

LitR - H.A.R.D.Core Patch's plugin has `HARDCore.esp` as a master. Before you deploy, read the Problems panel: it names each active plugin whose master is missing. Disable each one.

### 5. Deploy and play

1. Make an empty folder outside the clone, on the same drive, such as `LitR-Deploy`.
2. Run Modbench: Open Deployment Folder Setting, and set it to that folder.
3. Copy `Fallout4.exe` from `Stock Game Folder/` into it.
4. Run Modbench: Deploy. It hardlinks every file the game gets into the folder, and writes the plugin order.
5. Launch `f4se_loader.exe` in the deployment folder. On Linux, launch it from Steam as a non-Steam game: Modbench's [Deployment on Linux](https://github.com/WhiskyTangoFawks/ModBench/blob/main/docs/wiki/deployment-on-linux.md) says how.

After you change the modlist, deploy again: the game sees a change only after a deploy.

## Working on LitR

[Workflows](https://github.com/WhiskyTangoFawks/ModBench/blob/main/docs/wiki/workflows.md) says how manifests and mod folders sync: Update Manifests before a commit, and Restore from Manifests… after a pull. [CLAUDE.md](CLAUDE.md) holds LitR's rules for the modlist, for you and your agent.
