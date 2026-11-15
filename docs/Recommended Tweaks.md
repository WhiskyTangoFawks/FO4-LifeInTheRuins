# Recommended Tweaks

LitR ships one configuration, for mid-range PCs. These tweaks fit it to other hardware. Each is a setting you change yourself, in MO2, in the mod that holds the file. An update of the list resets these files, so make each change again after an update.

## Video memory

ENBoost lets the game use system RAM when it runs out of video memory. LitR ships it set to 12 GB, in `LitR Config - ENB Series`, file `root/enblocal.ini`, setting `VideoMemorySizeMb=12288`. The best value depends on your system. [This video](https://www.youtube.com/watch?v=xSz84F1kgkM) shows how to find it.

- If the game crashes, or your card has less video memory, lower the value, for example to `8192`.
- A higher value rarely helps, and can cost performance and stability.
- If textures load late, the game stutters, or faces turn brown, try a different value.

## Lower-end PCs

- Run the game at 1080p or lower. 1440p costs a lot of performance in Fallout 4.
- Less grass: in `LitR Config - True Grass`, open `TrueGrass.ini` and set `iMinGrassSize=50`. A higher value gives less grass and more FPS. Do not go below 20, True Grass's default.

## Steam Deck

Install the list with Jackify. Then apply the lower-end tweaks above, and these:

### Before you play

- Install [CryoUtilities](https://youtu.be/C9EjXYZUqUs) with its default settings.
- [Enable Huge Pages](https://youtu.be/C9EjXYZUqUs?t=986).
- Install VC++ 2019 with Protontricks. Several mods in the list need it. [This video](https://www.youtube.com/watch?v=8q2HuokqJo4) shows VC++ 2022; select VC++ 2019 instead.

### Mods

- Disable every mod whose name starts with `[PC]`.
- Install the [downscaled textures](https://www.nexusmods.com/Core/Libs/Common/Widgets/DownloadPopUp?id=291438&nmm=1&game_id=1151).
- Install [Baka Fullscreen Pip-Boy](https://www.nexusmods.com/fallout4/mods/73560). The map runs at reduced resolution with upscaling, and this mod works around it. It also makes the Pip-Boy readable on the Deck's screen.
- Install the [Fallout 4 Upscaler](https://www.nexusmods.com/fallout4/mods/68586) and the [Upscaler Base Plugin](https://www.nexusmods.com/site/mods/502), and the FSR2 DLLs from the Upscaler's page.

Tag each mod you install with `[NODELETE]`, so an update of the list does not remove it.

### Frame rate

High FPS Physics Fix caps the frame rate in game, and lifts the cap during loading screens so they load faster. The Deck's own limits must be off for this to work.

- In `LitR Config - High FPS Physics Fix`, open `F4SE/Plugins/HighFPSPhysicsFix.ini`. Set `EnableVSync=false`, and `InGameFPS=30.0` or `InGameFPS=40.0`.
- In Steam, Settings, Display, Advanced: disable "Enable Unified Frame Limit Management". This lets you set the refresh rate to 40 with no frame limit.
- Disable VSync and the frame limit in the Deck's performance settings.
