# TODO

- [ ] The tag set: as fine as the groups need, and named weapons within a class where an icon exists. Automatic instances need tags of their own.
- [ ] The icons: each tag's icon and colour, judged in game, from FIS's full set and its `Simple` variation.
- [ ] In game: FIS's grouping settings in its MCM leave LitR's tag groups as they are, its container options that split melee and explosives into tabs of their own (`bVarAppSepMelee`, `bVarAppSepExplosive`) among them.
- [ ] Whether LitR turns FIS's AutoTags off, or keeps it as the player's fallback for an item the patch missed.
- [ ] After the sorter: Immersive Animation Framework's keywords, a patcher of their own.
- [ ] Whether junk names carry their components in `{{{ }}}`, as the Complex Sorter's did on 1,281 items: check what FallUI does with the text first.
- [ ] Whether armor names carry a weight descriptor, as the Complex Sorter's "| Light", "| Medium" and "| Heavy" rules in `dn_CommonArmor` gave.
- [ ] The order of descriptors after the pipe. The Complex Sorter put the one nearest the item first: material before legendary, paint before mod. The naming order keeps each group's order, legendary first.
- [ ] Whether the patch strips an author's prefix from a name, as the Complex Sorter stripped "(DRGN) " from 93 Beantown gnomes and "- " from Workshop Framework's holotape.
- [ ] The names a script-filled quest alias gives a misc item, such as DN015's identified samples ("Hydrochloric Acid"): the run never reads them, so they show untagged.
- [ ] UFO4P's raider torso "01" sits in `dn_CommonArmor`'s base name, as that rule set also holds America Rising 2's "Enclave Covert Suit".
- [ ] Tags to check: `ccBGSFO4116_ConsolePassword` Key or Password; the `0RRTV_ModelKitBox` boxes Other or Collectible; `00sots_CoAO_Consumable_WaterAngels` Aid or Drink; Raw Sap and DCG's honey Food or Drink; `DN015_NoneNameMisc` and `MQ102TESTLaserMusket`.
- [ ] Whether `WSFW_Blank*` are name holders Workshop Framework shows as text, and whether `HC_Antibiotics_SILENT_SCRIPT_ONLY` ever reaches an inventory: each gets no tag if so.
- [ ] In game: the Lunchbox lists' override name leaves the lunchbox's own name, as an override names only weapons and armor.
- [ ] In game: whether the Galactic Zone's animatronic alien blaster can be looted. It has no tag.
- [ ] In game: which icon `Heavy` shows. Extra Icons for FIS also defines it, with a melee workbench icon.
- [ ] Whether to retire the seven `4estGimp - … CIS INNR ini` mods, which hold only Complex Sorter rules, and the Complex Sorter rules Extra Icons for FIS ships.
- [ ] The sorter builds after Faction Paintjobs, with it enabled, as both override the same armors and lists. A patch should read only the plugins that load before it: Faction Paintjobs now reads the sorter's copies back.
