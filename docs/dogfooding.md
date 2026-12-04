# Dogfooding: LitR into Modbench

The checklist for getting LitR into Modbench, goals 2–7 on the ModBench tracker. Temporary: never pushed, deleted when we're finished.
This is a living document. Everytime you complete an action update it here.

Two goals run in parallel: get LitR organized and working through Modbench and git, and file each Modbench bug. Open each finding on the ModBench tracker when it is met, labelled `needs-triage`; the tracker is its record, not this file. A bug is reproduced on the running build first, and gives the steps, what happened and the spec line it breaks. When no tool does a job, after trying Modbench's tools, it is an enhancement: "no tool for X; I did Y by hand". Work the open items top-down. A blocked item names its blocker, by issue number when the blocker is a bug; resume at the first item that isn't blocked. Tick items and add blockers and new items as the work happens. Test each action through the user's UI and through the MCP server.

Detail on finished work lives in git history and in `~/.cache/mbq/` (scripts, comparisons, LitR's old plugin copies in `litr_copies/`). The checklist before each cleanup: `~/.cache/mbq/dogfooding.before-cleanup.md` (2026-11-08) and `dogfooding.before-cleanup-2026-12-04.md`, which holds every closed item's record. History rewrite backup mirror: `~/Games/FO4/litr-history-rewrite/backup.git`.

Document as we go. Suprising choices, pitfalls, and such need to be documented. If it's not obvious where, ask the user.

## Principles to store in the repo

Each principle names where it could live. The user decides each home.

- Modlist policy and working rules belong `CLAUDE.md`
- Migration advice: `docs/migration.md`

### Working rules kept here (temporary)

1. Merging a member mod into its page's mod: `~/.cache/mbq/merge_repo.py TARGET MEMBER...`, copy the member's gitignored copy-step files, move its built files into the target's mod folder, uninstall it, build the target, then delete its source folder.
2. Run one gesture at a time and check its result before the next, while Modbench's load order reconcile is slow.
3. Build Faction Paintjobs with `LitR - Item Sorter.esp` disabled, then re-enable the sorter and build it: a patcher reads every winner but its own plugin, so Faction Paintjobs otherwise reads its own last output back through the sorter's copies (56 lists, 162 armors differ). Until a patcher reads only the plugins that load before it (both patchers' `TODO.md`).

### Modbench walkthrough model (Modbench: the shipped walkthrough)

1. Settings go in mod folders the modlist repository holds.
2. A small patch specific to the modlist is decompiled into a source folder the modlist repository holds, and holds the delta, not a vendored copy.
3. A plugin replacer has its own repository, so taking the author's update stays clean.
4. A patcher's output is a source mod: a submodule when the patcher is versioned in git, a source folder the modlist repository holds when the patcher ships as a script in a package.
5. Organization is the user's: single-responsibility mods with few dependencies maintain best, and separators organize them.

## Open

### Modbench findings to file

Checked on the running build (32691581d, 2026-12-04): filed #2526 (TesCan's FormKey case split), #2527 (update manifest on a source folder records its git-ignored files), #2528 (`make_patch_plugin` refuses a flag given only raw, and `ComparisonValue: 0.0`). Not bugs: update manifest refusing a built mod (its description: `mod_build` records it), version in git staging with `commit: false` (plugins.md, Version in git, story 2: git tracks them), `select_rows` running out of memory (the scripting guide warns a SELECT carrying body can). #2338 already has the pack step's timing. Not reproduced, so file when met again:

- [ ] `mod_build` gives a new plugin its plugin order line only after a delay, not on return
- [ ] Mod rename waited minutes for mEdit while it was stalled, though a rename touches no record
- [ ] Update manifest records a source folder's git-ignored files (`.pytest_cache/`, `.ruff_cache/`, `__pycache__/`, `scratch/`) in Faction Paintjobs', LitR - Item Sorter's and LitR - SeeRegionNamesOnSaves' manifests, and names FOLIP's download as a package of the last: pytest's `stepwise` cache holds `[]`, as FOLIP's `UserSettings.json` does. The three manifests stay uncommitted until it is filed
- [ ] The pre-push hook (`prePushHook.ts`) checks each pin of each pushed commit with its own `ls-remote` and fetch: `modbench-baseline`'s first push, 188 commits and 86 pins, took it 387 s and passed, and GitHub had closed the push's connection by then ("Connection to github.com closed by remote host")
- [ ] A new plugin's line lands winning-most (`spec/surfaces/plugins.md`, Sorting rules story 9), so the cleanup's new plugins collected after the generated patches (placed 2026-12-04). Land it after the plugins of the mods its mod wins over, or flag a plugin outside its mod's block: the user's decision

