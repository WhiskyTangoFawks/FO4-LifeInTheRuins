# TODO

- Manual patch, maybe: these items' records name only some of their materials, so their own paintjobs read as changing nothing and fold into the "no paint": `0ArmorReduxHelmet` (ReduxRanger.esp), `AR_Armor_Enclave_UnderArmor` (AmericaRising2.esm), `CROSSweap_Bal` (CROSS_BreakActionLaser.esp), `Mauser` (LunarArsenal.esp), `ccFSVFO4007_DecapitalistHelmet_NonPA` (ccFSVFO4007-Halloween.esl).
- Material paths that name no file: research whether they are a problem in game before fixing any.
- In game: does a material swap need the material's extension to match?
- In game: a faction's keyword joins the filter keywords some lists already carry, such as armor weights and power armor linings, at vanilla's chance for a list's only keyword. Does the game apply each keyword, or pick one by chance?
- In game: does a template keep working with as many child templates as the patch makes? The T-60 torso has the most.
- After v1: crafting a faction's paintjob needs a quest stage.
- In game: each paint mod's recipes show once at the workbench, the replacers in place. Lever Action Wood Finish's replacer differs from its author's only in its FormIDs and its override of the lever-action rifle; Gunmetal Armor Skins has none, as its author's plugin is Creation Club style.
- A patch reads only the plugins that load before it. Today the patcher reads every winner but its own plugin, so it reads its own last output back through the sorter's copies, and a second build differs: 56 lists and 162 armors. Until then, build with `LitR - Item Sorter.esp` disabled, then build the sorter.
- Clothing colours: the old default and epic clothing tiers are gone. Unaffiliated clothing fell from 1,821 to 83 default paintjob mods, and from 2,504 to 359 epic.
- Exclusion words: 59 camo paintjobs are faction-only and never epic, and "Institute White & Red" goes to 5 colour factions.
- 188 craft-only paintjobs are claimed by no tier, among them "Grey", "Crismon", "Denim", "Flannel" and "Steel": grow the word lists?
- Railroad and VaultTec claim paintjobs but reach no item, and the Institute reaches items only through borrowed lists: keep these factions?
- Whether a power armor stand's items count as placing, so Tobias's T-51 pieces are items and keep their workbench paintjobs.
- `PreWarMilitary`: the old patch gave vanilla's `if_tmp_PA_Military` children on 92 power armor items, the patch keeps vanilla's 10.
- Whether the 27 faction-named loot containers, such as `Container_Loot_Raider_Boss`, carry the faction keyword.
- The patch reads `Unique NPCs - Creatures and Monsters.esp`, which the old patch excluded for an unrecorded reason.
- The Tesla Cannon is missing: Modbench's index splits TesCanUpdate's FormKeys by case. File it.
