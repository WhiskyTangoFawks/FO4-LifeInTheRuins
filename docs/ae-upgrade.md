# Upgrade to the Anniversary Edition

LitR runs game version 1.10.163 (old-gen). The latest runtime is 1.11.240 (18 Aug 2026), with F4SE 0.7.9. The Nov 2026 patch changes only the Creation Kit. F4SE 0.7.x does not load an old-gen DLL, so every DLL mod needs an AE build.

This survey covers each mod that ships a DLL, as of 2026-12-04. No mod blocks the upgrade.

## Update for 1.11.240

Each mod has a file built for 1.11.240.

| Mod | Now → target |
|---|---|
| F4SE | 0.6.23 → 0.7.9 |
| Address Library | 1.10.163 → 1.11.240 |
| Addictol | 1.2 → 1.8.0 |
| Place Everywhere | 1.18 → 1.22.1.1240 |
| LooksMenu | 1.6.20 → 1.7.0.4. The file description says 1.11.221; the changelog says 1.11.240. |
| Mod Configuration Menu | 1.39 → 1.11.240 |
| Crafting Highlight Fix | 1.8.8 → 1.11.240 |
| Workshop Framework | 2.4.9 → 2.6.1 |
| Baka Framework | 1.10 → 5.0.0 |
| Bullet Counted Reload System (BCR) | 2.00 → 2.05 |
| Classic Holstered Weapons System | 1.06b → 1.10 |
| High FPS Physics Fix | 0.8.13 → 0.8.23 |
| Sprint Stuttering Fix | 1.2 → 1.6 |
| Nvidia Weapon Debris Crash Fix (disabled) | 1.2 → 2.0.6 |
| Encounter Zone Recalculation | 1.0 → 5.0. Nexus also ships its source. |
| Remove Ammo from Dropped Guns | 1.0.5 → 1.2.6 |
| Garden of Eden Papyrus Script Extender | 19.7 → 23.8 |
| Empty Vendor List Bug Fix - F4SE | 2.1 → 3.1 |
| Magic Effect and Spell Engine Fixes - F4SE | 2.1 → 3.2 |
| Facial Expression and Eyetracking Engine Fixes - F4SE | 2.1 → 3.2 |
| Better Fusion Core Management - F4SE | 1.0 → 3.1 |
| Customizable Combat AI Nearby Object Search - F4SE | 1.0 → 3.1 |
| Follower AI Approach Reaction Fix - F4SE | 1.0 → 3.1 |
| Armor Penetration Bug Fix - F4SE | 1.0.0 → 1.0.4 (OG, NG and AE) |
| Energy Weapon Calculation Fix | 1.1 → 1.5.1 (OG, NG and AE) |
| Pip-Boy Light Detection Fix - F4SE | OG 1.1.0 → 1.1.1 (OG, NG and AE) |
| Inertia - Physical Movement Response System - F4SE | OG 2.0.0 → 2.3.0 (OG, NG and AE) |
| VATS Freeze Fix - F4SE | OG 1.0.0 → 1.1.1 (OG, NG and AE) |
| Disable Healing on Level-Up F4SE | 1.0.2 → 1.0.3 |
| Cell Offset Generator | 1.0.0 → 2.0.0 |
| Put Ur Gun In - Immersive Weapon Switch | 1.03 → 1.12. The description says OG only. The 1.1 changelog says "AE support", two days after 1.11.240. |
| Lunar Arsenal | `MultipleAmmoUse.dll` is an old-gen build. Multiple Ammo Use (Nexus 87129) 2.0.3.0 supports 1.11.240. |

## Test on 1.11.240

Each mod has an AE build that does not name 1.11.240. A build that uses Address Library loads on each AE runtime. One launch settles each mod: `f4se.log` names each plugin that F4SE rejects.

