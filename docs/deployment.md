# Deployment

How to play LitR from Modbench with no MO2. Modbench has no virtual file system: deploy hardlinks every file the game gets into a deployment folder, and writes the plugin order to the game's `plugins.txt`. A non-Steam game in Steam launches F4SE from that folder under Proton.

This is a living document. Each step is marked Unverified until we have run it on a clean path. The end state is a working deployment and steps a player can repeat.

## Model

- The stock game folder is a source. It holds only `Fallout4.exe`, the one file no mod manages.
- The deployment folder is a sink, outside the instance, on the same filesystem as the mods. Wabbajack and git never see it, so the two folders cannot form a cycle.
- Deploy writes everything the modlist manages. The player puts `Fallout4.exe` in the deployment folder.
- The game starts through `f4se_loader.exe`, which wraps `Fallout4.exe`.
- The non-Steam game has its own Proton prefix. The prefix holds `plugins.txt`, the INIs and the saves.

## Steps

### Prerequisites

1. Steam is installed. Unverified
2. The instance is restored and open in Modbench, and `list_profiles` shows the stock game folder. Unverified

### Deployment folder

1. Make an empty folder outside the instance, such as `~/Games/FO4/LitR-Deploy`. Verified
2. Set `modbench.deployment.folder` in the workspace settings. Verified
3. Hardlink `Fallout4.exe` from the stock game folder into it. Verified
4. Run `instance_deploy`. Read the reply for warnings and left-out files. The F4SE mod's `root/f4se_loader.exe` and the Root mod's `dxvk.conf` land in the folder, every file a hardlink, and `Data/` holds 1,177 entries. Without a Steam shortcut the reply warns that it wrote no `plugins.txt`. Verified

### Steam shortcut and plugins.txt

Modbench's [Deployment on Linux](https://github.com/WhiskyTangoFawks/ModBench/blob/main/docs/wiki/deployment-on-linux.md) gives the steps: add the program as a non-Steam game, force a Proton version, launch once so Steam makes the prefix, deploy again. Deploy then finds the prefix by the program's path and writes `plugins.txt` there. LitR's program is `f4se_loader.exe` in the deployment folder.

1. Follow that page with `f4se_loader.exe`. The first launch used GE-Proton10-14 and made the prefix `compatdata/2911938886`. Verified
2. Launch options: none. The game started without the `STEAM_COMPAT_MOUNTS="/"` the MO2 shortcut has; whether that mount matters for anything else is unknown. Verified to start
3. The second deploy wrote `plugins.txt` into the prefix's `AppData/Local/Fallout4`: 616 lines, 614 enabled, as many as the profile's. `list_profiles` now names that folder. Verified

### Prefix

On Windows none of this exists: deploy, then double-click the icon. This section lists what Linux needs on top. The working MO2 prefix, made by Jackify with GE-Proton10-14, is observed, not specified: what it holds is a candidate for what Linux needs, and each item below says whether we confirmed it. We have not decided whether to recommend Jackify.

1. A fresh prefix gets default INIs on the first launch: `Fallout4Prefs.ini` has `bFull Screen=0` and 1280x720, so the game opens in a small window. Which LitR settings go in `My Games/Fallout4` is unchecked. Unverified
2. The reference prefix holds these winetricks components: `vcrun2022`, `d3dcompiler_47`, `d3dcompiler_43`, `d3dx11_43`, `xact`, `xact_x64`, `dotnet6`, `dotnet7`, `dotnet8`, `dotnetdesktop6`, `fontsmooth=rgb`, and Windows 10. Find which the game and F4SE need; the dotnet ones may be for MO2's tools only. Unverified
3. The reference prefix's registry names the game's install path (`HKLM\Software\Wow6432Node\Bethesda Softworks\Fallout4`, `Installed Path`), set to Steam's Fallout 4 folder. Check whether F4SE or the game needs it, and what it must name. Unverified
4. DXVK reads `dxvk.conf` from the game's working directory. The file holds `dxvk.enableGraphicsPipelineLibrary = False`. LitR's Fallout 4 - Root mod holds it, and deploy writes it, as a manifest's ignore does not stop deploy. Wabbajack ignores it, so a player's Root mod has none: the player creates it in `root/`. Unverified

5. Deploy also writes ENB's `d3d11.dll` into the game folder. Under Proton a `d3d11.dll` in the game folder may need a DLL override before the game loads it, and it may fight DXVK. At the first launch the loading screen showed ENB shader compile errors and the game kept running; ENB on Linux is deferred (user, 2026-11-24). Unverified

### Test

1. Deploy, and check the winners, `plugins.txt` and Overwrite's files on disk. Unverified
2. Launch from Steam. The checks are the main menu, a new game, and a save load. The game loaded the plugins under Proton, and Addictol logged a critical on a True Nights record (`dogfooding.md`). Unverified
3. In game, check Preston's face, a texture pack, FallUI and the SCOL placements listed in `dogfooding.md`. Unverified
4. Run `instance_purge`. Check that `plugins.txt` and the deployment folder are as they were. Unverified

## Pitfalls

- A user-level `modbench.deployment.folder` is ignored: deploy and the Toolbox read the workspace value only, and say "no deployment folder" without naming the cause (#2446). Set it in the workspace.