### 2 — LitR is in Modbench

- [ ] Known problems, no action now (recount 2026-12-04: 661). Lunar Arsenal 353: with its restructure (Later). SCOL meshes no file holds, 162: not problems (user, 2026-12-04), #2529: Beantown 123, Diamond City Vendor Clutter 17, Vault Boy 14 (Capital Wasteland ships them under `SCOL/ClassicBobbleheads.esl/`, Model.File says `.esp`), Nai's Goodneighbor 7, Radspiders Redux 1. WSFW - Orphans' 7 child hair meshes: each child draws a baked FaceGen head. A Forest's 7 LOD paths (`Trees/Elm/` for `Trees/Institute/`): later (user). Game files, about 40: goal 4. ENB Series 12, True Sight 3: Later. Pip-Boy Flashlight (FOMOD crash), H.A.R.D.Core (nested `.fomod`), Harder VATS (disabled), SuperAlloys Right Arm STS Patches and LitR Green Landscape Textures (manifest names a source): decided. No host 5: as planned for local repos. Record shapes 5: Region Names and Fast Travel Signs ignored, SotS's XWPG count fixed by LitR - South of the Sea Patch, Selakii's not loaded (#2341, #2342, #2343, #2345). LOOT: about 22 group placements (Information), `TrueStormsFO4-NukaWorld.esp` kept (it alone sets `TrueStorms_NukaWorldInstalled`). The 3 generated patches' Plugin source unreadable: #2524. "Made from several packages": Information. Inherited, no effect: Raider PA Chop-Shop's `modcol_PA_Raider_Torso_Misc` includes 0009C3, which its own plugin lacks, as the author ships it; Dangerous Deathclaws' `DeathclawAOEAttackExplosion` keeps vanilla's `Effects\TempPowerArmorHeavyImpactExplosion.nif`, which no vanilla archive holds; K198Recruit's quest names `Fragments:Quests:QF_K198Recruit_0100000F`, which no package ships
- [x] LOOT's ITMs in `3DNPC_FO4_DLC.esp` (CRC 0x2289431A, LOOT's dirty 2.5): no action, as they revert nothing. Modbench's compare finds 2 identical to their master, not LOOT's 5 (FO4Edit 4.0.2): the cell `f3DNPCNiah01`, which TFTC's Previsibines patch overrides after it, and Audrey's idle chatter INFO, which no other plugin holds. REFramework's Patch Hub note (Information): the Hub is installed and its patches for AmericaRising2 and AutoAxe active; no other plugin it names is in LitR
- [x] 2 problems no folder in the panel's count accounts for: the tool's `byFolder` sums to its 661, and the panel shows 661 (user, 2026-12-04)
- [ ] `GamePath` in `compiler_settings.json` is the Steam folder, not the Stock Game Folder, so the filter leaves it raw (public since 4e9eac08): the user's decision
- [x] Precombine SCOL meshes, 21 placements in no winning precombine list and with no NIF anywhere, as both authors ship them: Beantown 14 interior (BTIntWarehouseBuildings 001023, BTIntConHouse12 030C99, BTIntPollysBasment 061001, BTIntWarehouseBuildings01 85D297) and 4 exterior (02D25C in 00DB85, PRP's list leaves it out; C2584A in 00DB33; 0C0898 in LexingtonExt04; D3FF2B in BillysHouseExt); Diamond City Vendor Clutter 3 (Dugout Inn 0336E1, Fallons 02090E, Colonial Taphouse 01C612); Radspiders Redux's `MOD01HugeWeb` 00F2FC, placed 3 times. Vanilla does it too (`~/.cache/mbq/scol/`): 134 of its 3,509 SCOLs name a mesh no archive holds, and 14 of their placements are enabled and in no precombine list, such as Nuka-World's `DLC04_GamestandSC01_Blue` (011100, 4 placed), Automatron's standing construction light (00E2FF, 5 placed) and Far Harbor's `DLC03_PierRailingLong02SCBuoy01` (03DC68); no mod, PRP included, ships their meshes or overrides them. So a SCOL with no NIF is not a problem (user, 2026-12-04): #2529
- [ ] Problems, no way to ship (13 on `compiler_settings.json`). My merged mods' files no download holds: each gets one main file holding all it ships (Uploads, below). VaultGirlDistribution.esp ships once the split is published. See-Through-Scopes unpacks 9 `.hkx` from the author's BA2, which Modbench does not look inside: goes with Fatigue (Later). Deferred: H.A.R.D.Core. Known: TesCan, Remnants (goal 4). Each LitR header-only loader's path tagged Include (#2505: no quick fix does it)
- [ ] SBS's 51 and Unique Creatures' 46 paths that name no file: fixed by `~/.cache/mbq/cleanup/fix_paths.py` and built with no problem left. SBS: 42 unreferenced `vss/Others` stair statics deleted; 9 store chairs modelled `vendortest\vendorcustomchair.nif` now vanilla's `PlayerHouse_Ruin_ChairKitchen01.nif`. UC: 17 ghoul swaps lose a self-swap matching no file; 9 radroach wings `.BGSM` to the `.BGEM` the BA2 holds; the SavrenX glowing bloatfly and stalker scorpion, whose materials were never made, deleted; Nuka-World's brown tabby cat swap emptied. Committed and pushed (SBS 197cfb5, UC d673122; modlist f4a7befc). Next: publish each as a new file version (user), by hand until Modbench publishes (#328)
- [ ] In game, for the user, after a deploy:
  - Drunken Gnomes completes on picking up the hideout key
  - At Necropolis, the radio beacon is powered once the reactor is on (SotS XWPG count)
  - DECAY's hunter feral ghouls (level 35 on) wear the plain feral skin; ILM's chewed contaminated Buffout bottle shows the Buffout mesh; RAMO's painted robot armor shows a white neck cuff; Home Plate's small sauce pan is in place
  - SBS's store chairs look right with a vendor reading in them; radroach wings show their variant's material
  - LessLoot - DCGuard_Overhaul.esp, rebuilt on The Bleachers' records: its recipes off, references disabled, loading screens
  - Vault Girl bobbleheads still distribute from VaultGirlDistribution.esp, split out of Random Valuables Redux
- [ ] Addictol's critical on the first deployed launch (2026-11-24): `LowHealthImod` (IMAD `10C445:Fallout4.esm`), overridden by True Nights v03.esp and its FH-NW patch with `CinematicSaturationMult` as four empty entries, "an invalid key size of zero". True Nights - Crash Fix (Nexus 93672, 2.0) replaces `True Nights v03.esp` without the override, installed as shipped and deployed (uncommitted). Left: launch and see whether Addictol still names the FH-NW patch's copy, which holds the same override
- [x] Unpushed: ILM d2fe6db, DECAY Redux 9b8373f: pushed
- [ ] Merge `modbench-baseline` into `main`, when the user says (2026-11-17: not yet). Nothing blocks it
- [ ] `docs/migration.md` into ModBench's `docs/wiki/workflows.md`, wording approved

### For the user

- [ ] Uploads, future work, not dogfooding (user, 2026-11-17): Wabbajack ships a changed file as a diff against a download holding a file of that name, so `unpackaged` on my mods needs no upload to ship. But a merged mod should be one main file holding every file it ships, so Modbench's judgement agrees (2026-11-27): SBS (21 plugins from page 84015's other files), UNPCs (10 from Minor Conflict Resolution Patches), INI (7), Unique Creatures (4), RVR (2), SBotC (2), FGEP (Legendary Tanks), WSMAR (HSM Armor), Vault Boy (VaultGirlDistribution). LitR's edits to my mods never uploaded (Content Carnival, Gun Patch Emporium, Gameplay Patch Bodega, the UNPCs, BotC Simplified, Dangerous Deathclaws' biped names, Random Valuables Redux's `_gkx_addchem1`, INI's LBPAC enchantments). Check first: LeverActionWoodFinish's attach slot, Ashlands' rebalance
- [ ] Enhanced Color Correction's variant ("Darker"; only 1.01 is downloaded), disabled meanwhile. Redownload SavrenX Dogmeat 4k
- [ ] H.A.R.D.Core - Fusion Generator Overhaul, installed by hand from the download's inner `HARDCore.fomod`: check at the Wabbajack compile that Wabbajack finds its three files inside the nested archive
- [ ] Delete `copyright-free` on GitHub (Whisky's Tunes), when the user says. Whatever linked streamers to the branch, likely the Nexus page, goes with it

### Later

- [ ] Lunar Arsenal becomes a modular patching framework, after LitR's first Modbench release (user, 2026-11-15): it works and ships as it is. Target: `spec/architecture.md` in its source repository (framework, one replacer per weapon source, a distribution plugin owning every leveled list); a major version, as it breaks saves. Spec committed (8f442f1), with the design sheets in `sheets/` and zMerge's `merge.json` and `map.json` in `zmerge/`; open questions in its `TODO.md`. Evidence: the pre-merge instance `~/Games/FO4/LunarArsenal`, whose standalone members are current, its zMerge `merge.json` and `map.json`; `~/.cache/mbq/arsenal/` (members.tsv, weapons.tsv, the Nexus page); design sheets `~/Downloads/Arsenal - Rebuild - *.csv` and `FO4 Unique Weapons and Armor - *.csv`. Next, when it resumes: the slot map, then `references.md`
- [ ] With it: its 353 problems. 968 paths that name no file when counted (2026-11-17): 672 `.wav` paths the game plays from its `.xwm` (#2293); 7 path mistakes (6 records name `SoundX/` for `Sound/`, `PlasmaFire02SmallFXSP.nif` loose without `Meshes/`); 117 no file holds, 106 of them a `Sound/FX/modern_warfare_4/` pack. Its SuperMutantRedux.esp replacer lacks the original's 03039B (Bodega's LunarScaling-SMR) and 0008E7 (WSMAR, and `Lunar - SMR - HSMArmor.esp`); WSMAR's 000C08 is in neither copy. The source manifest's uncommitted update names Lunar Arsenal 2 Alpha3 (81133) and 0.7 where Extra Uniques, Super Mutant Redux and SotS were, as the older downloads hold the same bytes
- [ ] True Nights covers some weathers and not others: its plugins win 38 of the 127 winning weathers, and the other 89 (mostly vanilla and the DLCs') keep vanilla night values. Investigate a script that copies True Nights' night fields onto the uncovered weathers, as a generated patch (goal 5's shape). Open: which True Nights weather is each one's template, and whether its night values suit weathers it never touched. Read its Nexus page (65289) first
- [ ] Holotape Sorting made by a script rather than by hand
- [ ] True Storms Regions: both plugins override `DowntownRegion`; one is dead on it
- [ ] Harder VATS, disabled for now
- [ ] ENB: separate ENB's own files from True Sight's
- [ ] Radfall: an optional add-on; adopting its repository is design work
- [ ] A texture optimizer that runs on Linux, as a build step between unpack and pack
- [ ] Replace Fatigue and See-Through-Scopes (Resources Only) with https://www.nexusmods.com/fallout4/mods/107296 (user, 2026-11-27); dig in first

### 3 — My mods are source

Every mod I authored is a source mod with a remote and a submodule of the modlist repository. Done but Lunar Arsenal; local, another author's plugin: Beantown Interiors, Nai's Goodneighbor, NoRespawns, Prydwen.

- [ ] Lunar Arsenal: deferred with its restructure, which leaves its archives only the assets Arsenal makes or changes, the rest from their authors' downloads
- [ ] Acceptance: each compiles with no Problems-panel error, and a Wabbajack compile of LitR succeeds

### 4 — LitR restores

- [ ] The game's mods read as otherBytes against the Steam install, which is next-gen (buildid 24564252): Fallout 4's esm and 7 BA2s (v1 archives in the mods, v8 in the install), Automatron's esm and 2 BA2s, 14 root files, and only the esm or esl of the other 5 DLCs and 7 CC mods. Restore reads game files only from the game folder and the Steam install, so a depot fetched by hand with `download_depot` goes unread: #2530 (2026-12-04). Then fetch, and verify each by hash against the mods: 377161 at 7497069378349273908 and 377163 at 5819088023757897745 (downgrade guides agree), 435870 at 1691678129192680960, 435871 at 5106118861901111234, 435880 at 1255562923187931216 (unverified). 377162 done (5847529232406005096, the stock `Fallout4.exe` byte for byte); 377164 likely unneeded, as `Fallout4 - Voices.ba2` matches the install. The root's INIs that differ from every depot are LitR's edits: they go to a LitR Config mod
- [ ] The masters LitR cleans are a source mod that builds replacers with `clean.py`, the game mods staying as their depots ship them. Far Harbor's, Nuka-World's, Contraptions' and Vault-Tec's esms differ though their depots are unchanged since 1.10.163, and the 7 CC esls though their archives match: likely cleaned. Next, needing no depot: clean the install's copy of these 11 and compare each with LitR's by normalised body. 1.10.163's depots hold no CC content, so the CC mods' package is the install's current depots
- [ ] TesCan and Remnants: LitR holds an older release than the install's (TesCan's Main.ba2 holds 72 files against 261), which no host serves. Adopt the install's release (an in-game test on 1.10.163 with Backported Archive2 Support System, and `Lunar - Remnants.esp` checked against it) or drop them: the user's decision
- [ ] The restore test needs room: 61 GB free, against 110 GB of mods and 98 GB of downloads, and 377161 is most of the game. A second disk, or a sample of mods: the user's decision
- [ ] Acceptance: a restore from the modlist repository and the downloads reproduces LitR, and a Wabbajack compile succeeds

### 5 — Generated patches run in Modbench

Each patcher is a Modbench script that makes its patch with `make_patch_plugin`. Decided over a Synthesis patcher (user, 2026-11-21). Done: LitR - SeeRegionNamesOnSaves, Faction Paintjobs and LitR - Item Sorter, each v1.

- [ ] LitR - SeeRegionNamesOnSaves in game: a save in an exterior cell names its region
- [ ] Faction Paintjobs in game: each paint mod's recipes show once at the workbench, and a made "No Paint" (police glasses); NPCs of several factions (the Nuka-World gangs, the Atom Cats, a Disciple in raider gear) and unaffiliated gear wear their tiers' paintjobs, some gear plain; Brotherhood rank suits wear their rank paint, a faction's power armor suit one paintjob, a found suit none; Gunmetal and Clothing Color Variety paintjobs whose swaps lost parts recolour what is left and keep the rest vanilla; the assumptions in `spec/algorithm.md` and the in-game questions in its `TODO.md`
- [ ] LitR - Item Sorter in game: the weapon tab's groups and icons, a receiver swap moving a weapon between groups, and names with descriptors on the subtitle line; the apparel tab's groups and borrowed icons, power armor names, and labels stripped; aid icons in FIS's stock groups, [Resource] in the workbench's requirement lists, fusion cores' group; the Quest Items group in the misc and junk tabs, Pip-Boy and containers, valuable junk in FIS's valuables group in containers, `add-taggroups` working with no `when` and with FIS's iVarMisc and iVarJunk, [Settings] on config holotapes, magazine numbers, and name holders shown with no tag; the weapon tab's Other group, the Paddle Ball's tag by its patch keyword, Final Judgment, Survivor's Special and Protectron's Gaze tagged while in their aliases, (Broken) and Graf's colours on the subtitle line; the in-game questions in its `TODO.md`
- [ ] Synthesis Patcher (`Synthesis.esp`): Synthesis, a Mutagen tool, running only FOLIP's LOD generation (https://www.nexusmods.com/fallout4/mods/61884), the step before LOD
- [ ] LitR - FaceGen: an external tool (https://www.nexusmods.com/fallout4/mods/86374). Unknown whether it runs on Linux, or how it fits Modbench
- [ ] LitR - Lod: DynDOLOD and xTexGen, programs with UIs that run on xEdit's engine. A standalone version on Modbench is the candidate; how much of them to own is undecided
- [ ] Acceptance: each regenerates its patch. A port (regions) shows no unexplained diff against the patch the old tool made; a redesign (FPD, the sorter) meets its spec's stories

### 6 — Maintaining without MO2

- [ ] Deployment, tested in game: `docs/deployment.md` is the plan and the record. The deployment folder is a sink outside the instance, the stock game folder a source; a non-Steam shortcut launches F4SE (user, 2026-11-24). Next: find the VS Code setting, deploy, check the result on disk
- [ ] Dev tools are VS Code user tasks (`mods.md` § Build, story 14). LitR keeps its two FO4Edit executables in MO2 until Modbench deploys
- [ ] Acceptance: one Nexus update and one FOMOD install, each in Modbench alone

### 7 — LitR releases

- [ ] Move FO4Edit out of the instance, and remove `tools\\FO4Edit` from `NoMatchInclude`. Blocked: waits for Modbench to deploy
- [ ] Optional: ask GitHub Support to purge `refs/pull/*`, which still reach the old history's binaries
- [ ] Acceptance: Wabbajack compiles and publishes LitR; tag v1
- [ ] Delete this file

### Modbench, beyond bugs

- [ ] Agent onboarding: server instructions carry the rules and point at a guide holding the walkthrough. Prework: classify each action as a gesture, a safe hand action, or a hand action with implications Modbench must carry. Notes so far: moving a plugin between mods by hand keeps its line, but is unsafe into or out of a source mod, as a copy, under a new name, or into a disabled mod; hand actions with no gesture: moving files between mods, copying a plugin under a new name, deleting a retired source folder
- [ ] Teach medit: plugin content is read only through `select_rows`, `read_record` or a medit script. An agent that parses bytes misses CC plugins, misreads which copy loads, and reads float rounding as a change
- [ ] Gestures expose each setup, since a user discovers what Modbench does through its gestures
- [ ] Handoff for a grill, a spec change: git holds by default only the files the user owns. `whitelistIgnoreList` (`layout.ts:212-213`, since fb303961a) lets in LOOT's `masterlist.yaml` and `prelude.yaml` beside `userlist.yaml`; instance-repository.md story 2 says what a clone needs, not who owns it. Proposed: "The repository to hold by default only the files I own: what a clone needs to rebuild my modlist that no package, host or tool rebuilds. A file a tool fetches, such as LOOT's masterlist and prelude, stays out." Open: whether Modbench updates an ignore list written before a default changed (LitR's held none of the three, so its userlist stayed out until 5eeaad8)
- [ ] Idea for a grill, a spec change: an acknowledged problem. The user records a reason; the problem drops to Information showing it, and returns when its state changes. For decided cases such as H.A.R.D.Core's nested `.fomod`, Pip-Boy Flashlight's FOMOD crash and the texture loaders (#2246). Today: no suppression, by Never silently wrong; VS Code's Problems filter only hides from view

### Future releases

- [ ] Faction Housing Overhaul, removed with its Bobblehead Stand Fix and LitR's FHO PRP patch (a map marker cell by the Castle). The AiO's Far Harbor file mis-masters its own references to DLCCoast in the physics reference lists of 5 cells (about 950 entries), ships previs only for Railroad HQ, and is not PRP compatible (PRP's author, BenRierimanu, on the Posts tab, 28 Jun 2025). The single files (13035, 13218, 13490's FAR HARBOUR file, 15767) have correct lists and ship their previs; Castle 1.1 edits the Castle exterior, which the AiO 1.2 moved away from. The fix to bring it back: a patch after FHO that forwards PRP's previs fields for its cells, so FHO's objects render outside the precombines; first check FHO's moved or disabled vanilla references against PRP's precombines. Restoring it breaks saves (the author: empty every container first)