| Mod | AE build |
|---|---|
| Spell Perk Item Distributor | 3.1.1 (1.11.137+) |
| Base Object Swapper | 2.2.1 (1.11.137+) |
| Shadow Boost FO4 | AE 1.8.2 (1.11.159+) |
| Motion Vector Fixes | AE 1.0.4 (1.11.159+) |
| Better Console - F4SE | 1.6.2. Names runtimes up to 1.11.137. |
| Unlimited Survival Mode - F4SE | 1.6.0 ("OG, NG, AE") |
| FallUI Companion Carryweight Fix | AE edition 1.0.2 |
| Uneducated Shooter | 1.31 ("OG and AE", June 2026) |
| Blocking Overhaul | AE 1.2.2, built for 1.11.221. No source link. |
| Pip-Boy Radio Detection - F4SE | AE 1.0.1, built for 1.11.221. No source link. |

Blocking Overhaul and Pip-Boy Radio Detection have the highest risk. Their author moved five other mods to OG/NG/AE builds in Sept 2026.

## Replace with a port

The original mod is dead. Another author ports it.

| Mod | Port | Note |
|---|---|---|
| Remember Lockpick Angle - Updated | Remember Lockpick Angle NG (and AE), Nexus 96130, 1.1 | May 2026. Source: `github.com/Ungeziefi/Remember-Lockpick-Angle-NG`. Test on 1.11.240. |
| No Lockpick Activate (F4SE) | Baka No Lockpick Activate, Nexus 99750, 1.0.0 | Built for 1.11.191. Rebuild from `github.com/shad0wshayd3-FO4/BakaNoLockpickActivate`, or ask the author. |
| Whose Quest Is It Anyway | Whose Quest Is It NG, Nexus 98351, AE file | 1.11.137+ with Address Library |
| Disable Companion Collision | Disable Companion Collision AE, Nexus 99213 | 1.11.137+ with Address Library |
| Papyrus Common Library | Papyrus Common Library Anniversary Edition, Nexus 106621, 1.3.0-beta.1 | The original is deprecated. The port is a beta for 1.11.240. |
| [PC] ENB Helper for Fallout 4 | ENB Helper NG and AE, Nexus 107221, 1.5.3a | Names 1.11.240. The author calls it "AI created". |
| Discord Rich Presence REMAKE (F4SE) | Discord Rich Presence, Nexus 109058, 1.2.0 | OG, NG and AE |

## Port it or drop it

No AE build or port exists.

- Vertibird Jump: source is `github.com/reg2k/fo4-vertibird-jump`, last commit 2019 (F4SE 0.6.15). It patches hardcoded offsets. A port finds them again for 1.11.240, or rewrites the plugin on CommonLibF4 with Address Library. The author still ships 1.11.240 builds of Crafting Highlight Fix and MCM, so ask the author first.
- Rusty Face Fix: an OG-only DLL (2.0.2, March 2024). No source link. Addictol's `bFacegen` is a different fix. Ask the author, write a replacement, or drop it.
- NVIDIA Reflex Support (disabled): OG only (2022). Drop it.

## Remove

- Backported Archive2 Support System: its page says it is redundant on 1.10.980 and later.
- Workshop Framework Old-Gen Replacers.
- Engine Fixes - F4SE (Mentats): discontinued and merged into Addictol.

## Game files

- Fallout 4 - Root takes the new Steam depots: `Fallout4.exe`, `steam_api64.dll` and the other root files.
- [PC] ENB Series ships ENBSeries 0.501 from the True Sight ENB package. AE support is not confirmed. Check enbdev.com.

## Not surveyed

The update also changes `Fallout4.esm`, the DLC masters and the Creation Club content. Check previs, the LitR patches that edit vanilla records, and the plugins built against old-gen masters.

## Sources

- Nexus GraphQL API (`api.nexusmods.com/v2/graphql`): file lists, file descriptions and changelogs.
- [F4SE](https://www.nexusmods.com/fallout4/mods/42147)
- [Address Library for F4SE Plugins](https://www.nexusmods.com/fallout4/mods/47327)
- [modlag.com: F4SE and 1.11.240](https://modlag.com/fallout4)
